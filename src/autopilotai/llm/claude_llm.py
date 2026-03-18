import httpx
import json
import logging
from .base import BaseLLM

logger = logging.getLogger(__name__)

CLAUDE_API_URL = "https://api.anthropic.com/v1/messages"
CLAUDE_MODEL = "claude-opus-4-6"


class ClaudeLLM(BaseLLM):
    def __init__(self, api_key: str, model: str = CLAUDE_MODEL):
        self.api_key = api_key
        self.model = model
        self._client = httpx.AsyncClient(
            timeout=120.0,
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
        )

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> str:
        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            payload["system"] = system_prompt

        response = await self._client.post(CLAUDE_API_URL, json=payload)
        response.raise_for_status()
        return response.json()["content"][0]["text"]

    async def embed(self, text: str) -> list[float]:
        # Claude doesn't have embeddings; fall back to simple hash-based approach
        # In production, use a dedicated embedding model
        raise NotImplementedError("Claude does not support embeddings. Use Ollama for embeddings.")

    async def close(self) -> None:
        await self._client.aclose()
