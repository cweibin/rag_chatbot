"""RAG service for retrieval-augmented generation."""

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.knowledge_base import KnowledgeBase
from app.services.llm.zhipu import zhipu_llm_service
from app.services.rag.retriever import retriever_service

logger = logging.getLogger(__name__)

# Prompt template for query rewriting
QUERY_REWRITE_PROMPT = """你是一个查询优化专家。请将用户的原始问题改写为更适合检索的形式。

要求：
1. 保持原问题的核心意图不变
2. 扩展同义词和相关术语
3. 补充必要的上下文信息
4. 生成3个不同角度的改写版本

原始问题：{query}

请以JSON数组格式返回改写后的问题，例如：
["改写版本1", "改写版本2", "改写版本3"]

只返回JSON数组，不要返回其他内容。"""

# Prompt template for intent switching detection
INTENT_SWITCH_PROMPT = """你是一个对话意图分析专家。请判断用户的当前问题是否与之前的对话主题相关。

之前的对话内容：
{history}

当前问题：{query}

请分析：
1. 当前问题是否是对之前话题的追问或延续？
2. 当前问题是否是一个全新的话题？

返回JSON格式：
{{
  "is_topic_switch": true/false,
  "confidence": 0.0-1.0,
  "reason": "简短说明判断理由"
}}

只返回JSON，不要返回其他内容。"""


class RAGService:
    """Service for RAG operations."""

    async def rewrite_query(
        self,
        query: str,
        num_rewrites: int = 3,
    ) -> list[str]:
        """
        Rewrite query to improve retrieval recall.

        Uses LLM to generate multiple reformulations of the query
        with synonyms and different phrasings.

        Args:
            query: Original user query
            num_rewrites: Number of rewrite versions to generate

        Returns:
            List of rewritten queries including original
        """
        import json

        try:
            response = await zhipu_llm_service.chat(
                messages=[
                    {"role": "user", "content": QUERY_REWRITE_PROMPT.format(query=query)}
                ],
                model=settings.zhipu_model,
                temperature=0.3,
                max_tokens=500,
            )

            content = response.get("content", "").strip()

            # Extract JSON array from response
            # Handle potential markdown code blocks
            if "```" in content:
                import re
                json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', content)
                if json_match:
                    content = json_match.group(1)

            rewrites = json.loads(content)

            if isinstance(rewrites, list) and len(rewrites) > 0:
                # Ensure we have the requested number of rewrites
                rewrites = rewrites[:num_rewrites]
                # Always include original query
                return [query] + rewrites

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse rewrite response: {e}")
        except Exception as e:
            logger.warning(f"Query rewrite failed: {e}")

        # Return original query if rewrite fails
        return [query]

    async def detect_topic_switch(
        self,
        query: str,
        conversation_history: list[dict[str, str]],
        threshold: float = 0.7,
    ) -> dict[str, Any]:
        """
        Detect if the user has switched to a new topic.

        Args:
            query: Current user query
            conversation_history: List of previous messages [{"role": "user/assistant", "content": "..."}]
            threshold: Confidence threshold for topic switch detection

        Returns:
            Dictionary with:
                - is_topic_switch: bool
                - confidence: float
                - reason: str
        """
        import json
        import re

        if not conversation_history:
            return {
                "is_topic_switch": False,
                "confidence": 1.0,
                "reason": "No conversation history",
            }

        # Build history summary (last 5 messages)
        history_text = "\n".join([
            f"{msg['role']}: {msg['content'][:200]}"
            for msg in conversation_history[-5:]
        ])

        try:
            response = await zhipu_llm_service.chat(
                messages=[
                    {"role": "user", "content": INTENT_SWITCH_PROMPT.format(
                        history=history_text,
                        query=query
                    )}
                ],
                model=settings.zhipu_model,
                temperature=0.1,
                max_tokens=200,
            )

            content = response.get("content", "").strip()

            # Extract JSON from response
            if "```" in content:
                json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', content)
                if json_match:
                    content = json_match.group(1)

            result = json.loads(content)

            # Validate result
            is_switch = result.get("is_topic_switch", False)
            confidence = float(result.get("confidence", 0.5))

            # Apply threshold
            if confidence < threshold:
                is_switch = not is_switch  # Flip if confidence is low

            return {
                "is_topic_switch": is_switch,
                "confidence": confidence,
                "reason": result.get("reason", "No reason provided"),
            }

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse intent detection response: {e}")
        except Exception as e:
            logger.warning(f"Intent detection failed: {e}")

        # Default to no switch if detection fails
        return {
            "is_topic_switch": False,
            "confidence": 0.0,
            "reason": f"Detection failed: {str(e) if 'e' in dir() else 'Unknown error'}",
        }

    async def retrieve(
        self,
        db: AsyncSession,
        query: str,
        knowledge_base_ids: list[int],
        top_k: int = 5,
        score_threshold: float = 0.7,
        use_rewrite: bool = False,
    ) -> list[dict[str, Any]]:
        """
        Retrieve relevant documents from knowledge bases.

        Args:
            db: Database session
            query: User query
            knowledge_base_ids: List of knowledge base IDs to search
            top_k: Number of documents to retrieve per knowledge base
            score_threshold: Minimum similarity score
            use_rewrite: Whether to use query rewriting for better recall

        Returns:
            List of retrieved documents with content and metadata
        """
        if not knowledge_base_ids:
            return []

        # Get knowledge base collection names
        result = await db.execute(
            select(KnowledgeBase.id, KnowledgeBase.collection_name).where(
                KnowledgeBase.id.in_(knowledge_base_ids)
            )
        )
        kbs = result.all()

        if not kbs:
            logger.warning(f"No knowledge bases found for IDs: {knowledge_base_ids}")
            return []

        # Build collection names
        collection_names = [
            f"{settings.qdrant_collection_prefix}_{kb.id}"
            for kb in kbs
        ]

        # Optionally rewrite query for better recall
        queries = [query]
        if use_rewrite:
            queries = await self.rewrite_query(query)
            logger.info(f"Query rewritten: {query} -> {queries}")

        # Generate embeddings for all queries
        try:
            embeddings = await zhipu_llm_service.embed(queries)
        except Exception as e:
            logger.error(f"Failed to generate query embedding: {e}")
            return []

        # Collect all results with deduplication
        all_results: dict[str, dict[str, Any]] = {}

        for query_vector in embeddings:
            # Search across all collections
            results = await retriever_service.multi_collection_search(
                collection_names=collection_names,
                query_vector=query_vector,
                top_k_per_collection=top_k,
                score_threshold=score_threshold,
                total_limit=top_k * len(knowledge_base_ids),
            )

            # Merge results, keeping highest score for each chunk
            for item in results:
                payload = item.get("payload", {})
                chunk_id = payload.get("chunk_id")
                if chunk_id:
                    chunk_key = f"{item.get('collection')}_{chunk_id}"
                    if chunk_key not in all_results or item.get("score", 0) > all_results[chunk_key].get("score", 0):
                        all_results[chunk_key] = {
                            "chunk_id": chunk_id,
                            "document_id": payload.get("document_id"),
                            "content": payload.get("content"),
                            "chunk_index": payload.get("chunk_index"),
                            "score": item.get("score"),
                            "collection": item.get("collection"),
                        }

        # Sort by score and return
        enriched_results = list(all_results.values())
        enriched_results.sort(key=lambda x: x.get("score", 0), reverse=True)

        return enriched_results

    async def retrieve_and_rerank(
        self,
        db: AsyncSession,
        query: str,
        knowledge_base_ids: list[int],
        top_k: int = 5,
        score_threshold: float = 0.7,
        rerank_top_k: int = 3,
        use_rewrite: bool = False,
    ) -> list[dict[str, Any]]:
        """
        Retrieve and rerank documents.

        Args:
            db: Database session
            query: User query
            knowledge_base_ids: List of knowledge base IDs
            top_k: Initial retrieval count per KB
            score_threshold: Minimum similarity score
            rerank_top_k: Number of documents after reranking
            use_rewrite: Whether to use query rewriting

        Returns:
            Reranked list of documents
        """
        # Initial retrieval
        results = await self.retrieve(
            db=db,
            query=query,
            knowledge_base_ids=knowledge_base_ids,
            top_k=top_k,
            score_threshold=score_threshold,
            use_rewrite=use_rewrite,
        )

        if not results:
            return []

        # TODO: Implement actual reranking with a rerank model
        # For now, just return top results sorted by score
        results.sort(key=lambda x: x.get("score", 0), reverse=True)
        return results[:rerank_top_k]

    def build_context(
        self,
        retrieved_docs: list[dict[str, Any]],
        max_context_length: int = 4000,
    ) -> str:
        """
        Build context string from retrieved documents.

        Args:
            retrieved_docs: List of retrieved documents
            max_context_length: Maximum context length in characters

        Returns:
            Context string for LLM prompt
        """
        if not retrieved_docs:
            return ""

        context_parts = []
        total_length = 0

        for i, doc in enumerate(retrieved_docs, 1):
            content = doc.get("content", "")
            doc_id = doc.get("document_id", "unknown")
            score = doc.get("score", 0)

            part = f"[文档{i}] (来源: {doc_id}, 相关度: {score:.2f})\n{content}\n"

            if total_length + len(part) > max_context_length:
                break

            context_parts.append(part)
            total_length += len(part)

        return "\n".join(context_parts)

    def build_rag_prompt(
        self,
        query: str,
        context: str,
        system_prompt: str | None = None,
    ) -> list[dict[str, str]]:
        """
        Build RAG prompt with context.

        Args:
            query: User query
            context: Retrieved context
            system_prompt: Optional custom system prompt

        Returns:
            List of messages for LLM
        """
        default_system = """你是一个专业的知识库问答助手。请根据提供的参考资料回答用户问题。

要求：
1. 仅基于提供的参考资料回答问题，不要编造信息
2. 如果参考资料中没有相关信息，请诚实告知
3. 回答要准确、简洁、有条理
4. 在回答末尾标注引用的文档编号"""

        messages = [
            {"role": "system", "content": system_prompt or default_system},
        ]

        if context:
            messages.append({
                "role": "user",
                "content": f"参考资料：\n{context}\n\n用户问题：{query}",
            })
        else:
            messages.append({
                "role": "user",
                "content": query,
            })

        return messages


# Singleton instance
rag_service = RAGService()
