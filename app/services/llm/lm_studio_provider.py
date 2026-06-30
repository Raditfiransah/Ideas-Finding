from app.services.llm.openai_provider import OpenAIProvider
from app.services.llm.base import LLMConfig
from app.core.config import settings

class LMStudioProvider(OpenAIProvider):
    """LLM Provider implementation for LM Studio (local OpenAI-compatible API)."""

    def __init__(self, config: LLMConfig):
        # Configure LM Studio defaults if not provided in config
        config.model = config.model or settings.LM_STUDIO_MODEL
        config.base_url = config.base_url or settings.LM_STUDIO_BASE_URL
        config.api_key = config.api_key or "lm-studio" # Mock key
        super().__init__(config)
