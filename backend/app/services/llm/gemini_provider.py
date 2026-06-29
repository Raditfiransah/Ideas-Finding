"""
Google Gemini provider implementation.
"""

from __future__ import annotations

import json
from typing import Any, AsyncIterator, Optional

import google.generativeai as genai
from google.generativeai.types import GenerationConfig
from loguru import logger
from pydantic import BaseModel

from app.core.exceptions import LLMTimeoutError
from app.services.llm.base import LLMConfig, LLMProvider


class GeminiProvider(LLMProvider):
    """LLM provider backed by Google Gemini."""

    def __init__(self, config: LLMConfig) -> None:
        super().__init__(config)
        if config.api_key:
            genai.configure(api_key=config.api_key)

    # ── Core API ────────────────────────────────────────────────────────────

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Optional[type[BaseModel]] = None,
        **kwargs,
    ) -> str | BaseModel:
        merged = {**self._default_params(), **kwargs}
        gen_config = GenerationConfig(**merged)

        model = genai.GenerativeModel(
            model_name=self.config.model,
            system_instruction=system_prompt,
            generation_config=gen_config,
        )

        try:
            resp = await model.generate_content_async(user_prompt)
        except Exception as exc:
            self._handle_error(exc, "generate")

        text = resp.text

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
        gen_config = GenerationConfig(**merged)

        model = genai.GenerativeModel(
            model_name=self.config.model,
            system_instruction=system_prompt,
            generation_config=gen_config,
        )

        try:
            resp = await model.generate_content_async(user_prompt, stream=True)

            async for chunk in resp:
                if chunk.text:
                    yield chunk.text
        except Exception as exc:
            self._handle_error(exc, "stream")

    async def get_embedding(self, text: str) -> list[float]:
        try:
            result = await genai.embed_content_async(
                model=self.config.model,
                content=text,
                task_type="retrieval_document",
            )
            return result["embedding"]
        except Exception as exc:
            self._handle_error(exc, "embedding")
            return []  # unreachable

    # ── Internals ───────────────────────────────────────────────────────────

    def _default_params(self) -> dict[str, Any]:
        return {
            "temperature": self.config.temperature,
            "max_output_tokens": self.config.max_tokens,
        }

    @staticmethod
    def _parse_structured(text: str, model_cls: type[BaseModel]) -> BaseModel:
        """Attempt to parse the response text as JSON into *model_cls*."""
        # Gemini sometimes wraps JSON in ```json … ``` blocks
        cleaned = text.strip()
        if cleaned.startswith("```"):
            # Extract content between the first pair of triple backticks
            start = cleaned.find("\n") + 1
            end = cleaned.rfind("```")
            if start and end > start:
                cleaned = cleaned[start:end].strip()

        try:
            return model_cls.model_validate_json(cleaned)
        except (json.JSONDecodeError, ValueError) as exc:
            logger.warning(
                "Failed to parse structured output from Gemini into {}: {}",
                model_cls.__name__,
                exc,
            )
            raise

    @staticmethod
    def _handle_error(exc: Exception, context: str) -> None:
        """Map common Gemini exceptions to ADE domain exceptions."""
        msg = str(exc).lower()

        if "timeout" in msg or "deadline" in msg:
            raise LLMTimeoutError(f"Gemini {context} timed out") from exc
        if "api key" in msg or "permission" in msg or "unauthorized" in msg:
            logger.error("Gemini authentication failed: {}", exc)
            raise
        if "rate" in msg and "limit" in msg:
            logger.warning("Gemini rate limit hit: {}", exc)
            raise

        logger.error("Gemini API error during {}: {}", context, exc)
        raise
