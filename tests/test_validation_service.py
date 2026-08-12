from app.services.validation_service import validate_rows


def test_validate_rows_flags_duplicates_and_mobile_format():
    rows = [
        {"Name": "John", "MobileNumber": "9876543210", "ConsumerNumber": "0000000001234"},
        {"Name": "Jane", "MobileNumber": "987654321", "ConsumerNumber": "0000000001235"},
        {"Name": "Jake", "MobileNumber": "9876543210", "ConsumerNumber": "0000000001234"},
    ]

    valid, invalid = validate_rows(rows)

    assert len(valid) == 1
    assert len(invalid) == 2
    assert any(i["error"] == "MobileNumber must be a 10-digit string" for i in invalid)
    assert any(i["error"] == "Duplicate ConsumerNumber" for i in invalid)
