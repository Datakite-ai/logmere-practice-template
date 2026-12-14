"""Parse many log files at once, one thread per file, into one shared summary.

Run it from the practice folder:

    python3 -m concurrency.summary_race           # no lock
    python3 -m concurrency.summary_race --lock    # with a lock
"""

import argparse
import random
import threading
import time
from collections import Counter
from pathlib import Path

from logmere_parser.parser import count_failed_logins, parse_file

LOGS = Path(__file__).parent / "logs"

summary: dict[str, int] = {}
summary_lock = threading.Lock()


def add_to_summary(counts: Counter[str]) -> None:
    """Add one file's failed logins per source to the shared summary."""
    for source, n in counts.items():
        total = summary.get(source, 0)  # read
        time.sleep(random.uniform(0, 0.01))  # a short wait, as if this step took time
        summary[source] = total + n  # write


def add_to_summary_locked(counts: Counter[str]) -> None:
    """The same, but only one thread at a time."""
    with summary_lock:
        add_to_summary(counts)


def parse_one(path: Path, lock: bool) -> None:
    """Runs in its own thread: parse one file, then add its counts."""
    counts = count_failed_logins(parse_file(path))
    if lock:
        add_to_summary_locked(counts)
    else:
        add_to_summary(counts)


def main() -> None:
    cli = argparse.ArgumentParser(description="Parse log files in threads into one summary.")
    cli.add_argument("files", type=Path, nargs="*", help="log files (default: concurrency/logs)")
    cli.add_argument("--lock", action="store_true", help="use the lock")
    args = cli.parse_args()
    files: list[Path] = args.files or sorted(LOGS.glob("*.log"))

    threads = [threading.Thread(target=parse_one, args=(path, args.lock)) for path in files]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    expected: Counter[str] = Counter()
    for path in files:
        expected += count_failed_logins(parse_file(path))

    print(f"Files: {len(files)}, one thread each, {'with' if args.lock else 'no'} lock")
    print("Failed logins by source:")
    for source, n in expected.most_common():
        print(f"  {source:<15} {summary.get(source, 0):>3}  (expected {n})")
    missing = expected.total() - sum(summary.values())
    if missing:
        print(f"WRONG: {missing} of {expected.total()} failed logins are missing")
    else:
        print(f"OK: all {expected.total()} failed logins counted")


if __name__ == "__main__":
    main()
