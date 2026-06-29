"""
Anthropic Claude provider implementation.
"""

from __future__ import annotations

import json
from typing import Any, AsyncIterator, Optional

from anthropic import AsyncAnthropic
from anthropic import (
    APIError,
    APITimeoutError,
    RateLimitError,
    AuthenticationError,
)
from loguru import logger
from pydantic import BaseModel

from app.core.exceptions import LLMTimeoutError
from app.services.llm.base import LLMConfig, LLMProvider


class AnthropicProvider(LLMProvider):
    """LLM provider backed by Anthropic's Claude API."""

    def __init__(self, config: LLMConfig) -> None:
        super().__init__(config)
        client_kwargs: dict[str, Any] = {
            "timeout": config.timeout,
        }
        if config.api_key:
            client_kwargs["api_key"] = config.api_key
        self._client = AsyncAnthropic(**client_kwargs)

    # ── Core API ────────────────────────────────────────────────────────────

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Optional[type[BaseModel]] = None,
        **kwargs,
    ) -> str | BaseModel:
        merged = {**self._default_params(), **kwargs}

        try:
            resp = await self._client.messages.create(
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
                **merged,
            )
        except APITimeoutError:
            raise LLMTimeoutError(
                f"Anthropic request timed out after {self.config.timeout}s"
            )
        except RateLimitError as exc:
            logger.warning("Anthropic rate limit hit: {}", exc)
            raise
        except AuthenticationError as exc:
            logger.error("Anthropic authentication failed: {}", exc)
            raise
        except APIError as exc:
            logger.error("Anthropic API error: {} - {}", exc.status_code, exc.message)
            raise

        text = self._extract_text(resp)

        if response_model is not None:
            return self._parse_structured(text, response_model)
        return text

    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs,
    ) -> AsyncIterator[str]:
        merged = {**self._default_params(), **kwargs}
        merged["stream"] = True

        try:
            async with self._client.messages.stream(
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
                **merged,
            ) as stream:
                async for text in stream.text_stream:
                    yield text
        except APITimeoutError:
            raise LLMTimeoutError(
                f"Anthropic stream timed out after {self.config.timeout}s"
            )
        except (RateLimitError, AuthenticationError, APIError) as exc:
            logger.error("Anthropic stream error: {}", exc)
            raise

    async def get_embedding(self, text: str) -> list[float]:
        raise NotImplementedError(
            "Anthropic does not provide an embedding API. "
            "Use an alternative provider (e.g. OpenAI) for embeddings."
        )

    # ── Internals ───────────────────────────────────────────────────────────

    def _default_params(self) -> dict[str, Any]:
        return {
            "model": self.config.model,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }

    @staticmethod
    def _extract_text(resp: Any) -> str:
        """Pull the text content from an Anthropic message response."""
        for block in resp.content:
            if block.type == "text":
                return block.text
        return ""

    @staticmethod
    def _parse_structured(text: str, model_cls: type[BaseModel]) -> BaseModel:
        """Attempt to parse the response text as JSON into *model_cls*."""
        try:
            return model_cls.model_validate_json(text)
        except (json.JSONDecodeError, ValueError) as exc:
            logger.warning(
                "Failed to parse structured output from Anthropic into {}: {}",
                model_cls.__name__,
                exc,
            )
            raise
