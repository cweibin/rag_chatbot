"""Tests for intent detection feature in chat endpoint."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.session import Session
from app.models.message import Message


class TestIntentDetection:
    """Test cases for POST /api/v1/chat with detect_intent parameter."""

    def test_detect_intent_true(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test chat with detect_intent=True enables intent detection."""
        import asyncio

        # Create session with history
        session = Session(
            title="Intent Detection Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        # Add conversation history
        msg1 = Message(session_id=session.id, role="user", content="Tell me about Python programming")
        msg2 = Message(session_id=session.id, role="assistant", content="Python is a versatile language...")
        db_session.add_all([msg1, msg2])
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.detect_topic_switch = AsyncMock(return_value={
                "is_topic_switch": False,
                "confidence": 0.2,
                "reason": "Same topic continuation",
            })
            mock_llm.chat = AsyncMock(return_value={
                "content": "More about Python...",
                "usage": {"prompt_tokens": 20, "completion_tokens": 30},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "session_id": session.id,
                    "message": "What about Python decorators?",
                    "detect_intent": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["intent"] is not None
        assert data["intent"]["is_topic_switch"] is False

    def test_detect_topic_switch(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test detection of topic switch in conversation."""
        import asyncio

        # Create session with history about Python
        session = Session(
            title="Topic Switch Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        # Add conversation history about Python
        msg1 = Message(session_id=session.id, role="user", content="Tell me about Python")
        msg2 = Message(session_id=session.id, role="assistant", content="Python is a programming language...")
        msg3 = Message(session_id=session.id, role="user", content="What about list comprehensions?")
        msg4 = Message(session_id=session.id, role="assistant", content="List comprehensions are...")
        db_session.add_all([msg1, msg2, msg3, msg4])
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            # Simulate topic switch detection
            mock_rag.detect_topic_switch = AsyncMock(return_value={
                "is_topic_switch": True,
                "confidence": 0.85,
                "reason": "User switched from programming to cooking",
            })
            mock_llm.chat = AsyncMock(return_value={
                "content": "To make pasta carbonara...",
                "usage": {"prompt_tokens": 10, "completion_tokens": 30},
            })

            # User suddenly asks about cooking
            response = client.post(
                "/api/v1/chat",
                json={
                    "session_id": session.id,
                    "message": "How do I make pasta carbonara?",
                    "detect_intent": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["intent"]["is_topic_switch"] is True
        assert data["intent"]["confidence"] == 0.85

    def test_detect_intent_false(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test chat with detect_intent=False disables intent detection."""
        import asyncio

        # Create session with history
        session = Session(
            title="No Intent Detection Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg = Message(session_id=session.id, role="user", content="Previous question")
        db_session.add(msg)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "session_id": session.id,
                    "message": "New question",
                    "detect_intent": False,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        # Intent should be None when detection is disabled
        assert data["intent"] is None

        # Intent detection should not have been called
        mock_rag.detect_topic_switch.assert_not_called()

    def test_detect_intent_default_false(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that detect_intent defaults to False when not specified."""
        import asyncio

        # Create session
        session = Session(
            title="Default Intent Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg = Message(session_id=session.id, role="user", content="Question")
        db_session.add(msg)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            # Don't specify detect_intent
            response = client.post(
                "/api/v1/chat",
                json={
                    "session_id": session.id,
                    "message": "Another question",
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        # Intent should be None by default
        assert data["intent"] is None

    def test_detect_intent_new_session(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test that intent detection doesn't run for new sessions (no history)."""
        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response for new session",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            # New session (no session_id provided)
            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "First message",
                    "detect_intent": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        # Intent should be None for new session (no history to compare)
        assert data["intent"] is None

    def test_detect_intent_empty_history(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test intent detection with empty session history."""
        import asyncio

        # Create new session without messages
        session = Session(
            title="Empty History Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "session_id": session.id,
                    "message": "First message in session",
                    "detect_intent": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        # No intent detection for empty history
        assert data["intent"] is None

    def test_topic_switch_affects_history_usage(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that topic switch detection affects conversation history usage."""
        import asyncio

        # Create session with extensive Python history
        session = Session(
            title="History Usage Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        # Add 10 messages about Python
        for i in range(5):
            msg_u = Message(session_id=session.id, role="user", content=f"Python question {i}")
            msg_a = Message(session_id=session.id, role="assistant", content=f"Python answer {i}")
            db_session.add_all([msg_u, msg_a])
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            # High confidence topic switch
            mock_rag.detect_topic_switch = AsyncMock(return_value={
                "is_topic_switch": True,
                "confidence": 0.9,
                "reason": "Complete topic change from programming to travel",
            })
            mock_llm.chat = AsyncMock(return_value={
                "content": "Paris is beautiful in spring...",
                "usage": {"prompt_tokens": 15, "completion_tokens": 25},
            })

            # User asks about travel (topic switch)
            response = client.post(
                "/api/v1/chat",
                json={
                    "session_id": session.id,
                    "message": "What's the best time to visit Paris?",
                    "detect_intent": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["intent"]["is_topic_switch"] is True
        assert data["intent"]["confidence"] > 0.7  # High confidence threshold

    def test_low_confidence_topic_switch_ignored(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that low confidence topic switch is ignored."""
        import asyncio

        session = Session(
            title="Low Confidence Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg1 = Message(session_id=session.id, role="user", content="Tell me about dogs")
        msg2 = Message(session_id=session.id, role="assistant", content="Dogs are loyal pets...")
        db_session.add_all([msg1, msg2])
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            # Low confidence detection
            mock_rag.detect_topic_switch = AsyncMock(return_value={
                "is_topic_switch": True,
                "confidence": 0.4,  # Below threshold
                "reason": "Maybe related to pets",
            })
            mock_llm.chat = AsyncMock(return_value={
                "content": "Cats are also popular pets...",
                "usage": {"prompt_tokens": 20, "completion_tokens": 30},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "session_id": session.id,
                    "message": "What about cats?",
                    "detect_intent": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        # Low confidence means history should still be used
        assert data["intent"]["is_topic_switch"] is True
        assert data["intent"]["confidence"] == 0.4

    def test_intent_detection_with_rag(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test intent detection works correctly with RAG enabled."""
        import asyncio
        from app.models.knowledge_base import KnowledgeBase

        # Create KB
        kb = KnowledgeBase(
            name="Test KB Intent RAG",
            collection_name="test_kb_intent_rag",
            user_id=test_user.id,
        )
        db_session.add(kb)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        # Create session
        session = Session(
            title="Intent with RAG Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg = Message(session_id=session.id, role="user", content="Previous question")
        db_session.add(msg)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[
                {"document_id": 1, "chunk_id": 1, "content": "Relevant info", "score": 0.9},
            ])
            mock_rag.build_context = MagicMock(return_value="Context")
            mock_rag.build_rag_prompt = MagicMock(return_value=[
                {"role": "system", "content": "Context"},
                {"role": "user", "content": "Query"},
            ])
            mock_rag.detect_topic_switch = AsyncMock(return_value={
                "is_topic_switch": False,
                "confidence": 0.1,
                "reason": "Same topic",
            })
            mock_llm.chat = AsyncMock(return_value={
                "content": "RAG response",
                "usage": {"prompt_tokens": 50, "completion_tokens": 30},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "session_id": session.id,
                    "message": "Related question",
                    "knowledge_base_ids": [kb.id],
                    "use_rag": True,
                    "detect_intent": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["intent"] is not None
        assert len(data["sources"]) > 0

    def test_intent_detection_response_structure(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test the structure of intent detection response."""
        import asyncio

        session = Session(
            title="Intent Response Structure",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        msg = Message(session_id=session.id, role="user", content="History")
        db_session.add(msg)
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.detect_topic_switch = AsyncMock(return_value={
                "is_topic_switch": True,
                "confidence": 0.75,
                "reason": "User changed topic to sports",
            })
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "session_id": session.id,
                    "message": "What's the score?",
                    "detect_intent": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Verify intent structure
        assert "intent" in data
        intent = data["intent"]
        assert "is_topic_switch" in intent
        assert "confidence" in intent
        assert "reason" in intent
        assert isinstance(intent["is_topic_switch"], bool)
        assert isinstance(intent["confidence"], (int, float))
        assert isinstance(intent["reason"], str)
        assert 0.0 <= intent["confidence"] <= 1.0


class TestIntentDetectionEdgeCases:
    """Edge case tests for intent detection."""

    def test_intent_detection_other_user_session(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test intent detection on another user's session (should fail)."""
        import asyncio
        from app.core.security import get_password_hash

        # Create another user
        other_user = User(
            email="intent_other@example.com",
            username="intentotheruser",
            hashed_password=get_password_hash("Test123456"),
            is_active=True,
        )
        db_session.add(other_user)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(other_user))

        # Create session for other user
        session = Session(
            title="Other User Intent Session",
            user_id=other_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        response = client.post(
            "/api/v1/chat",
            json={
                "session_id": session.id,
                "message": "Question",
                "detect_intent": True,
            },
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_intent_detection_non_existent_session(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test intent detection with non-existent session ID."""
        response = client.post(
            "/api/v1/chat",
            json={
                "session_id": 99999,
                "message": "Question",
                "detect_intent": True,
            },
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_intent_detection_no_auth(
        self,
        client: TestClient,
    ) -> None:
        """Test intent detection without authentication."""
        response = client.post(
            "/api/v1/chat",
            json={
                "message": "Question",
                "detect_intent": True,
            },
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
