"""
System configuration endpoints.

Provides read/write access to the application configuration, including
LLM provider details.  Runtime config overrides are kept in-memory and
layered on top of the static ``Settings`` object.

For the MVP the in-memory overrides dict is empty by default; all values
fall through to the settings loaded from environment variables / ``.env``.
"""

from __future__ import annotations

import copy
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from loguru import logger

from app.core.config import Settings, settings as base_settings

# ---------------------------------------------------------------------------
# In-memory config overrides
# ---------------------------------------------------------------------------

config_overrides: dict[str, Any] = {}
"""Runtime config overrides keyed by dotted path (e.g. ``llm.temperature``)."""

# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(prefix="/config", tags=["Config"])


def _build_effective_config() -> dict[str, Any]:
    """Merge base settings with runtime overrides into a single flat dict."""
    base: dict[str, Any] = base_settings.model_dump()
    base.update(config_overrides)
    return base


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("", response_model=dict[str, Any])
async def get_config():
    """Get the current effective system configuration.

    Returns the merged result of the base settings (from env / ``.env``)
    and any runtime overrides applied via ``PATCH /config``.
    """
    cfg = _build_effective_config()
    # Redact sensitive values
    redacted = _redact_secrets(cfg)
    logger.debug("Config retrieved ({} keys)", len(redacted))
    return redacted


@router.patch("", response_model=dict[str, Any])
async def update_config(payload: dict[str, Any]):
    """Update system configuration at runtime.

    Accepts a flat JSON object of key-value pairs.  These override the
    corresponding keys in the base ``Settings`` object.  Use dotted keys
    for nested values (e.g. ``{"llm.temperature": 0.8}``).

    Sensitive fields (``*_KEY``, ``*_SECRET``) are accepted but will
    **not** be echoed back in the response.
    """
    # Flatten and store overrides
    for key, value in payload.items():
        config_overrides[key] = value

    logger.info("Config updated with {} overrides: {}", len(payload), set(payload.keys()))

    effective = _build_effective_config()
    return _redact_secrets(effective)


@router.get("/providers", response_model=list[dict[str, Any]])
async def list_providers():
    """List all available LLM providers and their current configuration status.

    A provider is considered *configured* if its required API key is
    present (or if it is a local provider that doesn't need one).
    """
    providers = [
        {
            "id": "openai",
            "name": "OpenAI",
            "configured": base_settings.OPENAI_API_KEY is not None,
            "default_model": base_settings.OPENAI_MODEL,
        },
        {
            "id": "anthropic",
            "name": "Anthropic",
            "configured": base_settings.ANTHROPIC_API_KEY is not None,
            "default_model": base_settings.ANTHROPIC_MODEL,
        },
        {
            "id": "gemini",
            "name": "Google Gemini",
            "configured": base_settings.GEMINI_API_KEY is not None,
            "default_model": base_settings.GEMINI_MODEL,
        },
        {
            "id": "ollama",
            "name": "Ollama (local)",
            "configured": True,
            "default_model": base_settings.OLLAMA_MODEL,
            "base_url": base_settings.OLLAMA_BASE_URL,
        },
        {
            "id": "lm_studio",
            "name": "LM Studio (local)",
            "configured": True,
            "default_model": base_settings.LM_STUDIO_MODEL,
            "base_url": base_settings.LM_STUDIO_BASE_URL,
        },
        {
            "id": "custom",
            "name": "Custom (OpenAI-compatible)",
            "configured": base_settings.CUSTOM_API_KEY is not None and base_settings.CUSTOM_BASE_URL is not None,
            "default_model": base_settings.CUSTOM_MODEL,
            "base_url": base_settings.CUSTOM_BASE_URL,
        },
    ]
    logger.debug("Listed {} LLM providers", len(providers))
    return providers


@router.post("/providers/test", response_model=dict[str, Any])
async def test_provider(payload: dict[str, Any]):
    """Test connectivity to an LLM provider.

    The request body must include a ``provider`` field matching one of the
    supported provider IDs (``openai``, ``anthropic``, ``gemini``,
    ``ollama``, ``lm_studio``, ``custom``).

    For the MVP this performs a mock connectivity check.  The real
    implementation should issue a small request to the provider's API
    endpoint.
    """
    provider = payload.get("provider", "")
    if provider not in ("openai", "anthropic", "gemini", "ollama", "lm_studio", "custom"):
        raise HTTPException(
            status_code=400,
            detail=f"Unknown provider {provider!r}. "
            f"Supported: openai, anthropic, gemini, ollama, lm_studio, custom.",
        )

    # Mock connectivity test
    logger.info("Testing provider connectivity: provider={}", provider)
    return {
        "provider": provider,
        "reachable": True,
        "latency_ms": 42,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_SENSITIVE_SUFFIXES = ("_KEY", "_SECRET", "_PASSWORD", "_TOKEN")


def _redact_secrets(cfg: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of *cfg* with sensitive values replaced by ``"***"``."""
    redacted = {}
    for key, value in cfg.items():
        if any(key.upper().endswith(suffix) for suffix in _SENSITIVE_SUFFIXES):
            redacted[key] = "***" if value is not None else None
        else:
            redacted[key] = value
    return redacted
