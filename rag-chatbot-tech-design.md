# RAG智能问答聊天机器人 技术架构设计文档

## 文档信息

| 项目 | 内容 |
|------|------|
| 文档名称 | RAG智能问答聊天机器人技术架构设计 |
| 版本号 | v1.0.0 |
| 创建日期 | 2026-03-27 |
| 文档状态 | 初稿 |
| 基于 | PRD v1.0.0 |

---

## 1. 系统架构概述

> **架构模式**: 混合部署 - 数据层私有化 + AI能力云端化

### 1.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              接入层 (Access Layer)                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                             │
│  │   Nginx     │  │   SSL/TLS   │  │  静态资源   │                             │
│  │  反向代理    │  │  HTTPS证书  │  │  CDN加速    │                             │
│  └─────────────┘  └─────────────┘  └─────────────┘                             │
├─────────────────────────────────────────────────────────────────────────────────┤
│                              前端层 (私有化部署)                                 │
│  ┌─────────────────────────────┐  ┌─────────────────────────────┐              │
│  │      Web 应用 (Next.js)      │  │    管理后台 (Ant Design Pro) │              │
│  │  - SSR 服务端渲染            │  │  - 知识库管理               │              │
│  │  - 对话界面                  │  │  - 系统设置、数据看板        │              │
│  └─────────────────────────────┘  └─────────────────────────────┘              │
├─────────────────────────────────────────────────────────────────────────────────┤
│                              服务层 (私有化部署)                                 │
│  ┌───────────────┐ ┌───────────────┐ ┌───────────────┐ ┌───────────────┐      │
│  │  Chat Service │ │  KB Service   │ │  User Service │ │  RAG Engine   │      │
│  │  对话管理服务  │ │  知识库服务   │ │  用户管理服务  │ │  RAG核心引擎   │      │
│  └───────┬───────┘ └───────┬───────┘ └───────┬───────┘ └───────┬───────┘      │
│          │                 │                 │                 │              │
│  ┌───────┴───────┐                                                  │      │
│  │ Doc Processor │                                                  │      │
│  │ 文档处理服务   │                                                  │      │
│  └───────────────┘                                                  │      │
├─────────────────────────────────────────────────────────────────────────────────┤
│                              消息队列层 (私有化部署)                             │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │                         RabbitMQ                                        │   │
│  │  - 文档处理队列  - 向量化队列  - 异步任务队列                           │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────────────────────────┤
│                              数据层 (私有化部署)                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐           │
│  │ PostgreSQL  │  │   Qdrant    │  │   Redis     │  │   MinIO     │           │
│  │  元数据存储  │  │  向量数据库  │  │  缓存/会话   │  │  文件存储    │           │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘           │
├─────────────────────────────────────────────────────────────────────────────────┤
│                          ☁️ 云端AI服务 (智谱AI)                                  │
│  ┌─────────────────────────────┐  ┌─────────────────────────────┐              │
│  │      GLM-4 (LLM)            │  │   Embedding-3               │              │
│  │  - 对话生成                  │  │  - 文本向量化               │              │
│  │  - 流式输出                  │  │  - 1024维向量               │              │
│  │  - 128K上下文                │  │  - 中文效果优秀             │              │
│  └─────────────────────────────┘  └─────────────────────────────┘              │
├─────────────────────────────────────────────────────────────────────────────────┤
│                              基础设施层 (私有化部署)                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐           │
│  │Docker Compose│  │ Prometheus  │  │   Grafana   │  │   日志收集   │           │
│  │  容器编排    │  │  指标采集    │  │  可视化监控  │  │  结构化日志  │           │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘           │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 1.2 架构设计原则

| 原则 | 说明 |
|------|------|
| 混合部署 | 数据私有化 + AI云端化，平衡合规与成本 |
| 服务解耦 | 核心服务独立部署，故障隔离 |
| 异步处理 | 文档处理、向量化等耗时操作异步化 |
| 多级缓存 | Redis缓存热点数据，减少数据库压力 |
| 统一网关 | LLM Gateway统一管理云端API调用 |
| 成本优化 | 无需GPU服务器，按需使用云端AI服务 |

### 1.3 部署模式说明

```
私有化组件 (数据安全):
├── PostgreSQL    - 用户数据、知识库元数据、对话记录
├── Qdrant        - 向量索引，包含文档片段
├── Redis         - 会话缓存、热点数据
├── MinIO         - 原始文档文件
└── 应用服务      - FastAPI服务、Next.js前端

云端服务 (AI能力):
├── 智谱 GLM-4    - 大语言模型，对话生成
└── 智谱 Embedding - 文本向量化

数据流向:
用户问题 → 应用服务 → 智谱Embedding(向量化) → Qdrant(检索)
        → 应用服务 → 智谱GLM-4(生成答案) → 用户
```

---

## 2. 微服务拆分方案

### 2.1 服务划分

```
┌─────────────────────────────────────────────────────────────────┐
│                        API Gateway                               │
└───────────────────────────┬─────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│ Chat Service  │   │  KB Service   │   │ User Service  │
│   对话服务     │   │  知识库服务    │   │   用户服务     │
│   Port: 8001  │   │   Port: 8002  │   │   Port: 8003  │
└───────┬───────┘   └───────┬───────┘   └───────┬───────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│  RAG Engine   │   │ LLM Gateway   │   │ Doc Processor │
│   RAG引擎     │   │   LLM网关      │   │  文档处理      │
│   Port: 8004  │   │   Port: 8005  │   │   Port: 8006  │
└───────────────┘   └───────────────┘   └───────────────┘
```

### 2.2 服务职责说明

#### 2.2.1 Chat Service (对话服务)

| 职责 | API | 说明 |
|------|-----|------|
| 对话管理 | POST /v1/chat | 发起对话 |
| 流式对话 | POST /v1/chat/stream | SSE流式响应 |
| 会话管理 | GET/POST/DELETE /v1/sessions | CRUD操作 |
| 反馈记录 | POST /v1/feedback | 用户反馈 |
| 对话导出 | GET /v1/sessions/{id}/export | 导出对话 |

**核心流程：**
1. 接收用户问题
2. 调用 RAG Engine 进行检索
3. 调用 LLM Gateway 生成答案
4. 保存对话记录
5. 返回结果（流式/非流式）

#### 2.2.2 KB Service (知识库服务)

| 职责 | API | 说明 |
|------|-----|------|
| 知识库管理 | CRUD /v1/knowledge-bases | 知识库生命周期 |
| 文档管理 | CRUD /v1/documents | 文档上传/删除 |
| 文档解析 | 内部调用 | 触发文档处理流水线 |
| 权限管理 | POST /v1/knowledge-bases/{id}/permissions | 权限配置 |

#### 2.2.3 User Service (用户服务)

| 职责 | API | 说明 |
|------|-----|------|
| 用户认证 | POST /v1/auth/login, /logout | 登录登出 |
| 用户管理 | CRUD /v1/users | 用户CRUD |
| 角色权限 | CRUD /v1/roles, /permissions | RBAC管理 |
| SSO集成 | GET /v1/auth/sso/{provider} | SSO登录 |

#### 2.2.4 RAG Engine (RAG引擎)

| 组件 | 功能 |
|------|------|
| Query Processor | 问题预处理、意图识别、问题改写 |
| Retriever | 向量检索、混合检索、多路召回 |
| Reranker | 重排序模型、相关性打分 |
| Context Builder | Prompt构建、上下文组装 |

#### 2.2.5 LLM Gateway (LLM网关)

| 功能 | 说明 |
|------|------|
| 多模型支持 | OpenAI, Claude, 本地模型统一接口 |
| 负载均衡 | 多模型负载均衡、故障转移 |
| 流量控制 | Token限制、并发控制 |
| 成本统计 | Token消耗统计、成本分析 |

#### 2.2.6 Doc Processor (文档处理服务)

| 功能 | 说明 |
|------|------|
| 格式解析 | PDF/Word/Excel/PPT/HTML等 |
| 文本提取 | OCR、表格识别 |
| 智能分段 | 语义分段、递归分段 |
| 向量化 | 调用 Embedding 服务 |

---

## 3. 数据库设计

### 3.1 PostgreSQL Schema

#### 3.1.1 用户与权限

```sql
-- 用户表
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(200),
    avatar_url VARCHAR(500),
    status VARCHAR(20) DEFAULT 'active', -- active, disabled, pending
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_login_at TIMESTAMP WITH TIME ZONE
);

-- 角色表
CREATE TABLE roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    permissions JSONB DEFAULT '[]',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 用户角色关联
CREATE TABLE user_roles (
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    role_id UUID REFERENCES roles(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, role_id)
);

-- 索引
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_status ON users(status);
```

#### 3.1.2 知识库管理

```sql
-- 知识库表
CREATE TABLE knowledge_bases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(200) NOT NULL,
    description TEXT,
    icon VARCHAR(100),
    category VARCHAR(100),
    status VARCHAR(20) DEFAULT 'active', -- active, processing, disabled
    embedding_model VARCHAR(100) DEFAULT 'bge-large-zh',
    chunk_size INTEGER DEFAULT 500,
    chunk_overlap INTEGER DEFAULT 50,
    retrieval_config JSONB DEFAULT '{}',
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 文档表
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    knowledge_base_id UUID REFERENCES knowledge_bases(id) ON DELETE CASCADE,
    name VARCHAR(500) NOT NULL,
    file_type VARCHAR(50),
    file_size BIGINT,
    file_path VARCHAR(1000),
    file_hash VARCHAR(128),
    status VARCHAR(20) DEFAULT 'pending', -- pending, processing, completed, failed
    chunk_count INTEGER DEFAULT 0,
    metadata JSONB DEFAULT '{}',
    error_message TEXT,
    uploaded_by UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 文档分块表
CREATE TABLE document_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    token_count INTEGER,
    metadata JSONB DEFAULT '{}',
    vector_id VARCHAR(100), -- Milvus中的向量ID
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 知识库权限表
CREATE TABLE kb_permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    knowledge_base_id UUID REFERENCES knowledge_bases(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    permission_level VARCHAR(20) DEFAULT 'read', -- read, write, admin
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(knowledge_base_id, user_id)
);

-- 索引
CREATE INDEX idx_kb_status ON knowledge_bases(status);
CREATE INDEX idx_kb_created_by ON knowledge_bases(created_by);
CREATE INDEX idx_doc_kb_id ON documents(knowledge_base_id);
CREATE INDEX idx_doc_status ON documents(status);
CREATE INDEX idx_chunk_doc_id ON document_chunks(document_id);
CREATE INDEX idx_chunk_vector_id ON document_chunks(vector_id);
```

#### 3.1.3 对话管理

```sql
-- 会话表
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(500),
    knowledge_base_ids UUID[] DEFAULT '{}',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 消息表
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES sessions(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL, -- user, assistant, system
    content TEXT NOT NULL,
    sources JSONB DEFAULT '[]',
    feedback INTEGER, -- 1: positive, -1: negative, null: no feedback
    feedback_comment TEXT,
    token_count INTEGER,
    latency_ms INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_session_user ON sessions(user_id);
CREATE INDEX idx_session_created ON sessions(created_at DESC);
CREATE INDEX idx_msg_session ON messages(session_id);
CREATE INDEX idx_msg_created ON messages(created_at DESC);
```

#### 3.1.4 系统与审计

```sql
-- 系统配置表
CREATE TABLE system_configs (
    key VARCHAR(100) PRIMARY KEY,
    value JSONB NOT NULL,
    description TEXT,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_by UUID REFERENCES users(id)
);

-- 审计日志表
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100),
    resource_id UUID,
    details JSONB DEFAULT '{}',
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- API调用日志表
CREATE TABLE api_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID,
    endpoint VARCHAR(200),
    method VARCHAR(10),
    status_code INTEGER,
    latency_ms INTEGER,
    request_body JSONB,
    response_body JSONB,
    ip_address INET,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_audit_user ON audit_logs(user_id);
CREATE INDEX idx_audit_action ON audit_logs(action);
CREATE INDEX idx_audit_created ON audit_logs(created_at DESC);
CREATE INDEX idx_api_user ON api_logs(user_id);
CREATE INDEX idx_api_endpoint ON api_logs(endpoint);
CREATE INDEX idx_api_created ON api_logs(created_at DESC);
```

### 3.2 Milvus Collections 设计

#### 3.2.1 文档向量集合

```python
from pymilvus import CollectionSchema, FieldSchema, DataType

# 向量集合定义
fields = [
    FieldSchema(name="id", dtype=DataType.VARCHAR, max_length=100, is_primary=True),
    FieldSchema(name="knowledge_base_id", dtype=DataType.VARCHAR, max_length=100),
    FieldSchema(name="document_id", dtype=DataType.VARCHAR, max_length=100),
    FieldSchema(name="chunk_id", dtype=DataType.VARCHAR, max_length=100),
    FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=8000),
    FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1024),
    FieldSchema(name="metadata", dtype=DataType.JSON),
]

schema = CollectionSchema(
    fields=fields,
    description="文档向量存储",
    enable_dynamic_field=True
)

# 创建集合
collection = Collection(name="document_vectors", schema=schema)

# 创建索引
index_params = {
    "metric_type": "COSINE",
    "index_type": "IVF_FLAT",
    "params": {"nlist": 1024}
}
collection.create_index(field_name="embedding", index_params=index_params)

# 创建标量索引
collection.create_index(field_name="knowledge_base_id")
collection.create_index(field_name="document_id")
```

#### 3.2.2 集合分区策略

| 分区策略 | 说明 |
|----------|------|
| 按知识库分区 | 每个知识库一个分区，便于隔离和删除 |
| 热数据分区 | 高频访问知识库独立分区 |
| 冷数据归档 | 低频知识库定期归档 |

---

## 4. API 接口设计

### 4.1 OpenAPI 规范

```yaml
openapi: 3.0.3
info:
  title: RAG智能问答API
  version: 1.0.0
  description: RAG智能问答聊天机器人API接口文档

servers:
  - url: https://api.example.com/v1
    description: 生产环境

tags:
  - name: Chat
    description: 对话相关接口
  - name: Knowledge Base
    description: 知识库管理
  - name: Document
    description: 文档管理
  - name: Session
    description: 会话管理

paths:
  /chat:
    post:
      tags: [Chat]
      summary: 发起对话
      operationId: createChat
      security:
        - bearerAuth: []
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ChatRequest'
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChatResponse'

  /chat/stream:
    post:
      tags: [Chat]
      summary: 流式对话
      operationId: streamChat
      security:
        - bearerAuth: []
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ChatRequest'
      responses:
        '200':
          description: SSE流式响应
          content:
            text/event-stream:
              schema:
                type: string

  /knowledge-bases:
    get:
      tags: [Knowledge Base]
      summary: 获取知识库列表
      operationId: listKnowledgeBases
      security:
        - bearerAuth: []
      parameters:
        - name: page
          in: query
          schema:
            type: integer
            default: 1
        - name: pageSize
          in: query
          schema:
            type: integer
            default: 10
        - name: status
          in: query
          schema:
            type: string
            enum: [active, processing, disabled]
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/KnowledgeBaseListResponse'

    post:
      tags: [Knowledge Base]
      summary: 创建知识库
      operationId: createKnowledgeBase
      security:
        - bearerAuth: []
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateKnowledgeBaseRequest'
      responses:
        '201':
          description: 创建成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/KnowledgeBase'

  /documents:
    post:
      tags: [Document]
      summary: 上传文档
      operationId: uploadDocument
      security:
        - bearerAuth: []
      requestBody:
        required: true
        content:
          multipart/form-data:
            schema:
              type: object
              properties:
                knowledge_base_id:
                  type: string
                  format: uuid
                file:
                  type: string
                  format: binary
              required:
                - knowledge_base_id
                - file
      responses:
        '201':
          description: 上传成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Document'

  /sessions:
    get:
      tags: [Session]
      summary: 获取会话列表
      operationId: listSessions
      security:
        - bearerAuth: []
      parameters:
        - name: page
          in: query
          schema:
            type: integer
            default: 1
        - name: pageSize
          in: query
          schema:
            type: integer
            default: 20
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SessionListResponse'

components:
  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT

  schemas:
    ChatRequest:
      type: object
      required:
        - query
      properties:
        query:
          type: string
          description: 用户问题
          example: "公司的请假流程是怎样的？"
        session_id:
          type: string
          format: uuid
          description: 会话ID，多轮对话时传入
        knowledge_base_ids:
          type: array
          items:
            type: string
            format: uuid
          description: 指定检索的知识库
        stream:
          type: boolean
          default: false
          description: 是否流式输出
        options:
          $ref: '#/components/schemas/ChatOptions'

    ChatOptions:
      type: object
      properties:
        temperature:
          type: number
          format: float
          minimum: 0
          maximum: 2
          default: 0.7
        max_tokens:
          type: integer
          default: 2048
        top_k:
          type: integer
          default: 10
          description: 检索召回数量
        score_threshold:
          type: number
          format: float
          default: 0.7
          description: 相似度阈值

    ChatResponse:
      type: object
      properties:
        id:
          type: string
          format: uuid
        session_id:
          type: string
          format: uuid
        answer:
          type: string
        sources:
          type: array
          items:
            $ref: '#/components/schemas/Source'
        confidence:
          type: number
          format: float
        created_at:
          type: string
          format: date-time

    Source:
      type: object
      properties:
        document_id:
          type: string
          format: uuid
        document_name:
          type: string
        chunk_id:
          type: string
        content:
          type: string
          description: 引用的文本片段
        relevance_score:
          type: number
          format: float
        metadata:
          type: object

    KnowledgeBase:
      type: object
      properties:
        id:
          type: string
          format: uuid
        name:
          type: string
        description:
          type: string
        status:
          type: string
          enum: [active, processing, disabled]
        document_count:
          type: integer
        chunk_count:
          type: integer
        created_at:
          type: string
          format: date-time
        updated_at:
          type: string
          format: date-time

    CreateKnowledgeBaseRequest:
      type: object
      required:
        - name
      properties:
        name:
          type: string
          maxLength: 200
        description:
          type: string
        embedding_model:
          type: string
          default: "bge-large-zh"
        chunk_size:
          type: integer
          default: 500
        chunk_overlap:
          type: integer
          default: 50

    Document:
      type: object
      properties:
        id:
          type: string
          format: uuid
        name:
          type: string
        file_type:
          type: string
        file_size:
          type: integer
        status:
          type: string
          enum: [pending, processing, completed, failed]
        chunk_count:
          type: integer
        created_at:
          type: string
          format: date-time

    KnowledgeBaseListResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/KnowledgeBase'
        pagination:
          $ref: '#/components/schemas/Pagination'

    SessionListResponse:
      type: object
      properties:
        data:
          type: array
          items:
            $ref: '#/components/schemas/Session'
        pagination:
          $ref: '#/components/schemas/Pagination'

    Session:
      type: object
      properties:
        id:
          type: string
          format: uuid
        title:
          type: string
        message_count:
          type: integer
        created_at:
          type: string
          format: date-time
        updated_at:
          type: string
          format: date-time

    Pagination:
      type: object
      properties:
        page:
          type: integer
        pageSize:
          type: integer
        total:
          type: integer
        totalPages:
          type: integer
```

### 4.2 SSE 流式响应格式

```
event: start
data: {"session_id": "uuid", "message_id": "uuid"}

event: token
data: {"token": "根据"}

event: token
data: {"token": "《员工手册》"}

event: token
data: {"token": "规定"}

event: sources
data: {"sources": [{"document_name": "员工手册", "relevance_score": 0.92}]}

event: done
data: {"message_id": "uuid", "token_count": 156}
```

---

## 5. 消息队列设计

### 5.1 队列架构

```
┌─────────────┐     ┌─────────────────────────────────────────────────────┐
│   Producer   │     │                   RabbitMQ                          │
│  (API服务)   │     │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │
└──────┬──────┘     │  │ doc.process │  │ embedding   │  │ notification│ │
       │            │  │   Exchange  │  │  Exchange   │  │  Exchange   │ │
       │            │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘ │
       │            │         │                │                │        │
       │            │  ┌──────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐ │
       └────────────┼─▶│  doc.parse  │  │  emb.task   │  │ notify.user │ │
                    │  │   Queue     │  │   Queue     │  │   Queue     │ │
                    │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘ │
                    │         │                │                │        │
                    └─────────┼────────────────┼────────────────┼────────┘
                              │                │                │
                    ┌─────────▼────────┐ ┌─────▼─────┐  ┌───────▼───────┐
                    │  Doc Processor   │ │ Embedding │  │  Notification │
                    │     Worker       │ │  Worker   │  │    Service    │
                    └──────────────────┘ └───────────┘  └───────────────┘
```

### 5.2 消息格式定义

#### 5.2.1 文档处理消息

```json
{
  "message_id": "uuid",
  "message_type": "document.process",
  "timestamp": "2026-03-27T10:00:00Z",
  "payload": {
    "document_id": "uuid",
    "knowledge_base_id": "uuid",
    "file_path": "s3://bucket/documents/file.pdf",
    "file_type": "pdf",
    "chunk_size": 500,
    "chunk_overlap": 50,
    "callback_url": "https://api.example.com/callback"
  }
}
```

#### 5.2.2 向量化任务消息

```json
{
  "message_id": "uuid",
  "message_type": "embedding.task",
  "timestamp": "2026-03-27T10:00:00Z",
  "payload": {
    "chunk_id": "uuid",
    "document_id": "uuid",
    "knowledge_base_id": "uuid",
    "content": "文本内容...",
    "embedding_model": "bge-large-zh"
  }
}
```

### 5.3 消费者配置

```python
# 文档处理消费者
DOC_PROCESS_QUEUE = {
    "queue": "doc.parse.queue",
    "prefetch_count": 2,  # 并发处理数
    "retry_policy": {
        "max_retries": 3,
        "retry_delay": 60,  # 秒
        "dead_letter_exchange": "doc.process.dlx"
    }
}

# 向量化消费者
EMBEDDING_QUEUE = {
    "queue": "embedding.task.queue",
    "prefetch_count": 10,
    "batch_size": 32,  # 批量向量化
    "retry_policy": {
        "max_retries": 5,
        "retry_delay": 30
    }
}
```

---

## 6. 缓存策略设计

### 6.1 多级缓存架构

```
┌─────────────────────────────────────────────────────────────────┐
│                         请求流程                                 │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  L1: 本地缓存 (进程内)                                           │
│  - 配置信息、用户权限                                            │
│  - TTL: 60s, 容量: 10000条                                      │
└───────────────────────────┬─────────────────────────────────────┘
                            │ Miss
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  L2: Redis 分布式缓存                                            │
│  - 会话信息、对话历史、热点知识                                   │
│  - TTL: 1h-24h, 支持分布式                                       │
└───────────────────────────┬─────────────────────────────────────┘
                            │ Miss
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  L3: 数据库 (PostgreSQL / Milvus)                               │
│  - 持久化存储                                                    │
└─────────────────────────────────────────────────────────────────┘
```

### 6.2 缓存Key设计

```
# 用户相关
user:info:{user_id}                    # 用户信息, TTL: 1h
user:permissions:{user_id}             # 用户权限, TTL: 30min
user:sessions:{user_id}:page:{page}    # 用户会话列表, TTL: 5min

# 会话相关
session:{session_id}                   # 会话信息, TTL: 24h
session:messages:{session_id}          # 会话消息列表, TTL: 1h

# 知识库相关
kb:info:{kb_id}                        # 知识库信息, TTL: 1h
kb:stats:{kb_id}                       # 知识库统计, TTL: 5min

# 文档相关
doc:chunks:{doc_id}                    # 文档分块, TTL: 24h
doc:status:{doc_id}                    # 文档处理状态, TTL: 1min

# 检索缓存
search:cache:{query_hash}:{kb_ids_hash}  # 检索结果缓存, TTL: 10min
```

### 6.3 Redis 数据结构

```python
# String - 简单KV
user:info:{user_id} = json.dumps(user_info)

# Hash - 对象属性
session:{session_id} = {
    "id": "uuid",
    "title": "会话标题",
    "created_at": "timestamp"
}

# List - 消息列表
session:messages:{session_id} = [
    json.dumps(message1),
    json.dumps(message2),
    ...
]

# Sorted Set - 热点问题排行
hot:questions:{date} = {
    "question1": score,
    "question2": score
}

# Set - 用户的知识库权限
user:kb:access:{user_id} = {kb_id1, kb_id2, ...}
```

---

## 7. 技术选型详细说明

> **最终确认版本** - 2026-03-27

### 7.1 确认的技术栈

| 层级 | 技术选型 | 说明 |
|------|----------|------|
| **前端** | Next.js 14 + Ant Design 5 | SSR支持，企业级UI |
| **后端** | FastAPI + Python 3.11 | 高性能异步框架 |
| **LLM** | 智谱 GLM-4 | 国内服务商，合规友好 |
| **Embedding** | 智谱 Embedding | 与LLM统一服务商 |
| **向量数据库** | Qdrant | 私有化部署，简单高效 |
| **关系数据库** | PostgreSQL 15 | 元数据存储 |
| **缓存** | Redis 7 | 会话、热点数据缓存 |
| **对象存储** | MinIO | 文档文件存储 |
| **消息队列** | RabbitMQ | 异步任务处理 |

### 7.2 前端技术栈

| 类别 | 技术选型 | 版本 | 说明 |
|------|----------|------|------|
| 框架 | Next.js | 14.x | SSR/SSG支持，SEO友好 |
| UI库 | React | 18.x | 组件化开发 |
| 组件库 | Ant Design | 5.x | 企业级UI组件 |
| 样式 | TailwindCSS | 3.x | 原子化CSS |
| 状态管理 | Zustand | 4.x | 轻量级状态管理 |
| 数据请求 | TanStack Query | 5.x | 服务端状态管理 |
| 表单 | React Hook Form | 7.x | 表单处理 |
| HTTP | Axios | 1.x | HTTP客户端 |
| 实时通信 | EventSource | - | SSE流式响应 |

### 7.3 后端技术栈

| 类别 | 技术选型 | 版本 | 说明 |
|------|----------|------|------|
| 框架 | FastAPI | 0.109+ | 高性能异步框架 |
| Python | Python | 3.11+ | 类型提示、性能优化 |
| ORM | SQLAlchemy | 2.x | 异步ORM支持 |
| 数据库驱动 | asyncpg | 0.29+ | PostgreSQL异步驱动 |
| 向量数据库 | qdrant-client | 1.x | Qdrant Python SDK |
| 缓存 | redis-py | 5.x | Redis异步客户端 |
| 消息队列 | aio-pika | 9.x | RabbitMQ异步客户端 |
| 任务队列 | Celery | 5.x | 异步任务处理 |
| 认证 | python-jose | 3.x | JWT处理 |
| API文档 | FastAPI内置 | - | OpenAPI自动生成 |

### 7.4 向量数据库选型：Qdrant

**选择理由：**

| 优势 | 说明 |
|------|------|
| 部署简单 | 单二进制文件，Docker一键部署 |
| 资源占用低 | 无需etcd等依赖，内存效率高 |
| 性能优秀 | 支持 HNSW 索引，毫秒级检索 |
| 混合检索 | 支持向量+标量过滤组合查询 |
| 易于维护 | RESTful API，管理界面友好 |
| 私有化友好 | 完全开源，数据完全自控 |

**Qdrant 配置建议：**

```yaml
# docker-compose.yml
qdrant:
  image: qdrant/qdrant:v1.8.x
  ports:
    - "6333:6333"  # REST API
    - "6334:6334"  # gRPC
  volumes:
    - qdrant_data:/qdrant/storage
  environment:
    QDRANT__SERVICE__GRPC_PORT: 6334
```

**Collection 设计：**

```python
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

client = QdrantClient(host="localhost", port=6333)

# 创建集合
client.create_collection(
    collection_name="documents",
    vectors_config=VectorParams(
        size=1024,  # 智谱 Embedding 维度
        distance=Distance.COSINE
    )
)
```

### 7.5 LLM 服务选型：智谱 GLM-4

**选择理由：**

| 优势 | 说明 |
|------|------|
| 效果优秀 | 国内顶尖模型，接近GPT-4水平 |
| 合规友好 | 国内服务商，数据不出境 |
| 成本合理 | 比OpenAI便宜约50% |
| 上下文长度 | 支持128K上下文 |
| 流式输出 | 支持SSE流式响应 |
| API稳定 | 企业级服务保障 |

**GLM-4 API 调用示例：**

```python
from zhipuai import ZhipuAI

client = ZhipuAI(api_key="your_api_key")

# 非流式调用
response = client.chat.completions.create(
    model="glm-4",
    messages=[
        {"role": "user", "content": "请解释什么是RAG"}
    ],
    temperature=0.7,
    max_tokens=2048
)

# 流式调用
response = client.chat.completions.create(
    model="glm-4",
    messages=[...],
    stream=True
)
for chunk in response:
    print(chunk.choices[0].delta.content)
```

**定价参考 (2026年)：**

| 模型 | 输入价格 | 输出价格 |
|------|----------|----------|
| GLM-4 | ¥0.1/千tokens | ¥0.1/千tokens |
| GLM-4-Flash | 免费 | 免费 (限速) |
| GLM-4-Air | ¥0.001/千tokens | ¥0.001/千tokens |

### 7.6 Embedding 服务选型：智谱 Embedding

**选择理由：**

- 与GLM-4统一服务商，API Key统一管理
- 中文效果优秀，适合企业知识库场景
- 价格低廉，性价比高

**API 调用示例：**

```python
from zhipuai import ZhipuAI

client = ZhipuAI(api_key="your_api_key")

response = client.embeddings.create(
    model="embedding-3",  # 智谱最新Embedding模型
    input="需要向量化的文本内容"
)

embedding = response.data[0].embedding  # 1024维向量
```

**定价：** ¥0.0005/千tokens

### 7.4 LLM服务集成方案

```python
# 统一LLM接口
from abc import ABC, abstractmethod
from typing import AsyncIterator

class LLMProvider(ABC):
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048
    ) -> str:
        pass

    @abstractmethod
    async def stream_generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2048
    ) -> AsyncIterator[str]:
        pass

# OpenAI实现
class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.client = OpenAI(api_key=api_key)
        self.model = model

    async def generate(self, prompt: str, **kwargs) -> str:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        )
        return response.choices[0].message.content

# Claude实现
class ClaudeProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "claude-3-sonnet"):
        self.client = Anthropic(api_key=api_key)
        self.model = model

    async def generate(self, prompt: str, **kwargs) -> str:
        response = await self.client.messages.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        )
        return response.content[0].text

# LLM网关
class LLMGateway:
    def __init__(self):
        self.providers = {}
        self.default_provider = "openai"

    def register(self, name: str, provider: LLMProvider):
        self.providers[name] = provider

    async def generate(self, prompt: str, provider: str = None, **kwargs):
        p = self.providers.get(provider or self.default_provider)
        if not p:
            raise ValueError(f"Provider {provider} not found")
        return await p.generate(prompt, **kwargs)
```

### 7.7 部署架构

#### Docker Compose 配置 (生产环境)

```yaml
# docker-compose.yml
version: '3.8'

services:
  # ============ 应用服务 ============
  # 后端 API 服务
  api:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://rag:password@postgres:5432/rag
      - REDIS_URL=redis://redis:6379/0
      - QDRANT_URL=http://qdrant:6333
      - MINIO_ENDPOINT=minio:9000
      - MINIO_ACCESS_KEY=minioadmin
      - MINIO_SECRET_KEY=minioadmin
      - RABBITMQ_URL=amqp://guest:guest@rabbitmq:5672
      - ZHIPU_API_KEY=${ZHIPU_API_KEY}
      - JWT_SECRET=${JWT_SECRET}
      - CORS_ORIGINS=http://localhost:3000
    depends_on:
      - postgres
      - redis
      - qdrant
      - minio
      - rabbitmq
    restart: unless-stopped

  # 前端 Web 应用
  web:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000
    depends_on:
      - api
    restart: unless-stopped

  # Celery Worker (文档处理)
  worker:
    build:
      context: ./backend
      dockerfile: Dockerfile
    command: celery -A app.worker worker -l info -Q document_processing,embedding
    environment:
      - DATABASE_URL=postgresql+asyncpg://rag:password@postgres:5432/rag
      - REDIS_URL=redis://redis:6379/0
      - QDRANT_URL=http://qdrant:6333
      - MINIO_ENDPOINT=minio:9000
      - RABBITMQ_URL=amqp://guest:guest@rabbitmq:5672
      - ZHIPU_API_KEY=${ZHIPU_API_KEY}
    depends_on:
      - postgres
      - redis
      - qdrant
      - rabbitmq
    restart: unless-stopped

  # Nginx 反向代理
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf
      - ./nginx/ssl:/etc/nginx/ssl
    depends_on:
      - api
      - web
    restart: unless-stopped

  # ============ 数据服务 ============
  # PostgreSQL 元数据库
  postgres:
    image: postgres:15-alpine
    ports:
      - "5432:5432"
    environment:
      - POSTGRES_USER=rag
      - POSTGRES_PASSWORD=password
      - POSTGRES_DB=rag
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U rag"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Qdrant 向量数据库
  qdrant:
    image: qdrant/qdrant:v1.8.1
    ports:
      - "6333:6333"  # REST API
      - "6334:6334"  # gRPC
    volumes:
      - qdrant_data:/qdrant/storage
    environment:
      - QDRANT__SERVICE__GRPC_PORT=6334
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:6333/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  # Redis 缓存
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  # MinIO 对象存储
  minio:
    image: minio/minio:latest
    ports:
      - "9000:9000"   # API
      - "9001:9001"   # Console
    environment:
      - MINIO_ROOT_USER=minioadmin
      - MINIO_ROOT_PASSWORD=minioadmin
    volumes:
      - minio_data:/data
    command: server /data --console-address ":9001"
    restart: unless-stopped

  # RabbitMQ 消息队列
  rabbitmq:
    image: rabbitmq:3-management-alpine
    ports:
      - "5672:5672"   # AMQP
      - "15672:15672" # Management UI
    environment:
      - RABBITMQ_DEFAULT_USER=guest
      - RABBITMQ_DEFAULT_PASS=guest
    volumes:
      - rabbitmq_data:/var/lib/rabbitmq
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "rabbitmqctl", "status"]
      interval: 30s
      timeout: 10s
      retries: 5

  # ============ 监控服务 ============
  # Prometheus 监控
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
    restart: unless-stopped

  # Grafana 可视化
  grafana:
    image: grafana/grafana:latest
    ports:
      - "3001:3000"
    environment:
      - GF_SECURITY_ADMIN_USER=admin
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
    depends_on:
      - prometheus
    restart: unless-stopped

volumes:
  postgres_data:
  qdrant_data:
  redis_data:
  minio_data:
  rabbitmq_data:
  prometheus_data:
  grafana_data:

networks:
  default:
    name: rag-network
```

#### 环境变量配置

```bash
# .env.example
# 智谱 AI API Key (必填)
ZHIPU_API_KEY=your_zhipu_api_key_here

# JWT 密钥 (必填，生产环境请使用强密码)
JWT_SECRET=your-super-secret-jwt-key-change-in-production

# 数据库密码
DB_PASSWORD=password

# MinIO 凭证
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin

# RabbitMQ 凭证
RABBITMQ_USER=guest
RABBITMQ_PASSWORD=guest
```

#### 一键启动命令

```bash
# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f api

# 停止所有服务
docker-compose down

# 清理数据 (危险操作)
docker-compose down -v
```

---

## 8. 工作量评估

### 8.1 模块开发工时

| 模块 | 功能点 | 工时(人天) | 优先级 | 依赖 |
|------|--------|-----------|--------|------|
| **基础架构** | 项目初始化、框架搭建 | 5 | P0 | - |
| | CI/CD配置 | 3 | P0 | - |
| | 监控告警配置 | 5 | P1 | CI/CD |
| **用户服务** | 用户认证/授权 | 8 | P0 | 基础架构 |
| | RBAC权限系统 | 10 | P0 | 用户认证 |
| | SSO集成 | 8 | P2 | 用户认证 |
| **知识库服务** | 知识库CRUD | 5 | P0 | 基础架构 |
| | 文档上传管理 | 5 | P0 | 知识库CRUD |
| | 权限控制 | 5 | P0 | RBAC |
| **文档处理** | PDF解析 | 8 | P0 | - |
| | Word/Excel解析 | 5 | P0 | - |
| | OCR处理 | 8 | P1 | - |
| | 智能分段 | 8 | P0 | - |
| | 向量化处理 | 8 | P0 | Milvus |
| **RAG引擎** | 向量检索 | 10 | P0 | 向量化 |
| | 混合检索 | 8 | P1 | 向量检索 |
| | 重排序 | 8 | P1 | 向量检索 |
| | Prompt构建 | 5 | P0 | - |
| **对话服务** | 对话接口 | 10 | P0 | RAG引擎 |
| | 流式输出 | 5 | P0 | LLM网关 |
| | 多轮对话 | 8 | P1 | 对话接口 |
| | 对话历史 | 5 | P0 | 对话接口 |
| **LLM网关** | 多模型集成 | 10 | P0 | - |
| | 负载均衡 | 5 | P1 | 多模型集成 |
| | 流量控制 | 5 | P1 | 多模型集成 |
| **前端-对话** | 对话界面 | 10 | P0 | - |
| | 流式显示 | 5 | P0 | - |
| | 历史记录 | 5 | P0 | - |
| **前端-管理** | 知识库管理 | 10 | P0 | - |
| | 文档上传 | 5 | P0 | - |
| | 数据看板 | 8 | P1 | - |
| | 系统设置 | 5 | P1 | - |

### 8.2 总工时汇总

| 阶段 | 工时(人天) | 团队规模 | 预计周期 |
|------|-----------|----------|----------|
| MVP (v1.0) | 150人天 | 5人 | 3个月 |
| 增强版 (v1.1) | 80人天 | 5人 | 2个月 |
| 完善版 (v1.2) | 60人天 | 5人 | 2个月 |
| 进阶版 (v2.0) | 100人天 | 5人 | 3个月 |

### 8.3 团队配置建议

| 角色 | 人数 | 职责 |
|------|------|------|
| 后端开发 | 2 | 服务端开发、API设计 |
| 前端开发 | 1 | Web界面开发 |
| AI工程师 | 1 | RAG引擎、模型集成 |
| 测试/运维 | 1 | 测试、部署、监控 |

### 8.4 成本估算 (混合部署架构)

#### 服务器成本 (月度)

| 组件 | 配置 | 云服务商参考价 | 月成本 |
|------|------|---------------|--------|
| 应用服务器 | 4C8G | 阿里云/腾讯云 | ¥400 |
| 数据库服务器 | 4C8G + 200G SSD | 阿里云/腾讯云 | ¥500 |
| 带宽 | 5Mbps | - | ¥200 |
| **服务器小计** | - | - | **¥1,100** |

#### 云端 AI 服务成本

| 服务 | 定价 | 月使用量估算 | 月成本 |
|------|------|-------------|--------|
| 智谱 GLM-4 | ¥0.1/千tokens | 100万tokens | ¥100 |
| 智谱 Embedding-3 | ¥0.0005/千tokens | 500万tokens | ¥2.5 |
| **AI服务小计** | - | - | **¥102.5** |

> 注：以上为MVP阶段估算，实际用量取决于用户活跃度

#### 成本对比：私有化 vs 云端AI

| 方案 | 月成本 | 说明 |
|------|--------|------|
| **当前方案 (云端AI)** | ~¥1,200 | 无需GPU服务器，按量付费 |
| 全私有化 (本地模型) | ~¥8,000+ | 需GPU服务器 (RTX 4090/A10) |
| 全云端 (向量库也上云) | ~¥2,000+ | Qdrant Cloud/Pinecone |

#### 成本优势分析

```
✅ 选择云端AI的优势:
├── 无GPU硬件投入 (省 ¥3-5万一次性投入)
├── 无GPU运维成本 (省 ¥5,000+/月)
├── 按量付费，弹性伸缩
├── 智谱国内访问稳定，无需科学上网
└── 人力成本降低 (无需专人维护模型服务)

⚠️ 注意事项:
├── 需要稳定的网络连接访问智谱API
├── 敏感数据会传输到智谱云端
└── API费用随使用量增长
```

#### 成本优化建议

1. **Embedding缓存**: 相同文档片段缓存向量，避免重复调用
2. **GLM-4-Flash**: 非核心场景使用免费Flash模型
3. **Prompt优化**: 减少不必要的上下文，降低token消耗
4. **异步批处理**: 批量向量化，提高效率

---

## 9. 开发里程碑

### 9.1 v1.0 MVP 详细计划

```
第1-2周: 基础架构
├── 项目初始化
│   ├── 后端框架搭建 (FastAPI)
│   ├── 前端框架搭建 (Next.js)
│   └── 数据库初始化
├── CI/CD配置
│   ├── GitHub Actions
│   ├── Docker镜像构建
│   └── K8s部署配置
└── 监控配置
    ├── Prometheus + Grafana
    └── 日志收集 (ELK)

第3-4周: 用户服务
├── 用户认证 (JWT)
├── 权限系统 (RBAC)
└── 基础用户管理API

第5-6周: 知识库服务
├── 知识库CRUD
├── 文档上传
└── 文档处理流水线

第7-8周: RAG引擎
├── 文档向量化
├── 向量检索
└── Prompt构建

第9-10周: 对话服务
├── 对话API
├── 流式输出
└── 对话历史

第11-12周: 前端开发
├── 对话界面
├── 知识库管理
└── 用户管理

第13周: 集成测试
├── 功能测试
├── 性能测试
└── 安全测试

第14周: 上线准备
├── Bug修复
├── 文档完善
└── 生产部署
```

### 9.2 技术依赖关系

```
                    ┌─────────────┐
                    │  基础架构   │
                    └──────┬──────┘
                           │
           ┌───────────────┼───────────────┐
           │               │               │
           ▼               ▼               ▼
    ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
    │  用户服务   │ │  知识库服务  │ │  文档处理   │
    └──────┬──────┘ └──────┬──────┘ └──────┬──────┘
           │               │               │
           │               │               │
           └───────────────┼───────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │  RAG引擎    │
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
                    │  对话服务   │
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
                    │  前端界面   │
                    └─────────────┘
```

### 9.3 关键路径分析

```
关键路径: 基础架构 → 知识库服务 → 文档处理 → RAG引擎 → 对话服务 → 前端

风险点:
1. 文档处理复杂度 (OCR、表格识别)
2. RAG检索效果调优
3. LLM服务稳定性

应对策略:
1. 预留buffer时间
2. 分阶段验收
3. 多模型备份方案
```

---

## 10. 技术风险与应对

### 10.1 风险清单

| 风险 | 等级 | 影响 | 应对措施 |
|------|------|------|----------|
| LLM API不稳定 | 高 | 服务不可用 | 多模型备份、本地模型降级 |
| 向量检索性能 | 中 | 响应变慢 | 索引优化、缓存策略、分片 |
| 文档解析质量 | 中 | 检索效果差 | 多解析器对比、人工审核 |
| 高并发压力 | 中 | 服务崩溃 | 限流、熔断、弹性扩容 |
| 数据安全 | 高 | 数据泄露 | 加密、访问控制、审计 |
| 成本超预算 | 中 | 项目延期 | 模型优化、缓存复用 |

### 10.2 降级策略

```python
# LLM服务降级策略 (国内多模型备份)
class LLMFallback:
    def __init__(self):
        self.providers = [
            ("zhipu", ZhipuProvider(api_key=settings.ZHIPU_API_KEY)),
            ("qwen", QwenProvider(api_key=settings.QWEN_API_KEY)),      # 通义千问备份
            ("deepseek", DeepSeekProvider(api_key=settings.DEEPSEEK_API_KEY)),  # DeepSeek备份
        ]

    async def generate(self, prompt: str, **kwargs) -> str:
        for name, provider in self.providers:
            try:
                return await provider.generate(prompt, **kwargs)
            except Exception as e:
                log.warning(f"Provider {name} failed: {e}")
                continue
        raise AllProvidersFailedError("所有LLM服务不可用")

# Embedding服务降级策略
class EmbeddingFallback:
    def __init__(self):
        self.providers = [
            ("zhipu", ZhipuEmbeddingProvider()),
            ("qwen", QwenEmbeddingProvider()),
        ]
```

### 10.3 智谱API限流应对

```python
# 请求限流配置
ZHIPU_RATE_LIMIT = {
    "rpm": 60,          # 每分钟请求数
    "tokens_per_min": 60000,  # 每分钟token数
    "retry_times": 3,   # 重试次数
    "retry_delay": 1,   # 重试延迟(秒)
}

# 使用令牌桶限流
from aiolimiter import AsyncLimiter

class ZhipuClient:
    def __init__(self):
        self.limiter = AsyncLimiter(60, 60)  # 60 requests per minute

    async def generate(self, prompt: str):
        async with self.limiter:
            return await self.client.chat.completions.create(...)
```

---

## 11. 附录

### 11.1 技术栈版本清单

| 组件 | 版本 | 备注 |
|------|------|------|
| Python | 3.11+ | 类型提示增强 |
| FastAPI | 0.109+ | 高性能异步框架 |
| PostgreSQL | 15+ | JSON支持增强 |
| Qdrant | 1.8+ | 向量数据库 (已确认) |
| Redis | 7.x | 缓存、会话管理 |
| MinIO | 最新 | 对象存储 |
| RabbitMQ | 3.x | 消息队列 |
| Node.js | 20 LTS | 长期支持 |
| Next.js | 14.x | App Router |
| React | 18.x | Concurrent模式 |
| Ant Design | 5.x | 企业级UI组件 |

### 11.2 云端服务

| 服务 | 提供商 | 用途 |
|------|--------|------|
| GLM-4 | 智谱AI | 大语言模型 (已确认) |
| Embedding-3 | 智谱AI | 文本向量化 (已确认) |

### 11.3 参考资源

- [FastAPI官方文档](https://fastapi.tiangolo.com/)
- [Qdrant文档](https://qdrant.tech/documentation/)
- [智谱AI开放平台](https://open.bigmodel.cn/)
- [LangChain文档](https://python.langchain.com/)
- [LlamaIndex文档](https://docs.llamaindex.ai/)
- [Next.js文档](https://nextjs.org/docs)
- [Ant Design文档](https://ant.design/)

### 11.4 快速链接

| 资源 | 链接 |
|------|------|
| 智谱API Key申请 | https://open.bigmodel.cn/ |
| Qdrant Docker镜像 | https://hub.docker.com/r/qdrant/qdrant |
| PostgreSQL下载 | https://www.postgresql.org/download/ |

---

*文档结束*
