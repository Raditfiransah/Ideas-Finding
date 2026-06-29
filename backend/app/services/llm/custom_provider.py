"""
Custom OpenAI-compatible provider (e.g. Together AI, Fireworks, etc.).
"""

from __future__ import annotations

from typing import Any, AsyncIterator, Optional

from loguru import logger
from openai import AsyncOpenAI, APIError, APITimeoutError, RateLimitError
from pydantic import BaseModel

from app.core.exceptions import LLMTimeoutError
from app.services.llm.base import LLMConfig, LLMProvider


class CustomProvider(LLMProvider):
    """Generic provider for any OpenAI-compatible API endpoint.

    Use this for third-party services (Together AI, Fireworks, DeepSeek, …)
    that expose an OpenAI-compatible ``/v1/chat/completions`` interface.
    """

    def __init__(self, config: LLMConfig) -> None:
        super().__init__(config)
        self._client = AsyncOpenAI(
            base_url=config.base_url or "",
            api_key=config.api_key or "",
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
                f"Custom provider request timed out after {self.config.timeout}s"
            )
        except RateLimitError as exc:
            logger.warning("Custom provider rate limit hit: {}", exc)
            raise
        except APIError as exc:
            logger.error(
                "Custom provider API error: {} - {}",
                exc.status_code,
                exc.message,
            )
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
                f"Custom provider stream timed out after {self.config.timeout}s"
            )
        except (RateLimitError, APIError) as exc:
            logger.error("Custom provider stream error: {}", exc)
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
                f"Custom provider embedding timed out after {self.config.timeout}s"
            )
        except (RateLimitError, APIError) as exc:
            logger.error("Custom provider embedding error: {}", exc)
            raise

    # ── Internals ───────────────────────────────────────────────────────────

    def _default_params(self) -> dict[str, Any]:
        return {
            "model": self.config.model,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }
