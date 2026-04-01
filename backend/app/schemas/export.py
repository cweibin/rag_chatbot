"""Export related Pydantic schemas."""

from enum import Enum

from pydantic import BaseModel, Field


class ExportFormat(str, Enum):
    """Supported export formats."""

    MARKDOWN = "markdown"
    JSON = "json"
    TEXT = "text"


class ExportRequest(BaseModel):
    """Schema for export request."""

    format: ExportFormat = Field(ExportFormat.MARKDOWN, description="Export format")
    include_metadata: bool = Field(True, description="Include session metadata")
    include_sources: bool = Field(True, description="Include RAG sources in messages")


class ExportResponse(BaseModel):
    """Schema for export response."""

    content: str = Field(..., description="Exported content")
    filename: str = Field(..., description="Suggested filename")
    content_type: str = Field(..., description="MIME type of the content")
