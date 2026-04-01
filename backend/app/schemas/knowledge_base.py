"""Knowledge Base related Pydantic schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class KnowledgeBaseBase(BaseModel):
    """Base knowledge base schema."""

    name: str = Field(..., min_length=1, max_length=255, description="Knowledge base name")
    description: str | None = Field(None, description="Knowledge base description")


class KnowledgeBaseCreate(KnowledgeBaseBase):
    """Schema for creating a knowledge base."""

    chunk_size: int = Field(500, ge=100, le=2000, description="Chunk size for document splitting")
    chunk_overlap: int = Field(50, ge=0, le=500, description="Chunk overlap for document splitting")
    is_public: bool = Field(False, description="Whether the knowledge base is public")


class KnowledgeBaseUpdate(BaseModel):
    """Schema for updating a knowledge base."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    is_active: bool | None = None
    is_public: bool | None = None
    chunk_size: int | None = Field(None, ge=100, le=2000)
    chunk_overlap: int | None = Field(None, ge=0, le=500)


class KnowledgeBaseResponse(KnowledgeBaseBase):
    """Schema for knowledge base response."""

    id: int
    user_id: int
    collection_name: str
    document_count: int = 0
    chunk_count: int = 0
    chunk_size: int
    chunk_overlap: int
    is_active: bool = True
    is_public: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class KnowledgeBaseWithStats(KnowledgeBaseResponse):
    """Schema for knowledge base with additional statistics."""

    total_characters: int = 0
    total_tokens: int = 0


class KnowledgeBaseListResponse(BaseModel):
    """Schema for list of knowledge bases."""

    items: list[KnowledgeBaseResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
