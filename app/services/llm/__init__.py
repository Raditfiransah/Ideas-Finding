from app.core.config import settings
from app.services.llm.base import LLMConfig, LLMProvider
from app.services.llm.openai_provider import OpenAIProvider
from app.services.llm.gemini_provider import GeminiProvider
from app.services.llm.ollama_provider import OllamaProvider
from app.services.llm.lm_studio_provider import LMStudioProvider
from app.services.llm.anthropic_provider import AnthropicProvider
from app.services.llm.custom_provider import CustomProvider
from loguru import logger

class LLMFactory:
    """Factory to create LLM providers based on config."""

    _providers = {
        "openai": OpenAIProvider,
        "gemini": GeminiProvider,
        "ollama": OllamaProvider,
        "lm_studio": LMStudioProvider,
        "anthropic": AnthropicProvider,
        "custom": CustomProvider,
    }

    @classmethod
    def create(cls, provider: str, config: LLMConfig) -> LLMProvider:
        if provider not in cls._providers:
            raise ValueError(f"Unknown provider: {provider}")
        return cls._providers[provider](config)

async def check_llm_health(provider_name: str) -> dict:
    """Ping provider to verify API connectivity and response validation."""
    try:
        if provider_name == "openai":
            if not settings.OPENAI_API_KEY:
                return {"status": "unconfigured", "message": "No API Key"}
            config = LLMConfig(model=settings.OPENAI_MODEL, temperature=0.0, timeout=10)
            provider = LLMFactory.create("openai", config)
            res = await provider.generate(
                system_prompt="You are a health check system.",
                user_prompt="Respond with 'healthy'"
            )
            if "healthy" in res.lower():
                return {"status": "healthy"}
            return {"status": "degraded", "response": res}
            
        elif provider_name == "gemini":
            if not settings.GEMINI_API_KEY:
                return {"status": "unconfigured", "message": "No API Key"}
            config = LLMConfig(model=settings.GEMINI_MODEL, temperature=0.0, timeout=10)
            provider = LLMFactory.create("gemini", config)
            res = await provider.generate(
                system_prompt="You are a health check system.",
                user_prompt="Respond with 'healthy'"
            )
            if "healthy" in res.lower():
                return {"status": "healthy"}
            return {"status": "degraded", "response": res}

        elif provider_name == "ollama":
            config = LLMConfig(model=settings.OLLAMA_MODEL, temperature=0.0, timeout=10)
            provider = LLMFactory.create("ollama", config)
            res = await provider.generate(
                system_prompt="You are a health check system.",
                user_prompt="Respond with 'healthy'"
            )
            if "healthy" in res.lower():
                return {"status": "healthy"}
            return {"status": "degraded", "response": res}

        elif provider_name == "lm_studio":
            config = LLMConfig(model=settings.LM_STUDIO_MODEL, temperature=0.0, timeout=10)
            provider = LLMFactory.create("lm_studio", config)
            res = await provider.generate(
                system_prompt="You are a health check system.",
                user_prompt="Respond with 'healthy'"
            )
            if "healthy" in res.lower():
                return {"status": "healthy"}
            return {"status": "degraded", "response": res}

        return {"status": "unknown_provider"}
    except Exception as e:
        logger.error(f"LLM health check failed for {provider_name}: {e}")
        return {"status": "unhealthy", "error": str(e)}
