from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class SelectorPattern(BaseModel):
    id: Optional[int] = None
    domain: str
    page_type: str  # login, job_list, apply_form, confirmation
    element_purpose: str  # email_field, next_button, submit_button, etc.
    selector: str
    fallback_selectors: list[str] = Field(default_factory=list)
    success_count: int = 0
    fail_count: int = 0
    last_verified: Optional[datetime] = None
    version: int = 1
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def reliability_score(self) -> float:
        total = self.success_count + self.fail_count
        if total == 0:
            return 0.5
        return self.success_count / total


class WorkflowPattern(BaseModel):
    id: Optional[int] = None
    domain: str
    steps: list[dict] = Field(default_factory=list)
    version: int = 1
    last_success: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
