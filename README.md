# RAG 智能问答聊天机器人

基于 RAG (Retrieval-Augmented Generation) 技术的企业级智能问答系统。

## 技术栈

### 后端
- Python 3.11 + FastAPI
- PostgreSQL (数据存储)
- Redis (缓存)
- Qdrant (向量数据库)
- MinIO (文件存储)
- RabbitMQ (消息队列)
- 智谱 AI (LLM + Embedding)

### 前端
- Next.js 14 + React 18
- TypeScript
- Tailwind CSS + Ant Design
- Zustand (状态管理)

## 快速开始

### 1. 环境准备

确保已安装以下软件：
- Docker Desktop 4.0+
- Docker Compose 2.0+

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入必要的配置
# 必须配置：ZHIPU_API_KEY（智谱 AI API Key）
```

获取智谱 AI API Key: https://open.bigmodel.cn/

### 3. 启动服务

```bash
# 开发模式（支持热重载）
make dev

# 或直接使用 docker-compose
docker-compose up
```

### 4. 访问服务

| 服务 | 地址 |
|------|------|
| 前端应用 | http://localhost:3000 |
| 后端 API | http://localhost:8000 |
| API 文档 | http://localhost:8000/docs |
| MinIO 控制台 | http://localhost:9001 |
| RabbitMQ 管理 | http://localhost:15672 |
| Qdrant 控制台 | http://localhost:6333/dashboard |

## 常用命令

```bash
make help        # 查看所有可用命令
make up          # 启动所有服务
make down        # 停止所有服务
make logs        # 查看日志
make logs-b      # 查看后端日志
make logs-f      # 查看前端日志
make build       # 构建所有容器
make clean       # 清理容器和数据卷
make test        # 运行测试
make migrate     # 运行数据库迁移
make shell-b     # 进入后端容器
make db-cli      # 进入 PostgreSQL CLI
```

## 项目结构

```
.
├── backend/                  # 后端代码
│   ├── app/
│   │   ├── api/             # API 路由
│   │   ├── core/            # 核心模块
│   │   ├── models/          # 数据库模型
│   │   ├── schemas/         # Pydantic 模型
│   │   ├── services/        # 业务逻辑
│   │   │   ├── rag/        # RAG 引擎
│   │   │   └── llm/        # LLM 服务
│   │   └── main.py         # 应用入口
│   ├── tests/               # 测试
│   ├── alembic/             # 数据库迁移
│   └── Dockerfile
│
├── frontend/                 # 前端代码
│   ├── app/                  # Next.js 页面
│   ├── components/           # React 组件
│   ├── stores/               # Zustand 状态
│   ├── hooks/                # 自定义 Hooks
│   └── Dockerfile
│
├── docker-compose.yml        # 生产环境配置
├── docker-compose.override.yml # 开发环境覆盖
├── .env.example              # 环境变量模板
└── Makefile                  # 常用命令
```

## 开发指南

### 本地开发（不使用 Docker）

#### 后端

```bash
cd backend

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 配置本地数据库等

# 运行数据库迁移
alembic upgrade head

# 启动开发服务器
uvicorn app.main:app --reload
```

#### 前端

```bash
cd frontend

# 安装依赖
npm install

# 配置环境变量
cp .env.example .env.local

# 启动开发服务器
npm run dev
```

### 数据库迁移

```bash
# 创建新迁移
alembic revision --autogenerate -m "description"

# 应用迁移
alembic upgrade head

# 回滚迁移
alembic downgrade -1
```

## 生产部署

```bash
# 使用生产配置启动
make prod

# 或
docker-compose -f docker-compose.yml up -d --build
```

**生产环境注意事项：**
1. 修改 `JWT_SECRET_KEY` 为强密钥
2. 修改所有数据库密码
3. 配置 HTTPS
4. 配置备份策略

## 文档

- [产品需求文档](./rag-chatbot-prd.md)
- [技术架构设计](./rag-chatbot-tech-design.md)
- [UI 设计文档](./rag-chatbot-ui-design.md)

## License

MIT
