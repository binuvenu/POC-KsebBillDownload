import csv
from pathlib import Path


def write_report(path: Path, rows: list[dict]) -> None:
    fields = ["Name", "MobileNumber", "ConsumerNumber", "Status", "Error", "Filename"]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fields})
