from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from .user_profile import UserProfile


class ResumeData(BaseModel):
    profile: UserProfile
    highlighted_skills: list[str] = Field(default_factory=list)
    reordered_experiences: list[dict] = Field(default_factory=list)
    custom_summary: Optional[str] = None
    keywords_injected: list[str] = Field(default_factory=list)
    job_id: Optional[str] = None
    company: Optional[str] = None


class ResumeVariant(BaseModel):
    id: str
    job_id: Optional[str] = None
    company: Optional[str] = None
    job_title: Optional[str] = None
    file_path: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    success_count: int = 0
    usage_count: int = 0

    @property
    def success_rate(self) -> float:
        if self.usage_count == 0:
            return 0.0
        return self.success_count / self.usage_count
