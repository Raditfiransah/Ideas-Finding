import httpx
from typing import AsyncIterator, List, Optional
from pydantic import BaseModel
from app.services.llm.base import LLMProvider, LLMConfig
from loguru import logger

class CustomProvider(LLMProvider):
    """Custom local or custom api protocol provider."""

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.endpoint = config.base_url or "http://localhost:5000/v1/completions"

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Optional[type[BaseModel]] = None,
        **kwargs
    ) -> str | BaseModel:
        """Perform generic POST request to the custom endpoint."""
        payload = {
            "prompt": f"{system_prompt}\n\nUser: {user_prompt}\nAssistant:",
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    self.endpoint,
                    json=payload,
                    timeout=self.config.timeout
                )
                response.raise_for_status()
                data = response.json()
                
                # Check standard formats
                if "choices" in data:
                    text = data["choices"][0].get("text", "")
                elif "text" in data:
                    text = data["text"]
                else:
                    text = str(data)

                if response_model:
                    try:
                        import json
                        import re
                        match = re.search(r"\{.*\}", text, re.DOTALL)
                        json_str = match.group(0) if match else text
                        return response_model(**json.loads(json_str))
                    except Exception as e:
                        logger.error(f"Custom response structural parsing error: {e}")
                return text
            except Exception as e:
                logger.error(f"Custom LLM call failed: {e}")
                raise e

    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs
    ) -> AsyncIterator[str]:
        """Mock stream for Custom provider."""
        text = await self.generate(system_prompt, user_prompt)
        async def stream():
            yield text
        return stream()

    async def get_embedding(self, text: str) -> List[float]:
        """Generates deterministic mock vector for custom provider (dimension 1536)."""
        import hashlib
        hash_val = hashlib.sha256(text.encode('utf-8')).hexdigest()
        val = int(hash_val, 16) / (1e77)
        return [((val * i) % 2.0 - 1.0) / 10.0 for i in range(1536)]
