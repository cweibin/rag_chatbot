"""Feedback API endpoints."""

import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import ActiveUser
from app.models.feedback import MessageFeedback
from app.models.message import Message
from app.models.session import Session
from app.schemas.common import SuccessResponse
from app.schemas.feedback import FeedbackCreate, FeedbackResponse, FeedbackStats, FeedbackUpdate

router = APIRouter()


@router.post("/messages/{message_id}/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
async def create_feedback(
    message_id: int,
    feedback_data: FeedbackCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> MessageFeedback:
    """
    Submit feedback for a message.

    Users can only submit feedback for messages in their own sessions.
    Only assistant messages can receive feedback.
    """
    # Get message and verify access
    result = await db.execute(
        select(Message)
        .where(Message.id == message_id)
    )
    message = result.scalar_one_or_none()

    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found",
        )

    # Verify user owns the session
    session_result = await db.execute(
        select(Session).where(Session.id == message.session_id)
    )
    session = session_result.scalar_one_or_none()

    if not session or session.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to provide feedback on this message",
        )

    # Only allow feedback on assistant messages
    if message.role != "assistant":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Feedback can only be provided for assistant messages",
        )

    # Check if feedback already exists
    existing_result = await db.execute(
        select(MessageFeedback).where(
            MessageFeedback.message_id == message_id,
            MessageFeedback.user_id == current_user.id,
        )
    )
    existing_feedback = existing_result.scalar_one_or_none()

    if existing_feedback:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Feedback already exists for this message. Use PUT to update.",
        )

    # Create feedback
    feedback = MessageFeedback(
        message_id=message_id,
        user_id=current_user.id,
        rating=feedback_data.rating,
        comment=feedback_data.comment,
        categories=json.dumps(feedback_data.categories) if feedback_data.categories else None,
    )

    db.add(feedback)
    await db.commit()
    await db.refresh(feedback)

    return feedback


@router.put("/messages/{message_id}/feedback", response_model=FeedbackResponse)
async def update_feedback(
    message_id: int,
    feedback_data: FeedbackUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> MessageFeedback:
    """Update existing feedback for a message."""
    # Get existing feedback
    result = await db.execute(
        select(MessageFeedback).where(
            MessageFeedback.message_id == message_id,
            MessageFeedback.user_id == current_user.id,
        )
    )
    feedback = result.scalar_one_or_none()

    if not feedback:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feedback not found",
        )

    # Update fields
    update_data = feedback_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field == "categories" and value is not None:
            value = json.dumps(value)
        setattr(feedback, field, value)

    await db.commit()
    await db.refresh(feedback)

    return feedback


@router.delete("/messages/{message_id}/feedback", response_model=SuccessResponse)
async def delete_feedback(
    message_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> dict[str, str]:
    """Delete feedback for a message."""
    result = await db.execute(
        select(MessageFeedback).where(
            MessageFeedback.message_id == message_id,
            MessageFeedback.user_id == current_user.id,
        )
    )
    feedback = result.scalar_one_or_none()

    if not feedback:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feedback not found",
        )

    await db.delete(feedback)
    await db.commit()

    return {"success": True, "message": "Feedback deleted successfully"}


@router.get("/messages/{message_id}/feedback", response_model=FeedbackResponse | None)
async def get_feedback(
    message_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> MessageFeedback | None:
    """Get feedback for a message."""
    result = await db.execute(
        select(MessageFeedback).where(
            MessageFeedback.message_id == message_id,
            MessageFeedback.user_id == current_user.id,
        )
    )
    feedback = result.scalar_one_or_none()

    return feedback


@router.get("/sessions/{session_id}/feedback-stats", response_model=FeedbackStats)
async def get_session_feedback_stats(
    session_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> dict:
    """Get feedback statistics for a session."""
    # Verify session ownership
    session_result = await db.execute(
        select(Session).where(Session.id == session_id)
    )
    session = session_result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    if session.user_id != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this session's feedback",
        )

    # Get message IDs for this session
    message_result = await db.execute(
        select(Message.id).where(
            Message.session_id == session_id,
            Message.role == "assistant",
        )
    )
    message_ids = [row[0] for row in message_result.all()]

    if not message_ids:
        return {
            "total_feedbacks": 0,
            "positive_count": 0,
            "negative_count": 0,
            "positive_rate": 0.0,
        }

    # Count feedbacks
    total_result = await db.execute(
        select(func.count()).select_from(MessageFeedback).where(
            MessageFeedback.message_id.in_(message_ids)
        )
    )
    total = total_result.scalar() or 0

    positive_result = await db.execute(
        select(func.count()).select_from(MessageFeedback).where(
            MessageFeedback.message_id.in_(message_ids),
            MessageFeedback.rating == "positive",
        )
    )
    positive = positive_result.scalar() or 0

    negative_result = await db.execute(
        select(func.count()).select_from(MessageFeedback).where(
            MessageFeedback.message_id.in_(message_ids),
            MessageFeedback.rating == "negative",
        )
    )
    negative = negative_result.scalar() or 0

    positive_rate = positive / total if total > 0 else 0.0

    return {
        "total_feedbacks": total,
        "positive_count": positive,
        "negative_count": negative,
        "positive_rate": round(positive_rate, 2),
    }
