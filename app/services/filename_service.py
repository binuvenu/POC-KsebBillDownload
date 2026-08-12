from pathvalidate import sanitize_filename


def build_bill_filename(consumer_number: str, name: str, extension: str) -> str:
    safe_name = sanitize_filename(name.replace(" ", "_"), replacement_text="_")
    # Strip traversal-like dot segments after sanitization.
    safe_name = safe_name.replace("..", "_").strip("._") or "unknown"
    safe_consumer = sanitize_filename(consumer_number, replacement_text="_")
    safe_consumer = safe_consumer.replace("..", "_").strip("._") or "unknown"
    safe_ext = sanitize_filename(extension.lower().lstrip("."), replacement_text="") or "bin"
    return f"{safe_consumer}_{safe_name}.{safe_ext}"
