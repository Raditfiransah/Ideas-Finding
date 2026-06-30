import httpx
import json
from typing import AsyncIterator, List, Optional
from pydantic import BaseModel
from app.services.llm.base import LLMProvider, LLMConfig
from loguru import logger

class AnthropicProvider(LLMProvider):
    """LLM provider for Anthropic Claude models using HTTP requests."""

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.api_key = config.api_key or "mock_anthropic_key"
        self.base_url = config.base_url or "https://api.anthropic.com/v1/messages"

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Optional[type[BaseModel]] = None,
        **kwargs
    ) -> str | BaseModel:
        """Sends request to Anthropic Messages API."""
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
        
        payload = {
            "model": self.config.model,
            "max_tokens": self.config.max_tokens,
            "temperature": self.config.temperature,
            "system": system_prompt,
            "messages": [
                {"role": "user", "content": user_prompt}
            ]
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    self.base_url,
                    headers=headers,
                    json=payload,
                    timeout=self.config.timeout
                )
                response.raise_for_status()
                data = response.json()
                text = data["content"][0]["text"]
                
                if response_model:
                    # Attempt structural parsing
                    try:
                        # Find json bounds if wrapped in markdown
                        import re
                        match = re.search(r"\{.*\}", text, re.DOTALL)
                        json_str = match.group(0) if match else text
                        parsed_dict = json.loads(json_str)
                        return response_model(**parsed_dict)
                    except Exception as parse_err:
                        logger.error(f"Structural parsing failed for Anthropic response: {parse_err}")
                        return text
                return text
            except Exception as e:
                logger.error(f"Anthropic API request failed: {e}")
                raise e

    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs
    ) -> AsyncIterator[str]:
        """Mock stream for Anthropic."""
        full_text = await self.generate(system_prompt, user_prompt)
        async def mock_stream():
            yield full_text
        return mock_stream()

    async def get_embedding(self, text: str) -> List[float]:
        """Anthropic does not offer an embedding endpoint natively. Falls back to generating a pseudo-random hash embedding vector."""
        import hashlib
        # Hash representation to generate deterministic mock embedding vector of dimension 1536
        hash_val = hashlib.sha256(text.encode('utf-8')).hexdigest()
        val = int(hash_val, 16) / (1e77)
        # Create reproducible vector
        return [((val * i) % 2.0 - 1.0) / 10.0 for i in range(1536)]
