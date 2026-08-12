import csv
from io import StringIO
from typing import List, Dict, Tuple

REQUIRED_COLUMNS = ["Name", "MobileNumber", "ConsumerNumber"]


def parse_csv_bytes(content: bytes) -> Tuple[List[Dict[str, str]], List[str]]:
    errors: List[str] = []
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = content.decode("latin-1")
        except Exception:
            return [], ["Unable to decode CSV file"]

    if not text.strip():
        return [], ["CSV file is empty"]

    reader = csv.DictReader(StringIO(text))
    if not reader.fieldnames:
        return [], ["CSV header row is missing"]

    missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
    if missing:
        return [], [f"Missing required columns: {', '.join(missing)}"]

    rows: List[Dict[str, str]] = []
    for idx, row in enumerate(reader, start=2):
        if row is None:
            errors.append(f"Row {idx}: malformed row")
            continue
        if None in row:
            errors.append(f"Row {idx}: malformed row (column mismatch)")
            continue
        rows.append({k: (row.get(k) or "") for k in REQUIRED_COLUMNS})

    return rows, errors
