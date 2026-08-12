from pathlib import Path

from app.services.report_service import write_report


def test_report_written(tmp_path: Path):
    report = tmp_path / "report.csv"
    write_report(report, [{"Name": "John", "MobileNumber": "999", "ConsumerNumber": "001", "Status": "Success", "Error": "", "Filename": "001_John.pdf"}])
    text = report.read_text(encoding="utf-8")
    assert "ConsumerNumber" in text
    assert "001_John.pdf" in text
