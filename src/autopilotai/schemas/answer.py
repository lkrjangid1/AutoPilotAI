from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class AnswerRequest(BaseModel):
    question: str
    job_description: str = ""
    profile_summary: str = ""
    job_title: str = ""
    company: str = ""


class CachedAnswer(BaseModel):
    question_hash: str
    normalized_question: str
    answer: str
    embedding: list[float] = Field(default_factory=list)
    success_score: float = 0.5
    usage_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def update_score(self, success: bool, weight: float = 0.1) -> None:
        delta = weight if success else -weight
        self.success_score = max(0.0, min(1.0, self.success_score + delta))
        self.usage_count += 1
        self.updated_at = datetime.utcnow()


class AnswerResult(BaseModel):
    answer: str
    confidence: float = Field(ge=0.0, le=1.0)
    from_cache: bool = False
    question_hash: str = ""
