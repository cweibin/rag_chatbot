"""Knowledge Base service."""

from typing import Sequence
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import NotFoundException, ForbiddenException
from app.models.knowledge_base import KnowledgeBase
from app.schemas.knowledge_base import KnowledgeBaseCreate, KnowledgeBaseUpdate


class KnowledgeBaseService:
    """Service for knowledge base operations."""

    @staticmethod
    def generate_collection_name() -> str:
        """Generate a unique collection name for Qdrant."""
        return f"{settings.qdrant_collection_prefix}_{uuid4().hex[:12]}"

    @staticmethod
    async def create_knowledge_base(
        db: AsyncSession,
        user_id: int,
        kb_data: KnowledgeBaseCreate,
    ) -> KnowledgeBase:
        """Create a new knowledge base."""
        kb = KnowledgeBase(
            name=kb_data.name,
            description=kb_data.description,
            user_id=user_id,
            collection_name=KnowledgeBaseService.generate_collection_name(),
            chunk_size=kb_data.chunk_size,
            chunk_overlap=kb_data.chunk_overlap,
            is_public=kb_data.is_public,
        )
        db.add(kb)
        await db.commit()
        await db.refresh(kb)
        return kb

    @staticmethod
    async def get_knowledge_base_by_id(
        db: AsyncSession,
        kb_id: int,
        user_id: int,
    ) -> KnowledgeBase:
        """Get knowledge base by ID with access check."""
        result = await db.execute(
            select(KnowledgeBase).where(KnowledgeBase.id == kb_id)
        )
        kb = result.scalar_one_or_none()

        if not kb:
            raise NotFoundException("Knowledge base", kb_id)

        if kb.user_id != user_id and not kb.is_public:
            raise ForbiddenException("Not authorized to access this knowledge base")

        return kb

    @staticmethod
    async def list_user_knowledge_bases(
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        include_public: bool = True,
    ) -> tuple[Sequence[KnowledgeBase], int]:
        """List knowledge bases for a user."""
        query = select(KnowledgeBase)

        if include_public:
            query = query.where(
                (KnowledgeBase.user_id == user_id) | (KnowledgeBase.is_public == True)
            )
        else:
            query = query.where(KnowledgeBase.user_id == user_id)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        # Paginate
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size).order_by(
            KnowledgeBase.created_at.desc()
        )

        result = await db.execute(query)
        kbs = result.scalars().all()

        return kbs, total

    @staticmethod
    async def update_knowledge_base(
        db: AsyncSession,
        kb: KnowledgeBase,
        kb_data: KnowledgeBaseUpdate,
    ) -> KnowledgeBase:
        """Update knowledge base."""
        data = kb_data.model_dump(exclude_unset=True)
        for field, value in data.items():
            setattr(kb, field, value)

        await db.commit()
        await db.refresh(kb)
        return kb

    @staticmethod
    async def delete_knowledge_base(db: AsyncSession, kb: KnowledgeBase) -> None:
        """Delete knowledge base."""
        # TODO: Delete vectors from Qdrant
        await db.delete(kb)
        await db.commit()
