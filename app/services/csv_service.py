import csv
from io import StringIO
from typing import List, Dict, Tuple

REQUIRED_COLUMNS = ["Name", "MobileNumber", "ConsumerNumber"]


def _has_header(first_line: str) -> bool:
    """Return True if the first line looks like a header row."""
    lowered = first_line.lower()
    return all(col.lower() in lowered for col in ("name", "mobilenumber", "consumernumber"))


def parse_csv_text(text: str) -> Tuple[List[Dict[str, str]], List[str]]:
    """Parse CSV from a string, with or without a header row."""
    if not text.strip():
        return [], ["CSV content is empty"]

    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return [], ["CSV content is empty"]

    if _has_header(lines[0]):
        reader = csv.DictReader(StringIO(text))
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            return [], [f"Missing required columns: {', '.join(missing)}"]
        rows: List[Dict[str, str]] = []
        errors: List[str] = []
        for idx, row in enumerate(reader, start=2):
            if row is None:
                errors.append(f"Row {idx}: malformed row")
                continue
            if None in row:
                errors.append(f"Row {idx}: malformed row (column mismatch)")
                continue
            rows.append({k: (row.get(k) or "") for k in REQUIRED_COLUMNS})
        return rows, errors
    else:
        # No header — treat columns positionally: Name, MobileNumber, ConsumerNumber
        rows = []
        errors = []
        for idx, line in enumerate(lines, start=1):
            parts = next(csv.reader([line]))
            if len(parts) < 3:
                errors.append(f"Row {idx}: expected 3 columns, got {len(parts)}")
                continue
            rows.append({
                "Name": parts[0].strip(),
                "MobileNumber": parts[1].strip(),
                "ConsumerNumber": parts[2].strip(),
            })
        return rows, errors


def parse_csv_bytes(content: bytes) -> Tuple[List[Dict[str, str]], List[str]]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = content.decode("latin-1")
        except Exception:
            return [], ["Unable to decode CSV file"]
    return parse_csv_text(text)
