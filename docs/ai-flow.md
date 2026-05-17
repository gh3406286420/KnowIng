# AI 流程分析

> wwKnowing 中三条 AI 管线的完整技术分析：问答、单题解释、ReAct Agent 提取。

---

## 总览

项目中有三个独立的 AI 功能入口，底层共享 `OpenAI-compatible API` 调用：

| 功能 | 路由 | 前端页面 | 核心模式 |
|------|------|----------|----------|
| **AI 问答** | `POST /api/ai/query/stream` | `AIQuery.vue` | BM25 检索 → LLM 生成（+ 可选联网） |
| **单题解释** | `POST /api/ai/ask-question/stream` | `QuestionPractice.vue` | 构造 prompt → LLM 流式 |
| **AI 提取** | `POST /api/ai/extract/chat` | `AIExtract.vue` | ReAct Agent + 6 工具 |

---

## 1. AI 问答（AI Query）

### 1.1 数据流

```
用户输入问题
    │
    ▼
┌─────────────────────┐
│  jieba 中文分词     │  ← bm25_service.py
│  BM25Okapi 检索     │     对题库中所有题目做相关性排序
│  取 top-5           │
└────────┬────────────┘
         │
    ┌────▼────┐
    │ 联网搜索 │ ← 可选：DuckDuckGo API
    │ 取 top-5 │
    └────┬────┘
         │
         ▼
┌─────────────────────┐
│  构建 system prompt │  "先列参考资料，再给理解和回答"
│  拼接上下文         │  [题目1]...[答案1]...[网页1]...
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  OpenAI Chat API    │  POST /v1/chat/completions
│  stream: true       │
└────────┬────────────┘
         │
         ▼
     SSE 流式输出到前端
     最后一条：sources 元数据
```

### 1.2 BM25 检索

```python
# bm25_service.py — 核心逻辑
tokens = jieba.cut(question_text)    # 中文分词
bm25 = BM25Okapi(tokenized_corpus)   # 构建索引
scores = bm25.get_scores(query_tokens)  # 相关性打分
```

- jieba 分词后交给 `rank-bm25` 做 Okapi BM25 排序
- 只返回相关性得分 > 0 的结果
- jieba/rank-bm25 未安装时回退到简单关键词匹配

### 1.3 联网搜索（可选）

- 前端 `AIQuery.vue` 提供"联网搜索"复选框
- 后端调用 DuckDuckGo 公开 JSON API：`https://api.duckduckgo.com/?q=...&format=json`
- 取前 5 条结果拼入上下文
- 搜索结果也作为 sources 返回前端展示

### 1.4 前端渲染

- SSE 逐 chunk 追加到 `messages[]` 的最后一个 assistant 消息
- 用 `renderMarkdown()` 渲染最终内容（支持表格、代码块等）
- sources 以链接形式展示在消息下方

---

## 2. 单题 AI 解释

### 2.1 流程

```
QuestionPractice.vue
    │  点击 "AI 解答"
    ▼
POST /api/ai/ask-question/stream?question_id=XXX
    │
    ▼
从 DB 读取题目 → 拼接 prompt
    │  "题目：{text}\n选项：{options}\n请给出答案并解释"
    ▼
ask_ai_stream() → SSE 流式返回
```

### 2.2 与 AI 问答的区别

- **不检索**：单题解释不需要 BM25 检索，直接用题目原文
- **不联网**：没有 web search 分支
- **更简单的 prompt**：直接要求"给出答案并解释"
- 在 `QuestionPractice.vue` 中以内联面板展示，不跳转页面

---

## 3. AI 提取 — ReAct Agent

### 3.1 架构

这是最复杂的 AI 管线，采用 **ReAct (Reasoning + Acting)** 模式：

```
用户输入（文本 + 指令）
    │
    ▼
┌─────────────────────────────────────┐
│           ReAct Agent Loop          │
│  ┌─────────────────────────────┐    │
│  │  LLM (带 tools 定义)         │    │
│  │  判断：回答用户 还是 调用工具 │    │
│  └──────────┬──────────────────┘    │
│             │                       │
│      ┌──────▼──────┐               │
│      │ 有 tool_call │               │
│      └──────┬──────┘               │
│             │ 执行工具               │
│      ┌──────▼──────┐               │
│      │ _execute_tool│              │
│      │ 修改 questions[]            │
│      └──────┬──────┘               │
│             │                       │
│             ▼ 结果追加到 messages    │
│             │ 继续下一轮             │
│             ▼                       │
│      ┌──────────┐                  │
│      │ 无 tool   │                  │
│      │ 输出内容   │ → 结束本轮       │
│      └──────────┘                  │
│  最多 10 轮                          │
└─────────────────────────────────────┘
    │ 每步 yield SSE chunk
    ▼
前端实时更新聊天 + 问题预览面板
```

### 3.2 六个工具

| 工具 | 参数 | 作用 |
|------|------|------|
| `view_questions` | 无 | 列出当前所有问题 |
| `add_question` | `question_text`, `answer`(可选) | 添加一个问题 |
| `update_question` | `index`(1-based), `question_text`(可选), `answer`(可选) | 修改指定问题 |
| `delete_question` | `index`(1-based) | 删除指定问题 |
| `extract_from_text` | `text`, `include_answers`(默认true) | 调用 `extract_questions()` 从文本自动提取 |
| `clear_questions` | 无 | 清空所有问题 |

### 3.3 Agent 循环细节

```python
# extract_agent.py — run_extract_agent()
for _ in range(max_turns):                    # 最多 10 轮
    resp = _call_llm_with_tools(messages)     # 带 tools 定义的 LLM 调用
    msg = resp["choices"][0]["message"]

    if msg.get("tool_calls"):                  # LLM 决定调用工具
        for tc in msg["tool_calls"]:
            result = _execute_tool(tc, questions, config)
            yield {"type": "tool", ...}        # SSE: 工具执行信息
        yield {"type": "questions", ...}       # SSE: 更新后的问题列表
        continue                                # 继续循环让 LLM 响应

    # 纯文本回复
    yield {"type": "content", "content": msg.content}
    break                                       # 结束
```

### 3.4 System Prompt 设计

```
你是一个题目提取助手。你的任务是通过对话帮助用户从文本中提取问题，并管理问题集。

工作流程：
1. 当用户提供文本并说"提取"时，使用 extract_from_text 工具
2. 当用户提出修改要求时，使用相应工具
3. 每次操作后，告知用户执行结果
4. 保持对话自然流畅

...
```

### 3.5 SSE 消息类型

前端 `AIExtract.vue` 根据 `type` 字段分发：

| type | 前端行为 |
|------|----------|
| `tool` | 渲染为可折叠的工具调用卡片（`tool-badge` 显示工具名，`▶/▼` 展开收起） |
| `questions` | 更新右侧问题预览面板 |
| `content` | Markdown 渲染到聊天区域 |

### 3.6 前端交互

- 左侧：聊天面板（用户输入 + AI 回复 + 工具调用卡片）
- 右侧：问题预览面板（实时更新，可手动删除）
- 用户说"保存"时，Agent 提醒点击保存按钮
- 保存触发 `POST /api/questions/batch-import`

---

## 4. 共享基础设施

### 4.1 API 配置

所有 AI 调用从 `user_settings` 表动态读取，通过 `_get_ai_config()` 统一获取：

```python
# routers/ai.py
config = {
    "api_key":     settings.get("api_key", ""),           # 用户在前端设置
    "model_name":  settings.get("model_name", "gpt-3.5-turbo"),
    "api_url":     settings.get("api_url", "https://api.openai.com/v1"),
}
```

- 无硬编码密钥
- 兼容任何 OpenAI API 格式的服务（如 Azure、本地模型等）

### 4.2 LLM 调用封装

| 函数 | 文件 | 特点 |
|------|------|------|
| `ask_ai()` | `ai_service.py` | 同步，返回完整响应 |
| `ask_ai_stream()` | `ai_service.py` | 流式，yield chunk |
| `_call_llm()` | `langgraph_service.py` | 同步 + 可选 tools |
| `_call_llm_with_tools()` | `extract_agent.py` | 同步 + 必选 tools |

所有调用统一使用：
- `temperature: 0.3`（平衡创造性与一致性）
- `requests.post()` + Bearer Token 认证
- 流式模式逐行解析 `data: {...}` SSE 格式

### 4.3 错误处理

- API key 未配置：返回 `400` + 明确提示
- LLM 调用失败：try/except 捕获，流式模式通过 `{"error": ...}` SSE chunk 通知前端
- JSON 解析失败（提取）：记录警告日志，尝试包裹裸文本
- 联网搜索失败：静默降级，不影响主流程

---

## 5. 关键设计决策

### 5.1 为什么用 BM25 而不是向量检索？

- **零依赖**：jieba + rank-bm25 是纯 Python，体积小，PyInstaller 打包友好
- **无需 embedding 模型**：不需要加载额外的模型文件，EXE 体积可控
- **中文分词**：jieba 对中文有良好支持
- **足够好**：题库规模通常是几百到几千题，BM25 精度完全够用

### 5.2 为什么用 ReAct Agent 而不是一次性提取？

- **交互式修改**：用户可以逐步完善提取结果（"把第3题答案改一下"）
- **工具可视化**：用户能看到 Agent 的每一步操作
- **错误恢复**：如果提取不完整，可以追加指令继续

### 5.3 为什么流式输出？

- **用户体验**：逐字输出比等待 10 秒后突然显示全文好得多
- **长文本友好**：AI 回答可能很长，流式让用户有心理预期
- **实现简单**：OpenAI SSE 格式标准，逐行解析即可