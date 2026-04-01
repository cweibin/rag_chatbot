"""Feedback related Pydantic schemas."""

import json
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class FeedbackCreate(BaseModel):
    """Schema for creating feedback."""

    rating: Literal["positive", "negative"] = Field(..., description="Feedback rating")
    comment: str | None = Field(None, max_length=1000, description="Optional feedback comment")
    categories: list[str] | None = Field(
        None,
        description="Feedback categories (for negative feedback)",
        examples=[["inaccurate", "incomplete", "irrelevant"]],
    )


class FeedbackUpdate(BaseModel):
    """Schema for updating feedback."""

    rating: Literal["positive", "negative"] | None = Field(None, description="Feedback rating")
    comment: str | None = Field(None, max_length=1000, description="Feedback comment")
    categories: list[str] | None = Field(None, description="Feedback categories")


class FeedbackResponse(BaseModel):
    """Schema for feedback response."""

    id: int
    message_id: int
    user_id: int
    rating: str
    comment: str | None
    categories: list[str] | None
    created_at: datetime
    updated_at: datetime

    @field_validator("categories", mode="before")
    @classmethod
    def parse_categories(cls, v: Any) -> list[str] | None:
        """Parse categories from JSON string if needed."""
        if v is None:
            return None
        if isinstance(v, list):
            return v
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return None
        return None

    model_config = {"from_attributes": True}


class FeedbackStats(BaseModel):
    """Schema for feedback statistics."""

    total_feedbacks: int
    positive_count: int
    negative_count: int
    positive_rate: float
