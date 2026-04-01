"""MinIO storage service for document files."""

import io
import logging
from typing import BinaryIO

from minio import Minio
from minio.error import S3Error

from app.config import settings

logger = logging.getLogger(__name__)


class MinIOService:
    """Service for managing file storage in MinIO."""

    def __init__(self, lazy: bool = False) -> None:
        """Initialize MinIO client.

        Args:
            lazy: If True, defer connection until first use
        """
        self._client = None
        self._bucket_name = settings.minio_bucket
        self._initialized = False

        if not lazy:
            self._initialize()

    def _initialize(self) -> None:
        """Initialize the MinIO client."""
        if self._initialized:
            return

        self._client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )
        self._ensure_bucket_exists()
        self._initialized = True

    @property
    def client(self) -> Minio:
        """Get the MinIO client, initializing if necessary."""
        if not self._initialized:
            self._initialize()
        return self._client

    @property
    def bucket_name(self) -> str:
        """Get the bucket name."""
        return self._bucket_name

    def _ensure_bucket_exists(self) -> None:
        """Create bucket if it doesn't exist."""
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info(f"Created MinIO bucket: {self.bucket_name}")
        except S3Error as e:
            logger.error(f"Error checking/creating bucket: {e}")
            # Don't raise here - bucket might be created by another instance

    async def upload_file(
        self,
        object_name: str,
        file_data: bytes | BinaryIO,
        content_type: str = "application/octet-stream",
        metadata: dict[str, str] | None = None,
    ) -> str:
        """
        Upload a file to MinIO.

        Args:
            object_name: Name/path for the object in MinIO
            file_data: File content as bytes or file-like object
            content_type: MIME type of the file
            metadata: Optional metadata to attach

        Returns:
            The object name (path) in MinIO

        Raises:
            S3Error: If upload fails
        """
        try:
            # Convert bytes to file-like object if needed
            if isinstance(file_data, bytes):
                file_data = io.BytesIO(file_data)
                data_length = len(file_data.getvalue())
            else:
                # For file-like objects, we need to get the size
                file_data.seek(0, 2)  # Seek to end
                data_length = file_data.tell()
                file_data.seek(0)  # Seek back to start

            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                data=file_data,
                length=data_length,
                content_type=content_type,
                metadata=metadata or {},
            )

            logger.info(f"Uploaded file to MinIO: {object_name}")
            return object_name

        except S3Error as e:
            logger.error(f"Error uploading file to MinIO: {e}")
            raise

    async def download_file(self, object_name: str) -> bytes:
        """
        Download a file from MinIO.

        Args:
            object_name: Name/path of the object in MinIO

        Returns:
            File content as bytes

        Raises:
            S3Error: If download fails or file doesn't exist
        """
        try:
            response = self.client.get_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
            )
            data = response.read()
            response.close()
            response.release_conn()
            return data

        except S3Error as e:
            logger.error(f"Error downloading file from MinIO: {e}")
            raise

    async def delete_file(self, object_name: str) -> bool:
        """
        Delete a file from MinIO.

        Args:
            object_name: Name/path of the object in MinIO

        Returns:
            True if deletion was successful

        Raises:
            S3Error: If deletion fails
        """
        try:
            self.client.remove_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
            )
            logger.info(f"Deleted file from MinIO: {object_name}")
            return True

        except S3Error as e:
            logger.error(f"Error deleting file from MinIO: {e}")
            raise

    async def file_exists(self, object_name: str) -> bool:
        """
        Check if a file exists in MinIO.

        Args:
            object_name: Name/path of the object in MinIO

        Returns:
            True if file exists, False otherwise
        """
        try:
            self.client.stat_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
            )
            return True
        except S3Error:
            return False

    async def get_file_url(self, object_name: str, expires: int = 3600) -> str:
        """
        Get a presigned URL for a file.

        Args:
            object_name: Name/path of the object in MinIO
            expires: URL expiration time in seconds (default: 1 hour)

        Returns:
            Presigned URL for the file

        Raises:
            S3Error: If URL generation fails
        """
        try:
            from datetime import timedelta

            url = self.client.presigned_get_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                expires=timedelta(seconds=expires),
            )
            return url

        except S3Error as e:
            logger.error(f"Error generating presigned URL: {e}")
            raise

    async def get_file_info(self, object_name: str) -> dict:
        """
        Get file metadata from MinIO.

        Args:
            object_name: Name/path of the object in MinIO

        Returns:
            Dictionary with file information

        Raises:
            S3Error: If file doesn't exist or query fails
        """
        try:
            stat = self.client.stat_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
            )
            return {
                "size": stat.size,
                "content_type": stat.content_type,
                "last_modified": stat.last_modified,
                "etag": stat.etag,
                "metadata": stat.metadata,
            }

        except S3Error as e:
            logger.error(f"Error getting file info from MinIO: {e}")
            raise

    def get_object_path(self, collection_name: str, filename: str) -> str:
        """
        Generate a standard object path for a document.

        Args:
            collection_name: Knowledge base collection name
            filename: Document filename

        Returns:
            Object path in format: documents/{collection_name}/{filename}
        """
        return f"documents/{collection_name}/{filename}"


# Singleton instance (lazy initialization)
minio_service = MinIOService(lazy=True)
