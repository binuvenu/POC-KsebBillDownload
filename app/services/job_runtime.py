import asyncio
from collections.abc import Callable
from typing import Awaitable

from app.models.job_models import JobState


class JobRuntimeStore:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._jobs: dict[str, JobState] = {}

    async def create(self, job: JobState) -> None:
        async with self._lock:
            self._jobs[job.job_id] = job

    async def get(self, job_id: str) -> JobState | None:
        async with self._lock:
            return self._jobs.get(job_id)

    async def update(self, job_id: str, updater: Callable[[JobState], None]) -> JobState | None:
        async with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            updater(job)
            return job


job_store = JobRuntimeStore()
