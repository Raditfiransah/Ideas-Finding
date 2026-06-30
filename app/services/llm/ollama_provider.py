from app.services.llm.openai_provider import OpenAIProvider
from app.services.llm.base import LLMConfig
from app.core.config import settings

class OllamaProvider(OpenAIProvider):
    """LLM Provider implementation for Ollama (local OpenAI-compatible API)."""

    def __init__(self, config: LLMConfig):
        # Configure Ollama defaults if not provided in config
        config.model = config.model or settings.OLLAMA_MODEL
        config.base_url = config.base_url or settings.OLLAMA_BASE_URL
        config.api_key = config.api_key or "ollama" # Mock key, typically ignored by Ollama
        super().__init__(config)
