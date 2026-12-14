"""Build the practice database data/logmere.db: python data/build_db.py

Standard library only. The data is made up and the same on every run (fixed seed,
fixed dates), so the numbers in the videos match yours. Run it again at any time to
start over: it deletes the old file first. Hosts, users and addresses are made up;
the addresses come from the ranges reserved for documentation.
"""

import random
import sqlite3
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).with_name("logmere.db")
SEED = 1922
EVENT_COUNT = 200_000
FIRST_DAY = datetime(2026, 11, 22, tzinfo=UTC)  # seven days: 2026-11-22 to 2026-11-28
DAYS = 7

CUSTOMERS = ["kestavia", "norrvik"]
TEAMS = ["ops", "dev", "support", "finance", "data"]
FIRST_LETTERS = "amsrdkjtpl"
LAST_NAMES = ["khan", "lopez", "iyer", "nunez", "okafor", "berg", "tanaka", "silva"]
UNKNOWN_USERS = ["admin", "test", "oracle", "guest", "ubuntu"]  # no account
HOSTS = ["web01", "web02", "web03", "db01", "mail01", "vpn01"]
NETWORKS = ["192.0.2", "198.51.100", "203.0.113"]

# The script checks its own result against these numbers and stops if they differ.
EXPECTED = {
    "accounts": 40,
    "events": EVENT_COUNT,
    "failed": 61_641,
    "accepted": 98_773,
    "other": 39_586,
    "no_account": 2_013,
}


def pick(rng: random.Random, items: list[str]) -> str:
    """Choose one item using only rng.random(), which Python keeps stable across versions."""
    return items[int(rng.random() * len(items))]


def make_accounts(rng: random.Random) -> list[tuple[int, str, str, str]]:
    names = ["a.khan", "m.lopez", "s.iyer"]  # the names the earlier videos show
    while len(names) < EXPECTED["accounts"]:
        name = f"{pick(rng, list(FIRST_LETTERS))}.{pick(rng, LAST_NAMES)}"
        if name not in names and name != "j.smith":
            names.append(name)
    names.sort()
    return [
        (i, pick(rng, CUSTOMERS), name, pick(rng, TEAMS)) for i, name in enumerate(names, start=1)
    ]


def make_sources(rng: random.Random) -> list[str]:
    sources = [f"{net}.{host}" for net in NETWORKS for host in range(1, 255)]
    return [s for s in sources if s != "203.0.113.7"]


def make_events(
    rng: random.Random, accounts: list[tuple[int, str, str, str]]
) -> list[tuple[str, str, str, str, str, str, int | None]]:
    account_of = {name: account_id for account_id, _, name, _ in accounts}
    users = sorted(account_of)
    sources = make_sources(rng)
    seconds = DAYS * 24 * 3600
    rows = []
    for _ in range(EVENT_COUNT):
        when = FIRST_DAY + timedelta(seconds=int(rng.random() * seconds))
        host = pick(rng, HOSTS)
        source = pick(rng, sources)
        port = 40000 + int(rng.random() * 20000)
        if rng.random() < 0.01:
            user = pick(rng, UNKNOWN_USERS)
            kind = "failed"
        else:
            user = pick(rng, users)
            roll = rng.random()
            kind = "failed" if roll < 0.3 else "accepted" if roll < 0.8 else "other"
        if kind == "failed":
            message = f"Failed password for {user} from {source} port {port} ssh2"
        elif kind == "accepted":
            method = "publickey" if rng.random() < 0.6 else "password"
            message = f"Accepted {method} for {user} from {source} port {port} ssh2"
        else:
            message = f"Disconnected from user {user} {source} port {port}"
        ts = when.strftime("%Y-%m-%dT%H:%M:%SZ")
        rows.append((ts, host, kind, user, source, message, account_of.get(user)))
    rows.sort(key=lambda row: row[0])  # id order is time order
    return rows


SCHEMA = """
CREATE TABLE accounts (
    id INTEGER PRIMARY KEY,
    customer TEXT NOT NULL,
    user_name TEXT NOT NULL UNIQUE,
    team TEXT NOT NULL
);
CREATE TABLE events (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL,
    host TEXT NOT NULL,
    kind TEXT NOT NULL,
    user_name TEXT,
    source TEXT,
    message TEXT NOT NULL,
    account_id INTEGER REFERENCES accounts(id)
);
CREATE TABLE account_changes (
    id INTEGER PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(id),
    changed_at TEXT NOT NULL,
    note TEXT NOT NULL
);
"""


def build(path: Path) -> dict[str, int]:
    rng = random.Random(SEED)
    accounts = make_accounts(rng)
    events = make_events(rng, accounts)
    path.unlink(missing_ok=True)
    con = sqlite3.connect(path)
    with con:
        con.executescript(SCHEMA)
        con.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?)", accounts)
        con.executemany(
            "INSERT INTO events (ts, host, kind, user_name, source, message, account_id)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            events,
        )
    counts = {
        "accounts": con.execute("SELECT COUNT(*) FROM accounts").fetchone()[0],
        "events": con.execute("SELECT COUNT(*) FROM events").fetchone()[0],
    }
    for kind in ("failed", "accepted", "other"):
        sql = "SELECT COUNT(*) FROM events WHERE kind = ?"
        counts[kind] = con.execute(sql, (kind,)).fetchone()[0]
    sql = "SELECT COUNT(*) FROM events WHERE account_id IS NULL"
    counts["no_account"] = con.execute(sql).fetchone()[0]
    con.close()
    return counts


def main() -> int:
    counts = build(DB_PATH)
    for name, value in counts.items():
        print(f"{name:>10}: {value:,}")
    wrong = [name for name, value in EXPECTED.items() if counts[name] != value]
    if wrong:
        print(f"Unexpected row counts ({', '.join(wrong)}): tell the course team.", file=sys.stderr)
        return 1
    print(f"Built {DB_PATH.parent.name}/{DB_PATH.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
