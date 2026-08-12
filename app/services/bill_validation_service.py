def detect_file_extension(content_type: str, content: bytes) -> str:
    if content.startswith(b"%PDF"):
        return "pdf"
    if "html" in (content_type or "").lower():
        return "html"
    if "json" in (content_type or "").lower():
        return "json"
    return "bin"
