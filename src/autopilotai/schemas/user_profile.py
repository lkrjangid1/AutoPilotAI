from pydantic import BaseModel, EmailStr, Field
from typing import Optional


class Skill(BaseModel):
    name: str
    level: str = "intermediate"  # beginner, intermediate, advanced, expert
    years: float = 0.0


class Experience(BaseModel):
    company: str
    title: str
    start_date: str
    end_date: Optional[str] = None  # None = current
    location: Optional[str] = None
    bullets: list[str] = Field(default_factory=list)
    is_current: bool = False

    @property
    def duration_years(self) -> float:
        from datetime import datetime
        try:
            start = datetime.strptime(self.start_date, "%Y-%m")
            end = datetime.now() if self.is_current else datetime.strptime(self.end_date or "", "%Y-%m")
            return max(0, (end - start).days / 365.25)
        except Exception:
            return 0.0


class Education(BaseModel):
    institution: str
    degree: str
    field_of_study: str
    graduation_year: Optional[int] = None
    gpa: Optional[float] = None


class JobPreferences(BaseModel):
    roles: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    remote_ok: bool = True
    experience_years: Optional[float] = None
    notice_period_days: int = 30
    employment_types: list[str] = Field(default_factory=lambda: ["full-time"])


class UserProfile(BaseModel):
    name: str
    email: str
    phone: str
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    summary: Optional[str] = None
    skills: list[Skill] = Field(default_factory=list)
    experiences: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    preferences: JobPreferences = Field(default_factory=JobPreferences)
    resume_path: Optional[str] = None

    @property
    def total_experience_years(self) -> float:
        return sum(exp.duration_years for exp in self.experiences)

    @property
    def skill_names(self) -> list[str]:
        return [s.name.lower() for s in self.skills]

    def to_summary_text(self) -> str:
        skills_str = ", ".join(s.name for s in self.skills[:15])
        exp_str = "; ".join(
            f"{e.title} at {e.company} ({e.start_date}-{e.end_date or 'present'})"
            for e in self.experiences[:3]
        )
        return (
            f"Name: {self.name}\n"
            f"Email: {self.email}\n"
            f"Phone: {self.phone}\n"
            f"Location: {self.location or 'Not specified'}\n"
            f"Total Experience: {self.total_experience_years:.1f} years\n"
            f"Skills: {skills_str}\n"
            f"Experience: {exp_str}\n"
            f"Preferences: {', '.join(self.preferences.roles)}"
        )
