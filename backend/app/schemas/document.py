"""Document related Pydantic schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class DocumentBase(BaseModel):
    """Base document schema."""

    title: str = Field(..., min_length=1, max_length=500, description="Document title")


class DocumentCreate(DocumentBase):
    """Schema for creating a document."""

    knowledge_base_id: int = Field(..., description="ID of the knowledge base")


class DocumentUpdate(BaseModel):
    """Schema for updating a document."""

    title: str | None = Field(None, min_length=1, max_length=500)


class DocumentChunkResponse(BaseModel):
    """Schema for document chunk response."""

    id: int
    document_id: int
    content: str
    chunk_index: int
    start_char: int
    end_char: int
    token_count: int
    score: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentResponse(DocumentBase):
    """Schema for document response."""

    id: int
    knowledge_base_id: int
    filename: str
    original_filename: str
    file_path: str
    file_size: int
    file_type: str
    file_hash: str
    status: str
    error_message: str | None = None
    chunk_count: int = 0
    character_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DocumentWithChunks(DocumentResponse):
    """Schema for document with chunks."""

    chunks: list[DocumentChunkResponse] = []


class DocumentListResponse(BaseModel):
    """Schema for list of documents."""

    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class DocumentUploadResponse(BaseModel):
    """Schema for document upload response."""

    id: int
    title: str
    filename: str
    original_filename: str
    file_size: int
    file_type: str
    status: str
    message: str = "Document uploaded successfully"

    model_config = {"from_attributes": True}


class BatchUploadItem(BaseModel):
    """Schema for a single item in batch upload response."""

    success: bool
    filename: str
    document_id: int | None = None
    error: str | None = None


class BatchUploadResponse(BaseModel):
    """Schema for batch upload response."""

    total: int
    successful: int
    failed: int
    items: list[BatchUploadItem]
    message: str = "Batch upload completed"
