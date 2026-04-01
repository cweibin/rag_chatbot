"""RAG Generator service for LLM-based response generation."""

import json
from typing import Any, AsyncGenerator

from app.config import settings
from app.services.llm.zhipu import ZhipuLLMService


class GeneratorService:
    """Service for generating responses using LLM."""

    def __init__(self) -> None:
        """Initialize the generator service."""
        self.llm_service = ZhipuLLMService()

    def build_rag_prompt(
        self,
        query: str,
        context_docs: list[dict[str, Any]],
        system_prompt: str | None = None,
    ) -> list[dict[str, str]]:
        """
        Build a RAG prompt with context.

        Args:
            query: User's question
            context_docs: Retrieved context documents
            system_prompt: Optional system prompt

        Returns:
            List of messages for the LLM
        """
        # Build context string
        context_parts = []
        for i, doc in enumerate(context_docs, 1):
            content = doc.get("content", doc.get("payload", {}).get("content", ""))
            source = doc.get("payload", {}).get("source", f"Document {i}")
            context_parts.append(f"[Source {i}: {source}]\n{content}")

        context_str = "\n\n".join(context_parts) if context_parts else "No relevant context found."

        # Default system prompt
        if system_prompt is None:
            system_prompt = (
                "You are a helpful AI assistant. "
                "Use the provided context to answer the user's question accurately. "
                "If the context doesn't contain enough information, "
                "say so and provide your best knowledge. "
                "Always cite your sources when using information from the context."
            )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Context:\n{context_str}\n\nQuestion: {query}"},
        ]

        return messages

    async def generate(
        self,
        query: str,
        context_docs: list[dict[str, Any]],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        system_prompt: str | None = None,
        chat_history: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """
        Generate a response using the LLM.

        Args:
            query: User's question
            context_docs: Retrieved context documents
            model: Model to use
            temperature: Generation temperature
            max_tokens: Maximum tokens to generate
            system_prompt: Optional system prompt
            chat_history: Optional chat history

        Returns:
            Generated response with metadata
        """
        messages = self.build_rag_prompt(query, context_docs, system_prompt)

        # Add chat history if provided
        if chat_history:
            # Insert history before the current query
            full_messages = [messages[0]]  # System prompt
            full_messages.extend(chat_history)  # History
            full_messages.append(messages[1])  # Current query
            messages = full_messages

        response = await self.llm_service.chat(
            messages=messages,
            model=model or settings.zhipu_model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return {
            "content": response.get("content", ""),
            "model": response.get("model"),
            "usage": response.get("usage", {}),
            "sources": [
                doc.get("payload", {}).get("source", f"Document {i}")
                for i, doc in enumerate(context_docs, 1)
            ],
        }

    async def generate_stream(
        self,
        query: str,
        context_docs: list[dict[str, Any]],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        system_prompt: str | None = None,
        chat_history: list[dict[str, str]] | None = None,
    ) -> AsyncGenerator[str, None]:
        """
        Generate a streaming response.

        Args:
            Same as generate()

        Yields:
            Chunks of the generated response
        """
        messages = self.build_rag_prompt(query, context_docs, system_prompt)

        if chat_history:
            full_messages = [messages[0]]
            full_messages.extend(chat_history)
            full_messages.append(messages[1])
            messages = full_messages

        async for chunk in self.llm_service.chat_stream(
            messages=messages,
            model=model or settings.zhipu_model,
            temperature=temperature,
            max_tokens=max_tokens,
        ):
            yield chunk


# Singleton instance
generator_service = GeneratorService()
