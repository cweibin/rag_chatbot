"""Tests for message feedback endpoints."""

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.session import Session
from app.models.message import Message
from app.models.feedback import MessageFeedback


class TestCreateFeedback:
    """Test cases for POST /api/v1/feedback/messages/{message_id}/feedback."""

    @pytest.fixture
    async def setup_session_with_message(
        self,
        db_session: AsyncSession,
        test_user: User,
    ) -> tuple[Session, Message]:
        """Create a session with an assistant message for testing."""
        session = Session(
            title="Test Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        await db_session.commit()
        await db_session.refresh(session)

        # Create assistant message
        message = Message(
            session_id=session.id,
            role="assistant",
            content="This is a test response from the assistant.",
        )
        db_session.add(message)
        await db_session.commit()
        await db_session.refresh(message)

        return session, message

    def test_create_positive_feedback(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test creating positive feedback for a message."""
        import asyncio

        # Setup
        session = Session(
            title="Test Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        message = Message(
            session_id=session.id,
            role="assistant",
            content="Test response",
        )
        db_session.add(message)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(message))

        response = client.post(
            f"/api/v1/feedback/messages/{message.id}/feedback",
            json={
                "rating": "positive",
            },
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["rating"] == "positive"
        assert data["message_id"] == message.id
        assert data["user_id"] == test_user.id

    def test_create_negative_feedback_with_categories(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test creating negative feedback with categories."""
        import asyncio

        # Setup
        session = Session(
            title="Test Session Negative",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        message = Message(
            session_id=session.id,
            role="assistant",
            content="Test response",
        )
        db_session.add(message)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(message))

        response = client.post(
            f"/api/v1/feedback/messages/{message.id}/feedback",
            json={
                "rating": "negative",
                "comment": "The answer was not accurate",
                "categories": ["inaccurate", "incomplete"],
            },
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["rating"] == "negative"
        assert data["comment"] == "The answer was not accurate"
        assert "inaccurate" in data["categories"]
        assert "incomplete" in data["categories"]

    def test_create_feedback_user_message_fails(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that feedback on user messages is not allowed."""
        import asyncio

        # Setup
        session = Session(
            title="Test Session User Msg",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        # Create USER message (not assistant)
        message = Message(
            session_id=session.id,
            role="user",
            content="User question",
        )
        db_session.add(message)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(message))

        response = client.post(
            f"/api/v1/feedback/messages/{message.id}/feedback",
            json={
                "rating": "positive",
            },
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "only be provided for assistant messages" in response.json()["detail"]

    def test_create_feedback_non_existent_message(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test feedback on non-existent message."""
        response = client.post(
            "/api/v1/feedback/messages/99999/feedback",
            json={
                "rating": "positive",
            },
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Message not found" in response.json()["detail"]

    def test_create_feedback_other_user_session(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that users cannot give feedback on other users' messages."""
        import asyncio
        from app.core.security import get_password_hash

        # Create another user
        other_user = User(
            email="other_feedback@example.com",
            username="otherfeedbackuser",
            hashed_password=get_password_hash("Test123456"),
            is_active=True,
        )
        db_session.add(other_user)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(other_user))

        # Create session for other user
        session = Session(
            title="Other User Session",
            user_id=other_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        # Create assistant message
        message = Message(
            session_id=session.id,
            role="assistant",
            content="Other user's response",
        )
        db_session.add(message)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(message))

        # Try to give feedback as test_user
        response = client.post(
            f"/api/v1/feedback/messages/{message.id}/feedback",
            json={
                "rating": "positive",
            },
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert "Not authorized" in response.json()["detail"]

    def test_create_duplicate_feedback(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that duplicate feedback is not allowed."""
        import asyncio

        # Setup
        session = Session(
            title="Test Session Dup",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        message = Message(
            session_id=session.id,
            role="assistant",
            content="Test response",
        )
        db_session.add(message)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(message))

        # Create first feedback
        response1 = client.post(
            f"/api/v1/feedback/messages/{message.id}/feedback",
            json={
                "rating": "positive",
            },
            headers=auth_headers,
        )
        assert response1.status_code == status.HTTP_201_CREATED

        # Try to create duplicate feedback
        response2 = client.post(
            f"/api/v1/feedback/messages/{message.id}/feedback",
            json={
                "rating": "negative",
            },
            headers=auth_headers,
        )

        assert response2.status_code == status.HTTP_409_CONFLICT
        assert "already exists" in response2.json()["detail"]

    def test_create_feedback_no_auth(
        self,
        client: TestClient,
    ) -> None:
        """Test feedback creation without authentication."""
        response = client.post(
            "/api/v1/feedback/messages/1/feedback",
            json={
                "rating": "positive",
            },
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestUpdateFeedback:
    """Test cases for PUT /api/v1/feedback/messages/{message_id}/feedback."""

    def test_update_feedback_rating(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test updating feedback rating."""
        import asyncio

        # Setup: Create session, message, and feedback
        session = Session(
            title="Test Session Update",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        message = Message(
            session_id=session.id,
            role="assistant",
            content="Test response",
        )
        db_session.add(message)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(message))

        # Create initial feedback
        feedback = MessageFeedback(
            message_id=message.id,
            user_id=test_user.id,
            rating="positive",
        )
        db_session.add(feedback)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(feedback))

        # Update feedback
        response = client.put(
            f"/api/v1/feedback/messages/{message.id}/feedback",
            json={
                "rating": "negative",
                "comment": "Changed my mind",
            },
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["rating"] == "negative"
        assert data["comment"] == "Changed my mind"

    def test_update_non_existent_feedback(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test updating feedback that doesn't exist."""
        response = client.put(
            "/api/v1/feedback/messages/99999/feedback",
            json={
                "rating": "positive",
            },
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Feedback not found" in response.json()["detail"]


class TestDeleteFeedback:
    """Test cases for DELETE /api/v1/feedback/messages/{message_id}/feedback."""

    def test_delete_feedback(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test deleting feedback."""
        import asyncio

        # Setup
        session = Session(
            title="Test Session Delete",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        message = Message(
            session_id=session.id,
            role="assistant",
            content="Test response",
        )
        db_session.add(message)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(message))

        feedback = MessageFeedback(
            message_id=message.id,
            user_id=test_user.id,
            rating="positive",
        )
        db_session.add(feedback)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Delete feedback
        response = client.delete(
            f"/api/v1/feedback/messages/{message.id}/feedback",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["success"] is True

    def test_delete_non_existent_feedback(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test deleting feedback that doesn't exist."""
        response = client.delete(
            "/api/v1/feedback/messages/99999/feedback",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestGetFeedback:
    """Test cases for GET /api/v1/feedback/messages/{message_id}/feedback."""

    def test_get_feedback(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test getting feedback for a message."""
        import asyncio

        # Setup
        session = Session(
            title="Test Session Get",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        message = Message(
            session_id=session.id,
            role="assistant",
            content="Test response",
        )
        db_session.add(message)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(message))

        feedback = MessageFeedback(
            message_id=message.id,
            user_id=test_user.id,
            rating="positive",
            comment="Great answer!",
        )
        db_session.add(feedback)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Get feedback
        response = client.get(
            f"/api/v1/feedback/messages/{message.id}/feedback",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["rating"] == "positive"
        assert data["comment"] == "Great answer!"

    def test_get_feedback_none_exists(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test getting feedback when none exists."""
        import asyncio

        # Setup
        session = Session(
            title="Test Session No Feedback",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        message = Message(
            session_id=session.id,
            role="assistant",
            content="Test response",
        )
        db_session.add(message)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(message))

        # Get feedback when none exists
        response = client.get(
            f"/api/v1/feedback/messages/{message.id}/feedback",
            headers=auth_headers,
        )

        # Should return null or empty
        assert response.status_code == status.HTTP_200_OK
        assert response.json() is None


class TestFeedbackStats:
    """Test cases for GET /api/v1/feedback/sessions/{session_id}/feedback-stats."""

    def test_get_feedback_stats(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test getting feedback statistics for a session."""
        import asyncio

        # Setup
        session = Session(
            title="Test Session Stats",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        # Create messages and feedbacks
        msg1 = Message(session_id=session.id, role="assistant", content="Response 1")
        msg2 = Message(session_id=session.id, role="assistant", content="Response 2")
        msg3 = Message(session_id=session.id, role="assistant", content="Response 3")
        db_session.add_all([msg1, msg2, msg3])
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(msg1))
        asyncio.get_event_loop().run_until_complete(db_session.refresh(msg2))
        asyncio.get_event_loop().run_until_complete(db_session.refresh(msg3))

        # Add feedbacks
        fb1 = MessageFeedback(message_id=msg1.id, user_id=test_user.id, rating="positive")
        fb2 = MessageFeedback(message_id=msg2.id, user_id=test_user.id, rating="positive")
        fb3 = MessageFeedback(message_id=msg3.id, user_id=test_user.id, rating="negative")
        db_session.add_all([fb1, fb2, fb3])
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Get stats
        response = client.get(
            f"/api/v1/feedback/sessions/{session.id}/feedback-stats",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total_feedbacks"] == 3
        assert data["positive_count"] == 2
        assert data["negative_count"] == 1
        assert data["positive_rate"] == 0.67  # 2/3 rounded

    def test_get_feedback_stats_empty_session(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test feedback stats for session with no feedbacks."""
        import asyncio

        # Setup
        session = Session(
            title="Test Session Empty Stats",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        # Get stats for session with no messages/feedbacks
        response = client.get(
            f"/api/v1/feedback/sessions/{session.id}/feedback-stats",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total_feedbacks"] == 0
        assert data["positive_count"] == 0
        assert data["negative_count"] == 0
        assert data["positive_rate"] == 0.0

    def test_get_feedback_stats_unauthorized_session(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test getting stats for another user's session."""
        import asyncio
        from app.core.security import get_password_hash

        # Create another user
        other_user = User(
            email="stats_other@example.com",
            username="statsotheruser",
            hashed_password=get_password_hash("Test123456"),
            is_active=True,
        )
        db_session.add(other_user)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(other_user))

        # Create session for other user
        session = Session(
            title="Other User Stats Session",
            user_id=other_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        # Try to get stats as test_user
        response = client.get(
            f"/api/v1/feedback/sessions/{session.id}/feedback-stats",
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN
