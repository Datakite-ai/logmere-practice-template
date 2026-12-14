"""Command line entry point: python3 -m logmere_parser logs/sample.log"""

import argparse
from pathlib import Path

from logmere_parser.config import load_settings
from logmere_parser.parser import summarize


def main(argv: list[str] | None = None) -> int:
    cli = argparse.ArgumentParser(
        prog="logmere_parser",
        description="Summarize failed logins in an auth log.",
    )
    cli.add_argument("log_file", type=Path, nargs="?", help="log file to read")
    cli.add_argument("--config", type=Path, default=Path("config/parser.conf"))
    args = cli.parse_args(argv)

    settings = load_settings(args.config)
    log_file = args.log_file or settings.log_dir / "sample.log"
    print(summarize(log_file))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
