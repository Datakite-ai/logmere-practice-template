"""Nightly job: summarize one day of raw events for reports.

Run it from the practice folder:   python pipeline/nightly.py 2026-11-28

  extract    read the day's raw file, data/incoming/events-<day>.csv
  transform  check every row, set bad rows aside with a reason,
             count the good rows per host and kind
  load       write daily_summary, quarantine and job_runs into data/warehouse.db

Safe to run again for the same day: it deletes that day's rows before it inserts.
Two parts are left for you: TODO 1 (the daily summary) and TODO 2 (the bad-row checks).
Check your work with:   python -m pytest exercises/test_nightly.py
"""

import csv
import json
import sqlite3
import sys
from datetime import UTC, date, datetime
from pathlib import Path

CODE_VERSION = "1"  # raise this whenever the job's rules change
KINDS = {"failed", "accepted", "other"}
WAREHOUSE = Path("data/warehouse.db")

Row = dict[str, str]

SCHEMA = """
CREATE TABLE IF NOT EXISTS job_runs (
    run_id INTEGER PRIMARY KEY,
    day TEXT NOT NULL,
    input TEXT NOT NULL,
    rows_in INTEGER NOT NULL,
    rows_out INTEGER NOT NULL,
    quarantined INTEGER NOT NULL,
    code_version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS daily_summary (
    day TEXT NOT NULL,
    host TEXT NOT NULL,
    kind TEXT NOT NULL,
    events INTEGER NOT NULL,
    run_id INTEGER NOT NULL REFERENCES job_runs(run_id)
);
CREATE TABLE IF NOT EXISTS quarantine (
    day TEXT NOT NULL,
    row_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    raw TEXT NOT NULL,
    run_id INTEGER NOT NULL REFERENCES job_runs(run_id)
);
"""


# ---- extract ---------------------------------------------------------------


def extract(path: Path) -> list[Row]:
    """Read every row of the day's raw CSV file, as text."""
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# ---- transform -------------------------------------------------------------


def find_problem(row: Row, day: date, seen_ids: set[str]) -> str | None:
    """Return why a row is bad, or None if the row is good."""
    # The timestamp must have an offset and fall on the day being processed.
    try:
        ts = datetime.fromisoformat(row["ts"])
    except ValueError:
        return "unreadable timestamp"
    if ts.tzinfo is None:
        return "no offset"
    if ts.astimezone(UTC).date() != day:
        return "outside the day"

    # TODO 2: add three more checks, in this order. Return the reason exactly as written.
    #   the host is empty                -> "missing host"
    #   the kind is not one of KINDS     -> "unknown kind"
    #   the row's id is in seen_ids      -> "duplicate id"
    return None


def check(rows: list[Row], day: date) -> tuple[list[Row], list[tuple[Row, str]]]:
    """Split the rows into good rows and bad rows. Every bad row keeps its reason."""
    good: list[Row] = []
    bad: list[tuple[Row, str]] = []
    seen_ids: set[str] = set()
    for row in rows:
        problem = find_problem(row, day, seen_ids)
        if problem is None:
            good.append(row)
        else:
            bad.append((row, problem))
        seen_ids.add(row["id"])
    return good, bad


def summarize(good: list[Row]) -> list[tuple[str, str, int]]:
    """Count the good rows per host and kind."""
    # TODO 1: return one (host, kind, count) tuple for each host and kind that occurs,
    # sorted by host, then by kind. Each tuple looks like ("web01", "failed", 2).
    return []


# ---- load ------------------------------------------------------------------


def load(
    db_path: Path,
    day: str,
    input_path: Path,
    rows_in: int,
    good: list[Row],
    bad: list[tuple[Row, str]],
    summary: list[tuple[str, str, int]],
) -> int:
    """Write one day's results and its lineage row in one transaction. Return the run id."""
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA)
    with con:  # one transaction: all of it is saved, or none of it
        run_id = con.execute(
            "INSERT INTO job_runs (day, input, rows_in, rows_out, quarantined, code_version)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (day, str(input_path), rows_in, len(good), len(bad), CODE_VERSION),
        ).lastrowid
        # Delete, then insert: a second run for the same day replaces the first.
        con.execute("DELETE FROM daily_summary WHERE day = ?", (day,))
        con.execute("DELETE FROM quarantine WHERE day = ?", (day,))
        con.executemany(
            "INSERT INTO daily_summary VALUES (?, ?, ?, ?, ?)",
            [(day, host, kind, events, run_id) for host, kind, events in summary],
        )
        con.executemany(
            "INSERT INTO quarantine VALUES (?, ?, ?, ?, ?)",
            [(day, row["id"], reason, json.dumps(row), run_id) for row, reason in bad],
        )
    con.close()
    assert run_id is not None
    return run_id


# ---- the job ---------------------------------------------------------------


def run(day: str, input_path: Path, db_path: Path) -> dict[str, int]:
    rows = extract(input_path)
    good, bad = check(rows, date.fromisoformat(day))
    summary = summarize(good)
    run_id = load(db_path, day, input_path, len(rows), good, bad, summary)
    return {
        "run_id": run_id,
        "rows_in": len(rows),
        "rows_out": len(good),
        "quarantined": len(bad),
        "summary_rows": len(summary),
    }


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python pipeline/nightly.py YYYY-MM-DD", file=sys.stderr)
        return 2
    day = args[0]
    input_path = Path(f"data/incoming/events-{day}.csv")
    result = run(day, input_path, WAREHOUSE)
    print(f"Nightly job for {day}: run {result['run_id']}, code version {CODE_VERSION}")
    print(f"  extract    {result['rows_in']} rows from {input_path}")
    print(f"  transform  {result['rows_out']} good, {result['quarantined']} quarantined")
    print(f"  load       {result['summary_rows']} summary rows into {WAREHOUSE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
