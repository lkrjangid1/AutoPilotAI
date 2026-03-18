from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class JobSearchFilter(BaseModel):
    roles: list[str] = Field(default_factory=list)
    location: Optional[str] = None
    remote: bool = False
    experience_years_min: Optional[float] = None
    experience_years_max: Optional[float] = None
    salary_min: Optional[int] = None
    keywords: list[str] = Field(default_factory=list)
    platforms: list[str] = Field(default_factory=lambda: ["linkedin"])
    max_results: int = 50


class Job(BaseModel):
    id: str
    title: str
    company: str
    location: Optional[str] = None
    url: str
    platform: str
    description: Optional[str] = None
    required_skills: list[str] = Field(default_factory=list)
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    is_remote: bool = False
    posted_date: Optional[str] = None
    apply_url: Optional[str] = None
    scraped_at: datetime = Field(default_factory=datetime.utcnow)

    def description_hash(self) -> str:
        import hashlib
        text = f"{self.title.lower()}{self.company.lower()}"
        return hashlib.sha256(text.encode()).hexdigest()[:16]


class JobScore(BaseModel):
    job_id: str
    score: float = Field(ge=0.0, le=100.0)
    reasoning: str = ""
    breakdown: dict[str, float] = Field(default_factory=dict)
    scored_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def is_above_threshold(self) -> bool:
        from autopilotai.config import get_settings
        return self.score >= get_settings().score_threshold
