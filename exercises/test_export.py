import json

from logmere_parser.export import event_to_json

PUNE_LINE = (
    "2026-11-28T15:30:00+05:30 pune01 sshd[2207]: "
    "Accepted publickey for s.iyer from 192.0.2.61 port 50311 ssh2"
)


def test_export_keeps_the_fields() -> None:
    record = json.loads(event_to_json(PUNE_LINE))
    assert record["host"] == "pune01"
    assert record["kind"] == "accepted"
    assert record["user"] == "s.iyer"


def test_export_writes_utc_timestamp() -> None:
    record = json.loads(event_to_json(PUNE_LINE))
    # UTC may be written as Z or as +00:00
    assert record["timestamp"] in ("2026-11-28T10:00:00Z", "2026-11-28T10:00:00+00:00")
