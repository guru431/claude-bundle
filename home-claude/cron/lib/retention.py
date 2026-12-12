"""Shared validation for retention jobs and their previews."""
import os


def retention_days(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        days = int(raw)
    except ValueError:
        raise ValueError(f"{name} must be an integer") from None
    if not 0 <= days <= 36500:
        raise ValueError(f"{name} is out of range (0..36500)")
    return days
