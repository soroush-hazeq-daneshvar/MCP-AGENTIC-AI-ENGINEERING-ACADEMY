"""The three builtin, strictly read-only tools of the Ops Assistant.

Every tool follows the same contract:

* its arguments are described by a pydantic model (``LogArgs``,
  ``EmptyArgs``, ``MetricArgs``) — the model's JSON Schema is what the
  LLM sees, and the model's validation is what the arguments must pass
  before the handler runs;
* its handler is async, takes exactly one argument (the validated args
  model), and returns a JSON-serializable dict;
* it only ever READS. Files are opened read-only, SQLite is opened with
  ``mode=ro``, and every file path is contained to the sample data
  directory (see :func:`_resolve_within_data_dir`).

The tools are constructed against an injected ``data_dir`` rather than a
global path, which keeps them trivially testable: tests point them at a
``tmp_path`` fixture, the CLI points them at the project's
``sample_data/`` (or ``$OPS_ASSISTANT_DATA_DIR``).
"""

from __future__ import annotations

import asyncio
import json
import os
import sqlite3
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from ops_assistant.schemas import (
    HostMetric,
    LogEntry,
    MetricKind,
    ServiceStatus,
)
from ops_assistant.tools.registry import Tool, ToolInputError

LOG_FILE_NAME = "app.log"
SERVICES_FILE_NAME = "services.json"
METRICS_DB_NAME = "metrics.db"


class StrictArgs(BaseModel):
    """Base class for tool argument models.

    ``extra="forbid"`` means unknown keys fail validation. A local 3B
    model sometimes invents extra keys (``{"path": ..., "lines": 50}``);
    rejecting them produces a precise ``invalid_arguments`` tool result
    the model can learn from, instead of silently ignoring the noise.
    """

    model_config = ConfigDict(extra="forbid")


class LogArgs(StrictArgs):
    """Arguments for the ``parse_log_file`` tool."""

    path: str = Field(
        ...,
        description=(
            "File name of the log file inside the data directory, e.g. "
            "'app.log'. Absolute paths and paths containing '..' are rejected."
        ),
    )
    level: str | None = Field(
        default=None,
        description=(
            "Optional case-insensitive log level filter, e.g. 'ERROR'. "
            "Omit to include all levels."
        ),
    )
    tail: int = Field(
        default=50,
        ge=1,
        le=500,
        description="Return only the LAST N matching entries (default 50).",
    )


class EmptyArgs(StrictArgs):
    """Arguments for the ``get_service_status`` tool: an empty JSON object."""


class MetricArgs(StrictArgs):
    """Arguments for the ``host_metrics`` tool."""

    host: str = Field(
        ...,
        description="Host name to query, e.g. 'host-7'.",
    )
    metric: MetricKind | None = Field(
        default=None,
        description=(
            "Optional metric filter: 'cpu', 'memory', 'disk', or "
            "'error_rate'. Omit to return all metrics for the host."
        ),
    )


def default_data_dir() -> Path:
    """Resolve the sample data directory.

    Resolution order:

    1. ``$OPS_ASSISTANT_DATA_DIR`` if set (absolute or relative),
    2. otherwise ``<project root>/sample_data``, where the project root
       is the parent of ``src/`` — i.e. the ``ops-assistant`` checkout.

    The default is anchored on this file's location, not the current
    working directory, so ``ops-assistant`` behaves the same from any
    shell.
    """
    override = os.environ.get("OPS_ASSISTANT_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()
    project_root = Path(__file__).resolve().parents[3]
    return (project_root / "sample_data").resolve()


def _resolve_within_data_dir(data_dir: Path, relative: str) -> Path:
    """Resolve ``relative`` inside ``data_dir`` and refuse escapes.

    This is the path-traversal protection for every file-reading tool.
    ``Path.resolve()`` follows ``..`` segments and symlinks, so the check
    ``candidate.relative_to(root)`` is performed on the FINAL path: a
    path like ``"../etc/passwd"`` or ``"app.log/../../secrets"`` or an
    absolute path resolves outside the root and is rejected here, before
    any file is opened.

    Raises:
        ToolInputError: If the resolved path is outside ``data_dir``.
    """
    root = data_dir.resolve()
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        raise ToolInputError(
            f"path {relative!r} resolves outside the data directory "
            f"{root}; refusing to read it"
        ) from None
    return candidate


import re
from datetime import datetime

_LEVEL_RE = re.compile(r"^(DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL)$", re.IGNORECASE)


def _parse_log_line(line: str) -> dict[str, Any] | None:
    """Parse one log line into a :class:`LogEntry` dump, or ``None``.

    Expected line format (space-separated, message optionally quoted)::

        2026-12-19T10:15:00Z ERROR api-gateway "upstream connection refused"

    A line is skipped (returns ``None``) unless it has all four parts
    AND the first part parses as an ISO-8601 timestamp AND the second
    part is a recognized log level. Structural shape alone is not
    enough — "this line is malformed and must be skipped" has four
    whitespace-separated parts and would otherwise parse as an entry
    with timestamp "this" and level "line". Validate at the boundary
    (chapter 01-02), not just for shape.
    """
    parts = line.split(maxsplit=3)
    if len(parts) != 4:
        return None
    timestamp, level, service, message = parts
    try:
        datetime.fromisoformat(timestamp)          # Python 3.11+ parses "Z"
    except ValueError:
        return None
    if not _LEVEL_RE.match(level):
        return None
    if len(message) >= 2 and message.startswith('"') and message.endswith('"'):
        message = message[1:-1]
    entry = LogEntry(
        timestamp=timestamp, level=level.upper(), service=service, message=message
    )
    return entry.model_dump(mode="json")


def make_parse_log_file_tool(data_dir: Path) -> Tool:
    """Build the ``parse_log_file`` tool bound to ``data_dir``."""

    async def handler(args: LogArgs) -> dict[str, Any]:
        """Read the log file, filter, and return the last ``tail`` entries.

        Returns:
            ``{"entries": [<LogEntry dicts>, ...], "count": <int>}``.

        Raises:
            ToolInputError: If the path escapes the data directory or
                the file does not exist.
        """
        path = _resolve_within_data_dir(data_dir, args.path)
        if not path.is_file():
            raise ToolInputError(
                f"log file not found: {args.path!r} "
                f"(expected a file inside {data_dir})"
            )
        # The file is a few KB; a plain read is fine here. Larger inputs
        # would warrant asyncio.to_thread (see host_metrics below).
        text = path.read_text(encoding="utf-8")

        entries: list[dict[str, Any]] = []
        for line in text.splitlines():
            parsed = _parse_log_line(line)
            if parsed is None:
                continue
            if args.level is not None and parsed["level"].upper() != args.level.upper():
                continue
            entries.append(parsed)
        tail = entries[-args.tail :]
        return {"entries": tail, "count": len(tail)}

    return Tool.from_model(
        name="parse_log_file",
        description=(
            "Read and parse a plain-text operations log file stored in "
            "the sample data directory. Returns the LAST matching "
            "entries (newest at the end). Read-only."
        ),
        handler=handler,
        model=LogArgs,
    )


def make_get_service_status_tool(data_dir: Path) -> Tool:
    """Build the ``get_service_status`` tool bound to ``data_dir``."""

    async def handler(args: EmptyArgs) -> dict[str, Any]:
        """Load and validate the service status file.

        Returns:
            ``{"services": [<ServiceStatus dicts>, ...]}``.

        Raises:
            ToolInputError: If the status file is missing.
        """
        path = data_dir / SERVICES_FILE_NAME
        if not path.is_file():
            raise ToolInputError(
                f"services file not found: {path} (run `make data` to "
                "generate the sample data)"
            )
        payload = json.loads(path.read_text(encoding="utf-8"))
        statuses = [
            ServiceStatus.model_validate(item)
            for item in payload.get("services", [])
        ]
        return {"services": [s.model_dump(mode="json") for s in statuses]}

    return Tool.from_model(
        name="get_service_status",
        description=(
            "Get the current lifecycle status (running, stopped, or "
            "failed) of every platform service, with a short explanation "
            "for each. Read-only; takes no arguments."
        ),
        handler=handler,
        model=EmptyArgs,
    )


def _query_metrics_sync(
    db_path: Path, host: str, metric: str | None
) -> list[tuple[Any, ...]]:
    """Run the metrics query against a read-only SQLite connection.

    Runs in a worker thread (via ``asyncio.to_thread``) so the event
    loop is never blocked by the database. The connection URI uses
    SQLite's ``mode=ro`` flag: the database is opened read-only at the
    OS level, enforcing the project's read-only rule even if a future
    edit tried to write.
    """
    uri = f"{db_path.resolve().as_uri()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    try:
        if metric is None:
            cursor = connection.execute(
                "SELECT host, metric, value, unit, recorded_at FROM metrics "
                "WHERE host = ? ORDER BY recorded_at, metric",
                (host,),
            )
        else:
            cursor = connection.execute(
                "SELECT host, metric, value, unit, recorded_at FROM metrics "
                "WHERE host = ? AND metric = ? ORDER BY recorded_at",
                (host, metric),
            )
        return cursor.fetchall()
    finally:
        connection.close()


def make_host_metrics_tool(data_dir: Path) -> Tool:
    """Build the ``host_metrics`` tool bound to ``data_dir``."""

    async def handler(args: MetricArgs) -> dict[str, Any]:
        """Query the metrics database for one host.

        Returns:
            ``{"metrics": [<HostMetric dicts>, ...]}`` — possibly empty
            for an unknown host (an empty list is data, not an error).

        Raises:
            ToolInputError: If the metrics database is missing.
        """
        db_path = data_dir / METRICS_DB_NAME
        if not db_path.is_file():
            raise ToolInputError(
                f"metrics database not found: {db_path} (run `make data` "
                "to generate the sample data)"
            )
        rows = await asyncio.to_thread(
            _query_metrics_sync, db_path, args.host, args.metric
        )
        metrics = [
            HostMetric(
                host=row[0],
                metric=row[1],
                value=row[2],
                unit=row[3],
                recorded_at=row[4],
            ).model_dump(mode="json")
            for row in rows
        ]
        return {"metrics": metrics}

    return Tool.from_model(
        name="host_metrics",
        description=(
            "Query recorded host metrics (cpu, memory, disk, error_rate) "
            "for one host, e.g. host-7. Returns the latest readings. "
            "Read-only."
        ),
        handler=handler,
        model=MetricArgs,
    )


def make_builtin_tools(data_dir: Path) -> list[Tool]:
    """Build the three builtin tools bound to ``data_dir``, in order.

    Order matters: it is the order the model sees the tools in the
    ``tools`` payload, and the order tests assert.
    """
    return [
        make_parse_log_file_tool(data_dir),
        make_get_service_status_tool(data_dir),
        make_host_metrics_tool(data_dir),
    ]
