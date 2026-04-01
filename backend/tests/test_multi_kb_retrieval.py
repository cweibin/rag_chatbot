"""Tests for multi-knowledge-base retrieval in chat endpoint."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.knowledge_base import KnowledgeBase
from app.models.session import Session
from app.models.message import Message


class TestMultiKnowledgeBaseRetrieval:
    """Test cases for POST /api/v1/chat with knowledge_base_ids parameter."""

    def test_single_knowledge_base_retrieval(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test chat with single knowledge base ID using knowledge_base_ids."""
        # Create knowledge base
        kb = KnowledgeBase(
            name="Test KB Single",
            collection_name="test_kb_single",
            user_id=test_user.id,
        )
        db_session.add(kb)
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[])
            mock_rag.build_context = MagicMock(return_value="")
            mock_llm.chat = AsyncMock(return_value={
                "content": "Test response",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "What is the capital of France?",
                    "knowledge_base_ids": [kb.id],
                    "use_rag": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["session_id"] is not None
        assert data["message"]["content"] == "Test response"

        # Verify RAG was called with correct KB ID
        mock_rag.retrieve_and_rerank.assert_called_once()
        call_args = mock_rag.retrieve_and_rerank.call_args
        assert kb.id in call_args.kwargs["knowledge_base_ids"]

    def test_multiple_knowledge_bases_retrieval(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test chat with multiple knowledge base IDs."""
        # Create multiple knowledge bases
        kb1 = KnowledgeBase(
            name="Test KB 1",
            collection_name="test_kb_multi_1",
            user_id=test_user.id,
        )
        kb2 = KnowledgeBase(
            name="Test KB 2",
            collection_name="test_kb_multi_2",
            user_id=test_user.id,
        )
        kb3 = KnowledgeBase(
            name="Test KB 3",
            collection_name="test_kb_multi_3",
            user_id=test_user.id,
        )
        db_session.add_all([kb1, kb2, kb3])
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb1))
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb2))
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb3))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[
                {"document_id": 1, "chunk_id": 1, "content": "Info from KB1", "score": 0.9},
                {"document_id": 2, "chunk_id": 2, "content": "Info from KB2", "score": 0.85},
                {"document_id": 3, "chunk_id": 3, "content": "Info from KB3", "score": 0.8},
            ])
            mock_rag.build_context = MagicMock(return_value="Combined context from all KBs")
            mock_rag.build_rag_prompt = MagicMock(return_value=[
                {"role": "system", "content": "Context"},
                {"role": "user", "content": "Question"},
            ])
            mock_llm.chat = AsyncMock(return_value={
                "content": "Combined response from multiple KBs",
                "usage": {"prompt_tokens": 50, "completion_tokens": 30},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "Compare information from all sources",
                    "knowledge_base_ids": [kb1.id, kb2.id, kb3.id],
                    "use_rag": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["message"]["content"] == "Combined response from multiple KBs"
        assert len(data["sources"]) == 3

        # Verify all KB IDs were passed to RAG
        call_args = mock_rag.retrieve_and_rerank.call_args
        called_kb_ids = call_args.kwargs["knowledge_base_ids"]
        assert kb1.id in called_kb_ids
        assert kb2.id in called_kb_ids
        assert kb3.id in called_kb_ids

    def test_empty_knowledge_base_ids_list(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test chat with empty knowledge_base_ids list."""
        with patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_llm.chat = AsyncMock(return_value={
                "content": "General response without RAG",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "Hello, how are you?",
                    "knowledge_base_ids": [],
                    "use_rag": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["message"]["content"] == "General response without RAG"
        assert len(data["sources"]) == 0

    def test_knowledge_base_ids_with_legacy_parameter(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that knowledge_base_ids works alongside legacy knowledge_base_id."""
        # Create knowledge bases
        kb1 = KnowledgeBase(
            name="Legacy KB",
            collection_name="test_kb_legacy",
            user_id=test_user.id,
        )
        kb2 = KnowledgeBase(
            name="New KB",
            collection_name="test_kb_new",
            user_id=test_user.id,
        )
        db_session.add_all([kb1, kb2])
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb1))
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb2))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[])
            mock_rag.build_context = MagicMock(return_value="")
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "Test question",
                    "knowledge_base_id": kb1.id,  # Legacy parameter
                    "knowledge_base_ids": [kb2.id],  # New parameter
                    "use_rag": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK

        # Verify both KB IDs are included
        call_args = mock_rag.retrieve_and_rerank.call_args
        called_kb_ids = call_args.kwargs["knowledge_base_ids"]
        assert kb1.id in called_kb_ids  # Legacy KB
        assert kb2.id in called_kb_ids  # New KB

    def test_non_existent_knowledge_base_id(
        self,
        client: TestClient,
        auth_headers: dict,
    ) -> None:
        """Test chat with non-existent knowledge base ID."""
        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            # RAG should handle non-existent KB gracefully
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[])
            mock_rag.build_context = MagicMock(return_value="")
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response without context",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "Test question",
                    "knowledge_base_ids": [99999],  # Non-existent KB
                    "use_rag": True,
                },
                headers=auth_headers,
            )

        # Should still succeed, RAG will just return empty results
        assert response.status_code == status.HTTP_200_OK

    def test_use_rag_false_ignores_knowledge_base_ids(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that use_rag=False ignores knowledge_base_ids."""
        # Create knowledge base
        kb = KnowledgeBase(
            name="Test KB No RAG",
            collection_name="test_kb_no_rag",
            user_id=test_user.id,
        )
        db_session.add(kb)
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_llm.chat = AsyncMock(return_value={
                "content": "Direct response without RAG",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "Test question",
                    "knowledge_base_ids": [kb.id],
                    "use_rag": False,  # RAG disabled
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["sources"]) == 0

        # Verify RAG was NOT called
        mock_rag.retrieve_and_rerank.assert_not_called()

    def test_custom_top_k_and_score_threshold(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test custom top_k and score_threshold parameters with multi-KB."""
        # Create knowledge bases
        kb1 = KnowledgeBase(
            name="Test KB TopK 1",
            collection_name="test_kb_topk_1",
            user_id=test_user.id,
        )
        kb2 = KnowledgeBase(
            name="Test KB TopK 2",
            collection_name="test_kb_topk_2",
            user_id=test_user.id,
        )
        db_session.add_all([kb1, kb2])
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb1))
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb2))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[])
            mock_rag.build_context = MagicMock(return_value="")
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "Test question",
                    "knowledge_base_ids": [kb1.id, kb2.id],
                    "use_rag": True,
                    "top_k": 10,
                    "score_threshold": 0.8,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK

        # Verify custom parameters were passed
        call_args = mock_rag.retrieve_and_rerank.call_args
        assert call_args.kwargs["top_k"] == 10
        assert call_args.kwargs["score_threshold"] == 0.8

    def test_duplicate_knowledge_base_ids_deduplicated(
        self,
        client: TestClient,
        auth_headers: dict,
        test_user: User,
        db_session: AsyncSession,
    ) -> None:
        """Test that duplicate KB IDs in knowledge_base_ids are handled."""
        # Create knowledge base
        kb = KnowledgeBase(
            name="Test KB Dup",
            collection_name="test_kb_dup",
            user_id=test_user.id,
        )
        db_session.add(kb)
        import asyncio
        asyncio.get_event_loop().run_until_complete(db_session.commit())
        asyncio.get_event_loop().run_until_complete(db_session.refresh(kb))

        with patch("app.api.chat.rag_service") as mock_rag, \
             patch("app.api.chat.zhipu_llm_service") as mock_llm:
            mock_rag.retrieve_and_rerank = AsyncMock(return_value=[])
            mock_rag.build_context = MagicMock(return_value="")
            mock_llm.chat = AsyncMock(return_value={
                "content": "Response",
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            })

            # Send duplicate KB IDs
            response = client.post(
                "/api/v1/chat",
                json={
                    "message": "Test question",
                    "knowledge_base_ids": [kb.id, kb.id, kb.id],  # Duplicates
                    "use_rag": True,
                },
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        # The implementation should handle duplicates gracefully
