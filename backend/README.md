# RAG Chatbot Backend

A FastAPI-based backend for RAG (Retrieval-Augmented Generation) Chatbot application.

## Tech Stack

- **Framework**: FastAPI
- **Database**: PostgreSQL with SQLAlchemy 2.x (async)
- **Vector Database**: Qdrant
- **Cache**: Redis
- **Object Storage**: MinIO
- **Message Queue**: RabbitMQ
- **LLM**: Zhipu AI (GLM-4, Embedding-3)

## Project Structure

```
backend/
├── app/
│   ├── main.py                 # FastAPI app entry
│   ├── config.py               # Settings and config
│   ├── database.py             # Database connection
│   ├── dependencies.py         # Dependency injection
│   ├── models/                 # SQLAlchemy models
│   │   ├── user.py
│   │   ├── knowledge_base.py
│   │   ├── document.py         # Document, DocumentChunk
│   │   ├── session.py
│   │   └── message.py
│   ├── schemas/                # Pydantic schemas
│   ├── api/                    # API routes
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── knowledge_bases.py
│   │   ├── documents.py        # 文档上传、管理
│   │   ├── sessions.py
│   │   └── chat.py
│   ├── services/               # Business logic
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── knowledge_base.py
│   │   ├── document.py
│   │   ├── chat.py
│   │   ├── parsers/            # 文档解析器
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── pdf_parser.py
│   │   │   ├── docx_parser.py
│   │   │   ├── txt_parser.py
│   │   │   └── md_parser.py
│   │   ├── storage/            # 文件存储
│   │   │   ├── __init__.py
│   │   │   └── minio_service.py
│   │   ├── pipeline/           # 处理流水线
│   │   │   ├── __init__.py
│   │   │   └── document_pipeline.py
│   │   ├── rag/                # RAG核心
│   │   │   ├── retriever.py
│   │   │   ├── reranker.py
│   │   │   └── generator.py
│   │   └── llm/                # LLM服务
│   │       ├── base.py
│   │       └── zhipu.py
│   ├── workers/                # 后台任务处理
│   │   ├── __init__.py
│   │   ├── task_queue.py       # RabbitMQ任务队列
│   │   └── document_worker.py  # 文档处理Worker
│   ├── core/                   # Core utilities
│   └── utils/                  # Helpers
├── alembic/                    # Database migrations
├── tests/                      # Tests
├── requirements.txt
├── pyproject.toml
├── Dockerfile
└── .env.example
```

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Qdrant 1.7+
- MinIO
- RabbitMQ

### Installation

1. Clone the repository
2. Create virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and configure environment variables:
   ```bash
   cp .env.example .env
   ```

5. Run database migrations:
   ```bash
   alembic upgrade head
   ```

6. Start the server:
   ```bash
   uvicorn app.main:app --reload
   ```

### API Documentation

After starting the server, access:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI JSON: http://localhost:8000/openapi.json

### Running Tests

```bash
pytest
```

### Code Formatting

```bash
black app tests
isort app tests
```

### Type Checking

```bash
mypy app
```

## Document Processing Pipeline

### Supported Formats

| Format | Extension | Library |
|--------|-----------|---------|
| PDF | `.pdf` | pypdf |
| Word | `.docx`, `.doc` | python-docx |
| Text | `.txt` | built-in |
| Markdown | `.md` | built-in |

### Processing Flow

```
Upload → MinIO Storage → Parse → Chunk → Embed → Qdrant
    │                                            │
    └─── Document record created (pending) ──────┘
                         │
                    RabbitMQ Task
                         │
                    Worker Process
                         │
                  Status: completed/failed
```

### Task Queue

The system uses RabbitMQ for async document processing. If RabbitMQ is unavailable, it falls back to synchronous processing.

Start the worker:
```bash
python -m app.workers.document_worker
```

## License

MIT License
