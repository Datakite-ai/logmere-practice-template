"""Reading the timestamps at the start of each log line."""

from datetime import UTC, datetime


class TimestampError(ValueError):
    """Raised when a timestamp cannot be read."""


def parse_timestamp(text: str) -> datetime:
    """Turn a timestamp such as 2026-11-28T10:00:00Z into a UTC datetime."""
    try:
        value = datetime.fromisoformat(text)
    except ValueError:
        raise TimestampError(
            f"malformed timestamp {text!r}: expected a form like 2026-11-28T10:00:00Z"
        ) from None
    if value.tzinfo is None:
        raise TimestampError(f"timestamp {text!r} has no time zone: add Z or an offset like +02:00")
    return value.astimezone(UTC)
