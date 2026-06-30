from abc import ABC, abstractmethod
from pydantic import BaseModel
from typing import Optional, AsyncIterator, List

class LLMConfig(BaseModel):
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: str
    temperature: float = 0.7
    max_tokens: int = 4096
    timeout: int = 60

class LLMProvider(ABC):
    """Abstract base for all LLM providers."""

    def __init__(self, config: LLMConfig):
        self.config = config

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Optional[type[BaseModel]] = None,
        **kwargs
    ) -> str | BaseModel:
        """Generate a response from the LLM."""
        pass

    @abstractmethod
    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs
    ) -> AsyncIterator[str]:
        """Stream response tokens."""
        pass

    @abstractmethod
    async def get_embedding(self, text: str) -> List[float]:
        """Get embedding vector for text."""
        pass
