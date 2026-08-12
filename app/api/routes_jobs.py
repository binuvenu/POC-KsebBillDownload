import asyncio
import secrets
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from typing import Optional

from app.config import settings
from app.models.job_models import JobState
from app.services.batch_service import BatchService
from app.services.csv_service import parse_csv_bytes, parse_csv_text
from app.services.job_runtime import job_store
from app.services.kseb_client import KSEBClient
from app.services.report_service import write_report
from app.services.validation_service import validate_rows
from app.services.zip_service import create_zip

router = APIRouter(prefix="/api/jobs", tags=["jobs"])

TEMP_ROOT = Path("temp")


def _build_job_paths(job_id: str) -> tuple[Path, Path, Path, Path]:
    job_dir = TEMP_ROOT / job_id
    bills_dir = job_dir / "bills"
    input_csv = job_dir / "input.csv"
    report_csv = job_dir / "processing_report.csv"
    zip_path = job_dir / f"KSEB_Bills_{datetime.now(UTC).date().isoformat()}.zip"
    return job_dir, bills_dir, input_csv, report_csv, zip_path


def _invalid_rows_for_report(invalid_rows: list[dict]) -> list[dict]:
    report_rows = []
    for row in invalid_rows:
        report_rows.append(
            {
                "Name": row.get("Name", ""),
                "MobileNumber": row.get("MobileNumber", ""),
                "ConsumerNumber": row.get("ConsumerNumber", ""),
                "Status": "Invalid",
                "Error": row.get("error", "Invalid row"),
                "Filename": "",
            }
        )
    return report_rows


async def _run_job(job_id: str) -> None:
    job = await job_store.get(job_id)
    if not job:
        return

    service = BatchService(KSEBClient())

    async def on_row_done(row_result: dict[str, str]) -> None:
        def updater(state: JobState) -> None:
            state.processed += 1
            state.results.append(row_result)
            if row_result.get("Status") == "Success":
                state.successful += 1
            else:
                state.failed += 1

        await job_store.update(job_id, updater)

    try:
        await service.process(job_id=job_id, valid_rows=job.valid_rows, bills_dir=job.bills_dir, on_row_done=on_row_done)

        files = [p for p in job.bills_dir.glob("*") if p.is_file()]
        if files:
            create_zip(job.zip_path, files)
            zip_ready = True
            status = "Completed"
        else:
            zip_ready = False
            status = "Completed_No_Success"

        report_rows = _invalid_rows_for_report(job.invalid_rows) + job.results
        write_report(job.report_path, report_rows)

        def finalize(state: JobState) -> None:
            state.report_ready = True
            state.zip_ready = zip_ready
            state.status = status
            state.finished_at = datetime.now(UTC)

        await job_store.update(job_id, finalize)
    except Exception:
        def fail(state: JobState) -> None:
            state.status = "Failed"
            state.finished_at = datetime.now(UTC)
            state.report_ready = True
            report_rows = _invalid_rows_for_report(state.invalid_rows) + state.results
            write_report(state.report_path, report_rows)

        await job_store.update(job_id, fail)


@router.get("/health")
def jobs_health() -> dict:
    return {"ok": True}


@router.post("/upload")
async def upload_csv(
    file: Optional[UploadFile] = File(None),
    csv_text: Optional[str] = Form(None),
) -> dict:
    # Accept either a file upload or pasted text, not both
    if file and file.filename:
        filename = (file.filename or "").strip()
        if not filename.lower().endswith(".csv"):
            raise HTTPException(status_code=400, detail="Only .csv files are allowed")
        content = await file.read()
        max_size_bytes = settings.max_upload_size_mb * 1024 * 1024
        if len(content) > max_size_bytes:
            raise HTTPException(status_code=400, detail=f"File exceeds {settings.max_upload_size_mb} MB limit")
        rows, parse_errors = parse_csv_bytes(content)
        raw_bytes = content
    elif csv_text and csv_text.strip():
        if len(csv_text.encode()) > settings.max_upload_size_mb * 1024 * 1024:
            raise HTTPException(status_code=400, detail=f"Text exceeds {settings.max_upload_size_mb} MB limit")
        rows, parse_errors = parse_csv_text(csv_text)
        raw_bytes = csv_text.encode("utf-8")
    else:
        raise HTTPException(status_code=400, detail="Provide either a CSV file or paste CSV text")

    if len(rows) > settings.max_rows:
        raise HTTPException(status_code=400, detail=f"CSV exceeds max rows limit ({settings.max_rows})")

    if not rows and parse_errors:
        raise HTTPException(status_code=400, detail={"errors": parse_errors})

    valid_rows, invalid_rows = validate_rows(rows)

    job_id = uuid4().hex
    token = secrets.token_urlsafe(24)
    job_dir, bills_dir, input_csv_path, report_path, zip_path = _build_job_paths(job_id)
    bills_dir.mkdir(parents=True, exist_ok=True)
    input_csv_path.write_bytes(raw_bytes)

    job = JobState(
        job_id=job_id,
        token=token,
        job_dir=job_dir,
        bills_dir=bills_dir,
        input_csv_path=input_csv_path,
        report_path=report_path,
        zip_path=zip_path,
        total_records=len(rows),
        valid_records=len(valid_rows),
        invalid_records=len(invalid_rows),
        parse_errors=parse_errors,
        invalid_rows=invalid_rows,
        valid_rows=valid_rows,
        status="Validated" if valid_rows else "Validation_Failed",
    )
    await job_store.create(job)
    return job.to_public_dict()


@router.post("/{job_id}/start")
async def start_job(job_id: str, wait: bool = False) -> dict:
    job = await job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status == "Processing":
        return job.to_public_dict()
    if job.status in {"Completed", "Completed_No_Success", "Failed"}:
        return job.to_public_dict()
    if not job.valid_rows:
        raise HTTPException(status_code=400, detail="No valid rows available to process")

    def mark_processing(state: JobState) -> None:
        state.status = "Processing"

    await job_store.update(job_id, mark_processing)
    if wait:
        await _run_job(job_id)
    else:
        asyncio.create_task(_run_job(job_id))
    updated = await job_store.get(job_id)
    return updated.to_public_dict() if updated else {"jobId": job_id, "status": "Processing"}


@router.get("/{job_id}")
async def get_job(job_id: str) -> dict:
    job = await job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job.to_public_dict()
