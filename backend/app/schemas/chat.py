"""Chat related Pydantic schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class MessageBase(BaseModel):
    """Base message schema."""

    content: str = Field(..., min_length=1, description="Message content")


class MessageCreate(MessageBase):
    """Schema for creating a message."""

    role: str = Field("user", description="Message role: user, assistant, or system")


class MessageResponse(MessageBase):
    """Schema for message response."""

    id: int
    session_id: int
    role: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    sources: str | None = None
    model: str | None = None
    is_streaming: bool = False
    is_error: bool = False
    error_message: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatRequest(BaseModel):
    """Schema for chat request."""

    session_id: int | None = Field(None, description="Session ID for continuing conversation")
    message: str = Field(..., min_length=1, description="User message")
    knowledge_base_id: int | None = Field(None, description="Knowledge base ID for RAG (deprecated, use knowledge_base_ids)")
    knowledge_base_ids: list[int] | None = Field(None, description="List of knowledge base IDs for multi-KB retrieval")
    model: str | None = Field(None, description="Model to use for generation")
    temperature: float | None = Field(None, ge=0, le=2, description="Temperature for generation")
    max_tokens: int | None = Field(None, ge=1, le=8192, description="Max tokens for response")
    stream: bool = Field(False, description="Whether to stream the response")
    use_rag: bool = Field(True, description="Whether to use RAG for context")
    use_rewrite: bool = Field(False, description="Whether to use query rewriting for better recall")
    detect_intent: bool = Field(False, description="Whether to detect topic switching")
    top_k: int | None = Field(None, ge=1, le=20, description="Number of documents to retrieve per knowledge base")
    score_threshold: float | None = Field(None, ge=0, le=1, description="Minimum similarity score threshold")


class IntentInfo(BaseModel):
    """Schema for intent detection info."""

    is_topic_switch: bool = False
    confidence: float = 0.0
    reason: str = ""


class ChatResponse(BaseModel):
    """Schema for chat response."""

    session_id: int
    message: MessageResponse
    sources: list[dict[str, Any]] = Field(default_factory=list)
    intent: IntentInfo | None = None
    finish_reason: str | None = None

    model_config = {"from_attributes": True}


class StreamChatRequest(BaseModel):
    """Schema for streaming chat request."""

    session_id: int | None = None
    message: str = Field(..., min_length=1)
    knowledge_base_id: int | None = None
    model: str | None = None
    temperature: float | None = Field(None, ge=0, le=2)
    max_tokens: int | None = Field(None, ge=1, le=8192)
    use_rag: bool = True


class SessionCreate(BaseModel):
    """Schema for creating a new session."""

    title: str | None = Field(None, max_length=500, description="Session title")
    knowledge_base_id: int | None = Field(None, description="Knowledge base ID")
    model: str = Field("glm-4", description="Model to use")
    temperature: float = Field(0.7, ge=0, le=2, description="Temperature")
    max_tokens: int | None = Field(None, ge=1, le=8192, description="Max tokens")


class SessionUpdate(BaseModel):
    """Schema for updating a session."""

    title: str | None = Field(None, max_length=500)
    is_active: bool | None = None
    model: str | None = None
    temperature: float | None = Field(None, ge=0, le=2)
    max_tokens: int | None = Field(None, ge=1, le=8192)


class SessionResponse(BaseModel):
    """Schema for session response."""

    id: int
    title: str
    user_id: int
    knowledge_base_id: int | None
    model: str
    temperature: float
    max_tokens: int | None
    message_count: int = 0
    total_tokens: int = 0
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SessionWithMessages(SessionResponse):
    """Schema for session with messages."""

    messages: list[MessageResponse] = []


class SessionListResponse(BaseModel):
    """Schema for list of sessions."""

    items: list[SessionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
