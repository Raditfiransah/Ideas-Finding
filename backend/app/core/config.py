"""
Application configuration via Pydantic Settings.

All environment variables are loaded from a .env file in the project root.
Settings are consumed through the module-level ``settings`` singleton.
"""

from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central configuration for the ADE (Agentic Deliberation Engine) backend."""

    # ── General ──────────────────────────────────────────────────────────────
    APP_NAME: str = "ADE Backend"
    VERSION: str = "0.1.0"
    DEBUG: bool = False
    API_PREFIX: str = "/api/v1"

    # ── Database ─────────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://ade:ade_password@localhost:5432/ade_db"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    # ── Redis ────────────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Qdrant ───────────────────────────────────────────────────────────────
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_GRPC_PORT: int = 6334
    QDRANT_PREFER_GRPC: bool = True

    # ── LLM - General ────────────────────────────────────────────────────────
    LLM_DEFAULT_PROVIDER: str = "openai"
    LLM_DEFAULT_MODEL: str = "gpt-4o"
    LLM_TIMEOUT: int = 60
    LLM_MAX_RETRIES: int = 3

    # ── LLM - OpenAI ─────────────────────────────────────────────────────────
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    # ── LLM - Anthropic ──────────────────────────────────────────────────────
    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"

    # ── LLM - Gemini ─────────────────────────────────────────────────────────
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # ── LLM - Ollama (local) ─────────────────────────────────────────────────
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    OLLAMA_MODEL: str = "llama3.2"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"

    # ── LLM - LM Studio (local) ──────────────────────────────────────────────
    LM_STUDIO_BASE_URL: str = "http://localhost:1234/v1"
    LM_STUDIO_MODEL: str = "local-model"

    # ── LLM - Custom (OpenAI-compatible) ─────────────────────────────────────
    CUSTOM_BASE_URL: Optional[str] = None
    CUSTOM_API_KEY: Optional[str] = None
    CUSTOM_MODEL: Optional[str] = None

    # ── Deliberation ─────────────────────────────────────────────────────────
    MAX_AGENTS_PER_SESSION: int = 10
    MIN_IDEAS_PER_AGENT: int = 3
    MAX_IDEAS_PER_AGENT: int = 5
    MAX_ITERATIONS: int = 3
    SIMILARITY_THRESHOLD: float = 0.75

    # ── Ranking weights ──────────────────────────────────────────────────────
    RANKING_WEIGHT_CONFIDENCE: float = 1.0
    RANKING_WEIGHT_SUPPORT: float = 0.8
    RANKING_WEIGHT_EVIDENCE: float = 0.7
    RANKING_WEIGHT_NOVELTY: float = 0.5
    RANKING_WEIGHT_FEASIBILITY: float = 0.6
    RANKING_WEIGHT_SCALABILITY: float = 0.4
    RANKING_WEIGHT_RISK_PENALTY: float = -0.9
    RANKING_WEIGHT_COST_PENALTY: float = -0.7

    # ── Observability ────────────────────────────────────────────────────────
    LOG_LEVEL: str = "INFO"

    # ── Redis TTL ─────────────────────────────────────────────────────────────
    REDIS_TTL_DEFAULT: int = 3600
    """Default TTL for generic cached items (1 hour)."""
    REDIS_SESSION_TTL: int = 86400
    """TTL for active session data (24 hours)."""
    REDIS_SESSION_COMPLETED_TTL: int = 604800
    """TTL for completed session data (7 days)."""
    REDIS_SNAPSHOT_TTL: int = 2592000
    """TTL for session snapshots (30 days)."""

    # ── Memory ────────────────────────────────────────────────────────────────
    MEMORY_DEFAULT_IMPORTANCE: float = 0.5
    MEMORY_CONSOLIDATION_MIN_COUNT: int = 5
    """Minimum ideas/memories before auto-consolidation triggers."""
    MEMORY_SEARCH_LIMIT: int = 10
    """Default number of memory results when building context."""

    # ── Vector ────────────────────────────────────────────────────────────────
    VECTOR_DEFAULT_LIMIT: int = 10
    VECTOR_SIMILARITY_THRESHOLD: float = 0.75
    VECTOR_EMBEDDING_CACHE_SIZE: int = 1000

    # ── Snapshots ─────────────────────────────────────────────────────────────
    SNAPSHOT_PERIODIC_INTERVAL: int = 30
    """Seconds between automatic periodic snapshots of active sessions."""
    SNAPSHOT_MAX_PER_SESSION: int = 100
    """Maximum number of snapshots retained per session."""

    # ── Security ─────────────────────────────────────────────────────────────
    API_KEY_ENABLED: bool = False
    API_KEY: Optional[str] = None

    # ── Rate Limiting ─────────────────────────────────────────────────────────
    RATE_LIMIT_ENABLED: bool = False
    """Enable/disable rate limiting middleware."""
    RATE_LIMIT_REQUESTS: int = 100
    """Maximum number of requests allowed within the time window."""
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    """Duration of the rate-limit sliding window in seconds."""
    RATE_LIMIT_BY: str = "ip"
    """Identifier used to group requests: ``ip`` or ``api_key``."""

    # ── RBAC ──────────────────────────────────────────────────────────────────
    ADMIN_API_KEY: Optional[str] = None
    """Separate API key with admin-level access.  When set, requests carrying
    this key bypass user-level restrictions."""

    # ── Metrics ───────────────────────────────────────────────────────────────
    METRICS_ENABLED: bool = True
    """Enable/disable the Prometheus ``/metrics`` endpoint and instrumentation."""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
"""Module-level singleton consumed throughout the application."""
