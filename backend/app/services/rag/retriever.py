"""RAG Retriever service for vector search."""

from typing import Any

from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models

from app.config import settings


class RetrieverService:
    """Service for retrieving relevant documents from vector store."""

    def __init__(self, lazy: bool = False) -> None:
        """Initialize the retriever service.

        Args:
            lazy: If True, defer connection until first use
        """
        self._client = None
        self._initialized = False

        if not lazy:
            self._initialize()

    def _initialize(self) -> None:
        """Initialize the Qdrant client."""
        if self._initialized:
            return
        self._client = AsyncQdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
        )
        self._initialized = True

    @property
    def client(self) -> AsyncQdrantClient:
        """Get the Qdrant client, initializing if necessary."""
        if not self._initialized:
            self._initialize()
        return self._client

    async def create_collection(
        self,
        collection_name: str,
        vector_size: int = 1024,  # Zhipu embedding dimension
    ) -> bool:
        """Create a new collection in Qdrant."""
        try:
            await self.client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE,
                ),
            )
            return True
        except Exception as e:
            print(f"Error creating collection: {e}")
            return False

    async def delete_collection(self, collection_name: str) -> bool:
        """Delete a collection from Qdrant."""
        try:
            await self.client.delete_collection(collection_name)
            return True
        except Exception as e:
            print(f"Error deleting collection: {e}")
            return False

    async def upsert_vectors(
        self,
        collection_name: str,
        points: list[models.PointStruct],
    ) -> bool:
        """Upsert vectors into a collection."""
        try:
            await self.client.upsert(
                collection_name=collection_name,
                points=points,
            )
            return True
        except Exception as e:
            print(f"Error upserting vectors: {e}")
            return False

    async def delete_vectors(
        self,
        collection_name: str,
        document_id: int,
    ) -> bool:
        """Delete vectors for a document."""
        try:
            await self.client.delete(
                collection_name=collection_name,
                points_selector=models.FilterSelector(
                    filter=models.Filter(
                        must=[
                            models.FieldCondition(
                                key="document_id",
                                match=models.MatchValue(value=document_id),
                            )
                        ]
                    )
                ),
            )
            return True
        except Exception as e:
            print(f"Error deleting vectors: {e}")
            return False

    async def search(
        self,
        collection_name: str,
        query_vector: list[float],
        top_k: int = 5,
        score_threshold: float = 0.7,
    ) -> list[dict[str, Any]]:
        """Search for similar vectors."""
        try:
            results = await self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=top_k,
                score_threshold=score_threshold,
            )

            return [
                {
                    "id": str(result.id),
                    "score": result.score,
                    "payload": result.payload,
                }
                for result in results
            ]
        except Exception as e:
            print(f"Error searching vectors: {e}")
            return []

    async def hybrid_search(
        self,
        collection_name: str,
        query_vector: list[float],
        keywords: list[str],
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """Perform hybrid search (vector + keyword)."""
        try:
            # Combine vector search with keyword filtering
            results = await self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                query_filter=models.Filter(
                    should=[
                        models.FieldCondition(
                            key="content",
                            match=models.MatchText(text=keyword),
                        )
                        for keyword in keywords
                    ]
                ),
                limit=top_k,
            )

            return [
                {
                    "id": str(result.id),
                    "score": result.score,
                    "payload": result.payload,
                }
                for result in results
            ]
        except Exception as e:
            print(f"Error in hybrid search: {e}")
            return []

    async def multi_collection_search(
        self,
        collection_names: list[str],
        query_vector: list[float],
        top_k_per_collection: int = 5,
        score_threshold: float = 0.7,
        total_limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search across multiple collections and merge results.

        Args:
            collection_names: List of collection names to search
            query_vector: Query embedding vector
            top_k_per_collection: Number of results per collection
            score_threshold: Minimum similarity score
            total_limit: Optional limit on total merged results

        Returns:
            Merged and sorted list of results from all collections
        """
        import asyncio

        async def search_single_collection(collection_name: str) -> list[dict[str, Any]]:
            """Search a single collection."""
            try:
                results = await self.client.search(
                    collection_name=collection_name,
                    query_vector=query_vector,
                    limit=top_k_per_collection,
                    score_threshold=score_threshold,
                )
                return [
                    {
                        "id": str(result.id),
                        "score": result.score,
                        "payload": result.payload,
                        "collection": collection_name,
                    }
                    for result in results
                ]
            except Exception as e:
                print(f"Error searching collection {collection_name}: {e}")
                return []

        # Search all collections in parallel
        tasks = [search_single_collection(name) for name in collection_names]
        all_results = await asyncio.gather(*tasks)

        # Merge and sort by score
        merged: list[dict[str, Any]] = []
        for results in all_results:
            merged.extend(results)

        # Sort by score descending
        merged.sort(key=lambda x: x["score"], reverse=True)

        # Apply total limit if specified
        if total_limit:
            merged = merged[:total_limit]

        return merged

    async def collection_exists(self, collection_name: str) -> bool:
        """Check if a collection exists."""
        try:
            collections = await self.client.get_collections()
            return any(c.name == collection_name for c in collections.collections)
        except Exception:
            return False


# Singleton instance (lazy initialization)
retriever_service = RetrieverService(lazy=True)
