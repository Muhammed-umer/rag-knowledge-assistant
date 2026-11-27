"""Unit tests for Gemini embedding service"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.embedding_service import (
    GeminiEmbeddingService,
    EmbeddingConfigurationError,
    EmbeddingDimensionMismatchError,
    EmbeddingError,
)


@pytest.mark.asyncio
async def test_unconfigured_embedding_service_raises():
    service = GeminiEmbeddingService(api_key="")
    with pytest.raises(EmbeddingConfigurationError):
        await service.generate_chunk_embeddings(["test chunk"])

    with pytest.raises(EmbeddingConfigurationError):
        await service.generate_query_embedding("test query")


@pytest.mark.asyncio
async def test_empty_query_raises_error():
    service = GeminiEmbeddingService(api_key="valid-dummy-key")
    with pytest.raises(EmbeddingError) as exc_info:
        await service.generate_query_embedding("   ")
    assert "empty query" in str(exc_info.value)


@pytest.mark.asyncio
async def test_dimension_mismatch_detection():
    service = GeminiEmbeddingService(
        api_key="valid-dummy-key",
        expected_dimension=768,
    )

    # Mock response with wrong dimension (e.g. 512 instead of 768)
    fake_response = MagicMock()
    fake_response.status_code = 200
    fake_response.json.return_value = {
        "embeddings": [{"values": [0.1] * 512}]
    }

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = fake_response
        with pytest.raises(EmbeddingDimensionMismatchError) as exc_info:
            await service.generate_chunk_embeddings(["Chunk of text"])
        assert "Dimension mismatch" in str(exc_info.value)
        assert "512" in str(exc_info.value)
        assert "768" in str(exc_info.value)


@pytest.mark.asyncio
async def test_successful_embedding_generation():
    service = GeminiEmbeddingService(
        api_key="valid-dummy-key",
        expected_dimension=768,
    )

    fake_response = MagicMock()
    fake_response.status_code = 200
    fake_response.json.return_value = {
        "embeddings": [
            {"values": [0.05] * 768},
            {"values": [-0.05] * 768},
        ]
    }

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = fake_response
        vectors = await service.generate_chunk_embeddings(["Chunk 1", "Chunk 2"])
        assert len(vectors) == 2
        assert len(vectors[0]) == 768
        assert len(vectors[1]) == 768
        request_url = mock_post.call_args.args[0]
        assert "valid-dummy-key" not in request_url
        assert mock_post.call_args.kwargs["headers"]["x-goog-api-key"] == "valid-dummy-key"


@pytest.mark.asyncio
async def test_gemini_rate_limit_retry_and_safe_failure():
    service = GeminiEmbeddingService(api_key="fixture-key")
    rate_limit = MagicMock(status_code=429)
    rejected = MagicMock(status_code=401, text="private provider body")
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, side_effect=[rate_limit, rejected]) as post, \
         patch("app.services.embedding_service.asyncio.sleep", new_callable=AsyncMock) as sleep:
        with pytest.raises(EmbeddingError, match="HTTP 401") as failure:
            await service.generate_query_embedding("Test question")
    assert "private provider body" not in str(failure.value)
    assert post.await_count == 2
    sleep.assert_awaited_once_with(1.0)
