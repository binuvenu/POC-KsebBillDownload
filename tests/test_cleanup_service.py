from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.services.cleanup_service import cleanup_old_jobs


def test_cleanup_removes_only_expired_job_dirs(tmp_path: Path):
    expired = tmp_path / "expired"
    fresh = tmp_path / "fresh"
    expired.mkdir()
    fresh.mkdir()
    (expired / "file.txt").write_text("old", encoding="utf-8")
    (fresh / "file.txt").write_text("new", encoding="utf-8")

    old_time = datetime.now(UTC) - timedelta(hours=10)
    ts = old_time.timestamp()
    expired.touch()
    (expired / "file.txt").touch()
    import os
    os.utime(expired, (ts, ts))
    os.utime(expired / "file.txt", (ts, ts))

    removed = cleanup_old_jobs(tmp_path, ttl_hours=1)

    assert removed == 1
    assert not expired.exists()
    assert fresh.exists()


def test_cleanup_missing_root_is_safe(tmp_path: Path):
    missing = tmp_path / "nope"
    removed = cleanup_old_jobs(missing, ttl_hours=1)
    assert removed == 0
