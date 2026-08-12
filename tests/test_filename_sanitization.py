from app.services.filename_service import build_bill_filename


def test_filename_sanitization():
    name = "../John/Doe"
    filename = build_bill_filename("00123", name, "pdf")
    assert ".." not in filename
    assert "/" not in filename
    assert filename.endswith(".pdf")
