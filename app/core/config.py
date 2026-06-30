from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # App
    APP_NAME: str = "AI Deliberation Engine"
    VERSION: str = "0.1.0"
    DEBUG: bool = True
    API_PREFIX: str = "/api/v1"
    SECRET_KEY: str = "change-this-in-production"
    API_KEY: str = "dev-api-key"
    REQUIRE_AUTH: bool = False

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://ade:ade_password@localhost:5432/ade_db"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Qdrant
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_GRPC_PORT: int = 6334
    QDRANT_PREFER_GRPC: bool = True

    # Default LLM Provider
    LLM_DEFAULT_PROVIDER: str = "openai"
    LLM_DEFAULT_MODEL: str = "gpt-4o"
    LLM_TIMEOUT: int = 60
    LLM_MAX_RETRIES: int = 3

    # Provider API Keys
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.5-flash"

    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"

    # Local Providers
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    OLLAMA_MODEL: str = "llama3.2"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"

    LM_STUDIO_BASE_URL: str = "http://localhost:1234/v1"
    LM_STUDIO_MODEL: str = "local-model"

    # Deliberation defaults
    MAX_AGENTS_PER_SESSION: int = 10
    MIN_IDEAS_PER_AGENT: int = 3
    MAX_IDEAS_PER_AGENT: int = 5
    MAX_ITERATIONS: int = 3
    SIMILARITY_THRESHOLD: float = 0.75

    # Ranking formula weights
    RANKING_WEIGHT_CONFIDENCE: float = 1.0
    RANKING_WEIGHT_SUPPORT: float = 0.8
    RANKING_WEIGHT_EVIDENCE: float = 0.7
    RANKING_WEIGHT_NOVELTY: float = 0.5
    RANKING_WEIGHT_FEASIBILITY: float = 0.6
    RANKING_WEIGHT_SCALABILITY: float = 0.4
    RANKING_WEIGHT_RISK_PENALTY: float = -0.9
    RANKING_WEIGHT_COST_PENALTY: float = -0.7

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

settings = Settings()
