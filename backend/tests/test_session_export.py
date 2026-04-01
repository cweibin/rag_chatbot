"""Tests for session export endpoint."""

import json
import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.session import Session
from app.models.message import Message


class TestSessionExport:
    """Test cases for GET /api/v1/sessions/{session_id}/export."""

    @pytest.fixture
    async def setup_session_with_messages(
        self,
        db_session: AsyncSession,
        test_user: User,
    ) -> Session:
        """Create a session with messages for export testing."""
        import asyncio

        session = Session(
            title="Export Test Session",
            user_id=test_user.id,
            model="glm-4",
            temperature=0.7,
        )
        db_session.add(session)
        await db_session.flush()

        # Add user message
        msg1 = Message(
            session_id=session.id,
            role="user",
            content="What is machine learning?",
        )
        db_session.add(msg1)

        # Add assistant message with sources
        msg2 = Message(
            session_id=session.id,
            role="assistant",
            content="Machine learning is a subset of artificial intelligence...",
            sources=json.dumps([
                {"document_id": 1, "chunk_id": 1, "score": 0.95, "content": "ML definition..."},
                {"document_id": 2, "chunk_id": 3, "score": 0.88, "content": "AI overview..."},
            ]),
        )
        db_session.add(msg2)

        # Add another exchange
        msg3 = Message(
            session_id=session.id,
            role="user",
            content="What are the types of machine learning?",
        )
        db_session.add(msg3)

        msg4 = Message(
            session_id=session.id,
            role="assistant",
            content="There are three main types: supervised, unsupervised, and reinforcement learning.",
        )
        db_session.add(msg4)

        await db_session.commit()
        await db_session.refresh(session)

        return session

    def test_export_markdown_format(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test exporting session to Markdown format."""
        import asyncio

        # Setup
        session = Session(
            title="Markdown Export Test",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg = Message(
            session_id=session.id,
            role="assistant",
            content="Test content",
        )
        db_session.add(msg)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        response = client.get(
            f"/api/v1/sessions/{session.id}/export?format=markdown",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.headers["content-type"] == "text/markdown; charset=utf-8"
        assert "attachment" in response.headers.get("content-disposition", "")
        assert ".md" in response.headers.get("content-disposition", "")

        # Check content structure
        content = response.text
        assert "# Markdown Export Test" in content
        assert "## 会话信息" in content
        assert "## 对话记录" in content

    def test_export_json_format(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test exporting session to JSON format."""
        import asyncio

        # Setup
        session = Session(
            title="JSON Export Test",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg = Message(
            session_id=session.id,
            role="user",
            content="Hello",
        )
        db_session.add(msg)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        response = client.get(
            f"/api/v1/sessions/{session.id}/export?format=json",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        assert "application/json" in response.headers["content-type"]
        assert ".json" in response.headers.get("content-disposition", "")

        # Parse and validate JSON
        data = json.loads(response.text)
        assert data["title"] == "JSON Export Test"
        assert "messages" in data
        assert len(data["messages"]) == 1

    def test_export_text_format(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test exporting session to plain text format."""
        import asyncio

        # Setup
        session = Session(
            title="Text Export Test",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg = Message(
            session_id=session.id,
            role="assistant",
            content="Plain text response",
        )
        db_session.add(msg)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        response = client.get(
            f"/api/v1/sessions/{session.id}/export?format=text",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        assert "text/plain" in response.headers["content-type"]
        assert ".txt" in response.headers.get("content-disposition", "")

        # Check content
        content = response.text
        assert "Text Export Test" in content
        assert "Plain text response" in content

    def test_export_with_metadata(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test export with metadata included."""
        import asyncio

        session = Session(
            title="Metadata Export Test",
            user_id=test_user.id,
            model="glm-4",
            message_count=2,
            total_tokens=100,
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg = Message(
            session_id=session.id,
            role="user",
            content="Test",
        )
        db_session.add(msg)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Export with metadata (default)
        response = client.get(
            f"/api/v1/sessions/{session.id}/export?format=markdown&include_metadata=true",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        content = response.text
        assert "创建时间" in content
        assert "模型" in content
        assert "glm-4" in content

    def test_export_without_metadata(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test export without metadata."""
        import asyncio

        session = Session(
            title="No Metadata Export",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg = Message(
            session_id=session.id,
            role="assistant",
            content="Content without metadata",
        )
        db_session.add(msg)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        response = client.get(
            f"/api/v1/sessions/{session.id}/export?format=markdown&include_metadata=false",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        content = response.text
        assert "创建时间" not in content
        assert "## 会话信息" not in content
        assert "Content without metadata" in content

    def test_export_with_sources(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test export with RAG sources included."""
        import asyncio

        session = Session(
            title="Sources Export Test",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg = Message(
            session_id=session.id,
            role="assistant",
            content="Answer with sources",
            sources=json.dumps([
                {"document_id": 1, "score": 0.95},
            ]),
        )
        db_session.add(msg)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        response = client.get(
            f"/api/v1/sessions/{session.id}/export?format=markdown&include_sources=true",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        content = response.text
        assert "引用来源" in content

    def test_export_without_sources(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test export without RAG sources."""
        import asyncio

        session = Session(
            title="No Sources Export",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg = Message(
            session_id=session.id,
            role="assistant",
            content="Answer without sources displayed",
            sources=json.dumps([{"document_id": 1}]),
        )
        db_session.add(msg)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        response = client.get(
            f"/api/v1/sessions/{session.id}/export?format=markdown&include_sources=false",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        content = response.text
        assert "引用来源" not in content

    def test_export_non_existent_session(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test exporting a session that doesn't exist."""
        response = client.get(
            "/api/v1/sessions/99999/export",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Session not found" in response.json()["detail"]

    def test_export_other_user_session(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test exporting another user's session."""
        import asyncio
        from app.core.security import get_password_hash

        # Create another user
        other_user = User(
            email="export_other@example.com",
            username="exportotheruser",
            hashed_password=get_password_hash("Test123456"),
            is_active=True,
        )
        db_session.add(other_user)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(other_user))

        # Create session for other user
        session = Session(
            title="Other User Export Session",
            user_id=other_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        # Try to export as test_user
        response = client.get(
            f"/api/v1/sessions/{session.id}/export",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert "Not authorized" in response.json()["detail"]

    def test_export_no_auth(
        self,
        client: TestClient,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test export without authentication."""
        import asyncio

        session = Session(
            title="No Auth Export",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        response = client.get(f"/api/v1/sessions/{session.id}/export")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_export_empty_session(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test exporting a session with no messages."""
        import asyncio

        session = Session(
            title="Empty Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        response = client.get(
            f"/api/v1/sessions/{session.id}/export?format=markdown",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        # Should still have title and structure, just no messages
        assert "# Empty Session" in response.text

    def test_export_json_structure(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that JSON export has correct structure."""
        import asyncio

        session = Session(
            title="JSON Structure Test",
            user_id=test_user.id,
            model="glm-4",
            temperature=0.5,
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg = Message(
            session_id=session.id,
            role="user",
            content="Question",
        )
        db_session.add(msg)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        response = client.get(
            f"/api/v1/sessions/{session.id}/export?format=json&include_metadata=true",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = json.loads(response.text)

        # Check required fields
        assert "title" in data
        assert "messages" in data
        assert "metadata" in data
        assert data["title"] == "JSON Structure Test"

        # Check metadata fields
        metadata = data["metadata"]
        assert "id" in metadata
        assert "created_at" in metadata
        assert "model" in metadata
        assert "temperature" in metadata

        # Check message structure
        assert len(data["messages"]) == 1
        msg_data = data["messages"][0]
        assert "role" in msg_data
        assert "content" in msg_data
        assert "created_at" in msg_data

    def test_export_invalid_format(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test export with invalid format."""
        import asyncio

        session = Session(
            title="Invalid Format Test",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        response = client.get(
            f"/api/v1/sessions/{session.id}/export?format=invalid_format",
            headers=auth_headers,
        )

        # Should return validation error for invalid enum value
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_export_default_format(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that default format is markdown."""
        import asyncio

        session = Session(
            title="Default Format Test",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        # Request without format parameter
        response = client.get(
            f"/api/v1/sessions/{session.id}/export",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        # Default should be markdown
        assert "text/markdown" in response.headers.get("content-type", "")
