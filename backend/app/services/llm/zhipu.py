"""Zhipu AI LLM service implementation."""

import json
from typing import Any, AsyncGenerator

import httpx
from zhipuai import ZhipuAI

from app.config import settings
from app.core.exceptions import ExternalServiceException
from app.services.llm.base import BaseLLMService


class ZhipuLLMService(BaseLLMService):
    """Zhipu AI LLM service implementation."""

    def __init__(self) -> None:
        """Initialize Zhipu AI client."""
        self.client = ZhipuAI(api_key=settings.zhipu_api_key)
        self.default_model = settings.zhipu_model
        self.default_embedding_model = settings.zhipu_embedding_model
        self.base_url = "https://open.bigmodel.cn/api/paas/v4"

    async def chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """
        Send a chat completion request to Zhipu AI.

        Args:
            messages: List of chat messages
            model: Model to use (default: glm-4)
            temperature: Generation temperature
            max_tokens: Maximum tokens to generate

        Returns:
            Response with content, model, usage, etc.
        """
        try:
            response = self.client.chat.completions.create(
                model=model or self.default_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )

            choice = response.choices[0]

            return {
                "content": choice.message.content,
                "role": choice.message.role,
                "model": response.model,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                },
                "finish_reason": choice.finish_reason,
            }
        except Exception as e:
            raise ExternalServiceException("Zhipu AI", str(e))

    async def chat_stream(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """
        Send a streaming chat completion request to Zhipu AI.

        Args:
            messages: List of chat messages
            model: Model to use
            temperature: Generation temperature
            max_tokens: Maximum tokens to generate

        Yields:
            Chunks of the generated response
        """
        try:
            response = self.client.chat.completions.create(
                model=model or self.default_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs,
            )

            for chunk in response:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            raise ExternalServiceException("Zhipu AI", str(e))

    async def embed(
        self,
        texts: list[str],
        model: str | None = None,
    ) -> list[list[float]]:
        """
        Generate embeddings using Zhipu AI.

        Args:
            texts: List of texts to embed
            model: Embedding model to use

        Returns:
            List of embedding vectors
        """
        try:
            response = self.client.embeddings.create(
                model=model or self.default_embedding_model,
                input=texts,
            )

            return [item.embedding for item in response.data]
        except Exception as e:
            raise ExternalServiceException("Zhipu AI Embedding", str(e))

    async def count_tokens(
        self,
        text: str,
        model: str | None = None,
    ) -> int:
        """
        Count tokens in text.

        Note: Zhipu AI doesn't have a dedicated token counting API,
        so this is an approximation.

        Args:
            text: Text to count tokens for
            model: Model to use (not used for approximation)

        Returns:
            Approximate number of tokens
        """
        # Rough approximation: ~1.5 tokens per Chinese character,
        # ~4 characters per English word
        import re

        # Count Chinese characters
        chinese_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
        # Count English words
        english_words = len(re.findall(r"\b[a-zA-Z]+\b", text))
        # Count other characters
        other_chars = len(text) - chinese_chars - sum(len(w) for w in re.findall(r"\b[a-zA-Z]+\b", text))

        return int(chinese_chars * 1.5 + english_words * 1.3 + other_chars * 0.5)

    async def async_chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> dict[str, Any]:
        """
        Async chat completion using httpx.

        This method uses direct HTTP calls for better async support.
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.zhipu_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model or self.default_model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
                timeout=60.0,
            )
            response.raise_for_status()
            data = response.json()

            choice = data["choices"][0]
            return {
                "content": choice["message"]["content"],
                "role": choice["message"]["role"],
                "model": data["model"],
                "usage": data["usage"],
                "finish_reason": choice["finish_reason"],
            }


# Singleton instance
zhipu_llm_service = ZhipuLLMService()
