"""Storage services module."""

from app.services.storage.minio_service import MinIOService, minio_service

__all__ = [
    "MinIOService",
    "minio_service",
]
