"""Tests for session search endpoint."""

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.session import Session
from app.models.message import Message


class TestSessionSearch:
    """Test cases for GET /api/v1/sessions/search."""

    @pytest.fixture
    async def setup_sessions_with_content(
        self,
        db_session: AsyncSession,
        test_user: User,
    ) -> list[Session]:
        """Create sessions with various content for search testing."""
        import asyncio

        sessions = []

        # Session 1: Python related title
        session1 = Session(
            title="Python Programming Guide",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session1)
        await db_session.flush()

        msg1 = Message(
            session_id=session1.id,
            role="user",
            content="How do I write a Python function?",
        )
        msg2 = Message(
            session_id=session1.id,
            role="assistant",
            content="To write a Python function, use the def keyword...",
        )
        db_session.add_all([msg1, msg2])
        sessions.append(session1)

        # Session 2: JavaScript related title
        session2 = Session(
            title="JavaScript Development Tips",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session2)
        await db_session.flush()

        msg3 = Message(
            session_id=session2.id,
            role="user",
            content="What is a closure in JavaScript?",
        )
        msg4 = Message(
            session_id=session2.id,
            role="assistant",
            content="A closure is a function that has access to outer scope...",
        )
        db_session.add_all([msg3, msg4])
        sessions.append(session2)

        # Session 3: Machine learning in message content
        session3 = Session(
            title="General Discussion",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session3)
        await db_session.flush()

        msg5 = Message(
            session_id=session3.id,
            role="user",
            content="Can you explain machine learning algorithms?",
        )
        msg6 = Message(
            session_id=session3.id,
            role="assistant",
            content="Machine learning algorithms include supervised and unsupervised methods...",
        )
        db_session.add_all([msg5, msg6])
        sessions.append(session3)

        # Session 4: Different user's session (should not appear in search)
        from app.core.security import get_password_hash
        other_user = User(
            email="search_other@example.com",
            username="searchotheruser",
            hashed_password=get_password_hash("Test123456"),
            is_active=True,
        )
        db_session.add(other_user)
        await db_session.flush()

        session4 = Session(
            title="Python Secret Discussion",
            user_id=other_user.id,
            model="glm-4",
        )
        db_session.add(session4)
        await db_session.flush()

        msg7 = Message(
            session_id=session4.id,
            role="user",
            content="This is a secret Python discussion",
        )
        db_session.add(msg7)

        await db_session.commit()
        for s in sessions:
            await db_session.refresh(s)

        return sessions

    def test_search_by_title(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test searching sessions by title."""
        import asyncio

        # Create sessions with specific titles
        session1 = Session(
            title="Python Tutorial Session",
            user_id=test_user.id,
            model="glm-4",
        )
        session2 = Session(
            title="JavaScript Basics",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add_all([session1, session2])
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Search for "Python"
        response = client.get(
            "/api/v1/sessions/search?q=Python",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] >= 1
        # All results should contain "Python" in title
        for item in data["items"]:
            assert "Python" in item["title"] or "python" in item["title"].lower()

    def test_search_by_message_content(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test searching sessions by message content."""
        import asyncio

        # Create session with specific message content
        session = Session(
            title="Generic Title",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        # Add message with specific content
        message = Message(
            session_id=session.id,
            role="user",
            content="Quantum computing uses qubits for processing",
        )
        db_session.add(message)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Search for "quantum"
        response = client.get(
            "/api/v1/sessions/search?q=quantum",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] >= 1
        # The session should be found because of message content
        session_ids = [item["id"] for item in data["items"]]
        assert session.id in session_ids

    def test_search_case_insensitive(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that search is case insensitive."""
        import asyncio

        session = Session(
            title="MACHINE LEARNING BASICS",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Search with different cases
        for query in ["machine", "MACHINE", "Machine", "MaChInE"]:
            response = client.get(
                f"/api/v1/sessions/search?q={query}",
                headers=auth_headers,
            )

            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["total"] >= 1

    def test_search_no_results(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test search with no matching results."""
        response = client.get(
            "/api/v1/sessions/search?q=xyznonexistentkeyword123",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 0
        assert len(data["items"]) == 0

    def test_search_pagination(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test search result pagination."""
        import asyncio

        # Create multiple sessions with same keyword
        for i in range(25):
            session = Session(
                title=f"Pagination Test Session {i}",
                user_id=test_user.id,
                model="glm-4",
            )
            db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Search with default page size
        response = client.get(
            "/api/v1/sessions/search?q=Pagination",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["page"] == 1
        assert data["page_size"] == 20
        assert len(data["items"]) == 20
        assert data["total"] == 25

        # Get second page
        response = client.get(
            "/api/v1/sessions/search?q=Pagination&page=2",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["page"] == 2
        assert len(data["items"]) == 5  # Remaining 5 items

    def test_search_custom_page_size(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test search with custom page size."""
        import asyncio

        # Create multiple sessions
        for i in range(10):
            session = Session(
                title=f"Custom Page Test {i}",
                user_id=test_user.id,
                model="glm-4",
            )
            db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Search with custom page size
        response = client.get(
            "/api/v1/sessions/search?q=Custom&page_size=5",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["page_size"] == 5
        assert len(data["items"]) == 5
        assert data["total_pages"] == 2

    def test_search_empty_query(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test search with empty query."""
        response = client.get(
            "/api/v1/sessions/search?q=",
            headers=auth_headers,
        )

        # Should return validation error (min_length=1)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_search_missing_query_param(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test search without query parameter."""
        response = client.get(
            "/api/v1/sessions/search",
            headers=auth_headers,
        )

        # Should return validation error (required parameter)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_search_no_auth(
        self,
        client: TestClient,
    ) -> None:
        """Test search without authentication."""
        response = client.get("/api/v1/sessions/search?q=test")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_search_only_own_sessions(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that search only returns current user's sessions."""
        import asyncio
        from app.core.security import get_password_hash

        # Create another user
        other_user = User(
            email="search_isolated@example.com",
            username="searchisolateduser",
            hashed_password=get_password_hash("Test123456"),
            is_active=True,
        )
        db_session.add(other_user)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(other_user))

        # Create session for test_user
        my_session = Session(
            title="My Unique Keyword Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(my_session)

        # Create session for other_user with same keyword
        other_session = Session(
            title="Other User Unique Keyword Session",
            user_id=other_user.id,
            model="glm-4",
        )
        db_session.add(other_session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Search for the keyword
        response = client.get(
            "/api/v1/sessions/search?q=Unique",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        # Should only find my session, not other user's
        assert data["total"] == 1
        assert data["items"][0]["user_id"] == test_user.id

    def test_search_special_characters(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test search with special characters in query."""
        import asyncio

        session = Session(
            title="C++ Programming Guide",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Search with special characters
        response = client.get(
            "/api/v1/sessions/search?q=C%2B%2B",  # URL encoded "C++"
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        # Should handle special characters gracefully

    def test_search_partial_match(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that search supports partial matches."""
        import asyncio

        session = Session(
            title="Comprehensive Database Systems",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Search with partial word
        response = client.get(
            "/api/v1/sessions/search?q=Database",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] >= 1

    def test_search_chinese_characters(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test search with Chinese characters."""
        import asyncio

        session = Session(
            title="Python 编程教程",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Search with Chinese
        response = client.get(
            "/api/v1/sessions/search?q=%E7%BC%96%E7%A8%8B",  # URL encoded "编程"
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] >= 1
