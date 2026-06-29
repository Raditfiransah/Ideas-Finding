"""
LLM Provider Layer — Factory & health check.

Usage::

    from app.services.llm import LLMFactory

    llm = LLMFactory.create("openai")
    result = await llm.generate("You are a helpful assistant.", "Hello!")
"""

from __future__ import annotations

from typing import Optional

from loguru import logger

from app.core.config import settings
from app.services.llm.base import LLMConfig, LLMProvider


class LLMFactory:
    """Registry + factory for creating LLM provider instances.

    Providers are registered once (lazily on first ``create`` call) and
    instantiated on every request so that configuration can be overridden.
    """

    _providers: dict[str, type[LLMProvider]] = {}

    # ── Registration ────────────────────────────────────────────────────────

    @classmethod
    def register(cls, name: str, provider_cls: type[LLMProvider]) -> None:
        """Register a provider class under *name*."""
        cls._providers[name] = provider_cls

    @classmethod
    def registered_providers(cls) -> list[str]:
        """Return the list of registered provider names."""
        return list(cls._providers.keys())

    # ── Factory ─────────────────────────────────────────────────────────────

    @classmethod
    def create(
        cls,
        provider: str,
        config: Optional[LLMConfig] = None,
    ) -> LLMProvider:
        """Create an LLM provider instance.

        If *config* is ``None`` a default configuration is built from
        :class:`app.core.config.Settings`.
        """
        if not cls._providers:
            cls._register_defaults()

        provider_cls = cls._providers.get(provider)
        if provider_cls is None:
            raise ValueError(
                f"Unknown LLM provider: {provider!r}. "
                f"Available: {', '.join(cls._providers)}"
            )

        resolved = config if config is not None else cls._default_config(provider)
        return provider_cls(resolved)

    # ── Embedding shortcut ──────────────────────────────────────────────────

    @classmethod
    async def get_embedding(
        cls,
        text: str,
        provider: str = "openai",
    ) -> list[float]:
        """Convenience method: create a provider and fetch an embedding in one
        call."""
        llm = cls.create(provider)
        return await llm.get_embedding(text)

    # ── Defaults ────────────────────────────────────────────────────────────

    @classmethod
    def _register_defaults(cls) -> None:
        """Lazy-import and register all built-in providers."""
        from app.services.llm.openai_provider import OpenAIProvider
        from app.services.llm.anthropic_provider import AnthropicProvider
        from app.services.llm.gemini_provider import GeminiProvider
        from app.services.llm.ollama_provider import OllamaProvider
        from app.services.llm.lm_studio_provider import LMStudioProvider
        from app.services.llm.custom_provider import CustomProvider

        cls.register("openai", OpenAIProvider)
        cls.register("anthropic", AnthropicProvider)
        cls.register("gemini", GeminiProvider)
        cls.register("ollama", OllamaProvider)
        cls.register("lm_studio", LMStudioProvider)
        cls.register("custom", CustomProvider)

    @classmethod
    def _default_config(cls, provider: str) -> LLMConfig:
        """Build a sensible :class:`LLMConfig` from environment settings."""
        config_map: dict[str, LLMConfig] = {
            "openai": LLMConfig(
                api_key=settings.OPENAI_API_KEY,
                base_url=settings.OPENAI_BASE_URL,
                model=settings.OPENAI_MODEL,
                timeout=settings.LLM_TIMEOUT,
            ),
            "anthropic": LLMConfig(
                api_key=settings.ANTHROPIC_API_KEY,
                model=settings.ANTHROPIC_MODEL,
                timeout=settings.LLM_TIMEOUT,
            ),
            "gemini": LLMConfig(
                api_key=settings.GEMINI_API_KEY,
                model=settings.GEMINI_MODEL,
                timeout=settings.LLM_TIMEOUT,
            ),
            "ollama": LLMConfig(
                base_url=settings.OLLAMA_BASE_URL,
                model=settings.OLLAMA_MODEL,
                api_key="ollama",
                timeout=settings.LLM_TIMEOUT,
            ),
            "lm_studio": LLMConfig(
                base_url=settings.LM_STUDIO_BASE_URL,
                model=settings.LM_STUDIO_MODEL,
                api_key="lm-studio",
                timeout=settings.LLM_TIMEOUT,
            ),
            "custom": LLMConfig(
                base_url=settings.CUSTOM_BASE_URL,
                api_key=settings.CUSTOM_API_KEY,
                model=settings.CUSTOM_MODEL or settings.LLM_DEFAULT_MODEL,
                timeout=settings.LLM_TIMEOUT,
            ),
        }

        cfg = config_map.get(provider)
        if cfg is None:
            raise ValueError(
                f"No default configuration for provider {provider!r}. "
                f"Pass an explicit ``LLMConfig`` or register a default."
            )
        return cfg


# ── Health check ─────────────────────────────────────────────────────────────


async def check_llm_health(provider: str = "openai") -> dict:
    """Quick connectivity test against the given LLM provider.

    Returns a dict with ``status`` ("ok" | "error"), ``provider``, and an
    optional ``detail`` message.
    """
    try:
        llm = LLMFactory.create(provider)
        # A short, cheap completion to verify the provider is reachable.
        result = await llm.generate(
            system_prompt="You are a helpful assistant.",
            user_prompt="Respond with exactly one word: ping",
        )
        logger.debug("Health check for {} succeeded: {!r}", provider, result)
        return {
            "status": "ok",
            "provider": provider,
            "detail": "Provider responded successfully.",
        }
    except Exception as exc:
        logger.warning("Health check for {} failed: {}", provider, exc)
        return {
            "status": "error",
            "provider": provider,
            "detail": str(exc),
        }


__all__ = [
    "LLMConfig",
    "LLMProvider",
    "LLMFactory",
    "check_llm_health",
]
