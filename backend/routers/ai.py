from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Question, UserSettings
from schemas import AIAskRequest, AIExtractRequest, AIExtractOut, AIQueryRequest, AIQueryOut
from services.ai_service import ask_ai, extract_questions, ask_ai_stream
from services.langgraph_service import qa_agent_query
from fastapi.responses import StreamingResponse

router = APIRouter(prefix="/api/ai", tags=["ai"])


def _get_ai_config(db: Session):
    settings = {}
    for s in db.query(UserSettings).all():
        settings[s.key] = s.value
    return {
        "api_key": settings.get("api_key", ""),
        "model_name": settings.get("model_name", "gpt-3.5-turbo"),
        "api_url": settings.get("api_url", "https://api.openai.com/v1"),
    }


@router.post("/ask")
def ai_ask(data: AIAskRequest, db: Session = Depends(get_db)):
    config = _get_ai_config(db)
    if not config["api_key"]:
        raise HTTPException(400, "API key not configured. Please set it in Settings.")
    prompt = f"题目：{data.question_text}"
    if data.options:
        prompt += f"\n选项：{data.options}"
    if data.answer:
        prompt += f"\n参考答案：{data.answer}\n请判断参考答案是否正确，如果不正确请给出正确答案并解释。"
    else:
        prompt += "\n请给出这道题的答案并解释。"
    result = ask_ai(prompt, config)
    return {"answer": result}


@router.post("/ask-question")
def ai_ask_question(question_id: int, db: Session = Depends(get_db)):
    config = _get_ai_config(db)
    if not config["api_key"]:
        raise HTTPException(400, "API key not configured")
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    prompt = f"题目：{q.question_text}"
    if q.options:
        prompt += f"\n选项：{q.options}"
    prompt += "\n请给出这道题的答案并解释。"
    result = ask_ai(prompt, config)
    return {"answer": result}


@router.post("/extract", response_model=AIExtractOut)
def ai_extract(data: AIExtractRequest, db: Session = Depends(get_db)):
    config = _get_ai_config(db)
    if not config["api_key"]:
        raise HTTPException(400, "API key not configured")
    custom_prompt = data.custom_prompt
    if not custom_prompt:
        if data.mode == "questions_only":
            custom_prompt = "请从以下文本中提取出所有问题，保持原意，以JSON数组格式返回，每个问题包含question_text字段。尽可能基于原文，不要修改原意。"
        else:
            custom_prompt = "请从以下文本中提取出所有问题和答案，保持原意，以JSON数组格式返回，每个问题包含question_text和answer字段。如果原文没有明确答案，answer设为空字符串。尽可能基于原文，不要修改原意。"

    result = extract_questions(data.text, custom_prompt, config, data.existing_questions)
    return {"questions": result}


@router.post("/query", response_model=AIQueryOut)
def ai_query(data: AIQueryRequest, db: Session = Depends(get_db)):
    config = _get_ai_config(db)
    if not config["api_key"]:
        raise HTTPException(400, "API key not configured")

    web_enabled = data.enable_web_search
    if not web_enabled:
        settings = db.query(UserSettings).filter(UserSettings.key == "web_search_enabled").first()
        if settings and settings.value == "true":
            web_enabled = True

    all_questions = db.query(Question).all()

    result = qa_agent_query(
        query=data.query,
        questions=[{"id": q.id, "text": q.question_text, "answer": q.answer or ""} for q in all_questions],
        config=config,
        enable_web_search=web_enabled,
    )
    return result


@router.post("/ask-question/stream")
def ai_ask_question_stream(question_id: int, db: Session = Depends(get_db)):
    """Stream AI answer via SSE for a specific question."""
    config = _get_ai_config(db)
    if not config["api_key"]:
        raise HTTPException(400, "API key not configured")
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    prompt = f"题目：{q.question_text}"
    if q.options:
        prompt += f"\n选项：{q.options}"
    prompt += "\n请给出这道题的答案并解释。"

    def generate():
        try:
            for chunk in ask_ai_stream(prompt, config):
                import json as _json
                yield f"data: {_json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            import json as _json
            yield f"data: {_json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.post("/ask/stream")
def ai_ask_stream(data: AIAskRequest, db: Session = Depends(get_db)):
    """Stream AI answer via SSE."""
    config = _get_ai_config(db)
    if not config["api_key"]:
        raise HTTPException(400, "API key not configured")
    prompt = f"题目：{data.question_text}"
    if data.options:
        prompt += f"\n选项：{data.options}"
    if data.answer:
        prompt += f"\n参考答案：{data.answer}\n请判断参考答案是否正确，如果不正确请给出正确答案并解释。"
    else:
        prompt += "\n请给出这道题的答案并解释。"

    def generate():
        try:
            for chunk in ask_ai_stream(prompt, config):
                import json as _json
                yield f"data: {_json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            import json as _json
            yield f"data: {_json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.post("/query/stream")
def ai_query_stream(data: AIQueryRequest, db: Session = Depends(get_db)):
    """Stream AI query answer via SSE using LangGraph agent context."""
    import json as _json
    config = _get_ai_config(db)
    if not config["api_key"]:
        raise HTTPException(400, "API key not configured")

    web_enabled = data.enable_web_search
    if not web_enabled:
        settings = db.query(UserSettings).filter(UserSettings.key == "web_search_enabled").first()
        if settings and settings.value == "true":
            web_enabled = True

    all_questions = db.query(Question).all()

    from services.langgraph_service import qa_agent_query_stream

    def generate():
        try:
            for chunk in qa_agent_query_stream(
                query=data.query,
                questions=[{"id": q.id, "text": q.question_text, "answer": q.answer or ""} for q in all_questions],
                config=config,
                enable_web_search=web_enabled,
            ):
                if isinstance(chunk, dict) and "sources" in chunk:
                    yield f"data: {_json.dumps({'sources': chunk['sources']}, ensure_ascii=False)}\n\n"
                else:
                    yield f"data: {_json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {_json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.post("/extract/chat")
def ai_extract_chat(data: dict, db: Session = Depends(get_db)):
    """ReAct Agent chat for interactive question extraction. SSE streaming."""
    import json as _json
    config = _get_ai_config(db)
    if not config["api_key"]:
        raise HTTPException(400, "API key not configured")

    messages = data.get("messages", [])
    questions = data.get("questions", [])  # current state from frontend

    from services.extract_agent import run_extract_agent

    def generate():
        try:
            for chunk in run_extract_agent(messages, questions, config):
                yield f"data: {_json.dumps(chunk, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {_json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")