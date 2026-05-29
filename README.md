[中文](#中文) | [English](#english)

---

## 中文

# wwKnowing — AI 刷题助手

基于 Vue 3 + FastAPI 的本地刷题工具，集成 AI 问答与智能抽题，支持打包为 Windows EXE 桌面应用。

### 功能

- **题库管理** — 文件夹层级管理题目，支持选择题、填空题等多种题型
- **刷题模式** — 顺序刷题 / 随机打乱（顺序持久化），答对自动跳转下一题
- **测验模式** — 限时测验，独立统计，不纳入日常刷题数据
- **收藏系统** — 零级收藏（手动，不受"会了"影响）+ 一级收藏（做错自动收藏）
- **AI 问答** — 流式输出（SSE）+ Markdown 渲染，不强制要求题目在题库中
- **AI 抽题** — ReAct Agent 架构，可从任意文本中提取/查看/修改/添加/删除题目，工具调用过程可折叠
- **力扣风格热力图** — 绿色深浅按刷题量变化，支持按年份切换
- **亮色 / 暗色模式** — CSS 变量 + localStorage 持久化
- **进度管理** — 一键重置所有进度 + 右键单题重置 + "会了"标记
- **桌面 EXE** — PyInstaller 打包，Edge WebView2 无边框窗口

### 截图

| 刷题界面 | AI 问答 | AI 提取 |
|:--------:|:-------:|:-------:|
| ![题目界面](static/题目界面.png) | ![AI问答](static/AI问答.png) | ![AI提取](static/AI提取.png) |

| 题库列表 | 题库管理 | 收藏系统 |
|:--------:|:--------:|:--------:|
| ![题库](static/题库.png) | ![题库界面](static/题库界面.png) | ![收藏界面](static/收藏界面.png) |

### 技术栈

| 层     | 技术                                |
| ------ | ----------------------------------- |
| 前端   | Vue 3 + Vue Router + Vite           |
| 后端   | FastAPI + SQLAlchemy + SQLite       |
| AI     | OpenAI API + ReAct Agent            |
| 分词   | jieba + BM25                        |
| 打包   | PyInstaller（单文件 EXE）           |

### 项目结构

```
wwKnowing/
├── frontend/                # Vue 3 前端
│   ├── src/
│   │   ├── views/           # 页面组件
│   │   ├── router/          # 路由配置
│   │   ├── stores/          # 全局状态
│   │   ├── api/             # API 请求封装
│   │   └── utils/           # 工具函数（Markdown 渲染等）
│   ├── vite.config.js       # build.outDir → ../backend/static
│   └── package.json
├── backend/                 # FastAPI 后端
│   ├── main.py              # 入口 + 静态文件托管
│   ├── database.py          # 数据库连接 + 自动迁移
│   ├── models.py            # ORM 模型
│   ├── schemas.py           # Pydantic 校验
│   ├── routers/             # API 路由（folders/questions/practice/ai/settings）
│   ├── services/            # AI 服务（问答 / 提取 Agent）
│   ├── launcher.py          # EXE 启动器（线程 + Edge WebView2）
│   ├── wwKnowing.spec       # PyInstaller 配置
│   └── requirements.txt
└── .gitignore
```

### 本地运行

```bash
# 1. 后端
cd backend
pip install -r requirements.txt
python main.py                  # http://127.0.0.1:8000

# 2. 前端（另一个终端）
cd frontend
npm install
npm run dev                     # http://localhost:5173
```

### 打包 EXE

```bash
cd backend
pip install pyinstaller
python -m PyInstaller --clean --noconfirm wwKnowing.spec
# 输出: backend/dist/wwKnowing.exe
```

---

## English

# wwKnowing — AI-Powered Practice Tool

A local practice tool built with Vue 3 + FastAPI, featuring AI Q&A and intelligent question extraction. Packs into a Windows desktop EXE.

### Features

- **Question Bank** — Folder-based question management, supports multiple choice, fill-in-the-blank, and more
- **Practice Mode** — Sequential or shuffled (order persisted), auto-advance to next question on correct answer
- **Test Mode** — Timed quiz with independent stats, separate from daily practice data
- **Collection System** — Level 0 (manual, unaffected by "mastered") + Level 1 (auto-collect on wrong answer)
- **AI Q&A** — Streaming output (SSE) + Markdown rendering, no requirement for questions to exist in the bank
- **AI Extraction** — ReAct Agent with tools to extract/view/modify/add/delete questions from any text, collapsible tool call logs
- **LeetCode-style Heatmap** — Green shades by practice volume, year selector
- **Dark / Light Mode** — CSS variables + localStorage persistence
- **Progress Management** — One-click reset all progress + right-click single-question reset + "Mastered" toggle
- **Desktop EXE** — PyInstaller + Edge WebView2 app window (no toolbar)

### Screenshots

| Practice | AI Q&A | AI Extraction |
|:--------:|:-------:|:-------:|
| ![题目界面](static/题目界面.png) | ![AI问答](static/AI问答.png) | ![AI提取](static/AI提取.png) |

| Question Bank List | Question Bank Management | Collection |
|:--------:|:--------:|:--------:|
| ![题库](static/题库.png) | ![题库界面](static/题库界面.png) | ![收藏界面](static/收藏界面.png) |

### Tech Stack

| Layer    | Tech                                |
| -------- | ----------------------------------- |
| Frontend | Vue 3 + Vue Router + Vite           |
| Backend  | FastAPI + SQLAlchemy + SQLite       |
| AI       | OpenAI API + ReAct Agent            |
| NLP      | jieba + BM25                        |
| Package  | PyInstaller (single EXE)            |

### Project Structure

```
wwKnowing/
├── frontend/                # Vue 3 frontend
│   ├── src/
│   │   ├── views/           # Page components
│   │   ├── router/          # Route config
│   │   ├── stores/          # Global state
│   │   ├── api/             # API wrappers
│   │   └── utils/           # Utilities (Markdown renderer, etc.)
│   ├── vite.config.js       # build.outDir → ../backend/static
│   └── package.json
├── backend/                 # FastAPI backend
│   ├── main.py              # Entry point + static file serving
│   ├── database.py          # DB connection + auto-migration
│   ├── models.py            # ORM models
│   ├── schemas.py           # Pydantic schemas
│   ├── routers/             # API routes (folders/questions/practice/ai/settings)
│   ├── services/            # AI services (Q&A / extraction agent)
│   ├── launcher.py          # EXE launcher (thread + Edge WebView2)
│   ├── wwKnowing.spec       # PyInstaller config
│   └── requirements.txt
└── .gitignore
```

### Run Locally

```bash
# 1. Backend
cd backend
pip install -r requirements.txt
python main.py                  # http://127.0.0.1:8000

# 2. Frontend (separate terminal)
cd frontend
npm install
npm run dev                     # http://localhost:5173
```

### Build EXE

```bash
cd backend
pip install pyinstaller
python -m PyInstaller --clean --noconfirm wwKnowing.spec
# Output: backend/dist/wwKnowing.exe
```