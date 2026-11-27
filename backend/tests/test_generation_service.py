"""Unit tests for OpenRouter generation service"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.generation_service import (
    OpenRouterGenerationService,
    GenerationConfigurationError,
    GenerationModelUnavailableError,
    GenerationError,
)


@pytest.mark.asyncio
async def test_unconfigured_openrouter_raises():
    service = OpenRouterGenerationService(api_key="")
    with pytest.raises(GenerationConfigurationError):
        await service.generate_completion([{"role": "user", "content": "Hi"}])


@pytest.mark.asyncio
async def test_successful_openrouter_completion():
    service = OpenRouterGenerationService(api_key="valid-dummy-key")

    fake_response = MagicMock()
    fake_response.status_code = 200
    fake_response.json.return_value = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "The system uses pgvector for semantic search.",
                }
            }
        ]
    }

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = fake_response
        result = await service.generate_completion([{"role": "user", "content": "Query"}])
        assert "The system uses pgvector" in result


@pytest.mark.asyncio
async def test_openrouter_empty_response_raises():
    service = OpenRouterGenerationService(api_key="valid-dummy-key")

    fake_response = MagicMock()
    fake_response.status_code = 200
    fake_response.json.return_value = {"choices": [{"message": {"content": "   "}}]}

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = fake_response
        with pytest.raises(GenerationError) as exc_info:
            await service.generate_completion([{"role": "user", "content": "Query"}])
        assert "empty text completion" in str(exc_info.value)


@pytest.mark.asyncio
async def test_openrouter_model_unavailable_error():
    service = OpenRouterGenerationService(api_key="valid-dummy-key", model="non-existent/model")

    fake_response = MagicMock()
    fake_response.status_code = 404
    fake_response.text = '{"error": {"message": "Model not found"}}'

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = fake_response
        with pytest.raises(GenerationModelUnavailableError) as exc_info:
            await service.generate_completion([{"role": "user", "content": "Query"}])
        assert "currently unavailable on OpenRouter" in str(exc_info.value)
