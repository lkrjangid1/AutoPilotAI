import hashlib
import logging
from datetime import datetime
from typing import Optional
from autopilotai.db.database import Database

logger = logging.getLogger(__name__)


class LLMCache:
    def __init__(self, db: Database, ttl_hours: int = 24):
        self.db = db
        self.ttl_hours = ttl_hours
        self._hits = 0
        self._misses = 0

    def _hash(self, prompt: str, model: str) -> str:
        content = f"{model}:{prompt}"
        return hashlib.sha256(content.encode()).hexdigest()

    async def get(self, prompt: str, model: str) -> Optional[str]:
        prompt_hash = self._hash(prompt, model)
        row = await self.db.fetch_one(
            """
            SELECT response FROM llm_cache
            WHERE prompt_hash = ?
            AND datetime(created_at) > datetime('now', ?)
            """,
            (prompt_hash, f"-{self.ttl_hours} hours"),
        )
        if row:
            self._hits += 1
            logger.debug(f"LLM cache hit (total hits: {self._hits})")
            return row["response"]
        self._misses += 1
        return None

    async def set(self, prompt: str, model: str, response: str) -> None:
        prompt_hash = self._hash(prompt, model)
        await self.db.execute(
            """
            INSERT OR REPLACE INTO llm_cache (prompt_hash, response, model, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (prompt_hash, response, model, datetime.utcnow().isoformat()),
        )

    @property
    def hit_rate(self) -> float:
        total = self._hits + self._misses
        if total == 0:
            return 0.0
        return self._hits / total * 100

    @property
    def stats(self) -> dict:
        return {
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": f"{self.hit_rate:.1f}%",
        }
