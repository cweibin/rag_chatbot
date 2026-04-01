"""Pydantic schemas module."""

from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    MessageCreate,
    MessageResponse,
    StreamChatRequest,
)
from app.schemas.common import (
    ErrorResponse,
    PaginatedResponse,
    PaginationParams,
    SuccessResponse,
)
from app.schemas.document import (
    DocumentCreate,
    DocumentResponse,
    DocumentUpdate,
    DocumentWithChunks,
)
from app.schemas.knowledge_base import (
    KnowledgeBaseCreate,
    KnowledgeBaseResponse,
    KnowledgeBaseUpdate,
    KnowledgeBaseWithStats,
)
from app.schemas.user import (
    Token,
    TokenPayload,
    UserCreate,
    UserLogin,
    UserResponse,
    UserUpdate,
)

__all__ = [
    # User schemas
    "UserCreate",
    "UserLogin",
    "UserResponse",
    "UserUpdate",
    "Token",
    "TokenPayload",
    # Knowledge Base schemas
    "KnowledgeBaseCreate",
    "KnowledgeBaseResponse",
    "KnowledgeBaseUpdate",
    "KnowledgeBaseWithStats",
    # Document schemas
    "DocumentCreate",
    "DocumentResponse",
    "DocumentUpdate",
    "DocumentWithChunks",
    # Chat schemas
    "ChatRequest",
    "ChatResponse",
    "MessageCreate",
    "MessageResponse",
    "StreamChatRequest",
    # Common schemas
    "PaginationParams",
    "PaginatedResponse",
    "SuccessResponse",
    "ErrorResponse",
]
