import google.generativeai as genai
from google.generativeai import GenerationConfig
from app.services.llm.base import LLMProvider, LLMConfig
from pydantic import BaseModel
from typing import Optional, AsyncIterator, List
import json
from app.core.config import settings

class GeminiProvider(LLMProvider):
    """LLM Provider implementation for Google Gemini."""

    def __init__(self, config: LLMConfig):
        super().__init__(config)
        api_key = config.api_key or settings.GEMINI_API_KEY
        genai.configure(api_key=api_key)

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Optional[type[BaseModel]] = None,
        **kwargs
    ) -> str | BaseModel:
        # Gemini expects the system instructions during model initialization
        model = genai.GenerativeModel(
            model_name=self.config.model,
            system_instruction=system_prompt
        )

        if response_model:
            # Set up structured JSON configuration
            gen_config = GenerationConfig(
                temperature=self.config.temperature,
                response_mime_type="application/json",
                response_schema=response_model
            )
            response = await model.generate_content_async(
                user_prompt,
                generation_config=gen_config
            )
            # Parse the JSON output into the Pydantic model
            parsed_json = json.loads(response.text)
            return response_model.model_validate(parsed_json)
        else:
            gen_config = GenerationConfig(
                temperature=self.config.temperature,
            )
            response = await model.generate_content_async(
                user_prompt,
                generation_config=gen_config
            )
            return response.text

    async def generate_stream(
        self,
        system_prompt: str,
        user_prompt: str,
        **kwargs
    ) -> AsyncIterator[str]:
        model = genai.GenerativeModel(
            model_name=self.config.model,
            system_instruction=system_prompt
        )
        gen_config = GenerationConfig(
            temperature=self.config.temperature,
        )
        response = await model.generate_content_async(
            user_prompt,
            generation_config=gen_config,
            stream=True
        )

        async def stream_iterator():
            async for chunk in response:
                if chunk.text:
                    yield chunk.text

        return stream_iterator()

    async def get_embedding(self, text: str) -> List[float]:
        # Using text-embedding-004 as default embedding model for Gemini
        response = genai.embed_content(
            model="models/text-embedding-004",
            content=text,
            task_type="retrieval_document"
        )
        return response['embedding']
