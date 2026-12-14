from datetime import UTC, datetime

import pytest

from logmere_parser.dates import parse_timestamp


def test_reads_utc_timestamp() -> None:
    assert parse_timestamp("2026-11-28T10:00:00Z") == datetime(2026, 11, 28, 10, 0, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("text", "expected_hour"),
    [
        ("2026-11-28T12:00:00+02:00", 10),
        ("2026-11-28T15:30:00+05:30", 10),
    ],
)
def test_converts_offset_to_utc(text: str, expected_hour: int) -> None:
    result = parse_timestamp(text)
    assert result.tzinfo == UTC
    assert result.hour == expected_hour
