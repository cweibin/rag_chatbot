"""Feedback model for message ratings."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.message import Message
    from app.models.user import User


class MessageFeedback(Base):
    """Model for storing user feedback on messages."""

    __tablename__ = "message_feedbacks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    message_id: Mapped[int] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Rating: positive, negative, or none (for removing feedback)
    rating: Mapped[str] = mapped_column(String(20), nullable=False)  # "positive", "negative"

    # Optional feedback details
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Feedback categories for negative feedback
    categories: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array of category strings

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    message: Mapped["Message"] = relationship("Message", back_populates="feedbacks")
    user: Mapped["User"] = relationship("User", back_populates="feedbacks")

    def __repr__(self) -> str:
        return f"<MessageFeedback(id={self.id}, message_id={self.message_id}, rating='{self.rating}')>"
