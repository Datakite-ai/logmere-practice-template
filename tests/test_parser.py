from pathlib import Path

import pytest

from logmere_parser.parser import Kind, count_failed_logins, parse_file, parse_line, summarize

LOGS = Path(__file__).parent.parent / "logs"


@pytest.fixture
def failed_line() -> str:
    return (
        "2026-11-28T10:00:00Z web01 sshd[4182]: "
        "Failed password for j.smith from 203.0.113.7 port 51022 ssh2"
    )


@pytest.fixture
def small_log(tmp_path: Path, failed_line: str) -> Path:
    path = tmp_path / "small.log"
    path.write_text(
        failed_line + "\n"
        "\n"
        "2026-11-28T10:00:40Z web02 sshd[3310]: "
        "Accepted publickey for a.khan from 192.0.2.44 port 50110 ssh2\n",
        encoding="utf-8",
    )
    return path


def test_parse_failed_login(failed_line: str) -> None:
    event = parse_line(failed_line)
    assert event.kind is Kind.FAILED
    assert event.host == "web01"
    assert event.program == "sshd"
    assert event.pid == 4182
    assert event.user == "j.smith"
    assert event.source == "203.0.113.7"


def test_other_lines_have_no_user() -> None:
    event = parse_line("2026-11-28T10:03:12Z web01 sshd[4190]: Connection closed by 192.0.2.44")
    assert event.kind is Kind.OTHER
    assert event.user is None


def test_parse_file_skips_blank_lines(small_log: Path) -> None:
    events = parse_file(small_log)
    assert [e.kind for e in events] == [Kind.FAILED, Kind.ACCEPTED]


def test_count_failed_logins_per_source() -> None:
    counts = count_failed_logins(parse_file(LOGS / "sample.log"))
    assert counts == {"203.0.113.7": 6, "198.51.100.23": 2, "192.0.2.44": 1}


def test_summarize_flags_busy_source() -> None:
    text = summarize(LOGS / "sample.log")
    assert "Events:  14 (9 failed, 3 accepted, 2 other)" in text
    assert "203.0.113.7       6  ALERT (5 or more)" in text
    assert "198.51.100.23     2" in text
