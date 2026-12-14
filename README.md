# Logmere parser (practice copy)

> **Teaching code, not production code.** This folder has flaws on purpose (for example, a crash on an unexpected log line, missing input checks and weak tests) so that learners can find and fix them in the exercises. Do not harden it or use it in a real system. Code reviews and security scanners will flag these; that is expected.

Logmere is a made-up product. This small program reads auth log lines like

```
2026-11-28T10:00:00Z web01 sshd[4182]: Failed password for j.smith from 203.0.113.7 port 51022 ssh2
```

turns each one into an `Event`, and counts failed logins per source address.
All hosts, users and addresses are made up; the addresses come from the ranges
reserved for documentation.

## Run it

You need Python 3.12 or newer. The parser itself uses only the standard library.
On Windows, use Ubuntu 24.04 in WSL (`wsl --install -d Ubuntu-24.04`) and run these commands there.

```
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install --group dev  # pytest, pytest-cov, mypy and ruff (needs pip 25.1 or newer)
python -m logmere_parser logs/sample.log
```

With an older pip, use `python -m pip install pytest pytest-cov mypy ruff` instead.
Type `deactivate` to leave the virtual environment.

## Check it

```
python -m pytest     # unit tests
mypy logmere_parser tests
ruff check
```

## What is where

| Path | What it holds |
| --- | --- |
| `logmere_parser/__main__.py` | the command line entry point |
| `logmere_parser/parser.py` | `Event`, `parse_line`, `parse_file`, `count_failed_logins`, `summarize` |
| `logmere_parser/dates.py` | `parse_timestamp` |
| `logmere_parser/export.py` | prints each log line as JSON (`python -m logmere_parser.export logs/pune.log`) |
| `logmere_parser/config.py` | reads `config/parser.conf` |
| `tests/` | pytest tests |
| `logs/` | sample log files (`pune.log` for the data formats exercise) |
| `exercises/` | checks for exercises, run one at a time (not part of `python -m pytest`) |
| `alert-service/AlertService.java` | a small Java alert service that reads the same log |
| `concurrency/` | two small threaded programs and a week of sample logs, for the concurrency video and exercise |
| `data/build_db.py` | builds the practice database `data/logmere.db` for the data videos (not shipped; see below) |
| `data/events_small.csv`, `data/*.ndjson` | small event samples: a CSV, and ten events each for the search demo and exercise |
| `bin/search-start.sh`, `bin/search-stop.sh` | start and stop the practice search server (OpenSearch in Docker) |

## The practice database and search server

The database is not shipped: build it once (about two seconds; standard library only).
Run it again at any time to start over. Git ignores `data/*.db`.

```
python data/build_db.py
python -m sqlite3 data/logmere.db
```

The search server needs Docker. It listens only on this laptop, on `localhost:9200`.
The first start downloads about 1 GB.

```
bin/search-start.sh
curl -s -X POST 'localhost:9200/events/_bulk?refresh=true' -H 'Content-Type: application/x-ndjson' --data-binary @data/events_small.ndjson
bin/search-stop.sh
```

## The Java alert service

It needs Java 17 or newer and nothing else (no exercise needs Java). On Ubuntu, optional:
`sudo apt install openjdk-17-jdk-headless`. From this folder:

```
java alert-service/AlertService.java logs/sample.log
```
