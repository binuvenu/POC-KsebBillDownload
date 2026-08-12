from app.services.csv_service import parse_csv_bytes


def test_parse_csv_ok():
    content = b"Name,MobileNumber,ConsumerNumber\nJohn,9999999999,0000000000123\n"
    rows, errors = parse_csv_bytes(content)
    assert not errors
    assert rows[0]["ConsumerNumber"] == "0000000000123"
