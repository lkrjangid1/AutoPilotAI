import logging
from pydantic import BaseModel
from autopilotai.config.constants import SCORING_WEIGHTS
from autopilotai.llm.base import BaseLLM
from autopilotai.llm.embeddings import EmbeddingService, cosine_similarity
from autopilotai.schemas import Job, JobScore, UserProfile

logger = logging.getLogger(__name__)


class ScoreBreakdown(BaseModel):
    skills_match: float = 0.0
    experience_match: float = 0.0
    location_salary: float = 0.0
    keyword_match: float = 0.0


class JobScorer:
    def __init__(self, llm: BaseLLM):
        self.llm = llm
        self.embedding_service = EmbeddingService(llm)
        self._score_cache: dict[str, JobScore] = {}

    async def score(self, job: Job, profile: UserProfile) -> JobScore:
        cache_key = f"{job.id}:{profile.email}"
        if cache_key in self._score_cache:
            return self._score_cache[cache_key]

        breakdown = ScoreBreakdown()
        description = (job.description or "").lower()
        user_skills = [s.lower() for s in profile.skill_names]

        # 1. Skills match (40%) — embedding similarity
        breakdown.skills_match = await self._score_skills(description, user_skills)

        # 2. Experience match (30%)
        breakdown.experience_match = self._score_experience(job, profile)

        # 3. Location/salary match (20%)
        breakdown.location_salary = self._score_location_salary(job, profile)

        # 4. Keyword match (10%)
        breakdown.keyword_match = self._score_keywords(description, user_skills)

        total = (
            breakdown.skills_match * SCORING_WEIGHTS["skills_match"]
            + breakdown.experience_match * SCORING_WEIGHTS["experience_match"]
            + breakdown.location_salary * SCORING_WEIGHTS["location_salary"]
            + breakdown.keyword_match * SCORING_WEIGHTS["keyword_match"]
        ) * 100

        score = JobScore(
            job_id=job.id,
            score=round(min(100.0, max(0.0, total)), 1),
            reasoning=self._generate_reasoning(breakdown, job, profile),
            breakdown={
                "skills_match": round(breakdown.skills_match * 100, 1),
                "experience_match": round(breakdown.experience_match * 100, 1),
                "location_salary": round(breakdown.location_salary * 100, 1),
                "keyword_match": round(breakdown.keyword_match * 100, 1),
            },
        )

        self._score_cache[cache_key] = score
        return score

    async def _score_skills(self, description: str, user_skills: list[str]) -> float:
        if not user_skills or not description:
            return 0.3
        try:
            skills_text = " ".join(user_skills)
            sim = await self.embedding_service.similarity(skills_text, description[:1000])
            return min(1.0, sim * 1.5)  # Scale up slightly
        except Exception:
            return self._score_keywords(description, user_skills)

    def _score_experience(self, job: Job, profile: UserProfile) -> float:
        user_years = profile.total_experience_years
        desc = (job.description or "").lower()

        # Check for experience requirements in description
        import re
        matches = re.findall(r"(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s*)?experience", desc)
        if matches:
            required_years = float(matches[0])
            if user_years >= required_years:
                return 1.0
            elif user_years >= required_years * 0.75:
                return 0.8
            elif user_years >= required_years * 0.5:
                return 0.5
            return 0.2
        return 0.7  # No explicit requirement

    def _score_location_salary(self, job: Job, profile: UserProfile) -> float:
        score = 0.0
        prefs = profile.preferences

        # Remote preference
        if job.is_remote and prefs.remote_ok:
            score += 0.5
        elif not job.is_remote:
            if job.location and prefs.locations:
                loc_lower = job.location.lower()
                if any(loc.lower() in loc_lower for loc in prefs.locations):
                    score += 0.5
                else:
                    score += 0.2
            else:
                score += 0.4

        # Salary match
        if prefs.salary_min and job.salary_max:
            if job.salary_max >= prefs.salary_min:
                score += 0.5
            else:
                score += 0.1
        else:
            score += 0.4

        return min(1.0, score)

    def _score_keywords(self, description: str, user_skills: list[str]) -> float:
        if not user_skills or not description:
            return 0.3
        matches = sum(1 for skill in user_skills if skill in description)
        return min(1.0, matches / max(len(user_skills), 1))

    def _generate_reasoning(self, breakdown: ScoreBreakdown, job: Job, profile: UserProfile) -> str:
        parts = []
        if breakdown.skills_match >= 0.8:
            parts.append("Strong skills match")
        elif breakdown.skills_match >= 0.5:
            parts.append("Moderate skills match")
        else:
            parts.append("Low skills overlap")

        user_years = profile.total_experience_years
        parts.append(f"{user_years:.0f}yrs experience")

        if job.is_remote and profile.preferences.remote_ok:
            parts.append("Remote-friendly")

        return "; ".join(parts)
