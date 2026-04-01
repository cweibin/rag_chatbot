"""Document API endpoints."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.dependencies import ActiveUser
from app.models.document import Document
from app.models.knowledge_base import KnowledgeBase
from app.schemas.common import PaginatedResponse, SuccessResponse
from app.schemas.document import (
    BatchUploadItem,
    BatchUploadResponse,
    DocumentResponse,
    DocumentUpdate,
    DocumentUploadResponse,
)
from app.services.storage.minio_service import minio_service
from app.services.pipeline.document_pipeline import document_pipeline
from app.workers.task_queue import task_queue
from app.utils.helpers import calculate_content_hash, get_file_extension, sanitize_filename

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
    knowledge_base_id: int,
    file: UploadFile = File(...),
    title: str | None = None,
) -> Document:
    """Upload a document to a knowledge base."""
    # Check knowledge base exists and user has access
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == knowledge_base_id))
    kb = result.scalar_one_or_none()

    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found",
        )

    if kb.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to upload to this knowledge base",
        )

    # Validate file
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No filename provided",
        )

    file_ext = get_file_extension(file.filename)
    if file_ext not in settings.allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File extension '{file_ext}' is not allowed. Allowed: {settings.allowed_extensions}",
        )

    # Read file content
    content = await file.read()
    file_size = len(content)

    if file_size > settings.max_upload_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size ({file_size}) exceeds maximum allowed ({settings.max_upload_size})",
        )

    # Generate file info
    file_hash = calculate_content_hash(content)
    safe_filename = sanitize_filename(file.filename)

    # Check for duplicate
    result = await db.execute(
        select(Document).where(
            Document.knowledge_base_id == knowledge_base_id,
            Document.file_hash == file_hash,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document with the same content already exists in this knowledge base",
        )

    # Upload to MinIO
    file_path = minio_service.get_object_path(kb.collection_name, safe_filename)
    try:
        await minio_service.upload_file(
            object_name=file_path,
            file_data=content,
            content_type=file.content_type or "application/octet-stream",
        )
    except Exception as e:
        logger.error(f"Failed to upload file to MinIO: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Failed to store file. Please try again later.",
        )

    # Create document record
    document = Document(
        title=title or file.filename,
        filename=safe_filename,
        original_filename=file.filename,
        file_path=file_path,
        file_size=file_size,
        file_type=file_ext,
        file_hash=file_hash,
        knowledge_base_id=knowledge_base_id,
        status="pending",
    )

    db.add(document)
    await db.commit()
    await db.refresh(document)

    # Queue document for processing
    enqueued = await task_queue.enqueue(
        task_type="process_document",
        payload={"document_id": document.id},
    )

    # Fallback to synchronous processing if queue is unavailable
    if not enqueued:
        logger.warning(f"Task queue unavailable, processing document {document.id} synchronously")
        await task_queue.enqueue_sync_fallback(
            task_type="process_document",
            payload={"document_id": document.id},
        )

    return document


@router.post("/upload/batch", response_model=BatchUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_documents_batch(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
    knowledge_base_id: int,
    files: list[UploadFile] = File(...),
) -> BatchUploadResponse:
    """
    Upload multiple documents to a knowledge base.

    Supports batch uploading of up to 20 files at once.
    Each file is processed independently, so failures won't affect other files.
    """
    # Check knowledge base exists and user has access
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == knowledge_base_id))
    kb = result.scalar_one_or_none()

    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge base not found",
        )

    if kb.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to upload to this knowledge base",
        )

    # Limit batch size
    if len(files) > 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 20 files can be uploaded at once",
        )

    results: list[BatchUploadItem] = []
    successful = 0
    failed = 0

    for file in files:
        try:
            # Validate file
            if not file.filename:
                results.append(BatchUploadItem(
                    success=False,
                    filename="unknown",
                    error="No filename provided",
                ))
                failed += 1
                continue

            file_ext = get_file_extension(file.filename)
            if file_ext not in settings.allowed_extensions:
                results.append(BatchUploadItem(
                    success=False,
                    filename=file.filename,
                    error=f"File extension '{file_ext}' is not allowed",
                ))
                failed += 1
                continue

            # Read file content
            content = await file.read()
            file_size = len(content)

            if file_size > settings.max_upload_size:
                results.append(BatchUploadItem(
                    success=False,
                    filename=file.filename,
                    error=f"File size ({file_size}) exceeds maximum allowed ({settings.max_upload_size})",
                ))
                failed += 1
                continue

            # Generate file info
            file_hash = calculate_content_hash(content)
            safe_filename = sanitize_filename(file.filename)

            # Check for duplicate
            dup_result = await db.execute(
                select(Document).where(
                    Document.knowledge_base_id == knowledge_base_id,
                    Document.file_hash == file_hash,
                )
            )
            if dup_result.scalar_one_or_none():
                results.append(BatchUploadItem(
                    success=False,
                    filename=file.filename,
                    error="Document with the same content already exists",
                ))
                failed += 1
                continue

            # Upload to MinIO
            file_path = minio_service.get_object_path(kb.collection_name, safe_filename)
            await minio_service.upload_file(
                object_name=file_path,
                file_data=content,
                content_type=file.content_type or "application/octet-stream",
            )

            # Create document record
            document = Document(
                title=file.filename,
                filename=safe_filename,
                original_filename=file.filename,
                file_path=file_path,
                file_size=file_size,
                file_type=file_ext,
                file_hash=file_hash,
                knowledge_base_id=knowledge_base_id,
                status="pending",
            )

            db.add(document)
            await db.flush()  # Get ID without committing

            # Queue document for processing
            await task_queue.enqueue(
                task_type="process_document",
                payload={"document_id": document.id},
            )

            results.append(BatchUploadItem(
                success=True,
                filename=file.filename,
                document_id=document.id,
            ))
            successful += 1

        except Exception as e:
            logger.error(f"Error uploading file {file.filename}: {e}")
            results.append(BatchUploadItem(
                success=False,
                filename=file.filename or "unknown",
                error=str(e),
            ))
            failed += 1

    # Commit all successful uploads
    await db.commit()

    return BatchUploadResponse(
        total=len(files),
        successful=successful,
        failed=failed,
        items=results,
    )


@router.get("", response_model=PaginatedResponse[DocumentResponse])
async def list_documents(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
    knowledge_base_id: int | None = None,
    page: int = 1,
    page_size: int = 20,
) -> PaginatedResponse[DocumentResponse]:
    """List documents."""
    query = select(Document)

    if knowledge_base_id:
        query = query.where(Document.knowledge_base_id == knowledge_base_id)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size).order_by(Document.created_at.desc())

    result = await db.execute(query)
    documents = result.scalars().all()

    return PaginatedResponse.create(
        items=list(documents),
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> Document:
    """Get document by ID."""
    result = await db.execute(
        select(Document)
        .where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Check ownership via knowledge base
    kb_result = await db.execute(
        select(KnowledgeBase).where(KnowledgeBase.id == document.knowledge_base_id)
    )
    kb = kb_result.scalar_one_or_none()

    if not kb or (kb.user_id != current_user.id and not kb.is_public):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this document",
        )

    return document


@router.patch("/{document_id}", response_model=DocumentResponse)
async def update_document(
    document_id: int,
    document_data: DocumentUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> Document:
    """Update document."""
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Check ownership via knowledge base
    kb_result = await db.execute(
        select(KnowledgeBase).where(KnowledgeBase.id == document.knowledge_base_id)
    )
    kb = kb_result.scalar_one_or_none()

    if not kb or kb.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this document",
        )

    update_data = document_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(document, field, value)

    await db.commit()
    await db.refresh(document)

    return document


@router.delete("/{document_id}", response_model=SuccessResponse)
async def delete_document(
    document_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> dict[str, str]:
    """Delete document."""
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Check ownership via knowledge base
    kb_result = await db.execute(
        select(KnowledgeBase).where(KnowledgeBase.id == document.knowledge_base_id)
    )
    kb = kb_result.scalar_one_or_none()

    if not kb or kb.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this document",
        )

    # Delete from MinIO
    try:
        await minio_service.delete_file(document.file_path)
    except Exception as e:
        logger.warning(f"Failed to delete file from MinIO: {e}")

    # Delete vectors from Qdrant
    try:
        await document_pipeline.delete_document_vectors(db, document.id)
    except Exception as e:
        logger.warning(f"Failed to delete vectors from Qdrant: {e}")

    await db.delete(document)
    await db.commit()

    return {"success": True, "message": "Document deleted successfully"}
