"""
Abstract base provider for all LLM backends.

Every concrete provider inherits from :class:`LLMProvider` and must implement
the three core methods: ``generate``, ``generate_stream`` and
``get_embedding``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional

from pydantic import BaseModel


class LLMConfig(BaseModel):
    """Configuration for a single LLM provider instance."""

    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: str
    temperature: float = 0.7
    max_tokens: int = 4096
    timeout: int = 60


class LLMProvider(ABC):
    """Abstract interface every LLM provider must satisfy."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    # ── Public API ──────────────────────────────────────────────────────────

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Optional[type[BaseModel]] = None,
        **kwargs,
    ) -> str | BaseModel:
        """Send a prompt to the LLM and return the response.

        If *response_model* is provided the implementation SHOULD attempt to
        return a structured (parsed) instance of that model.
        """
        ...

    @abstractmethod
    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs,
    ) -> AsyncIterator[str]:
        """Send a prompt and stream the response tokens."""
        ...
        yield ""  # make the generator非-empty so the abstract method is valid

    @abstractmethod
    async def get_embedding(self, text: str) -> list[float]:
        """Return a dense vector embedding for *text*."""
        ...

    # ── Internals ───────────────────────────────────────────────────────────

    def _build_messages(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> list[dict]:
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
