"""Tests for query rewrite feature in chat endpoint."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.knowledge_base import KnowledgeBase
from app.models.session import Session


class TestQueryRewrite:
    """Test cases for POST /api/v1/chat with use_rewrite parameter."""

    def test_use_rewrite_true(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test chat with use_rewrite=True enables query rewriting."""
        import asyncio

        # Create knowledge base
        kb = KnowledgeBase(
            name="Test KB Rewrite",
            collection_name="test_kb_rewrite",
            user_id=test_user.id,
        )
        db_session.add(kb)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[])
            mock_rag.build_context = MagicMock(return_value="")
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response with rewritten query",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "What are the benefits?",
                    "knowledge_base_ids": [kb.id],
                    "use_rag": True,
                    "use_rewrite": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK

        # Verify that use_rewrite=True was passed to RAG service
        call_args = mock_rag.retrieve_and_rerank.call_args
        assert call_args.kwargs["use_rewrite"] is True

    def test_use_rewrite_false(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test chat with use_rewrite=False disables query rewriting."""
        import asyncio

        # Create knowledge base
        kb = KnowledgeBase(
            name="Test KB No Rewrite",
            collection_name="test_kb_no_rewrite",
            user_id=test_user.id,
        )
        db_session.add(kb)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[])
            mock_rag.build_context = MagicMock(return_value="")
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response without rewriting",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "What are the benefits?",
                    "knowledge_base_ids": [kb.id],
                    "use_rag": True,
                    "use_rewrite": False,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK

        # Verify that use_rewrite=False was passed to RAG service
        call_args = mock_rag.retrieve_and_rerank.call_args
        assert call_args.kwargs["use_rewrite"] is False

    def test_use_rewrite_default_false(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that use_rewrite defaults to False when not specified."""
        import asyncio

        # Create knowledge base
        kb = KnowledgeBase(
            name="Test KB Default Rewrite",
            collection_name="test_kb_default_rewrite",
            user_id=test_user.id,
        )
        db_session.add(kb)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[])
            mock_rag.build_context = MagicMock(return_value="")
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response with default settings",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            # Don't specify use_rewrite
            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "What are the benefits?",
                    "knowledge_base_ids": [kb.id],
                    "use_rag": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK

        # Verify that use_rewrite defaults to False
        call_args = mock_rag.retrieve_and_rerank.call_args
        assert call_args.kwargs["use_rewrite"] is False

    def test_use_rewrite_without_rag(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test that use_rewrite has no effect when RAG is disabled."""
        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_llm.chat = AsyncMock(return_value={
                "content": "Direct response",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "What are the benefits?",
                    "use_rag": False,  # RAG disabled
                    "use_rewrite": True,  # This should have no effect
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK

        # RAG should not be called at all
        mock_rag.retrieve_and_rerank.assert_not_called()

    def test_use_rewrite_without_knowledge_base(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test that use_rewrite has no effect without knowledge base."""
        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response without KB",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            # No knowledge_base_ids specified
            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "What are the benefits?",
                    "use_rag": True,  # RAG enabled
                    "use_rewrite": True,  # Rewrite enabled but no KB
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK

        # RAG should not be called without knowledge base IDs
        mock_rag.retrieve_and_rerank.assert_not_called()

    def test_use_rewrite_improves_retrieval(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that query rewriting can improve retrieval results."""
        import asyncio

        # Create knowledge base
        kb = KnowledgeBase(
            name="Test KB Improved Retrieval",
            collection_name="test_kb_improved_retrieval",
            user_id=test_user.id,
        )
        db_session.add(kb)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            # Simulate improved retrieval with rewritten query
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[
                {"document_id": 1, "chunk_id": 1, "content": "Benefits include...", "score": 0.95},
            ])
            mock_rag.build_context = MagicMock(return_value="Context about benefits")
            mock_rag.build_rag_prompt = MagicMock(return_value=[
                {"role": "system", "content": "Context"},
                {"role": "user", "content": "What are the benefits?"},
            ])
            mock_llm.chat = AsyncMock(return_value={
                "content": "Here are the benefits...",
                "usage": {"prompt_tokens": 50, "completion_tokens": 100},
            })

            # Query that could benefit from rewriting (e.g., pronoun resolution)
            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "What are they?",  # Ambiguous query
                    "knowledge_base_ids": [kb.id],
                    "use_rag": True,
                    "use_rewrite": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["sources"]) == 1

    def test_use_rewrite_multilingual_query(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test query rewriting with multilingual queries."""
        import asyncio

        # Create knowledge base
        kb = KnowledgeBase(
            name="Test KB Multilingual",
            collection_name="test_kb_multilingual",
            user_id=test_user.id,
        )
        db_session.add(kb)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[])
            mock_rag.build_context = MagicMock(return_value="")
            mock_llm.chat = AsyncMock(return_value={
                "content": "多语言回答",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            # Chinese query with rewrite enabled
            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "什么是机器学习？",
                    "knowledge_base_ids": [kb.id],
                    "use_rag": True,
                    "use_rewrite": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK

        # Verify the query was processed with rewrite
        call_args = mock_rag.retrieve_and_rerank.call_args
        assert call_args.kwargs["query"] == "什么是机器学习？"
        assert call_args.kwargs["use_rewrite"] is True

    def test_use_rewrite_with_continuation_session(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test query rewriting in continuation of existing session."""
        import asyncio
        from app.models.message import Message

        # Create session with history
        session = Session(
            title="Rewrite Continuation Session",
            user_id=test_user.id,
            model="glm-4",
        )
        db_session.add(session)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(session))

        # Add conversation history
        msg1 = Message(session_id=session.id, role="user", content="Tell me about Python")
        msg2 = Message(session_id=session.id, role="assistant", content="Python is a programming language...")
        db_session.add_all([msg1, msg2])
        asyncio.get_event_loop().run_until_complete(db_session.commit())

        # Create knowledge base
        kb = KnowledgeBase(
            name="Test KB Continuation",
            collection_name="test_kb_continuation",
            user_id=test_user.id,
        )
        db_session.add(kb)
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[])
            mock_rag.build_context = MagicMock(return_value="")
            mock_llm.chat = AsyncMock(return_value={
                "content": "Follow-up response",
                "usage": {"prompt_tokens": 20, "completion_tokens": 30},
            })

            # Continuation query with rewrite
            response = client.post(
                "/api/v1/chat",
                json={
                    "session_id": session.id,
                    "message": "What about its performance?",
                    "knowledge_base_ids": [kb.id],
                    "use_rag": True,
                    "use_rewrite": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK

        # Verify rewrite was used
        call_args = mock_rag.retrieve_and_rerank.call_args
        assert call_args.kwargs["use_rewrite"] is True


class TestQueryRewriteIntegration:
    """Integration tests for query rewrite functionality."""

    def test_rewrite_with_rag_service(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that query rewrite is properly integrated with RAG service."""
        import asyncio

        # Create knowledge bases
        kb1 = KnowledgeBase(
            name="Test KB Integration 1",
            collection_name="test_kb_integration_1",
            user_id=test_user.id,
        )
        kb2 = KnowledgeBase(
            name="Test KB Integration 2",
            collection_name="test_kb_integration_2",
            user_id=test_user.id,
        )
        db_session.add_all([kb1, kb2])
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb1))
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb2))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[
                {"document_id": 1, "chunk_id": 1, "content": "Result 1", "score": 0.9},
                {"document_id": 2, "chunk_id": 2, "content": "Result 2", "score": 0.85},
            ])
            mock_rag.build_context = MagicMock(return_value="Combined context")
            mock_rag.build_rag_prompt = MagicMock(return_value=[
                {"role": "system", "content": "Context"},
                {"role": "user", "content": "Query"},
            ])
            mock_llm.chat = AsyncMock(return_value={
                "content": "Integrated response",
                "usage": {"prompt_tokens": 30, "completion_tokens": 50},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "Complex query needing rewriting",
                    "knowledge_base_ids": [kb1.id, kb2.id],
                    "use_rag": True,
                    "use_rewrite": True,
                    "top_k": 5,
                    "score_threshold": 0.7,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["sources"]) == 2

        # Verify all parameters were passed correctly
        call_args = mock_rag.retrieve_and_rerank.call_args
        assert call_args.kwargs["use_rewrite"] is True
        assert call_args.kwargs["top_k"] == 5
        assert call_args.kwargs["score_threshold"] == 0.7
        assert kb1.id in call_args.kwargs["knowledge_base_ids"]
        assert kb2.id in call_args.kwargs["knowledge_base_ids"]
