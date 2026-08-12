import asyncio
from pathlib import Path
from typing import Awaitable, Callable

from app.models.job_models import JobSummary
from app.config import settings
from app.services.filename_service import build_bill_filename
from app.services.kseb_client import KSEBClient


class BatchService:
    def __init__(self, client: KSEBClient):
        self.client = client

    async def process(
        self,
        job_id: str,
        valid_rows: list[dict],
        bills_dir: Path,
        on_row_done: Callable[[dict[str, str]], Awaitable[None]] | None = None,
    ) -> tuple[JobSummary, list[dict]]:
        summary = JobSummary(job_id=job_id, total=len(valid_rows), valid=len(valid_rows))
        results = []

        for index, row in enumerate(valid_rows):
            result = await self.client.fetch_latest_bill(row["ConsumerNumber"], row["MobileNumber"])
            if result.ok:
                filename = build_bill_filename(row["ConsumerNumber"], row["Name"], result.extension or "bin")
                (bills_dir / filename).write_bytes(result.content)
                summary.success += 1
                row_result = {**row, "Status": "Success", "Error": "", "Filename": filename}
            else:
                summary.failed += 1
                row_result = {**row, "Status": "Failed", "Error": result.error or result.status, "Filename": ""}

            results.append(row_result)
            if on_row_done:
                await on_row_done(row_result)

            # Keep request pace conservative to avoid stressing upstream systems.
            if index < len(valid_rows) - 1:
                await asyncio.sleep(settings.request_delay_seconds)

        return summary, results
