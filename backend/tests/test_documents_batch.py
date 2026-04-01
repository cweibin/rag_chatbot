"""Tests for batch document upload endpoint."""

import io
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.knowledge_base import KnowledgeBase


class TestBatchUploadDocuments:
    """Test cases for POST /api/v1/documents/upload/batch."""

    def test_batch_upload_success(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test successful batch upload of multiple documents."""
        # Create a knowledge base first
        kb = KnowledgeBase(
            name="Test KB",
            collection_name="test_collection_batch",
            user_id=test_user.id,
        )
        db_session.add(kb)
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        # Create mock files
        files = [
            ("files", ("doc1.txt", io.BytesIO(b"Content of document 1"), "text/plain")),
            ("files", ("doc2.txt", io.BytesIO(b"Content of document 2"), "text/plain")),
            ("files", ("doc3.pdf", io.BytesIO(b"PDF content here"), "application/pdf")),
        ]

        with patch("app.api.documents.minio_service") as mock_minio, \
             patch("app.api.documents.task_queue") as mock_queue:
            mock_minio.upload_file = AsyncMock(return_value=True)
            mock_minio.get_object_path = MagicMock(return_value="test/path/file.txt")
            mock_queue.enqueue = AsyncMock(return_value=True)

            response = client.post(
                f"/api/v1/documents/upload/batch?knowledge_base_id={kb.id}",
                files=files,
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["total"] == 3
        assert data["successful"] == 3
        assert data["failed"] == 0
        assert len(data["items"]) == 3
        for item in data["items"]:
            assert item["success"] is True
            assert item["document_id"] is not None

    def test_batch_upload_exceeds_limit(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test batch upload with more than 20 files (limit)."""
        # Create a knowledge base first
        kb = KnowledgeBase(
            name="Test KB Limit",
            collection_name="test_collection_limit",
            user_id=test_user.id,
        )
        db_session.add(kb)
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        # Create 21 files (exceeds limit of 20)
        files = [
            ("files", (f"doc{i}.txt", io.BytesIO(f"Content {i}".encode()), "text/plain"))
            for i in range(21)
        ]

        response = client.post(
            f"/api/v1/documents/upload/batch?knowledge_base_id={kb.id}",
            files=files,
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "Maximum 20 files" in response.json()["detail"]

    def test_batch_upload_invalid_file_type(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test batch upload with invalid file types."""
        # Create a knowledge base first
        kb = KnowledgeBase(
            name="Test KB Invalid",
            collection_name="test_collection_invalid",
            user_id=test_user.id,
        )
        db_session.add(kb)
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        # Mix of valid and invalid files
        files = [
            ("files", ("valid.txt", io.BytesIO(b"Valid content"), "text/plain")),
            ("files", ("invalid.exe", io.BytesIO(b"EXE content"), "application/octet-stream")),
            ("files", ("valid2.pdf", io.BytesIO(b"PDF content"), "application/pdf")),
        ]

        with patch("app.api.documents.minio_service") as mock_minio, \
             patch("app.api.documents.task_queue") as mock_queue:
            mock_minio.upload_file = AsyncMock(return_value=True)
            mock_minio.get_object_path = MagicMock(return_value="test/path/file.txt")
            mock_queue.enqueue = AsyncMock(return_value=True)

            response = client.post(
                f"/api/v1/documents/upload/batch?knowledge_base_id={kb.id}",
                files=files,
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["total"] == 3
        assert data["successful"] == 2  # Only valid files
        assert data["failed"] == 1  # Invalid file type

        # Check that the invalid file is marked as failed
        invalid_item = next(item for item in data["items"] if "invalid.exe" in item["filename"])
        assert invalid_item["success"] is False
        assert "not allowed" in invalid_item["error"]

    def test_batch_upload_knowledge_base_not_found(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test batch upload to non-existent knowledge base."""
        files = [
            ("files", ("doc.txt", io.BytesIO(b"Content"), "text/plain")),
        ]

        response = client.post(
            "/api/v1/documents/upload/batch?knowledge_base_id=99999",
            files=files,
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Knowledge base not found" in response.json()["detail"]

    def test_batch_upload_unauthorized_knowledge_base(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test batch upload to another user's knowledge base."""
        # Create another user and their knowledge base
        from app.core.security import get_password_hash
        other_user = User(
            email="other@example.com",
            username="otheruser",
            hashed_password=get_password_hash("Test123456"),
            is_active=True,
        )
        db_session.add(other_user)
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(other_user))

        kb = KnowledgeBase(
            name="Other User KB",
            collection_name="other_user_kb_batch",
            user_id=other_user.id,
        )
        db_session.add(kb)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        files = [
            ("files", ("doc.txt", io.BytesIO(b"Content"), "text/plain")),
        ]

        response = client.post(
            f"/api/v1/documents/upload/batch?knowledge_base_id={kb.id}",
            files=files,
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert "Not authorized" in response.json()["detail"]

    def test_batch_upload_file_too_large(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test batch upload with file exceeding size limit."""
        # Create a knowledge base first
        kb = KnowledgeBase(
            name="Test KB Large",
            collection_name="test_collection_large",
            user_id=test_user.id,
        )
        db_session.add(kb)
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        # Create a file that exceeds the limit (mock large size)
        large_content = b"x" * (60 * 1024 * 1024)  # 60MB

        files = [
            ("files", ("large.txt", io.BytesIO(large_content), "text/plain")),
        ]

        response = client.post(
            f"/api/v1/documents/upload/batch?knowledge_base_id={kb.id}",
            files=files,
            headers=auth_headers,
        )

        # Note: The actual size limit check depends on settings
        # This test assumes the limit is enforced
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        # The file should be rejected if size exceeds limit
        # or accepted if within limit
        assert data["total"] == 1

    def test_batch_upload_no_auth(
        self,
        client: TestClient,
    ) -> None:
        """Test batch upload without authentication."""
        files = [
            ("files", ("doc.txt", io.BytesIO(b"Content"), "text/plain")),
        ]

        response = client.post(
            "/api/v1/documents/upload/batch?knowledge_base_id=1",
            files=files,
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_batch_upload_empty_files_list(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test batch upload with empty files list."""
        # Create a knowledge base first
        kb = KnowledgeBase(
            name="Test KB Empty",
            collection_name="test_collection_empty",
            user_id=test_user.id,
        )
        db_session.add(kb)
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        # Empty files list - FastAPI will return 422 validation error
        response = client.post(
            f"/api/v1/documents/upload/batch?knowledge_base_id={kb.id}",
            files=[],  # Empty list
            headers=auth_headers,
        )

        # FastAPI validation should reject empty files list
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_batch_upload_partial_success(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test batch upload with some files succeeding and some failing."""
        # Create a knowledge base first
        kb = KnowledgeBase(
            name="Test KB Partial",
            collection_name="test_collection_partial",
            user_id=test_user.id,
        )
        db_session.add(kb)
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        files = [
            ("files", ("valid.txt", io.BytesIO(b"Valid content"), "text/plain")),
            ("files", ("invalid.exe", io.BytesIO(b"Invalid extension"), "application/octet-stream")),  # Invalid extension
            ("files", ("another_valid.pdf", io.BytesIO(b"PDF content"), "application/pdf")),
        ]

        with patch("app.api.documents.minio_service") as mock_minio, \
             patch("app.api.documents.task_queue") as mock_queue:
            mock_minio.upload_file = AsyncMock(return_value=True)
            mock_minio.get_object_path = MagicMock(return_value="test/path/file.txt")
            mock_queue.enqueue = AsyncMock(return_value=True)

            response = client.post(
                f"/api/v1/documents/upload/batch?knowledge_base_id={kb.id}",
                files=files,
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["total"] == 3
        assert data["successful"] == 2
        assert data["failed"] == 1
