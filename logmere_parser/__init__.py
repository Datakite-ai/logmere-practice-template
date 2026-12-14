"""Logmere parser: read auth log lines and count failed logins.

Logmere is a made-up product used for practice.
"""

from logmere_parser.dates import TimestampError, parse_timestamp
from logmere_parser.parser import Event, Kind, count_failed_logins, parse_file, parse_line

__all__ = [
    "Event",
    "Kind",
    "TimestampError",
    "count_failed_logins",
    "parse_file",
    "parse_line",
    "parse_timestamp",
]
__version__ = "0.1.0"
