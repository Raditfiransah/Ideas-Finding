"""
OpenAI / Azure OpenAI provider implementation.
"""

from __future__ import annotations

import json
from typing import Any, AsyncIterator, Optional

from loguru import logger
from openai import AsyncOpenAI
from openai import (
    APIError,
    APITimeoutError,
    RateLimitError,
    AuthenticationError,
)
from pydantic import BaseModel

from app.core.exceptions import LLMTimeoutError
from app.services.llm.base import LLMConfig, LLMProvider


class OpenAIProvider(LLMProvider):
    """LLM provider backed by OpenAI's API (or any OpenAI-compatible
    endpoint when ``base_url`` is customised)."""

    def __init__(self, config: LLMConfig) -> None:
        super().__init__(config)
        client_kwargs: dict[str, Any] = {
            "timeout": config.timeout,
            "max_retries": 0,  # we handle retries at a higher level
        }
        if config.api_key:
            client_kwargs["api_key"] = config.api_key
        if config.base_url:
            client_kwargs["base_url"] = config.base_url
        self._client = AsyncOpenAI(**client_kwargs)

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
            if response_model is not None:
                return await self._structured_generate(messages, response_model, merged)
            return await self._text_generate(messages, merged)
        except APITimeoutError:
            raise LLMTimeoutError(
                f"OpenAI request timed out after {self.config.timeout}s"
            )
        except RateLimitError as exc:
            logger.warning("OpenAI rate limit hit: {}", exc)
            raise
        except AuthenticationError as exc:
            logger.error("OpenAI authentication failed: {}", exc)
            raise
        except APIError as exc:
            logger.error("OpenAI API error: {} - {}", exc.status_code, exc.message)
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
                f"OpenAI stream timed out after {self.config.timeout}s"
            )
        except (RateLimitError, AuthenticationError, APIError) as exc:
            logger.error("OpenAI stream error: {}", exc)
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
                f"OpenAI embedding timed out after {self.config.timeout}s"
            )
        except (RateLimitError, AuthenticationError, APIError) as exc:
            logger.error("OpenAI embedding error: {}", exc)
            raise

    # ── Internals ───────────────────────────────────────────────────────────

    def _default_params(self) -> dict[str, Any]:
        return {
            "model": self.config.model,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }

    async def _text_generate(self, messages: list[dict], params: dict) -> str:
        resp = await self._client.chat.completions.create(
            messages=messages,
            **params,
        )
        return resp.choices[0].message.content or ""

    async def _structured_generate(
        self,
        messages: list[dict],
        model_cls: type[BaseModel],
        params: dict,
    ) -> BaseModel:
        """Use OpenAI structured-output / function-tool calling to return a
        parsed Pydantic instance."""
        schema = model_cls.model_json_schema()

        params.setdefault("tools", [
            {
                "type": "function",
                "function": {
                    "name": "extract_structured_output",
                    "description": f"Extract structured data into {model_cls.__name__}",
                    "parameters": schema,
                },
            },
        ])
        params.setdefault("tool_choice", {
            "type": "function",
            "function": {"name": "extract_structured_output"},
        })

        resp = await self._client.chat.completions.create(
            messages=messages,
            **params,
        )

        msg = resp.choices[0].message
        if msg.tool_calls:
            raw = msg.tool_calls[0].function.arguments
        else:
            raw = msg.content or "{}"

        try:
            parsed = json.loads(raw) if isinstance(raw, str) else raw
            return model_cls.model_validate(parsed)
        except (json.JSONDecodeError, ValueError) as exc:
            logger.warning(
                "Failed to parse structured output into {}: {}",
                model_cls.__name__,
                exc,
            )
            # Fallback: return raw string wrapped in a best-effort parse
            return model_cls.model_validate_json(raw)
