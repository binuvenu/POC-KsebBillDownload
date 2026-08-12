from pathlib import Path
from zipfile import ZipFile

from app.services.zip_service import create_zip


def test_zip_contains_files(tmp_path: Path):
    a = tmp_path / "a.pdf"
    b = tmp_path / "b.pdf"
    a.write_bytes(b"a")
    b.write_bytes(b"b")
    z = tmp_path / "out.zip"
    create_zip(z, [a, b])
    with ZipFile(z, "r") as zf:
        names = sorted(zf.namelist())
    assert names == ["a.pdf", "b.pdf"]
