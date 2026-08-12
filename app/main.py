import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes_downloads import router as downloads_router
from app.api.routes_jobs import router as jobs_router
from app.config import settings
from app.services.cleanup_service import cleanup_old_jobs

static_dir = Path(__file__).parent / "static"
templates_dir = Path(__file__).parent / "templates"
cleanup_task: asyncio.Task | None = None


async def _cleanup_loop() -> None:
    temp_root = Path("temp")
    temp_root.mkdir(parents=True, exist_ok=True)
    while True:
        cleanup_old_jobs(temp_root=temp_root, ttl_hours=settings.job_ttl_hours)
        await asyncio.sleep(max(settings.cleanup_interval_minutes, 1) * 60)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global cleanup_task
    if cleanup_task is None:
        cleanup_task = asyncio.create_task(_cleanup_loop())
    try:
        yield
    finally:
        if cleanup_task:
            cleanup_task.cancel()
            try:
                await cleanup_task
            except asyncio.CancelledError:
                pass
            cleanup_task = None


app = FastAPI(title=settings.app_name, lifespan=lifespan)
templates = Jinja2Templates(directory=str(templates_dir))
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

app.include_router(jobs_router)
app.include_router(downloads_router)


@app.get("/health")
def health() -> dict:
    return {"ok": True, "app": settings.app_name}


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "app_name": settings.app_name, "kseb_mode": settings.kseb_mode.lower()},
    )
