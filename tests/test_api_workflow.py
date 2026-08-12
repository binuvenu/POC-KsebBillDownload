import time

from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


def test_upload_and_process_workflow():
    settings.kseb_mode = "mock"
    client = TestClient(app)

    csv_bytes = b"Name,MobileNumber,ConsumerNumber\nJohn,9876543210,0000000001238\nJane,9876543210,0000000001239\n"
    upload = client.post(
        "/api/jobs/upload",
        files={"file": ("consumers.csv", csv_bytes, "text/csv")},
    )
    assert upload.status_code == 200
    payload = upload.json()
    assert payload["validRecords"] == 2

    job_id = payload["jobId"]
    start = client.post(f"/api/jobs/{job_id}/start?wait=true")
    assert start.status_code == 200

    done = None
    for _ in range(30):
        status = client.get(f"/api/jobs/{job_id}")
        assert status.status_code == 200
        done = status.json()
        if done["status"] in {"Completed", "Completed_No_Success", "Failed"}:
            break
        time.sleep(0.1)

    assert done is not None
    assert done["status"] in {"Completed", "Completed_No_Success"}
    assert done["successful"] >= 1
    assert done["downloads"]["report"]
