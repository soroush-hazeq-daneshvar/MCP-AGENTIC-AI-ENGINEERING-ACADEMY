"""Data loading for linux-ops-mcp: log parsing, service registry, metrics DB.

Season 02 bridge: in the raw server these helpers lived inside the
``tools/call`` handler and every byte of file I/O was the handler's own
business. Here they are plain library functions the SDK-decorated handlers
call — the SDK owns the protocol, this module owns the fleet's data.
"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

from linux_ops_mcp.schemas import HostMetric, LogEntry, ServiceStatus

# '2026-12-19T10:01:00Z ERROR api-gateway "upstream ... refused"'
LOG_LINE_RE = re.compile(
    r'^(?P<timestamp>\S+) (?P<level>INFO|WARN|ERROR) (?P<service>\S+) "(?P<message>.*)"$'
)

DATA_FILES = ("app.log", "services.json", "metrics.db")


def resolve_data_dir(value: str | Path | None = None) -> Path:
    """Resolve the data directory: explicit arg > env var > project default."""
    import os

    if value is not None:
        return Path(value).expanduser().resolve()
    env = os.environ.get("LINUX_OPS_DATA_DIR")
    if env:
        return Path(env).expanduser().resolve()
    from linux_ops_mcp.sample_data import DEFAULT_DATA_DIR

    return DEFAULT_DATA_DIR.resolve()


def data_file(data_dir: Path, name: str) -> Path:
    """Validate a client-supplied file name and return its absolute path.

    Teaching point: the SDK's path-safety checks protect *resource URI
    template* parameters (docs: servers/uri-templates.md). A tool
    *argument* like ``path`` is yours to validate — a hostile model can
    send ``../../etc/passwd`` just as easily as ``app.log``. Only a plain
    base name is accepted; anything containing a separator, a ``..``
    component, or a null byte is rejected before the filesystem is touched.
    """
    candidate = Path(name)
    if (
        candidate.name != name
        or name in {"", ".", ".."}
        or "\x00" in name
    ):
        raise ValueError(f"{name!r} is not a plain file name")
    return data_dir / name


def parse_log_line(line: str) -> LogEntry | None:
    """Parse one log line; return None for blank/malformed lines."""
    match = LOG_LINE_RE.match(line.strip())
    if match is None:
        return None
    return LogEntry(
        timestamp=match.group("timestamp"),
        level=match.group("level"),
        service=match.group("service"),
        message=match.group("message"),
    )


def load_log_entries(path: Path) -> list[LogEntry]:
    """Parse a log file into entries (blank lines skipped)."""
    entries: list[LogEntry] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        entry = parse_log_line(line)
        if entry is not None:
            entries.append(entry)
    return entries


def load_services(path: Path) -> list[ServiceStatus]:
    """Load the service registry (services.json)."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [ServiceStatus.model_validate(item) for item in payload["services"]]


def load_host_rows(db_path: Path) -> list[HostMetric]:
    """Read all metric rows from the sqlite DB (read-only, one connection)."""
    connection = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        rows = connection.execute(
            "SELECT host, metric, value, unit, recorded_at FROM metrics "
            "ORDER BY host, metric"
        ).fetchall()
    finally:
        connection.close()
    return [HostMetric(host=r[0], metric=r[1], value=r[2], unit=r[3], recorded_at=r[4]) for r in rows]
