"""
LM Studio local provider implementation.

LM Studio exposes an OpenAI-compatible endpoint so we reuse the OpenAI client
with a custom ``base_url``.
"""

from __future__ import annotations

from typing import Any, AsyncIterator, Optional

from loguru import logger
from openai import AsyncOpenAI, APIError, APITimeoutError, RateLimitError
from pydantic import BaseModel

from app.core.exceptions import LLMTimeoutError
from app.services.llm.base import LLMConfig, LLMProvider


class LMStudioProvider(LLMProvider):
    """LLM provider backed by a local LM Studio instance."""

    def __init__(self, config: LLMConfig) -> None:
        super().__init__(config)
        self._client = AsyncOpenAI(
            base_url=config.base_url or "http://localhost:1234/v1",
            api_key=config.api_key or "lm-studio",
            timeout=config.timeout,
            max_retries=0,
        )

    # ── Core API ────────────────────────────────────────────────────────────

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Optional[type[BaseModel]] = None,
        **kwargs,
    ) -> str | BaseModel:
        messages = self._build_messages(system_prompt, user_prompt)
        merged = {**self._default_params(), **kwargs}

        try:
            resp = await self._client.chat.completions.create(
                messages=messages,
                **merged,
            )
            text = resp.choices[0].message.content or ""

            if response_model is not None:
                return response_model.model_validate_json(text)
            return text
        except APITimeoutError:
            raise LLMTimeoutError(
                f"LM Studio request timed out after {self.config.timeout}s"
            )
        except RateLimitError as exc:
            logger.warning("LM Studio rate limit hit: {}", exc)
            raise
        except APIError as exc:
            logger.error("LM Studio API error: {} - {}", exc.status_code, exc.message)
            raise

    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs,
    ) -> AsyncIterator[str]:
        messages = self._build_messages(system_prompt, user_prompt)
        merged = {**self._default_params(), **kwargs}
        merged.pop("max_tokens", None)
        merged["stream"] = True

        try:
            stream = await self._client.chat.completions.create(
                messages=messages,
                **merged,
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta if chunk.choices else None
                if delta and delta.content:
                    yield delta.content
        except APITimeoutError:
            raise LLMTimeoutError(
                f"LM Studio stream timed out after {self.config.timeout}s"
            )
        except (RateLimitError, APIError) as exc:
            logger.error("LM Studio stream error: {}", exc)
            raise

    async def get_embedding(self, text: str) -> list[float]:
        try:
            resp = await self._client.embeddings.create(
                model=self.config.model,
                input=text,
            )
            return resp.data[0].embedding
        except APITimeoutError:
            raise LLMTimeoutError(
                f"LM Studio embedding timed out after {self.config.timeout}s"
            )
        except (RateLimitError, APIError) as exc:
            logger.error("LM Studio embedding error: {}", exc)
            raise

    # ── Internals ───────────────────────────────────────────────────────────

    def _default_params(self) -> dict[str, Any]:
        return {
            "model": self.config.model,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }
