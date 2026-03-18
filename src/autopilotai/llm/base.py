from abc import ABC, abstractmethod
from typing import Type
from pydantic import BaseModel


class BaseLLM(ABC):
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> str:
        pass

    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        pass

    async def generate_structured(
        self,
        prompt: str,
        schema: Type[BaseModel],
        system_prompt: str = "",
    ) -> BaseModel:
        import json
        schema_str = json.dumps(schema.model_json_schema(), indent=2)
        structured_prompt = (
            f"{prompt}\n\n"
            f"Respond ONLY with valid JSON matching this schema:\n{schema_str}\n"
            f"Do not include any explanation, only the JSON object."
        )
        response = await self.generate(structured_prompt, system_prompt, temperature=0.3)
        # Extract JSON from response
        response = response.strip()
        if response.startswith("```"):
            lines = response.split("\n")
            response = "\n".join(lines[1:-1])
        data = json.loads(response)
        return schema.model_validate(data)
