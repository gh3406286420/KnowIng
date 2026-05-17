import json
import logging
import requests

logger = logging.getLogger(__name__)


def ask_ai(prompt: str, config: dict) -> str:
    api_key = config.get("api_key", "")
    model_name = config.get("model_name", "gpt-3.5-turbo")
    api_url = config.get("api_url", "https://api.openai.com/v1").rstrip("/")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model_name,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
    }

    resp = requests.post(f"{api_url}/chat/completions", headers=headers, json=payload, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def extract_questions(text: str, custom_prompt: str, config: dict, existing_questions: list = None) -> list:
    # Build context about existing questions for re-extraction
    context = ""
    if existing_questions:
        existing_list = "\n".join(
            f"{i+1}. {q.get('question_text', q.get('questionText', ''))}"
            for i, q in enumerate(existing_questions)
        )
        context = f"\n\n===== 当前已提取的问题 =====\n{existing_list}\n===== 当前已提取的问题结束 =====\n\n用户要求：{custom_prompt}"
    
    full_prompt = f"{custom_prompt}{context}\n\n文本：\n{text}\n\n请直接返回JSON数组，不要有其他文字。"
    result = ask_ai(full_prompt, config)
    logger.info(f"AI extract raw response (first 500 chars): {result[:500]}")
    # Check if result is an error message from a failed API call
    if result.startswith("请求AI时出错") or result.startswith("解析AI响应时出错"):
        raise RuntimeError(result)
    try:
        start = result.find("[")
        end = result.rfind("]") + 1
        if start >= 0 and end > start:
            json_str = result[start:end]
            questions = json.loads(json_str)
            if isinstance(questions, list):
                # Normalize: convert string items to dicts with question_text key
                questions = [{"question_text": q, "answer": ""} if isinstance(q, str) else q for q in questions]
                if not questions:
                    logger.warning(f"AI returned empty array. Raw response: {result[:500]}")
                return questions
        logger.warning(f"No JSON array found in AI response: {result[:500]}")
        return []
    except (json.JSONDecodeError, ValueError):
        logger.warning(f"JSON parse failed, wrapping raw text. Response: {result[:500]}")
        return [{"question_text": result}]


def ask_ai_stream(prompt: str, config: dict):
    """Stream AI response chunks via OpenAI-compatible streaming API."""
    import json as _json
    api_key = config.get("api_key", "")
    model_name = config.get("model_name", "gpt-3.5-turbo")
    api_url = config.get("api_url", "https://api.openai.com/v1").rstrip("/")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model_name,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
        "stream": True,
    }

    resp = requests.post(f"{api_url}/chat/completions", headers=headers, json=payload, timeout=120, stream=True)
    resp.raise_for_status()

    for line in resp.iter_lines(decode_unicode=True):
        if not line or line.startswith(":"):
            continue
        if line.startswith("data: "):
            data_str = line[6:]
            if data_str.strip() == "[DONE]":
                break
            try:
                obj = _json.loads(data_str)
                delta = obj.get("choices", [{}])[0].get("delta", {})
                content = delta.get("content", "")
                if content:
                    yield content
            except (_json.JSONDecodeError, KeyError, IndexError):
                continue