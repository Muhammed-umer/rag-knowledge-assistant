"""Google Gemini Embedding Service"""
import asyncio
from typing import List, Optional
import httpx
from app.core.config import settings
from app.core.logging import logger


class EmbeddingError(Exception):
    """Base exception for embedding operations."""
    pass


class EmbeddingConfigurationError(EmbeddingError):
    """Raised when Gemini API key or model configuration is missing."""
    pass


class EmbeddingDimensionMismatchError(EmbeddingError):
    """Raised when the returned embedding dimension does not match pgvector column."""
    pass


class GeminiEmbeddingService:
    """
    Asynchronous embedding service for Google Gemini API.
    Uses batchEmbedContents for high throughput and handles rate limiting.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        expected_dimension: Optional[int] = None,
        max_batch_size: int = 50,
    ):
        self.api_key = settings.GEMINI_API_KEY if api_key is None else api_key
        self.model = model or settings.GEMINI_EMBEDDING_MODEL
        # Normalize model string (strip 'models/' if needed for endpoint or keep consistent)
        self.normalized_model = self.model if self.model.startswith("models/") else f"models/{self.model}"
        self.expected_dimension = expected_dimension or settings.EMBEDDING_DIMENSION
        self.max_batch_size = max_batch_size
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"

    def _ensure_configured(self) -> None:
        if not self.api_key or "your-gemini" in self.api_key:
            raise EmbeddingConfigurationError(
                "Gemini API key is not configured. Please set GEMINI_API_KEY in backend/.env"
            )

    async def generate_chunk_embeddings(
        self, texts: List[str], task_type: str = "RETRIEVAL_DOCUMENT"
    ) -> List[List[float]]:
        """
        Generates embeddings for a list of document chunk texts using batching.
        Uses task_type='RETRIEVAL_DOCUMENT' by default for indexing knowledge chunks.
        """
        self._ensure_configured()
        if not texts:
            return []

        all_embeddings: List[List[float]] = []

        # Process in batches
        for i in range(0, len(texts), self.max_batch_size):
            batch = texts[i : i + self.max_batch_size]
            batch_embeddings = await self._embed_batch_with_retry(batch, task_type=task_type)
            all_embeddings.extend(batch_embeddings)

        logger.info(
            f"Successfully generated {len(all_embeddings)} embeddings using '{self.normalized_model}'."
        )
        return all_embeddings

    async def generate_query_embedding(
        self, query: str, task_type: str = "RETRIEVAL_QUERY"
    ) -> List[float]:
        """
        Generates a single query embedding using task_type='RETRIEVAL_QUERY'.
        """
        self._ensure_configured()
        cleaned_query = query.strip()
        if not cleaned_query:
            raise EmbeddingError("Cannot generate embedding for empty query.")

        results = await self._embed_batch_with_retry([cleaned_query], task_type=task_type)
        if not results:
            raise EmbeddingError("No embedding was returned for query.")
        return results[0]

    async def _embed_batch_with_retry(
        self, texts: List[str], task_type: str, max_retries: int = 3
    ) -> List[List[float]]:
        """
        Invokes batchEmbedContents endpoint with exponential backoff on 429/503.
        """
        url = f"{self.base_url}/{self.normalized_model}:batchEmbedContents"

        requests_payload = [
            {
                "model": self.normalized_model,
                "content": {"parts": [{"text": text}]},
                "taskType": task_type,
                "outputDimensionality": self.expected_dimension,
            }
            for text in texts
        ]

        payload = {"requests": requests_payload}

        backoff = 1.0
        async with httpx.AsyncClient(timeout=30.0) as client:
            for attempt in range(max_retries):
                try:
                    response = await client.post(url, json=payload, headers={"x-goog-api-key": self.api_key})

                    if response.status_code == 200:
                        data = response.json()
                        raw_embeddings = data.get("embeddings", [])
                        embeddings_list: List[List[float]] = []

                        for idx, item in enumerate(raw_embeddings):
                            values = item.get("values", [])
                            actual_dim = len(values)
                            if actual_dim != self.expected_dimension:
                                raise EmbeddingDimensionMismatchError(
                                    f"Dimension mismatch for item {idx}: model returned {actual_dim} "
                                    f"dimensions, expected {self.expected_dimension} for pgvector."
                                )
                            embeddings_list.append(values)

                        return embeddings_list

                    elif response.status_code in [429, 500, 503]:
                        logger.warning(
                            f"Gemini API rate-limit/transient error (HTTP {response.status_code}), "
                            f"retry {attempt + 1}/{max_retries} in {backoff:.1f}s."
                        )
                        if attempt < max_retries - 1:
                            await asyncio.sleep(backoff)
                            backoff *= 2.0
                    else:
                        logger.error(f"Gemini API error (HTTP {response.status_code})")
                        raise EmbeddingError(
                            f"Gemini embedding API failed with HTTP {response.status_code}"
                        )

                except httpx.RequestError as req_err:
                    logger.warning(
                        f"Network error contacting Gemini API (attempt {attempt + 1}/{max_retries}): {type(req_err).__name__}"
                    )
                    if attempt == max_retries - 1:
                        raise EmbeddingError(f"Network error contacting Gemini API: {type(req_err).__name__}") from req_err
                    await asyncio.sleep(backoff)
                    backoff *= 2.0

        raise EmbeddingError(f"Failed to generate embeddings after {max_retries} attempts.")


# Singleton default service instance
embedding_service = GeminiEmbeddingService()
