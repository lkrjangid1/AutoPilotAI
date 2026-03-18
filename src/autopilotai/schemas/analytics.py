from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ApplicationStats(BaseModel):
    total_found: int = 0
    total_applied: int = 0
    successful: int = 0
    failed: int = 0
    pending: int = 0
    skipped: int = 0
    duplicates_avoided: int = 0

    @property
    def success_rate(self) -> float:
        if self.total_applied == 0:
            return 0.0
        return self.successful / self.total_applied * 100

    @property
    def failure_rate(self) -> float:
        if self.total_applied == 0:
            return 0.0
        return self.failed / self.total_applied * 100


class LLMStats(BaseModel):
    total_calls: int = 0
    cache_hits: int = 0
    total_tokens_estimated: int = 0
    provider: str = "ollama"

    @property
    def cache_hit_rate(self) -> float:
        if self.total_calls == 0:
            return 0.0
        return self.cache_hits / self.total_calls * 100


class DailyCount(BaseModel):
    date: str
    applied: int = 0
    successful: int = 0
    failed: int = 0


class DashboardData(BaseModel):
    stats: ApplicationStats = Field(default_factory=ApplicationStats)
    llm_stats: LLMStats = Field(default_factory=LLMStats)
    daily_counts: list[DailyCount] = Field(default_factory=list)
    recent_applications: list[dict] = Field(default_factory=list)
    top_companies: list[dict] = Field(default_factory=list)
    active_workers: int = 0
    last_updated: datetime = Field(default_factory=datetime.utcnow)
