from typing import Dict, List, Tuple


def validate_rows(rows: List[Dict[str, str]]) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    valid: List[Dict[str, str]] = []
    invalid: List[Dict[str, str]] = []
    seen = set()

    for idx, row in enumerate(rows, start=2):
        name = row["Name"].strip()
        mobile = row["MobileNumber"].strip()
        consumer = row["ConsumerNumber"].strip()

        if not name and not mobile and not consumer:
            invalid.append({"row": idx, "error": "Empty row", **row})
            continue

        if not name:
            invalid.append({"row": idx, "error": "Name missing", **row})
            continue
        if not mobile:
            invalid.append({"row": idx, "error": "MobileNumber missing", **row})
            continue
        if not mobile.isdigit() or len(mobile) != 10:
            invalid.append({"row": idx, "error": "MobileNumber must be a 10-digit string", **row})
            continue
        if not consumer:
            invalid.append({"row": idx, "error": "ConsumerNumber missing", **row})
            continue
        if not consumer.isdigit() or len(consumer) != 13:
            invalid.append({"row": idx, "error": "ConsumerNumber must be a 13-digit string", **row})
            continue
        if consumer in seen:
            invalid.append({"row": idx, "error": "Duplicate ConsumerNumber", **row})
            continue

        seen.add(consumer)
        valid.append({"Name": name, "MobileNumber": mobile, "ConsumerNumber": consumer})

    return valid, invalid
