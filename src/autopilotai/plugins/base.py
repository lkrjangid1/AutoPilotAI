from abc import ABC, abstractmethod
from autopilotai.schemas import Job, JobSearchFilter, ApplicationState, UserProfile


class BaseJobPlugin(ABC):
    name: str = ""
    domain: str = ""
    version: str = "1.0.0"
    enabled: bool = True

    @abstractmethod
    async def search_jobs(self, filters: JobSearchFilter, page) -> list[Job]:
        """Search for jobs and return normalized Job objects."""
        pass

    @abstractmethod
    async def open_job(self, job: Job, page) -> bool:
        """Navigate to the job apply page. Returns True if successful."""
        pass

    async def apply(
        self,
        job: Job,
        profile: UserProfile,
        page,
        flow_engine,
        state: ApplicationState,
    ) -> ApplicationState:
        """Execute the full application flow. Default uses generic flow engine."""
        if not await self.open_job(job, page):
            state.mark_failed("Failed to open job page")
            return state
        return await flow_engine.run(page, job, profile, state)

    async def check_login(self, page) -> bool:
        """Check if user is logged in. Override per platform."""
        from autopilotai.browser.dom_utils import check_login_required
        return not await check_login_required(page)

    def normalize_job(self, raw: dict) -> dict:
        """Normalize raw scraped job data to standard format."""
        return raw
