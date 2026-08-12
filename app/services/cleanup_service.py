from datetime import UTC, datetime, timedelta
from pathlib import Path


def cleanup_old_jobs(temp_root: Path, ttl_hours: int) -> int:
    if not temp_root.exists() or not temp_root.is_dir():
        return 0

    cutoff = datetime.now(UTC) - timedelta(hours=ttl_hours)
    removed = 0
    for path in temp_root.iterdir():
        if not path.is_dir():
            continue
        mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
        if mtime < cutoff:
            if _delete_job_dir(path):
                removed += 1
    return removed


def _delete_job_dir(path: Path) -> bool:
    try:
        for child in path.rglob("*"):
            if child.is_file():
                child.unlink(missing_ok=True)
        for child in sorted(path.rglob("*"), reverse=True):
            if child.is_dir():
                child.rmdir()
        path.rmdir()
        return True
    except OSError:
        return False
