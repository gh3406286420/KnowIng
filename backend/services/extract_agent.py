"""ReAct Agent for interactive question extraction with tool calling."""

import json
import logging
import requests

logger = logging.getLogger(__name__)

# Tool definitions for the LLM
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "view_questions",
            "description": "查看当前已提取的所有问题列表",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_question",
            "description": "添加一个新问题到问题集",
            "parameters": {
                "type": "object",
                "properties": {
                    "question_text": {"type": "string", "description": "问题内容"},
                    "answer": {"type": "string", "description": "问题的答案，如果没有可以为空字符串"},
                },
                "required": ["question_text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_question",
            "description": "修改指定序号的问题或答案。序号从1开始",
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "要修改的问题序号，从1开始"},
                    "question_text": {"type": "string", "description": "新的问题内容（可选，不传则保留原内容）"},
                    "answer": {"type": "string", "description": "新的答案内容（可选，不传则保留原答案）"},
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_question",
            "description": "删除指定序号的问题。序号从1开始",
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "要删除的问题序号，从1开始"},
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "extract_from_text",
            "description": "从给定的文本中自动提取问题和答案",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "包含问题的原始文本"},
                    "include_answers": {"type": "boolean", "description": "是否同时提取答案，默认为true"},
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "clear_questions",
            "description": "清空当前所有已提取的问题",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]

SYSTEM_PROMPT = """你是一个题目提取助手。你的任务是通过对话帮助用户从文本中提取问题，并管理问题集。

你可以使用以下工具：
- view_questions: 查看当前问题列表
- add_question: 添加新问题（同时可以添加答案）
- update_question: 修改指定序号的问题或答案
- delete_question: 删除指定序号的问题
- extract_from_text: 从文本中自动提取问题
- clear_questions: 清空所有问题

工作流程：
1. 当用户提供文本并说"提取"时，使用 extract_from_text 工具
2. 当用户提出修改要求（如"去掉序号"、"给第3题加答案"、"删除第2题"）时，使用相应工具
3. 每次操作后，告知用户执行结果
4. 保持对话自然流畅

注意事项：
- 问题序号从1开始
- 用户可能不知道答案，此时答案可以为空
- 最终目标是与用户协作，构建出一个满意的问题集
- 当用户说"OK"、"没问题"、"保存"等时，提醒用户点击保存按钮"""


def _call_llm_with_tools(messages: list, config: dict, stream: bool = False) -> dict:
    """Call LLM with tool definitions."""
    api_key = config.get("api_key", "")
    model_name = config.get("model_name", "gpt-3.5-turbo")
    api_url = config.get("api_url", "https://api.openai.com/v1").rstrip("/")

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"model": model_name, "messages": messages, "temperature": 0.3, "tools": TOOLS}

    if stream:
        payload["stream"] = True

    resp = requests.post(f"{api_url}/chat/completions", headers=headers, json=payload, timeout=120, stream=stream)
    resp.raise_for_status()
    if stream:
        return resp  # return response object for streaming
    return resp.json()


def _execute_tool(tool_name: str, arguments: dict, questions: list, config: dict) -> str:
    """Execute a tool and return result string. Modifies questions list in-place."""
    if tool_name == "view_questions":
        if not questions:
            return "当前没有任何问题。"
        lines = []
        for i, q in enumerate(questions, 1):
            ans = q.get("answer", "")
            ans_str = f" (答案: {ans})" if ans else ""
            lines.append(f"{i}. {q['question_text']}{ans_str}")
        return "当前问题列表：\n" + "\n".join(lines)

    elif tool_name == "add_question":
        q_text = arguments.get("question_text", "")
        if not q_text:
            return "错误：问题内容不能为空"
        new_q = {"question_text": q_text, "answer": arguments.get("answer", "")}
        questions.append(new_q)
        return f"已添加问题 #{len(questions)}: {q_text}"

    elif tool_name == "update_question":
        idx = arguments.get("index", 0)
        if idx < 1 or idx > len(questions):
            return f"错误：序号 {idx} 超出范围（共 {len(questions)} 题）"
        q = questions[idx - 1]
        if "question_text" in arguments and arguments["question_text"]:
            q["question_text"] = arguments["question_text"]
        if "answer" in arguments:
            q["answer"] = arguments["answer"]
        return f"已更新问题 #{idx}: {q['question_text']}"

    elif tool_name == "delete_question":
        idx = arguments.get("index", 0)
        if idx < 1 or idx > len(questions):
            return f"错误：序号 {idx} 超出范围（共 {len(questions)} 题）"
        removed = questions.pop(idx - 1)
        return f"已删除问题: {removed['question_text']}"

    elif tool_name == "extract_from_text":
        text = arguments.get("text", "")
        if not text:
            return "错误：未提供文本"
        include_answers = arguments.get("include_answers", True)
        # Call the existing extraction logic
        from services.ai_service import extract_questions

        mode_prompt = (
            "请从以下文本中提取出所有问题和答案，保持原意，以JSON数组格式返回，每个问题包含question_text和answer字段。如果原文没有明确答案，answer设为空字符串。尽可能基于原文，不要修改原意。"
            if include_answers
            else "请从以下文本中提取出所有问题，保持原意，以JSON数组格式返回，每个问题包含question_text字段。尽可能基于原文，不要修改原意。"
        )
        try:
            extracted = extract_questions(text, mode_prompt, config)
            for eq in extracted:
                q_text = eq.get("question_text", eq.get("questionText", ""))
                answer = eq.get("answer", "")
                if q_text:
                    questions.append({"question_text": q_text, "answer": answer})
            return f"成功从文本中提取了 {len(extracted)} 个问题"
        except Exception as e:
            return f"提取失败：{str(e)}"

    elif tool_name == "clear_questions":
        count = len(questions)
        questions.clear()
        return f"已清空所有 {count} 个问题"

    return f"未知工具：{tool_name}"


def run_extract_agent(messages: list, questions: list, config: dict, max_turns: int = 10):
    """ReAct agent loop. Yields SSE chunks. Modifies questions in-place."""
    import json as _json

    system_msg = {"role": "system", "content": SYSTEM_PROMPT}
    # Filter out tool messages from frontend history (they lack tool_call_id)
    clean_messages = [m for m in messages if m.get("role") != "tool"]
    full_messages = [system_msg] + clean_messages

    for _ in range(max_turns):
        resp = _call_llm_with_tools(full_messages, config, stream=False)
        choice = resp["choices"][0]
        msg = choice["message"]

        # Check for tool calls
        if msg.get("tool_calls"):
            # Add assistant message with tool calls
            full_messages.append(msg)

            for tc in msg["tool_calls"]:
                tool_name = tc["function"]["name"]
                try:
                    arguments = _json.loads(tc["function"]["arguments"])
                except _json.JSONDecodeError:
                    arguments = {}

                result = _execute_tool(tool_name, arguments, questions, config)

                # Yield tool execution info as SSE
                yield {"type": "tool", "tool": tool_name, "result": result}

                # Add tool result message
                full_messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": result,
                })

            # Yield updated question list
            yield {"type": "questions", "questions": questions[:]}

            continue  # Continue the loop to let LLM respond

        # Regular content response
        content = msg.get("content", "")
        if content:
            yield {"type": "content", "content": content}

        break  # No more tool calls, conversation turn complete