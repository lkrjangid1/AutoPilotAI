import json
import logging
from datetime import datetime
from typing import Optional
from ..database import Database
from autopilotai.schemas import CachedAnswer

logger = logging.getLogger(__name__)


class AnswerRepository:
    def __init__(self, db: Database):
        self.db = db

    async def save_answer(self, answer: CachedAnswer) -> None:
        await self.db.execute(
            """
            INSERT OR REPLACE INTO answers
            (question_hash, normalized_question, answer, embedding, success_score, usage_count, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                answer.question_hash,
                answer.normalized_question,
                answer.answer,
                json.dumps(answer.embedding),
                answer.success_score,
                answer.usage_count,
                answer.created_at.isoformat(),
                answer.updated_at.isoformat(),
            ),
        )

    async def find_by_hash(self, question_hash: str) -> Optional[CachedAnswer]:
        row = await self.db.fetch_one(
            "SELECT * FROM answers WHERE question_hash = ?", (question_hash,)
        )
        return self._row_to_answer(row) if row else None

    async def get_all_with_embeddings(self) -> list[CachedAnswer]:
        rows = await self.db.fetch_all(
            "SELECT * FROM answers WHERE embedding != '[]' ORDER BY success_score DESC"
        )
        return [self._row_to_answer(r) for r in rows]

    async def update_score(self, question_hash: str, success: bool) -> None:
        row = await self.db.fetch_one(
            "SELECT success_score, usage_count FROM answers WHERE question_hash = ?",
            (question_hash,),
        )
        if not row:
            return
        current_score = row["success_score"]
        usage = row["usage_count"]
        delta = 0.1 if success else -0.1
        new_score = max(0.0, min(1.0, current_score + delta))
        await self.db.execute(
            "UPDATE answers SET success_score = ?, usage_count = ?, updated_at = ? WHERE question_hash = ?",
            (new_score, usage + 1, datetime.utcnow().isoformat(), question_hash),
        )

    def _row_to_answer(self, row: dict) -> CachedAnswer:
        return CachedAnswer(
            question_hash=row["question_hash"],
            normalized_question=row["normalized_question"],
            answer=row["answer"],
            embedding=json.loads(row.get("embedding") or "[]"),
            success_score=row["success_score"],
            usage_count=row["usage_count"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )
