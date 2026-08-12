import pytest

from app.services.kseb_client import KSEBClient, KSEBResult


class RetryClient(KSEBClient):
    def __init__(self):
        self.calls = 0

    async def _fetch_live_once(self, consumer_number: str, mobile_number: str) -> KSEBResult:  # type: ignore[override]
        _ = (consumer_number, mobile_number)
        self.calls += 1
        if self.calls < 3:
            return KSEBResult(ok=False, status="KSEB Server Error", error="HTTP 503")
        return KSEBResult(ok=True, status="Success", content=b"%PDF", extension="pdf")


class NonRetryClient(KSEBClient):
    async def _fetch_live_once(self, consumer_number: str, mobile_number: str) -> KSEBResult:  # type: ignore[override]
        _ = (consumer_number, mobile_number)
        return KSEBResult(ok=False, status="Consumer Not Found", error="Not found")


@pytest.mark.anyio
async def test_live_retry_succeeds_after_transient_errors(monkeypatch):
    monkeypatch.setattr("app.services.kseb_client.settings.kseb_mode", "live")
    monkeypatch.setattr("app.services.kseb_client.settings.kseb_billview_url", "https://old.kseb.in/billview/index.php")
    monkeypatch.setattr("app.services.kseb_client.settings.retry_count", 2)
    monkeypatch.setattr("app.services.kseb_client.settings.retry_base_delay_seconds", 0)

    client = RetryClient()
    result = await client.fetch_latest_bill("123456", "9876543210")

    assert result.ok is True
    assert client.calls == 3


@pytest.mark.anyio
async def test_live_non_retryable_stops_immediately(monkeypatch):
    monkeypatch.setattr("app.services.kseb_client.settings.kseb_mode", "live")
    monkeypatch.setattr("app.services.kseb_client.settings.kseb_billview_url", "https://old.kseb.in/billview/index.php")
    monkeypatch.setattr("app.services.kseb_client.settings.retry_count", 5)

    client = NonRetryClient()
    result = await client.fetch_latest_bill("123456", "9876543210")

    assert result.ok is False
    assert result.status == "Consumer Not Found"
