"""Count the events in many log files at once, one thread per file.

Run it from the practice folder:

    python3 -m concurrency.counter_race
"""

import tempfile
import threading
from pathlib import Path

from logmere_parser.parser import Event, parse_file

LOGS = Path(__file__).parent / "logs"
PROGRESS_FILE = Path(tempfile.gettempdir()) / "logmere-progress.txt"


class EventCounter:
    """Counts events, and saves the latest count to a progress file."""

    def __init__(self, progress_file: Path) -> None:
        self.count = 0
        self.progress_file = progress_file

    def add(self, event: Event) -> None:
        count = self.count
        self.progress_file.write_text(f"{count + 1} events, last from {event.host}\n")
        self.count = count + 1


def count_file(path: Path, counter: EventCounter) -> None:
    """Runs in its own thread: parse one file and count its events."""
    for event in parse_file(path):
        counter.add(event)


def main() -> None:
    files = sorted(LOGS.glob("*.log"))
    counter = EventCounter(PROGRESS_FILE)

    threads = [threading.Thread(target=count_file, args=(path, counter)) for path in files]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    expected = sum(len(parse_file(path)) for path in files)
    print(f"Files:  {len(files)}, one thread each")
    print(f"Events: {counter.count} counted (expected {expected})")
    if counter.count == expected:
        print("OK: every event counted")
    else:
        print(f"WRONG: {expected - counter.count} events were not counted")


if __name__ == "__main__":
    main()
