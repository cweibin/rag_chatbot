"""Chat service."""

import json
from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.core.exceptions import NotFoundException, ForbiddenException
from app.models.message import Message
from app.models.session import Session
from app.schemas.chat import SessionCreate, SessionUpdate


class ChatService:
    """Service for chat operations."""

    @staticmethod
    async def create_session(
        db: AsyncSession,
        user_id: int,
        session_data: SessionCreate,
    ) -> Session:
        """Create a new chat session."""
        session = Session(
            title=session_data.title or "New Chat",
            user_id=user_id,
            knowledge_base_id=session_data.knowledge_base_id,
            model=session_data.model,
            temperature=session_data.temperature,
            max_tokens=session_data.max_tokens,
        )
        db.add(session)
        await db.commit()
        await db.refresh(session)
        return session

    @staticmethod
    async def get_session_by_id(
        db: AsyncSession,
        session_id: int,
        user_id: int,
        include_messages: bool = False,
    ) -> Session:
        """Get session by ID with access check."""
        query = select(Session).where(Session.id == session_id)

        if include_messages:
            query = query.options(selectinload(Session.messages))

        result = await db.execute(query)
        session = result.scalar_one_or_none()

        if not session:
            raise NotFoundException("Session", session_id)

        if session.user_id != user_id:
            raise ForbiddenException("Not authorized to access this session")

        return session

    @staticmethod
    async def list_sessions(
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        is_active: bool | None = None,
    ) -> tuple[Sequence[Session], int]:
        """List sessions for a user."""
        query = select(Session).where(Session.user_id == user_id)

        if is_active is not None:
            query = query.where(Session.is_active == is_active)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        # Paginate
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size).order_by(
            Session.updated_at.desc()
        )

        result = await db.execute(query)
        sessions = result.scalars().all()

        return sessions, total

    @staticmethod
    async def update_session(
        db: AsyncSession,
        session: Session,
        session_data: SessionUpdate,
    ) -> Session:
        """Update session."""
        data = session_data.model_dump(exclude_unset=True)
        for field, value in data.items():
            setattr(session, field, value)

        await db.commit()
        await db.refresh(session)
        return session

    @staticmethod
    async def delete_session(db: AsyncSession, session: Session) -> None:
        """Delete session."""
        await db.delete(session)
        await db.commit()

    @staticmethod
    async def add_message(
        db: AsyncSession,
        session_id: int,
        role: str,
        content: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        sources: list | None = None,
        model: str | None = None,
    ) -> Message:
        """Add a message to a session."""
        message = Message(
            session_id=session_id,
            role=role,
            content=content,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            sources=json.dumps(sources) if sources else None,
            model=model,
        )
        db.add(message)

        # Update session stats
        result = await db.execute(select(Session).where(Session.id == session_id))
        session = result.scalar_one()
        session.message_count += 1
        session.total_tokens += message.total_tokens

        await db.commit()
        await db.refresh(message)
        return message

    @staticmethod
    async def get_session_messages(
        db: AsyncSession,
        session_id: int,
        limit: int | None = None,
    ) -> Sequence[Message]:
        """Get messages for a session."""
        query = (
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(Message.created_at)
        )

        if limit:
            query = query.limit(limit)

        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    def build_chat_context(messages: Sequence[Message]) -> list[dict]:
        """Build chat context from messages for LLM."""
        return [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]
