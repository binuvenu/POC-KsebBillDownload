import pytest
from pathlib import Path

from app.services.batch_service import BatchService
from app.services.kseb_client import KSEBClient, KSEBResult


class DummyClient(KSEBClient):
    async def fetch_latest_bill(self, consumer_number: str, mobile_number: str) -> KSEBResult:
        if consumer_number == "bad":
            return KSEBResult(ok=False, status="Failed", error="Consumer not found")
        return KSEBResult(ok=True, status="Success", content=b"%PDF-1.4", extension="pdf")


@pytest.mark.anyio
async def test_batch_mixed_results(tmp_path: Path):
    service = BatchService(DummyClient())
    rows = [
        {"Name": "A", "MobileNumber": "1", "ConsumerNumber": "ok1"},
        {"Name": "B", "MobileNumber": "2", "ConsumerNumber": "bad"},
    ]
    summary, results = await service.process("job1", rows, tmp_path)
    assert summary.success == 1
    assert summary.failed == 1
    assert len(results) == 2
