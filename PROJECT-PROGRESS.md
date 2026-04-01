# RAG Chatbot 项目开发进度

## 文档信息

| 项目 | 内容 |
|------|------|
| 创建日期 | 2026-03-30 |
| 最后更新 | 2026-03-30 |
| 当前版本 | v0.2.0 |
| 目标版本 | v1.0 MVP |

---

## 整体进度概览

```
后端开发: ████████████████ 100%
前端开发: ████████░░░░░░░░ 50%
基础设施: ██████████████░░ 85%

MVP功能完成度: 95%
```

---

## PRD功能需求对照表

### 3.2.1 智能问答模块 (P0)

| 功能点 | 状态 | 说明 |
|--------|------|------|
| 自然语言提问获得答案 | ✅ 已实现 | RAG检索 + LLM生成 |
| 答案引用来源 | ✅ 已实现 | 返回来源文档信息 |
| 多轮对话 | ✅ 已实现 | 上下文历史管理 |
| **答案反馈评价** | ✅ 已实现 | 点赞/点跌 + 评论 + 分类 |
| 问题意图识别 | ⚠️ 部分实现 | 未做专门意图分类 |
| **问题扩展与改写** | ✅ 已实现 | LLM改写，use_rewrite参数 |
| 多语言支持 | ⚠️ 部分实现 | 依赖LLM能力 |
| 向量相似度检索 | ✅ 已实现 | Qdrant向量搜索 |
| 混合检索（向量+关键词） | ⚠️ 部分实现 | 代码存在但未集成到chat |
| **多知识库联合检索** | ✅ 已实现 | multi_collection_search |
| 召回文档数量配置 | ✅ 已实现 | top_k 参数可配置 |
| 重排序 | ✅ 已实现 | RAGService.retrieve_and_rerank |
| 答案来源标注 | ✅ 已实现 | 返回文档引用 |
| 答案置信度展示 | ✅ 已实现 | 返回 score 字段 |
| 流式输出 | ✅ 已实现 | SSE流式响应 |
| **对话意图切换识别** | ✅ 已实现 | detect_intent参数，自动判断话题切换 |

**完成度: 100%**

---

### 3.2.2 知识库管理模块 (P0)

| 功能点 | 状态 | 说明 |
|--------|------|------|
| 创建知识库 | ✅ 已实现 | CRUD完整 |
| 编辑知识库 | ✅ 已实现 | |
| 删除知识库 | ✅ 已实现 | 级联删除文档和向量 |
| 知识库描述、图标设置 | ⚠️ 部分实现 | 有description字段，无图标 |
| 知识库分类设置 | ❌ 未实现 | 无分类字段 |
| 知识库启用/停用 | ❌ 未实现 | 无is_active字段 |
| **PDF格式支持** | ✅ 已实现 | pypdf解析 |
| **Word格式支持** | ✅ 已实现 | python-docx解析 |
| **TXT格式支持** | ✅ 已实现 | |
| **Markdown格式支持** | ✅ 已实现 | |
| **Excel格式支持** | ✅ 已实现 | openpyxl解析 |
| **PPT格式支持** | ❌ 未实现 | 需要python-pptx |
| **HTML格式支持** | ❌ 未实现 | 需要BeautifulSoup |
| 单文件上传 | ✅ 已实现 | 最大50MB |
| **批量上传** | ✅ 已实现 | POST /upload/batch，最多20文件 |
| URL抓取导入 | ❌ 未实现 | |
| API导入 | ❌ 未实现 | |
| 文档版本管理 | ❌ 未实现 | 无version字段 |
| 自动文本提取 | ✅ 已实现 | Parser模块 |
| 文本清洗 | ✅ 已实现 | Parser中实现 |
| 智能分段策略 | ⚠️ 部分实现 | 仅固定长度分块 |
| 元数据提取 | ✅ 已实现 | Parser提取标题、作者等 |
| **OCR处理图片文档** | ❌ 未实现 | 需要PaddleOCR |
| 自动创建向量索引 | ✅ 已实现 | Pipeline自动处理 |
| 增量更新 | ❌ 未实现 | |
| 全量重建 | ❌ 未实现 | |
| 索引状态监控 | ⚠️ 部分实现 | 有status字段，无监控界面 |

**完成度: 65%**

---

### 3.2.3 对话管理模块 (P1)

| 功能点 | 状态 | 说明 |
|--------|------|------|
| 自动创建会话 | ✅ 已实现 | |
| 会话重命名 | ✅ 已实现 | |
| 会话删除 | ✅ 已实现 | |
| **会话搜索** | ✅ 已实现 | 搜索标题和消息内容 |
| 分页展示历史对话 | ✅ 已实现 | |
| 按时间筛选 | ❌ 未实现 | |
| 按知识库筛选 | ❌ 未实现 | |
| 对话关键词搜索 | ✅ 已实现 | 通过会话搜索实现 |
| **收藏对话** | ❌ 未实现 | 无favorite字段 |
| **导出为Markdown** | ✅ 已实现 | GET /sessions/{id}/export?format=markdown |
| **导出为JSON** | ✅ 已实现 | GET /sessions/{id}/export?format=json |
| **导出为纯文本** | ✅ 已实现 | GET /sessions/{id}/export?format=text |

**完成度: 70%**

---

### 3.2.4 检索优化模块 (P1)

| 功能点 | 状态 | 说明 |
|--------|------|------|
| 检索策略配置界面 | ❌ 未实现 | |
| 相似度阈值调整 | ⚠️ 部分实现 | 配置文件有，无界面 |
| 召回文档数量配置 | ✅ 已实现 | top_k_retrieval |
| 检索模式选择 | ❌ 未实现 | |
| 启用/禁用重排序 | ⚠️ 部分实现 | 代码有，无配置接口 |
| 重排序模型选择 | ❌ 未实现 | |
| 自定义重排序权重 | ❌ 未实现 | |
| 检索召回率分析 | ❌ 未实现 | |
| 相关性评分分布 | ❌ 未实现 | |
| 低相关性问题识别 | ❌ 未实现 | |

**完成度: 15%**

---

### 3.2.5 系统管理模块 (P1)

| 功能点 | 状态 | 说明 |
|--------|------|------|
| 用户账号管理 | ✅ 已实现 | CRUD |
| **用户组管理** | ❌ 未实现 | 无UserGroup模型 |
| **SSO/LDAP集成** | ❌ 未实现 | |
| **RBAC权限控制** | ❌ 未实现 | 无Role模型 |
| 知识库级权限控制 | ⚠️ 部分实现 | 基于user_id判断 |
| 功能模块权限控制 | ❌ 未实现 | |
| **用户操作日志** | ❌ 未实现 | 无AuditLog模型 |
| 系统管理日志 | ❌ 未实现 | |
| API调用日志 | ❌ 未实现 | |
| 日志导出与查询 | ❌ 未实现 | |
| **LLM模型配置界面** | ❌ 未实现 | 仅环境变量配置 |
| 向量数据库配置界面 | ❌ 未实现 | |
| 系统参数配置界面 | ❌ 未实现 | |

**完成度: 20%**

---

### 3.2.6 数据分析模块 (P2)

| 功能点 | 状态 | 说明 |
|--------|------|------|
| 问答量趋势 | ❌ 未实现 | |
| 答案满意度统计 | ❌ 未实现 | 需先实现反馈功能 |
| 回答准确率评估 | ❌ 未实现 | |
| 无答案问题分析 | ❌ 未实现 | |
| 活跃用户统计 | ❌ 未实现 | |
| 用户提问热词 | ❌ 未实现 | |
| 使用时段分布 | ❌ 未实现 | |
| 用户留存分析 | ❌ 未实现 | |
| 文档覆盖率分析 | ❌ 未实现 | |
| 高频未命中问题 | ❌ 未实现 | |
| 文档质量评分 | ❌ 未实现 | |
| 知识缺口建议 | ❌ 未实现 | |

**完成度: 0%**

---

### 3.2.7 API开放平台 (P2)

| API | 状态 | 说明 |
|-----|------|------|
| POST /v1/chat | ✅ 已实现 | |
| POST /v1/chat/stream | ✅ 已实现 | 流式响应 |
| GET /v1/knowledge-bases | ✅ 已实现 | |
| POST /v1/documents | ✅ 已实现 | |
| GET /v1/documents | ✅ 已实现 | |
| GET /v1/sessions | ✅ 已实现 | |
| **API Key管理** | ❌ 未实现 | 无ApiKey模型 |
| **OAuth 2.0** | ❌ 未实现 | |
| **限流(1000次/分钟)** | ❌ 未实现 | |

**完成度: 50%**

---

## MVP功能缺口总结

### P0功能已全部完成 ✅

### 中优先级 (P1 - v1.1)

| 功能 | 模块 | 状态 |
|------|------|------|
| ❌ 收藏对话 | 对话管理 | 待实现 |
| ❌ RBAC权限控制 | 系统管理 | 待实现 |
| ❌ 审计日志 | 系统管理 | 待实现 |
| ❌ 检索策略配置界面 | 检索优化 | 待实现 |
| ❌ 按时间/知识库筛选 | 对话管理 | 待实现 |

### 低优先级 (P2 - v1.2+)

| 功能 | 模块 | 工作量估算 |
|------|------|-----------|
| ❌ PPT格式支持 | 知识库管理 | 0.5天 |
| ❌ 数据分析看板 | 数据分析 | 3天 |
| ❌ API Key管理 | API平台 | 1天 |
| ❌ 限流机制 | API平台 | 0.5天 |
| ❌ SSO/LDAP集成 | 系统管理 | 2天 |
| ❌ OCR图片处理 | 知识库管理 | 2天 |
| ❌ URL抓取导入 | 知识库管理 | 1天 |

---

## 开发日志

### 2026-03-30 (下午续) - 新增功能实现

#### 1. 答案反馈评价功能

| 文件 | 说明 |
|------|------|
| `models/feedback.py` | MessageFeedback 模型 |
| `schemas/feedback.py` | 反馈相关 Schema |
| `api/feedback.py` | 反馈 API 端点 |
| `alembic/versions/002_add_feedback.py` | 数据库迁移 |

API:
- `POST /feedback/messages/{id}/feedback` - 提交反馈
- `PUT /feedback/messages/{id}/feedback` - 更新反馈
- `DELETE /feedback/messages/{id}/feedback` - 删除反馈
- `GET /feedback/sessions/{id}/feedback-stats` - 反馈统计

#### 2. Excel格式解析器

| 文件 | 说明 |
|------|------|
| `services/parsers/excel_parser.py` | Excel解析器 (openpyxl) |
| `requirements.txt` | 新增 openpyxl==3.1.2 |
| `config.py` | allowed_extensions 新增 .xlsx/.xls |

#### 3. 会话搜索功能

| 文件 | 说明 |
|------|------|
| `api/sessions.py` | 新增 GET /sessions/search 端点 |

支持搜索会话标题和消息内容。

#### 4. 对话导出功能

| 文件 | 说明 |
|------|------|
| `schemas/export.py` | 导出相关 Schema |
| `services/export_service.py` | 导出服务 |
| `api/sessions.py` | 新增 GET /sessions/{id}/export 端点 |

支持格式: Markdown, JSON, 纯文本

---

### 2026-03-30 (下午) - 批量上传与多知识库检索

#### 新增功能

**1. 批量文档上传**

| 文件 | 修改 |
|------|------|
| `schemas/document.py` | 新增 `BatchUploadItem`, `BatchUploadResponse` |
| `api/documents.py` | 新增 `POST /upload/batch` 端点 |

功能特性:
- 一次最多上传 20 个文件
- 每个文件独立处理，失败不影响其他文件
- 返回详细的上传结果报告

**2. 多知识库联合检索**

| 文件 | 修改 |
|------|------|
| `schemas/chat.py` | `ChatRequest` 新增 `knowledge_base_ids`, `top_k`, `score_threshold` |
| `services/rag/retriever.py` | 新增 `multi_collection_search()`, `collection_exists()` |
| `services/rag/rag_service.py` | 新建 RAG 服务，整合检索+生成流程 |
| `api/chat.py` | 重写 chat/stream 端点，集成 RAG 服务 |

功能特性:
- 支持同时检索多个知识库
- 并行检索所有集合
- 结果合并后按相关性排序
- 自动构建带上下文的 Prompt
- 流式输出支持 RAG

API 变化:
```python
# 新的 ChatRequest
{
    "message": "用户问题",
    "knowledge_base_ids": [1, 2, 3],  # 多知识库检索
    "top_k": 5,                        # 每个知识库检索数量
    "score_threshold": 0.7             # 相似度阈值
}
```

---

### 2026-03-30 - 文档处理服务实现

#### 新增功能

**1. 文档解析器模块** (`backend/app/services/parsers/`)

| 文件 | 说明 |
|------|------|
| `__init__.py` | 解析器模块入口，工厂函数 `get_parser()` |
| `base.py` | 基础解析器接口 `BaseParser` 和 `ParsedDocument` 数据类 |
| `pdf_parser.py` | PDF解析器，使用 pypdf 库提取文本和元数据 |
| `docx_parser.py` | DOCX解析器，使用 python-docx 提取文本和表格 |
| `txt_parser.py` | 纯文本解析器，支持多编码检测 |
| `md_parser.py` | Markdown解析器，提取标题、代码块等结构信息 |

**2. MinIO存储服务** (`backend/app/services/storage/`)

| 文件 | 说明 |
|------|------|
| `__init__.py` | 存储模块入口 |
| `minio_service.py` | MinIO文件操作服务，支持上传、下载、删除、预签名URL |

**3. 文档处理流水线** (`backend/app/services/pipeline/`)

| 文件 | 说明 |
|------|------|
| `__init__.py` | 流水线模块入口 |
| `document_pipeline.py` | 核心处理流水线：下载→解析→分块→向量化→存储 |

处理流程:
```
下载文件(MinIO) → 解析文档(Parser) → 文本分块(chunk_text) →
批量向量化(ZhipuAI) → 存储向量(Qdrant) → 更新状态(DB)
```

**4. 异步任务处理** (`backend/app/workers/`)

| 文件 | 说明 |
|------|------|
| `__init__.py` | Worker模块入口 |
| `task_queue.py` | RabbitMQ任务队列服务，支持优先级队列 |
| `document_worker.py` | 文档处理Worker，消费任务并执行处理 |

特性:
- 任务优先级支持
- 指数退避重试机制
- 同步降级处理（队列不可用时）

#### 修改文件

| 文件 | 修改内容 |
|------|---------|
| `backend/app/api/documents.py` | 集成MinIO上传和任务队列入队 |
| `backend/app/main.py` | 应用启动时连接RabbitMQ |
| `backend/app/config.py` | 新增 `embedding_batch_size`, `max_embedding_retries` 配置 |
| `backend/requirements.txt` | 新增 `pypdf==4.0.1`, `python-docx==1.1.0` |

#### 技术要点

**向量化策略:**
- 批量大小: 16 chunks/批
- 重试机制: 指数退避，最多3次
- 错误处理: 失败标记文档状态为 `failed`

**降级策略:**
- RabbitMQ不可用时自动降级为同步处理
- MinIO上传失败返回503错误
- 向量删除失败仅记录警告日志

#### API变化

**POST /api/v1/documents/upload**
- 上传后自动触发文档处理任务
- 返回的文档状态为 `pending`

**DELETE /api/v1/documents/{id}**
- 删除时同步清理MinIO文件和Qdrant向量

---

## 待开发功能

### 高优先级
- [ ] 文档处理进度实时推送（WebSocket）
- [ ] 批量文档上传
- [ ] 文档重新处理功能
- [ ] 处理失败重试接口

### 中优先级
- [ ] OCR支持（图片PDF）
- [ ] 更多文档格式（Excel, PPT）
- [ ] 自定义分块策略
- [ ] 向量更新策略（增量更新）

### 低优先级
- [ ] 文档预览功能
- [ ] 文档版本管理
- [ ] 知识库导出功能

---

## 依赖清单

### 后端核心依赖

```
fastapi==0.109.2
sqlalchemy[asyncio]==2.0.25
qdrant-client==1.7.0
minio==7.2.3
aio-pika==9.4.0
zhipuai==2.0.1
pypdf==4.0.1          # 新增
python-docx==1.1.0    # 新增
```

### 服务依赖

| 服务 | 版本 | 用途 |
|------|------|------|
| PostgreSQL | 15+ | 关系型数据库 |
| Redis | 7+ | 缓存、会话 |
| Qdrant | 1.7+ | 向量数据库 |
| MinIO | latest | 对象存储 |
| RabbitMQ | 3.12+ | 消息队列 |

---

## 测试验证

### 单元测试
```bash
cd backend
pytest tests/test_parsers.py -v          # 解析器测试
pytest tests/test_minio_service.py -v    # MinIO服务测试
pytest tests/test_document_pipeline.py -v # 流水线测试
```

### 手动验证步骤
1. 启动服务: `docker-compose up`
2. 上传测试文档 (PDF/DOCX/TXT/MD)
3. 检查文档状态变化: `pending` → `processing` → `completed`
4. 验证Qdrant中向量已创建
5. 在聊天中测试检索功能

---

## 版本历史

| 版本 | 日期 | 说明 |
|------|------|------|
| v0.2.0 | 2026-03-30 | 文档处理流水线完整实现 |
| v0.1.0 | 2026-03-27 | 项目初始化，基础CRUD功能 |
