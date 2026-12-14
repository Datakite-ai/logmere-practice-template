"""Checks for the nightly job exercise:   python -m pytest exercises/test_nightly.py

They fail until both gaps in pipeline/nightly.py are filled (TODO 1 and TODO 2).
They write only to a temporary folder, never to data/*.db.
"""

import sqlite3
from datetime import date
from pathlib import Path

from pipeline.nightly import check, run, summarize

DAY = date(2026, 11, 28)
INCOMING = Path(__file__).parents[1] / "data" / "incoming" / "events-2026-11-28.csv"


def make_row(
    row_id: str, ts: str = "2026-11-28T10:00:00Z", host: str = "web01", kind: str = "failed"
) -> dict[str, str]:
    return {
        "id": row_id,
        "ts": ts,
        "host": host,
        "kind": kind,
        "user_name": "a.khan",
        "source": "192.0.2.10",
        "message": "test event",
    }


def test_todo1_summary_counts_per_host_and_kind() -> None:
    rows = [
        make_row("1"),
        make_row("2"),
        make_row("3", kind="accepted"),
        make_row("4", host="db01"),
    ]
    assert summarize(rows) == [
        ("db01", "failed", 1),
        ("web01", "accepted", 1),
        ("web01", "failed", 2),
    ]


def test_todo2_bad_rows_are_set_aside_with_a_reason() -> None:
    rows = [
        make_row("1"),
        make_row("2", host=""),
        make_row("3", kind="login"),
        make_row("1"),
        make_row("4", ts="2026-11-28T10:00:00"),
        make_row("5", kind="accepted"),
    ]
    good, bad = check(rows, DAY)
    assert [row["id"] for row in good] == ["1", "5"]
    assert [(row["id"], reason) for row, reason in bad] == [
        ("2", "missing host"),
        ("3", "unknown kind"),
        ("1", "duplicate id"),
        ("4", "no offset"),
    ]


def test_the_day_adds_up(tmp_path: Path) -> None:
    db = tmp_path / "warehouse.db"
    result = run("2026-11-28", INCOMING, db)
    assert result["rows_in"] == result["rows_out"] + result["quarantined"]
    con = sqlite3.connect(db)
    total = con.execute("SELECT SUM(events) FROM daily_summary").fetchone()[0]
    con.close()
    assert total == result["rows_out"]
    assert result["quarantined"] == 10


def test_running_twice_does_not_double(tmp_path: Path) -> None:
    db = tmp_path / "warehouse.db"
    first = run("2026-11-28", INCOMING, db)
    run("2026-11-28", INCOMING, db)
    con = sqlite3.connect(db)
    total = con.execute("SELECT SUM(events) FROM daily_summary").fetchone()[0]
    quarantined = con.execute("SELECT COUNT(*) FROM quarantine").fetchone()[0]
    runs = con.execute("SELECT COUNT(*) FROM job_runs").fetchone()[0]
    con.close()
    assert total == first["rows_out"]
    assert quarantined == first["quarantined"]
    assert runs == 2
