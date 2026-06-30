from app.services.llm.base import LLMProvider, LLMConfig
from openai import AsyncOpenAI
from pydantic import BaseModel
from typing import Optional, AsyncIterator, List
import httpx
from app.core.config import settings

class OpenAIProvider(LLMProvider):
    """LLM Provider implementation for OpenAI."""

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        api_key = config.api_key or settings.OPENAI_API_KEY
        base_url = config.base_url or settings.OPENAI_BASE_URL
        
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            http_client=httpx.AsyncClient(timeout=config.timeout)
        )

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Optional[type[BaseModel]] = None,
        **kwargs
    ) -> str | BaseModel:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        if response_model:
            # Structured generation using openai SDK parse
            response = await self.client.beta.chat.completions.parse(
                model=self.config.model,
                messages=messages,
                response_format=response_model,
                temperature=self.config.temperature,
                **kwargs
            )
            return response.choices[0].message.parsed
        else:
            response = await self.client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                **kwargs
            )
            return response.choices[0].message.content or ""

    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs
    ) -> AsyncIterator[str]:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        response = await self.client.chat.completions.create(
            model=self.config.model,
            messages=messages,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            stream=True,
            **kwargs
        )
        
        async def stream_iterator():
            async for chunk in response:
                content = chunk.choices[0].delta.content
                if content:
                    yield content
                    
        return stream_iterator()

    async def get_embedding(self, text: str) -> List[float]:
        # Choose appropriate embedding model depending on the endpoint base_url
        base_url_str = str(self.client.base_url)
        if "host.docker.internal" in base_url_str or "localhost" in base_url_str:
            if "1234" in base_url_str:
                emb_model = "text-embedding-embeddinggemma-300m"
            else:
                emb_model = "nomic-embed-text"
        else:
            emb_model = settings.OPENAI_EMBEDDING_MODEL

        response = await self.client.embeddings.create(
            input=[text],
            model=emb_model
        )
        return response.data[0].embedding
