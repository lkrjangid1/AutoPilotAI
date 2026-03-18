import math
import logging
from typing import Optional
from .base import BaseLLM

logger = logging.getLogger(__name__)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x ** 2 for x in a))
    mag_b = math.sqrt(sum(x ** 2 for x in b))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


class EmbeddingService:
    def __init__(self, llm: BaseLLM):
        self.llm = llm

    async def embed(self, text: str) -> list[float]:
        return await self.llm.embed(text)

    async def similarity(self, text_a: str, text_b: str) -> float:
        emb_a = await self.embed(text_a)
        emb_b = await self.embed(text_b)
        return cosine_similarity(emb_a, emb_b)

    def find_most_similar(
        self,
        query_embedding: list[float],
        candidates: list[tuple[str, list[float]]],
        threshold: float = 0.85,
    ) -> Optional[tuple[str, float]]:
        best_match = None
        best_score = threshold

        for candidate_id, candidate_embedding in candidates:
            score = cosine_similarity(query_embedding, candidate_embedding)
            if score > best_score:
                best_score = score
                best_match = candidate_id

        return (best_match, best_score) if best_match else None
