"""Knowledge Base API endpoints."""

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.dependencies import ActiveUser
from app.models.document import Document
from app.models.knowledge_base import KnowledgeBase
from app.schemas.common import PaginatedResponse, SuccessResponse
from app.schemas.knowledge_base import (
    KnowledgeBaseCreate,
    KnowledgeBaseResponse,
    KnowledgeBaseUpdate,
)

router = APIRouter()


def generate_collection_name() -> str:
    """Generate a unique collection name for Qdrant."""
    return f"{settings.qdrant_collection_prefix}_{uuid4().hex[:12]}"


@router.post("", response_model=KnowledgeBaseResponse, status_code=status.HTTP_201_CREATED)
async def create_knowledge_base(
    kb_data: KnowledgeBaseCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> KnowledgeBase:
    """Create a new knowledge base."""
    kb = KnowledgeBase(
        name=kb_data.name,
        description=kb_data.description,
        user_id=current_user.id,
        collection_name=generate_collection_name(),
        chunk_size=kb_data.chunk_size,
        chunk_overlap=kb_data.chunk_overlap,
        is_public=kb_data.is_public,
    )
    db.add(kb)
    await db.commit()
    await db.refresh(kb)

    return kb


@router.get("", response_model=PaginatedResponse[KnowledgeBaseResponse])
async def list_knowledge_bases(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
    page: int = 1,
    page_size: int = 20,
    include_public: bool = True,
) -> PaginatedResponse[KnowledgeBaseResponse]:
    """List knowledge bases for current user."""
    query = select(KnowledgeBase)

    # Filter by user or public
    if include_public:
        query = query.where(
            (KnowledgeBase.user_id == current_user.id) | (KnowledgeBase.is_public == True)
        )
    else:
        query = query.where(KnowledgeBase.user_id == current_user.id)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size).order_by(KnowledgeBase.created_at.desc())

    result = await db.execute(query)
    kbs = result.scalars().all()

    return PaginatedResponse.create(
        items=list(kbs),
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{kb_id}", response_model=KnowledgeBaseResponse)
async def get_knowledge_base(
    kb_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> KnowledgeBase:
    """Get knowledge base by ID."""
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()

    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found",
        )

    # Check access
    if kb.user_id != current_user.id and not kb.is_public:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this knowledge base",
        )

    return kb


@router.patch("/{kb_id}", response_model=KnowledgeBaseResponse)
async def update_knowledge_base(
    kb_id: int,
    kb_data: KnowledgeBaseUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> KnowledgeBase:
    """Update knowledge base."""
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()

    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found",
        )

    if kb.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this knowledge base",
        )

    update_data = kb_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(kb, field, value)

    await db.commit()
    await db.refresh(kb)

    return kb


@router.delete("/{kb_id}", response_model=SuccessResponse)
async def delete_knowledge_base(
    kb_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> dict[str, str]:
    """Delete knowledge base."""
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()

    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found",
        )

    if kb.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this knowledge base",
        )

    # TODO: Delete vectors from Qdrant

    await db.delete(kb)
    await db.commit()

    return {"success": True, "message": "Knowledge base deleted successfully"}
