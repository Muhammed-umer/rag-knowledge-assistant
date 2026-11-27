"""OpenRouter LLM Answer Generation Service"""
import asyncio
from typing import List, Dict, Any, Optional
import httpx
from app.core.config import settings
from app.core.logging import logger


class GenerationError(Exception):
    """Base exception for LLM generation operations."""
    pass


class GenerationConfigurationError(GenerationError):
    """Raised when OpenRouter API key or model configuration is missing."""
    pass


class GenerationModelUnavailableError(GenerationError):
    """Raised when the specified model is unavailable or sunset on OpenRouter."""
    pass


class OpenRouterGenerationService:
    """
    OpenRouter chat completion generation service.
    Uses standard OpenAI-compatible completions API with retry and backoff.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ):
        self.api_key = settings.OPENROUTER_API_KEY if api_key is None else api_key
        self.base_url = (base_url or settings.OPENROUTER_BASE_URL).rstrip("/")
        self.model = model or settings.OPENROUTER_MODEL
        self.temperature = temperature if temperature is not None else settings.GENERATION_TEMPERATURE
        self.max_tokens = max_tokens if max_tokens is not None else settings.MAX_OUTPUT_TOKENS

    def _ensure_configured(self) -> None:
        if not self.api_key or "your-openrouter" in self.api_key:
            raise GenerationConfigurationError(
                "OpenRouter API key is not configured. Please set OPENROUTER_API_KEY in backend/.env"
            )

    async def generate_completion(
        self,
        messages: List[Dict[str, str]],
        max_retries: int = 3,
        timeout: float = 60.0,
    ) -> str:
        """
        Calls OpenRouter Chat Completions API with exponential backoff on transient errors.
        """
        self._ensure_configured()

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8000",
            "X-Title": "RAG Knowledge Assistant",
        }

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

        logger.info(f"Dispatching chat completion to OpenRouter (model: {self.model}).")

        backoff = 1.5
        async with httpx.AsyncClient(timeout=timeout) as client:
            for attempt in range(max_retries):
                try:
                    response = await client.post(url, json=payload, headers=headers)

                    if response.status_code == 200:
                        data = response.json()
                        choices = data.get("choices", [])
                        if not choices:
                            raise GenerationError("OpenRouter returned an empty choices list.")

                        first_choice = choices[0]
                        message = first_choice.get("message", {})
                        content = message.get("content", "")

                        if not content or not content.strip():
                            raise GenerationError("OpenRouter model returned an empty text completion.")

                        logger.info(
                            f"Successfully generated answer with OpenRouter '{self.model}' "
                            f"({len(content)} characters)."
                        )
                        return content.strip()

                    elif response.status_code in [404, 400] and any(
                        err in response.text.lower()
                        for err in ["not found", "does not exist", "unsupported model", "unavailable"]
                    ):
                        logger.error(
                            f"Configured generation model '{self.model}' is unavailable on OpenRouter"
                        )
                        raise GenerationModelUnavailableError(
                            f"The configured generation model '{self.model}' is currently unavailable on OpenRouter. "
                            f"Please check OPENROUTER_MODEL in backend/.env."
                        )

                    elif response.status_code in [429, 500, 502, 503, 504]:
                        logger.warning(
                            f"OpenRouter transient error (HTTP {response.status_code}), "
                            f"retrying {attempt + 1}/{max_retries} in {backoff:.1f}s."
                        )
                        if attempt < max_retries - 1:
                            await asyncio.sleep(backoff)
                            backoff *= 2.0

                    else:
                        logger.error(f"OpenRouter generation failed (HTTP {response.status_code})")
                        raise GenerationError(
                            f"OpenRouter API request failed with status {response.status_code}"
                        )

                except httpx.TimeoutException as time_err:
                    logger.warning(
                        f"Timeout connecting to OpenRouter (attempt {attempt + 1}/{max_retries}): {type(time_err).__name__}"
                    )
                    if attempt == max_retries - 1:
                        raise GenerationError(f"OpenRouter request timed out after {timeout} seconds.") from time_err
                    await asyncio.sleep(backoff)
                    backoff *= 2.0

                except httpx.RequestError as req_err:
                    logger.warning(
                        f"Network error contacting OpenRouter (attempt {attempt + 1}/{max_retries}): {type(req_err).__name__}"
                    )
                    if attempt == max_retries - 1:
                        raise GenerationError(f"Network error contacting OpenRouter: {type(req_err).__name__}") from req_err
                    await asyncio.sleep(backoff)
                    backoff *= 2.0

        raise GenerationError(f"Failed to generate answer from OpenRouter after {max_retries} attempts.")


generation_service = OpenRouterGenerationService()
