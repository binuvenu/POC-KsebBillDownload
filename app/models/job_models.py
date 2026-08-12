from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass
class JobSummary:
    job_id: str
    total: int = 0
    valid: int = 0
    invalid: int = 0
    success: int = 0
    failed: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class JobState:
    job_id: str
    token: str
    job_dir: Path
    bills_dir: Path
    input_csv_path: Path
    report_path: Path
    zip_path: Path
    status: str = "Validated"
    total_records: int = 0
    valid_records: int = 0
    invalid_records: int = 0
    processed: int = 0
    successful: int = 0
    failed: int = 0
    parse_errors: list[str] = field(default_factory=list)
    invalid_rows: list[dict[str, Any]] = field(default_factory=list)
    valid_rows: list[dict[str, str]] = field(default_factory=list)
    results: list[dict[str, str]] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    finished_at: datetime | None = None
    zip_ready: bool = False
    report_ready: bool = False

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "jobId": self.job_id,
            "status": self.status,
            "totalRecords": self.total_records,
            "validRecords": self.valid_records,
            "invalidRecords": self.invalid_records,
            "processed": self.processed,
            "successful": self.successful,
            "failed": self.failed,
            "parseErrors": self.parse_errors,
            "invalidRows": self.invalid_rows,
            "recentResults": self.results[-15:],
            "downloads": {
                "zip": f"/api/downloads/{self.job_id}/zip?token={self.token}" if self.zip_ready else "",
                "report": f"/api/downloads/{self.job_id}/report?token={self.token}" if self.report_ready else "",
            },
        }
