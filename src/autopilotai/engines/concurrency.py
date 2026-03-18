from __future__ import annotations
import asyncio
import heapq
import logging
from dataclasses import dataclass, field
from typing import Callable, Any
from autopilotai.schemas import Job, UserProfile

logger = logging.getLogger(__name__)


@dataclass(order=True)
class PrioritizedJob:
    priority: float  # negative score (lower = higher priority in min-heap)
    job: Job = field(compare=False)


class ApplicationWorkerPool:
    def __init__(self, max_workers: int = 3):
        self.max_workers = max_workers
        self._semaphore = asyncio.Semaphore(max_workers)
        self._queue: list[PrioritizedJob] = []
        self._active_tasks: list[asyncio.Task] = []
        self._results: list[dict] = []

    def enqueue(self, job: Job, score: float) -> None:
        heapq.heappush(self._queue, PrioritizedJob(priority=-score, job=job))

    def enqueue_batch(self, jobs: list[tuple[Job, float]]) -> None:
        for job, score in jobs:
            self.enqueue(job, score)

    async def run(
        self,
        profile: UserProfile,
        apply_func: Callable,
        on_complete: Callable | None = None,
    ) -> list[dict]:
        tasks = []
        while self._queue:
            prioritized = heapq.heappop(self._queue)
            task = asyncio.create_task(
                self._worker(prioritized.job, profile, apply_func, on_complete)
            )
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)
        for r in results:
            if isinstance(r, Exception):
                logger.error(f"Worker error: {r}")
            elif r:
                self._results.append(r)

        return self._results

    async def _worker(
        self,
        job: Job,
        profile: UserProfile,
        apply_func: Callable,
        on_complete: Callable | None,
    ) -> dict:
        async with self._semaphore:
            logger.info(f"Worker started: {job.title} at {job.company}")
            try:
                result = await apply_func(job, profile)
                if on_complete:
                    await on_complete(job, result)
                return {"job_id": job.id, "status": "success", "result": result}
            except Exception as e:
                logger.error(f"Worker failed for {job.id}: {e}")
                return {"job_id": job.id, "status": "failed", "error": str(e)}

    @property
    def queue_size(self) -> int:
        return len(self._queue)
