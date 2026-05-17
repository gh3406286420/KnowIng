"""LangGraph-based QA agent that searches the question library and answers based on content."""
import json
import requests
from services.bm25_service import bm25_search


def _call_llm(messages: list, config: dict, tools: list = None) -> dict:
    api_key = config.get("api_key", "")
    model_name = config.get("model_name", "gpt-3.5-turbo")
    api_url = config.get("api_url", "https://api.openai.com/v1").rstrip("/")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model_name,
        "messages": messages,
        "temperature": 0.3,
    }
    if tools:
        payload["tools"] = tools

    resp = requests.post(f"{api_url}/chat/completions", headers=headers, json=payload, timeout=60)
    resp.raise_for_status()
    return resp.json()


def _search_web(query: str) -> list[dict]:
    """Simple web search via a public API. Returns list of {title, snippet, url}."""
    try:
        resp = requests.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            results = []
            for topic in data.get("RelatedTopics", []):
                if "Text" in topic and "FirstURL" in topic:
                    results.append({
                        "title": topic.get("Text", "")[:100],
                        "snippet": topic.get("Text", ""),
                        "url": topic.get("FirstURL", ""),
                    })
            return results[:5]
    except Exception:
        pass
    return []


def qa_agent_query(query: str, questions: list[dict], config: dict, enable_web_search: bool = False) -> dict:
    """LangGraph-style QA agent using BM25 retrieval + optional web search."""
    # Step 1: Retrieve relevant questions via BM25
    retrieved = bm25_search(query, questions, top_k=5)

    # Step 2: Build context from retrieved questions
    context_parts = []
    sources = []
    for i, q in enumerate(retrieved, 1):
        context_parts.append(f"[题目{i}] {q['text']}")
        if q.get("answer"):
            context_parts.append(f"[答案{i}] {q['answer']}")
        sources.append({
            "id": q.get("id", 0),
            "text": q.get("text", "")[:100],
            "score": q.get("relevance_score", 0),
        })

    context = "\n".join(context_parts) if context_parts else "题库中没有找到相关题目。"
    web_results = []

    # Step 3: Optionally search the web
    if enable_web_search:
        web_results = _search_web(query)
        if web_results:
            web_context_parts = []
            for i, wr in enumerate(web_results, 1):
                web_context_parts.append(f"[网页{i}] {wr['snippet']}")
            context += "\n\n网络搜索结果：\n" + "\n".join(web_context_parts)

    # Step 4: Generate answer using LLM
    system_prompt = (
        "你是一个学习助手。回答问题时请遵循以下格式：\n"
        "1. 先列出找到的相关参考资料（题库题目、网络搜索结果等）\n"
        "2. 然后基于参考资料和你自己的理解，给出完整的回答\n"
        "如果没有任何参考资料，请直接基于你自己的知识回答。"
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"用户问题：{query}\n\n参考资料：\n{context}\n\n请先列出参考资料，再给出你的理解和回答。"},
    ]

    try:
        response = _call_llm(messages, config)
        answer = response["choices"][0]["message"]["content"]
    except Exception as e:
        answer = f"生成答案时出错：{str(e)}"

    # Include web sources
    for wr in web_results:
        sources.append({
            "type": "web",
            "title": wr.get("title", ""),
            "url": wr.get("url", ""),
            "snippet": wr.get("snippet", "")[:100],
        })

    return {"answer": answer, "sources": sources}


def qa_agent_query_stream(query: str, questions: list[dict], config: dict, enable_web_search: bool = False):
    """Streaming version: yields answer chunks via SSE, final chunk is a dict with sources."""
    from services.ai_service import ask_ai_stream

    # Step 1-3: Same prep work as qa_agent_query
    retrieved = bm25_search(query, questions, top_k=5)

    context_parts = []
    sources = []
    for i, q in enumerate(retrieved, 1):
        context_parts.append(f"[题目{i}] {q['text']}")
        if q.get("answer"):
            context_parts.append(f"[答案{i}] {q['answer']}")
        sources.append({
            "id": q.get("id", 0),
            "text": q.get("text", "")[:100],
            "score": q.get("relevance_score", 0),
        })

    context = "\n".join(context_parts) if context_parts else "题库中没有找到相关题目。"
    web_results = []

    if enable_web_search:
        web_results = _search_web(query)
        if web_results:
            web_context_parts = []
            for i, wr in enumerate(web_results, 1):
                web_context_parts.append(f"[网页{i}] {wr['snippet']}")
            context += "\n\n网络搜索结果：\n" + "\n".join(web_context_parts)

    system_prompt = (
        "你是一个学习助手。回答问题时请遵循以下格式：\n"
        "1. 先列出找到的相关参考资料（题库题目、网络搜索结果等）\n"
        "2. 然后基于参考资料和你自己的理解，给出完整的回答\n"
        "如果没有任何参考资料，请直接基于你自己的知识回答。"
    )

    prompt = f"用户问题：{query}\n\n参考资料：\n{context}\n\n请先列出参考资料，再给出你的理解和回答。"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt},
    ]

    # Build prompt for streaming (combine messages)
    full_prompt = f"系统指令：{system_prompt}\n\n{prompt}"

    # Include web sources
    for wr in web_results:
        sources.append({
            "type": "web",
            "title": wr.get("title", ""),
            "url": wr.get("url", ""),
            "snippet": wr.get("snippet", "")[:100],
        })

    # Stream the LLM response, then yield sources as the final chunk
    for chunk in ask_ai_stream(full_prompt, config):
        yield chunk

    # Final yield: sources metadata
    yield {"sources": sources}