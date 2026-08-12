from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def create_zip(zip_path: Path, files: list[Path]) -> None:
    with ZipFile(zip_path, "w", compression=ZIP_DEFLATED) as zf:
        for file_path in files:
            zf.write(file_path, arcname=file_path.name)
