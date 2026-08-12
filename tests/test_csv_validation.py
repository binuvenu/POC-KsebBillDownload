from app.services.csv_service import parse_csv_bytes, parse_csv_text


def test_parse_csv_ok():
    content = b"Name,MobileNumber,ConsumerNumber\nJohn,9999999999,0000000000123\n"
    rows, errors = parse_csv_bytes(content)
    assert not errors
    assert rows[0]["ConsumerNumber"] == "0000000000123"


def test_parse_csv_no_header():
    content = b"John Doe,9876543210,0000000000123\nJane Smith,9123456789,0000000000124\n"
    rows, errors = parse_csv_bytes(content)
    assert not errors
    assert len(rows) == 2
    assert rows[0]["Name"] == "John Doe"
    assert rows[1]["ConsumerNumber"] == "0000000000124"


def test_parse_csv_text_no_header():
    text = "John,9876543210,0000000000123"
    rows, errors = parse_csv_text(text)
    assert not errors
    assert rows[0]["Name"] == "John"


def test_parse_csv_text_with_header():
    text = "Name,MobileNumber,ConsumerNumber\nJohn,9876543210,0000000000123"
    rows, errors = parse_csv_text(text)
    assert not errors
    assert rows[0]["ConsumerNumber"] == "0000000000123"


def test_parse_csv_text_too_few_columns():
    text = "John,9876543210"
    rows, errors = parse_csv_text(text)
    assert rows == []
    assert errors
