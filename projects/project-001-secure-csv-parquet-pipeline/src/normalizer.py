import re
from collections.abc import Iterable


class HeaderError(ValueError):
    """Raised when CSV headers cannot be safely normalized."""


def normalize_header(value: str) -> str:
    cleaned = value.strip().lower()
    cleaned = re.sub(r"[\s-]+", "_", cleaned)
    cleaned = re.sub(r"[^a-z0-9_]", "", cleaned)
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned:
        raise HeaderError("header becomes empty after normalization")
    return cleaned


def normalize_headers(
    headers: Iterable[str | None], *, max_columns: int = 32, max_header_length: int = 128
) -> list[str]:
    raw = list(headers)
    if not raw or any(value is None for value in raw):
        raise HeaderError("CSV must contain non-empty headers")
    if len(raw) > max_columns:
        raise HeaderError("CSV exceeds the configured column limit")
    if any(len(str(value)) > max_header_length for value in raw):
        raise HeaderError("CSV header exceeds the configured length limit")
    normalized = [normalize_header(str(value)) for value in raw]
    duplicates = sorted({name for name in normalized if normalized.count(name) > 1})
    if duplicates:
        raise HeaderError(f"normalized header collision: {', '.join(duplicates)}")
    return normalized
