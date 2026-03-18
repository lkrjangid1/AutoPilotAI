import json
import logging
from datetime import datetime
from typing import Optional
from ..database import Database
from autopilotai.schemas import Job, JobScore

logger = logging.getLogger(__name__)


class JobRepository:
    def __init__(self, db: Database):
        self.db = db

    async def save_job(self, job: Job) -> None:
        await self.db.execute(
            """
            INSERT OR REPLACE INTO jobs
            (id, title, company, location, url, platform, description, required_skills,
             salary_min, salary_max, is_remote, posted_date, apply_url, scraped_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                job.id, job.title, job.company, job.location, job.url,
                job.platform, job.description, json.dumps(job.required_skills),
                job.salary_min, job.salary_max, int(job.is_remote),
                job.posted_date, job.apply_url, job.scraped_at.isoformat(),
            ),
        )

    async def get_job(self, job_id: str) -> Optional[Job]:
        row = await self.db.fetch_one("SELECT * FROM jobs WHERE id = ?", (job_id,))
        return self._row_to_job(row) if row else None

    async def get_by_url(self, url: str) -> Optional[Job]:
        row = await self.db.fetch_one("SELECT * FROM jobs WHERE url = ?", (url,))
        return self._row_to_job(row) if row else None

    async def check_duplicate(self, url: str) -> bool:
        count = await self.db.fetch_scalar(
            "SELECT COUNT(*) FROM jobs WHERE url = ?", (url,)
        )
        return (count or 0) > 0

    async def check_duplicate_by_hash(self, title: str, company: str) -> bool:
        import hashlib
        hash_val = hashlib.sha256(f"{title.lower()}{company.lower()}".encode()).hexdigest()[:16]
        count = await self.db.fetch_scalar(
            "SELECT COUNT(*) FROM applications a JOIN jobs j ON a.job_id = j.id "
            "WHERE a.status IN ('completed', 'in_progress') "
            "AND LOWER(j.title) = LOWER(?) AND LOWER(j.company) = LOWER(?)",
            (title, company),
        )
        return (count or 0) > 0

    async def save_score(self, score: JobScore) -> None:
        await self.db.execute(
            "UPDATE jobs SET score = ?, score_reasoning = ? WHERE id = ?",
            (score.score, score.reasoning, score.job_id),
        )

    async def list_by_platform(self, platform: str, limit: int = 100) -> list[Job]:
        rows = await self.db.fetch_all(
            "SELECT * FROM jobs WHERE platform = ? ORDER BY scraped_at DESC LIMIT ?",
            (platform, limit),
        )
        return [self._row_to_job(r) for r in rows if r]

    async def list_above_score(self, threshold: float) -> list[Job]:
        rows = await self.db.fetch_all(
            "SELECT * FROM jobs WHERE score >= ? ORDER BY score DESC",
            (threshold,),
        )
        return [self._row_to_job(r) for r in rows if r]

    def _row_to_job(self, row: dict) -> Job:
        return Job(
            id=row["id"],
            title=row["title"],
            company=row["company"],
            location=row.get("location"),
            url=row["url"],
            platform=row["platform"],
            description=row.get("description"),
            required_skills=json.loads(row.get("required_skills") or "[]"),
            salary_min=row.get("salary_min"),
            salary_max=row.get("salary_max"),
            is_remote=bool(row.get("is_remote", 0)),
            posted_date=row.get("posted_date"),
            apply_url=row.get("apply_url"),
            scraped_at=datetime.fromisoformat(row["scraped_at"]),
        )
