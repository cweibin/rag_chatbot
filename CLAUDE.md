# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

RAG (Retrieval-Augmented Generation) 智能问答聊天机器人系统，采用前后端分离架构。

**技术栈:**
- **后端:** Python 3.11 + FastAPI, PostgreSQL, Redis, Qdrant, MinIO, RabbitMQ, 智谱AI
- **前端:** Next.js 14, React 18, TypeScript, Tailwind CSS, Ant Design, Zustand

## Common Commands

### Docker 开发环境 (推荐)
```bash
make dev          # 启动开发环境（支持热重载）
make down         # 停止所有服务
make logs         # 查看所有日志
make logs-b       # 查看后端日志
make logs-f       # 查看前端日志
make test         # 运行后端测试
make migrate      # 运行数据库迁移
make shell-b      # 进入后端容器
make db-cli       # 进入 PostgreSQL CLI
```

### 本地开发（无 Docker）

**后端:**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

**前端:**
```bash
cd frontend
npm install
npm run dev
```

**后端测试:**
```bash
cd backend
pytest                          # 运行所有测试
pytest tests/test_auth.py       # 运行单个测试文件
pytest -k "test_login"          # 运行匹配的测试
pytest --cov=app                # 带覆盖率
```

**代码格式化 (后端):**
```bash
cd backend
black app tests
isort app tests
mypy app
```

**前端命令:**
```bash
cd frontend
npm run lint        # ESLint 检查
npm run type-check  # TypeScript 类型检查
npm run build       # 生产构建
```

## Architecture

### 后端架构 (`backend/`)

```
app/
├── api/           # API 路由层 - 处理 HTTP 请求
├── core/          # 核心模块 - 安全、中间件、异常
├── models/        # SQLAlchemy ORM 模型
├── schemas/       # Pydantic 请求/响应模型
├── services/      # 业务逻辑层
│   ├── rag/       # RAG 引擎 (retriever, reranker, generator)
│   └── llm/       # LLM 服务抽象 (base, zhipu)
├── workers/       # 后台任务处理
└── main.py        # FastAPI 应用入口
```

**关键设计模式:**
- 依赖注入通过 `dependencies.py`，使用 `DBSession`, `CurrentUser`, `ActiveUser` 类型别名
- LLM 服务通过 `BaseLLMService` 抽象层，支持切换不同供应商
- RAG 流程: Retriever → Reranker → Generator
- 配置通过 `app/config.py` 的 `Settings` 类，使用 pydantic-settings

### 前端架构 (`frontend/`)

```
app/                    # Next.js App Router 页面
├── (auth)/            # 认证相关页面
└── (main)/            # 主应用页面
components/
├── ui/                # 基础 UI 组件
├── layout/            # 布局组件
├── common/            # 通用组件
└── chat/              # 聊天相关组件
stores/                # Zustand 状态管理
hooks/                 # 自定义 Hooks
lib/                   # 工具函数
```

**状态管理:**
- `useUIStore` - UI 状态（主题、侧边栏、通知）
- `useStreaming` - SSE 流式响应处理

### RAG 数据流

1. 用户提问 → Chat API
2. Retriever 从 Qdrant 检索相关文档片段
3. Reranker 重排序并筛选 top-k 结果
4. Generator 构建提示词并调用智谱 AI
5. 流式返回响应给前端

## 环境配置

必需配置 `ZHIPU_API_KEY`（从 https://open.bigmodel.cn/ 获取）。

复制 `.env.example` 到 `.env` 并填入 API Key 后即可启动。

## 服务端口

| 服务 | 端口 |
|------|------|
| 前端 | 3000 |
| 后端 API | 8000 |
| PostgreSQL | 5432 |
| Redis | 6379 |
| Qdrant | 6333 (HTTP), 6334 (gRPC) |
| MinIO | 9000 (API), 9001 (Console) |
| RabbitMQ | 5672 (AMQP), 15672 (Management) |
