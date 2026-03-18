import httpx
import logging
from .base import BaseLLM

logger = logging.getLogger(__name__)

OPENAI_API_URL = "https://api.openai.com/v1"


class OpenAILLM(BaseLLM):
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.api_key = api_key
        self.model = model
        self._client = httpx.AsyncClient(
            timeout=120.0,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        )

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        response = await self._client.post(f"{OPENAI_API_URL}/chat/completions", json=payload)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

    async def embed(self, text: str) -> list[float]:
        payload = {
            "model": "text-embedding-3-small",
            "input": text,
        }
        response = await self._client.post(f"{OPENAI_API_URL}/embeddings", json=payload)
        response.raise_for_status()
        return response.json()["data"][0]["embedding"]

    async def close(self) -> None:
        await self._client.aclose()
