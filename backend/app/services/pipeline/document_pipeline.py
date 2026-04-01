"""Document processing pipeline for parsing, chunking, and vectorizing."""

import asyncio
import json
import logging
import uuid
from typing import Any

from qdrant_client.http import models
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.document import Document, DocumentChunk
from app.services.llm.zhipu import zhipu_llm_service
from app.services.parsers import get_parser
from app.services.rag.retriever import retriever_service
from app.services.storage.minio_service import minio_service
from app.utils.helpers import chunk_text

logger = logging.getLogger(__name__)


class DocumentPipeline:
    """Pipeline for processing documents: parse → chunk → embed → store."""

    def __init__(
        self,
        batch_size: int = 16,
        max_retries: int = 3,
    ) -> None:
        """
        Initialize document pipeline.

        Args:
            batch_size: Number of chunks to embed per batch
            max_retries: Maximum retry attempts for embedding
        """
        self.batch_size = batch_size
        self.max_retries = max_retries

    async def process_document(
        self,
        db: AsyncSession,
        document_id: int,
    ) -> bool:
        """
        Process a document through the complete pipeline.

        Args:
            db: Database session
            document_id: ID of the document to process

        Returns:
            True if processing was successful, False otherwise
        """
        # Fetch document
        result = await db.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()

        if not document:
            logger.error(f"Document not found: {document_id}")
            return False

        try:
            # Update status to processing
            document.status = "processing"
            document.error_message = None
            await db.commit()

            # Step 1: Download file from MinIO
            logger.info(f"Downloading document {document_id} from MinIO")
            file_content = await minio_service.download_file(document.file_path)

            # Step 2: Parse document
            logger.info(f"Parsing document {document_id}")
            parser = get_parser(document.file_type)
            parsed_doc = await parser.parse(file_content)

            # Step 3: Chunk text
            logger.info(f"Chunking document {document_id}")
            chunks = chunk_text(
                parsed_doc.content,
                chunk_size=settings.chunk_size,
                overlap=settings.chunk_overlap,
            )

            if not chunks:
                raise ValueError("Document produced no text chunks")

            # Step 4: Create chunk records
            chunk_records = await self._create_chunk_records(
                db, document, chunks, parsed_doc.content
            )

            # Step 5: Embed and store vectors
            logger.info(f"Embedding {len(chunk_records)} chunks for document {document_id}")
            await self._embed_and_store(db, document, chunk_records)

            # Update document stats
            document.status = "completed"
            document.chunk_count = len(chunk_records)
            document.character_count = len(parsed_doc.content)
            document.metadata = json.dumps(parsed_doc.metadata)
            await db.commit()

            logger.info(f"Successfully processed document {document_id}")
            return True

        except Exception as e:
            logger.error(f"Error processing document {document_id}: {e}")
            document.status = "failed"
            document.error_message = str(e)
            await db.commit()
            return False

    async def _create_chunk_records(
        self,
        db: AsyncSession,
        document: Document,
        chunks: list[str],
        full_content: str,
    ) -> list[DocumentChunk]:
        """
        Create DocumentChunk records for each text chunk.

        Args:
            db: Database session
            document: Document model instance
            chunks: List of text chunks
            full_content: Full document content for position calculation

        Returns:
            List of created DocumentChunk records
        """
        chunk_records: list[DocumentChunk] = []
        current_pos = 0

        for index, chunk in enumerate(chunks):
            # Find chunk position in content
            start_char = full_content.find(chunk, current_pos)
            if start_char == -1:
                start_char = current_pos
            end_char = start_char + len(chunk)
            current_pos = end_char

            chunk_record = DocumentChunk(
                document_id=document.id,
                content=chunk,
                chunk_index=index,
                start_char=start_char,
                end_char=end_char,
                token_count=0,  # Will be updated after embedding if needed
            )
            db.add(chunk_record)
            chunk_records.append(chunk_record)

        await db.flush()  # Get IDs without committing
        return chunk_records

    async def _embed_and_store(
        self,
        db: AsyncSession,
        document: Document,
        chunks: list[DocumentChunk],
    ) -> None:
        """
        Embed chunks and store in Qdrant.

        Args:
            db: Database session
            document: Document model instance
            chunks: List of DocumentChunk records
        """
        # Get collection name from knowledge base
        result = await db.execute(
            select(Document).where(Document.id == document.id)
        )
        # We already have document, but need to get knowledge base collection name
        # This is done through the relationship

        # Build collection name
        collection_name = f"{settings.qdrant_collection_prefix}_{document.knowledge_base_id}"

        # Process in batches
        for i in range(0, len(chunks), self.batch_size):
            batch = chunks[i : i + self.batch_size]
            await self._process_batch(db, collection_name, document.id, batch)

    async def _process_batch(
        self,
        db: AsyncSession,
        collection_name: str,
        document_id: int,
        chunks: list[DocumentChunk],
    ) -> None:
        """
        Process a batch of chunks: embed and store.

        Args:
            db: Database session
            collection_name: Qdrant collection name
            document_id: Document ID
            chunks: Batch of DocumentChunk records
        """
        texts = [chunk.content for chunk in chunks]

        # Embed with retry
        embeddings = await self._embed_with_retry(texts)

        # Create Qdrant points
        points = []
        for chunk, embedding in zip(chunks, embeddings):
            point_id = str(uuid.uuid4())
            chunk.vector_id = point_id

            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={
                        "document_id": document_id,
                        "chunk_id": chunk.id,
                        "content": chunk.content,
                        "chunk_index": chunk.chunk_index,
                    },
                )
            )

        # Ensure collection exists
        await retriever_service.create_collection(collection_name)

        # Store in Qdrant
        success = await retriever_service.upsert_vectors(collection_name, points)
        if not success:
            raise RuntimeError(f"Failed to store vectors in Qdrant for document {document_id}")

        await db.flush()

    async def _embed_with_retry(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """
        Generate embeddings with exponential backoff retry.

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors

        Raises:
            RuntimeError: If all retries fail
        """
        last_error: Exception | None = None

        for attempt in range(self.max_retries):
            try:
                return await zhipu_llm_service.embed(texts)
            except Exception as e:
                last_error = e
                wait_time = (2**attempt) * 1  # Exponential backoff: 1s, 2s, 4s
                logger.warning(
                    f"Embedding attempt {attempt + 1} failed: {e}. "
                    f"Retrying in {wait_time}s..."
                )
                await asyncio.sleep(wait_time)

        raise RuntimeError(
            f"Failed to generate embeddings after {self.max_retries} attempts: {last_error}"
        )

    async def delete_document_vectors(
        self,
        db: AsyncSession,
        document_id: int,
    ) -> bool:
        """
        Delete all vectors for a document from Qdrant.

        Args:
            db: Database session
            document_id: ID of the document

        Returns:
            True if deletion was successful
        """
        try:
            # Get document to find knowledge base
            result = await db.execute(
                select(Document).where(Document.id == document_id)
            )
            document = result.scalar_one_or_none()

            if not document:
                logger.warning(f"Document not found for deletion: {document_id}")
                return False

            # Delete from Qdrant
            collection_name = f"{settings.qdrant_collection_prefix}_{document.knowledge_base_id}"
            await retriever_service.delete_vectors(collection_name, document_id)

            logger.info(f"Deleted vectors for document {document_id}")
            return True

        except Exception as e:
            logger.error(f"Error deleting vectors for document {document_id}: {e}")
            return False


# Singleton instance
document_pipeline = DocumentPipeline(
    batch_size=16,
    max_retries=3,
)
