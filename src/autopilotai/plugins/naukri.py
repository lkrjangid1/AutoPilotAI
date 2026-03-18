from .base import BaseJobPlugin
from autopilotai.schemas import Job, JobSearchFilter


class NaukriPlugin(BaseJobPlugin):
    name = "Naukri"
    domain = "naukri.com"
    version = "1.0.0"

    async def search_jobs(self, filters: JobSearchFilter, page) -> list[Job]:
        raise NotImplementedError("Naukri plugin coming soon")

    async def open_job(self, job: Job, page) -> bool:
        raise NotImplementedError("Naukri plugin coming soon")
