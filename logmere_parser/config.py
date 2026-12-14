"""Reading config/parser.conf."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    batch_size: int = 100
    format: str = "rfc5424"
    read_timeout: int = 5
    retry_limit: int = 3
    log_dir: Path = Path("logs")


def load_settings(path: Path) -> Settings:
    """Read 'key = value' lines; a missing file gives the defaults."""
    if not path.exists():
        return Settings()
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep:
            raise ValueError(f"{path}: expected 'key = value', got {raw!r}")
        values[key.strip()] = value.strip()
    defaults = Settings()
    return Settings(
        batch_size=int(values.get("batch_size", defaults.batch_size)),
        format=values.get("format", defaults.format),
        read_timeout=int(values.get("read_timeout", defaults.read_timeout)),
        retry_limit=int(values.get("retry_limit", defaults.retry_limit)),
        log_dir=Path(values.get("log_dir", str(defaults.log_dir))),
    )
