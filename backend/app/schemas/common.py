"""Common Pydantic schemas for reusable patterns."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationParams(BaseModel):
    """Schema for pagination parameters."""

    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(20, ge=1, le=100, description="Items per page")

    @property
    def offset(self) -> int:
        """Calculate offset for database query."""
        return (self.page - 1) * self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic schema for paginated response."""

    items: list[T]
    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")

    @classmethod
    def create(
        cls,
        items: list[T],
        total: int,
        page: int,
        page_size: int,
    ) -> "PaginatedResponse[T]":
        """Create a paginated response."""
        total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )


class SuccessResponse(BaseModel):
    """Schema for success response."""

    success: bool = True
    message: str = "Operation completed successfully"
    data: dict[str, Any] | None = None


class ErrorResponse(BaseModel):
    """Schema for error response."""

    error: dict[str, Any] = Field(
        ...,
        description="Error details",
        examples=[{"message": "Error message", "details": "Additional details"}],
    )


class HealthCheckResponse(BaseModel):
    """Schema for health check response."""

    status: str = "healthy"
    app_name: str
    version: str
    environment: str
    checks: dict[str, bool] | None = None


class FileUploadInfo(BaseModel):
    """Schema for file upload information."""

    filename: str
    content_type: str
    size: int
    extension: str
    is_allowed: bool
