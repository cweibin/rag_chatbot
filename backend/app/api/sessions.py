"""Session API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import PlainTextResponse
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.dependencies import ActiveUser
from app.models.message import Message
from app.models.session import Session
from app.schemas.chat import (
    SessionCreate,
    SessionListResponse,
    SessionResponse,
    SessionUpdate,
    SessionWithMessages,
)
from app.schemas.export import ExportFormat, ExportRequest, ExportResponse
from app.services.export_service import export_service

router = APIRouter()


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    session_data: SessionCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> Session:
    """Create a new chat session."""
    session = Session(
        title=session_data.title or "New Chat",
        user_id=current_user.id,
        knowledge_base_id=session_data.knowledge_base_id,
        model=session_data.model,
        temperature=session_data.temperature,
        max_tokens=session_data.max_tokens,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    return session


@router.get("", response_model=SessionListResponse)
async def list_sessions(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
    page: int = 1,
    page_size: int = 20,
    is_active: bool | None = None,
) -> SessionListResponse:
    """List chat sessions for current user."""
    query = select(Session).where(Session.user_id == current_user.id)

    if is_active is not None:
        query = query.where(Session.is_active == is_active)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size).order_by(Session.updated_at.desc())

    result = await db.execute(query)
    sessions = result.scalars().all()

    return SessionListResponse(
        items=list(sessions),
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if page_size > 0 else 0,
    )


@router.get("/search", response_model=SessionListResponse)
async def search_sessions(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
    q: str = Query(..., min_length=1, description="Search query"),
    page: int = 1,
    page_size: int = 20,
) -> SessionListResponse:
    """
    Search sessions by title or message content.

    Returns sessions where the title or any message content matches the query.
    """
    search_pattern = f"%{q}%"

    # Search in session titles
    title_query = (
        select(Session)
        .where(
            Session.user_id == current_user.id,
            Session.title.ilike(search_pattern),
        )
    )

    # Search in message content
    message_subquery = (
        select(Message.session_id)
        .where(Message.content.ilike(search_pattern))
        .distinct()
    )

    # Combine both searches
    query = (
        select(Session)
        .where(
            Session.user_id == current_user.id,
            or_(
                Session.title.ilike(search_pattern),
                Session.id.in_(message_subquery),
            ),
        )
        .distinct()
    )

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size).order_by(Session.updated_at.desc())

    result = await db.execute(query)
    sessions = result.scalars().all()

    return SessionListResponse(
        items=list(sessions),
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if page_size > 0 else 0,
    )


@router.get("/{session_id}", response_model=SessionWithMessages)
async def get_session(
    session_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> Session:
    """Get session by ID with messages."""
    result = await db.execute(
        select(Session)
        .where(Session.id == session_id)
        .options(selectinload(Session.messages))
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    if session.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this session",
        )

    return session


@router.patch("/{session_id}", response_model=SessionResponse)
async def update_session(
    session_id: int,
    session_data: SessionUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> Session:
    """Update session."""
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    if session.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this session",
        )

    update_data = session_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(session, field, value)

    await db.commit()
    await db.refresh(session)

    return session


@router.delete("/{session_id}")
async def delete_session(
    session_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> dict[str, str]:
    """Delete session."""
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    if session.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this session",
        )

    await db.delete(session)
    await db.commit()

    return {"success": True, "message": "Session deleted successfully"}


@router.get("/{session_id}/export")
async def export_session(
    session_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
    format: ExportFormat = Query(ExportFormat.MARKDOWN, description="Export format"),
    include_metadata: bool = Query(True, description="Include session metadata"),
    include_sources: bool = Query(True, description="Include RAG sources"),
) -> PlainTextResponse:
    """
    Export a session to downloadable format.

    Supported formats: markdown, json, text
    """
    # Get session with messages
    result = await db.execute(
        select(Session)
        .where(Session.id == session_id)
        .options(selectinload(Session.messages))
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    if session.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this session",
        )

    # Export
    content, filename, content_type = await export_service.export_session(
        session=session,
        format=format,
        include_metadata=include_metadata,
        include_sources=include_sources,
    )

    return PlainTextResponse(
        content=content,
        media_type=content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )
