"""Document processing worker."""

import asyncio
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_maker
from app.services.pipeline.document_pipeline import document_pipeline
from app.workers.task_queue import task_queue

logger = logging.getLogger(__name__)


class DocumentWorker:
    """Worker for processing document tasks."""

    def __init__(self) -> None:
        """Initialize document worker."""
        self.is_running = False

    async def start(self) -> None:
        """Start the document worker."""
        if self.is_running:
            logger.warning("Document worker is already running")
            return

        # Register task handlers
        task_queue.register_handler("process_document", self.process_document)
        task_queue.register_handler("delete_document_vectors", self.delete_document_vectors)

        # Connect to RabbitMQ
        await task_queue.connect()

        # Start consuming
        self.is_running = True
        await task_queue.start_consumer("document_tasks")
        logger.info("Document worker started")

    async def stop(self) -> None:
        """Stop the document worker."""
        self.is_running = False
        await task_queue.disconnect()
        logger.info("Document worker stopped")

    async def process_document(self, document_id: int) -> None:
        """
        Process a document through the pipeline.

        Args:
            document_id: ID of the document to process
        """
        logger.info(f"Processing document: {document_id}")

        async with async_session_maker() as db:
            try:
                success = await document_pipeline.process_document(db, document_id)
                if success:
                    logger.info(f"Successfully processed document: {document_id}")
                else:
                    logger.error(f"Failed to process document: {document_id}")
            except Exception as e:
                logger.error(f"Error processing document {document_id}: {e}")
                raise

    async def delete_document_vectors(self, document_id: int) -> None:
        """
        Delete vectors for a document.

        Args:
            document_id: ID of the document
        """
        logger.info(f"Deleting vectors for document: {document_id}")

        async with async_session_maker() as db:
            try:
                success = await document_pipeline.delete_document_vectors(db, document_id)
                if success:
                    logger.info(f"Successfully deleted vectors for document: {document_id}")
                else:
                    logger.warning(f"Failed to delete vectors for document: {document_id}")
            except Exception as e:
                logger.error(f"Error deleting vectors for document {document_id}: {e}")
                raise

    async def run_forever(self) -> None:
        """Run the worker until cancelled."""
        await self.start()
        try:
            while self.is_running:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            await self.stop()


# Singleton instance
document_worker = DocumentWorker()
