"""Print each log line as one JSON object: python3 -m logmere_parser.export logs/pune.log"""

import json
import sys
from pathlib import Path

from logmere_parser.parser import parse_line


def event_to_json(line: str) -> str:
    """Turn one raw log line into a JSON object with a UTC timestamp."""
    event = parse_line(line)
    record = {
        "timestamp": line[:19],
        "host": event.host,
        "program": event.program,
        "kind": event.kind.value,
        "user": event.user,
        "source": event.source,
    }
    return json.dumps(record)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    path = Path(args[0]) if args else Path("logs/pune.log")
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            print(event_to_json(line.strip()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
