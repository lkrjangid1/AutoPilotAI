import httpx
import json
import logging
from .base import BaseLLM

logger = logging.getLogger(__name__)


class OllamaLLM(BaseLLM):
    def __init__(self, base_url: str, model: str, embedding_model: str):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.embedding_model = embedding_model
        self._client = httpx.AsyncClient(timeout=120.0)

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        if system_prompt:
            payload["system"] = system_prompt

        for attempt in range(3):
            try:
                response = await self._client.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                )
                response.raise_for_status()
                return response.json()["response"]
            except httpx.ConnectError:
                if attempt == 2:
                    raise RuntimeError(
                        f"Cannot connect to Ollama at {self.base_url}. "
                        "Make sure Ollama is running: `ollama serve`"
                    )
                import asyncio
                await asyncio.sleep(2)
            except Exception as e:
                logger.error(f"Ollama generate error: {e}")
                raise

    async def embed(self, text: str) -> list[float]:
        payload = {
            "model": self.embedding_model,
            "prompt": text,
        }
        for attempt in range(3):
            try:
                response = await self._client.post(
                    f"{self.base_url}/api/embeddings",
                    json=payload,
                )
                response.raise_for_status()
                return response.json()["embedding"]
            except httpx.ConnectError:
                if attempt == 2:
                    raise RuntimeError(f"Cannot connect to Ollama at {self.base_url}")
                import asyncio
                await asyncio.sleep(2)

    async def close(self) -> None:
        await self._client.aclose()
