"""Document service."""

import json
from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    NotFoundException,
)
from app.models.document import Document, DocumentChunk
from app.models.knowledge_base import KnowledgeBase
from app.utils.helpers import calculate_content_hash, chunk_text


class DocumentService:
    """Service for document operations."""

    @staticmethod
    async def create_document(
        db: AsyncSession,
        kb_id: int,
        title: str,
        filename: str,
        file_path: str,
        file_size: int,
        file_type: str,
        content_hash: str,
    ) -> Document:
        """Create a new document record."""
        document = Document(
            title=title,
            filename=filename,
            original_filename=filename,
            file_path=file_path,
            file_size=file_size,
            file_type=file_type,
            file_hash=content_hash,
            knowledge_base_id=kb_id,
            status="pending",
        )
        db.add(document)
        await db.commit()
        await db.refresh(document)
        return document

    @staticmethod
    async def get_document_by_id(db: AsyncSession, document_id: int) -> Document:
        """Get document by ID."""
        result = await db.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()
        if not document:
            raise NotFoundException("Document", document_id)
        return document

    @staticmethod
    async def list_documents(
        db: AsyncSession,
        kb_id: int | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[Sequence[Document], int]:
        """List documents with optional filtering."""
        query = select(Document)

        if kb_id:
            query = query.where(Document.knowledge_base_id == kb_id)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        # Paginate
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size).order_by(
            Document.created_at.desc()
        )

        result = await db.execute(query)
        documents = result.scalars().all()

        return documents, total

    @staticmethod
    async def check_duplicate(
        db: AsyncSession,
        kb_id: int,
        content_hash: str,
    ) -> bool:
        """Check if document with same content exists."""
        result = await db.execute(
            select(Document).where(
                Document.knowledge_base_id == kb_id,
                Document.file_hash == content_hash,
            )
        )
        return result.scalar_one_or_none() is not None

    @staticmethod
    async def update_status(
        db: AsyncSession,
        document: Document,
        status: str,
        error_message: str | None = None,
    ) -> Document:
        """Update document processing status."""
        document.status = status
        if error_message:
            document.error_message = error_message
        await db.commit()
        await db.refresh(document)
        return document

    @staticmethod
    async def delete_document(db: AsyncSession, document: Document) -> None:
        """Delete document."""
        # TODO: Delete from MinIO and Qdrant
        await db.delete(document)
        await db.commit()

    @staticmethod
    async def create_chunks(
        db: AsyncSession,
        document: Document,
        content: str,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
    ) -> list[DocumentChunk]:
        """Create document chunks from content."""
        chunks = chunk_text(content, chunk_size, chunk_overlap)
        document_chunks = []

        for i, chunk_content in enumerate(chunks):
            start_char = i * (chunk_size - chunk_overlap) if i > 0 else 0
            end_char = start_char + len(chunk_content)

            doc_chunk = DocumentChunk(
                document_id=document.id,
                content=chunk_content,
                chunk_index=i,
                start_char=start_char,
                end_char=end_char,
                token_count=len(chunk_content.split()),  # Approximate
            )
            document_chunks.append(doc_chunk)

        db.add_all(document_chunks)
        document.chunk_count = len(document_chunks)
        document.character_count = len(content)
        await db.commit()

        return document_chunks
