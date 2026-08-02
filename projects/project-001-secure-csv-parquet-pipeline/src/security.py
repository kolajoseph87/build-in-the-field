from hashlib import sha256
from pathlib import Path
import stat


class SecurityError(ValueError):
    """Raised when an input violates a security boundary."""


def validate_source(path: Path, max_file_bytes: int) -> None:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError as exc:
        raise SecurityError("source does not exist") from exc
    if stat.S_ISLNK(mode):
        raise SecurityError("source must not be a symbolic link")
    if not path.is_file():
        raise SecurityError("source must be a regular file")
    if path.suffix.lower() != ".csv":
        raise SecurityError("source must use the .csv extension")
    size = path.stat().st_size
    if size == 0:
        raise SecurityError("source file is empty")
    if size > max_file_bytes:
        raise SecurityError("source file exceeds the configured size limit")
    with path.open("rb") as handle:
        prefix = handle.read(min(size, 8192))
    if b"\x00" in prefix:
        raise SecurityError("source contains binary NUL bytes")


def file_checksum(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()
