from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from app.services.job_runtime import job_store

router = APIRouter(prefix="/api/downloads", tags=["downloads"])


@router.get("/health")
def downloads_health() -> dict:
    return {"ok": True}


@router.get("/{job_id}/zip")
async def download_zip(job_id: str, token: str = Query(...)):
    job = await job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if token != job.token:
        raise HTTPException(status_code=403, detail="Invalid download token")
    if not job.zip_ready or not job.zip_path.exists():
        raise HTTPException(status_code=404, detail="ZIP is not available")

    return FileResponse(path=job.zip_path, filename=job.zip_path.name, media_type="application/zip")


@router.get("/{job_id}/report")
async def download_report(job_id: str, token: str = Query(...)):
    job = await job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if token != job.token:
        raise HTTPException(status_code=403, detail="Invalid download token")
    if not job.report_ready or not job.report_path.exists():
        raise HTTPException(status_code=404, detail="Report is not available")

    return FileResponse(path=job.report_path, filename=job.report_path.name, media_type="text/csv")
