"""Parse auth log lines into events and summarize them."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path

from logmere_parser.dates import parse_timestamp


class Kind(StrEnum):
    FAILED = "failed"
    ACCEPTED = "accepted"
    OTHER = "other"


@dataclass(frozen=True)
class Event:
    """One log line, split into its parts."""

    timestamp: datetime
    host: str
    program: str
    pid: int
    kind: Kind
    user: str | None
    source: str | None
    message: str


def parse_line(line: str) -> Event:
    """Parse one line, for example:

    2026-11-28T10:00:00Z web01 sshd[4182]: Failed password for j.smith from 203.0.113.7 port ...
    """
    timestamp_text, host, tag, message = line.split(" ", 3)
    program, pid = _split_tag(tag)
    kind, user, source = _read_message(message)
    return Event(
        timestamp=parse_timestamp(timestamp_text),
        host=host,
        program=program,
        pid=pid,
        kind=kind,
        user=user,
        source=source,
        message=message,
    )


def _split_tag(tag):
    program, _, rest = tag.partition("[")
    return program, int(rest.rstrip("]:"))


def _read_message(message: str) -> tuple[Kind, str | None, str | None]:
    words = message.split()
    if message.startswith("Failed password"):
        return Kind.FAILED, _word_after(words, "for"), _word_after(words, "from")
    if message.startswith("Accepted"):
        return Kind.ACCEPTED, _word_after(words, "for"), _word_after(words, "from")
    return Kind.OTHER, None, None


def _word_after(words: list[str], marker: str) -> str:
    return words[words.index(marker) + 1]


def parse_file(path: Path) -> list[Event]:
    """Parse every non-blank line of a log file."""
    with path.open(encoding="utf-8") as log:
        return [parse_line(line.strip()) for line in log if line.strip()]


def count_failed_logins(events: Iterable[Event]) -> Counter[str]:
    """Count failed logins per source address."""
    return Counter(e.source for e in events if e.kind is Kind.FAILED and e.source)


def summarize(path: Path, alert_threshold: int = 5) -> str:
    """Read a log file and build the text summary that the command prints."""
    lines = path.read_text(encoding="utf-8").splitlines()
    events: list[Event] = []
    skipped = 0
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            skipped += 1
            continue
        events.append(parse_line(line))
    if not events:
        return f"No events in {path}"

    failed = 0
    accepted = 0
    other = 0
    by_source: dict[str, int] = {}
    by_host: dict[str, int] = {}
    for e in events:
        by_host[e.host] = by_host.get(e.host, 0) + 1
        if e.kind is Kind.FAILED:
            failed += 1
            if e.source:
                by_source[e.source] = by_source.get(e.source, 0) + 1
        elif e.kind is Kind.ACCEPTED:
            accepted += 1
        else:
            other += 1

    first = min(e.timestamp for e in events)
    last = max(e.timestamp for e in events)
    window = f"{first:%Y-%m-%d %H:%M:%S} to {last:%H:%M:%S} UTC"
    hosts = ", ".join(f"{h} ({n})" for h, n in sorted(by_host.items()))

    out = []
    out.append("Logmere parser summary")
    out.append(f"File:    {path}")
    out.append(f"Events:  {len(events)} ({failed} failed, {accepted} accepted, {other} other)")
    if skipped:
        out.append(f"Skipped: {skipped} blank or comment lines")
    out.append(f"Hosts:   {hosts}")
    out.append(f"Window:  {window}")
    out.append("")
    out.append("Failed logins by source:")
    ranked = sorted(by_source.items(), key=lambda item: (-item[1], item[0]))
    for source, n in ranked:
        flag = f"  ALERT ({alert_threshold} or more)" if n >= alert_threshold else ""
        out.append(f"  {source:<15} {n:>3}{flag}")
    if not ranked:
        out.append("  none")
    return "\n".join(out)
