from .base import BaseJobPlugin
from autopilotai.schemas import Job, JobSearchFilter


class IndeedPlugin(BaseJobPlugin):
    name = "Indeed"
    domain = "indeed.com"
    version = "1.0.0"

    async def search_jobs(self, filters: JobSearchFilter, page) -> list[Job]:
        raise NotImplementedError("Indeed plugin coming soon")

    async def open_job(self, job: Job, page) -> bool:
        raise NotImplementedError("Indeed plugin coming soon")
