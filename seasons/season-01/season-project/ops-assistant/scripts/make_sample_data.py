#!/usr/bin/env python3
"""Generate the deterministic sample data for the Ops Assistant.

Creates (or re-creates — the script is idempotent) inside the target
directory:

* ``app.log`` — 60 plain-text log lines (one per minute, 10:00Z-10:59Z)
  telling one coherent incident story: payment-service fails, api-gateway
  logs connection-refused errors, and host-7's disk usage climbs from
  91.0 to 96.4 percent.
* ``services.json`` — the status of 5 services, exactly one of them
  failed (``payment-service``).
* ``metrics.db`` — a read-only-by-convention SQLite database with a
  ``metrics`` table: 8 hosts (host-1..host-8) x 4 metrics
  (cpu, memory, disk, error_rate); host-7's disk reads 96.4 percent.
* ``.gitkeep`` — keeps the directory in git when databases are ignored.

Everything is deterministic — no randomness, no clock, no network — so
the generated data is byte-identical on every machine, which is what
makes the tools' behavior reproducible in demos and tests.

Repo policy: ``app.log`` and ``services.json`` are committed (small
text files, so the repo works right after checkout); ``metrics.db`` is
NOT committed (binary artifact) and is ignored via ``.gitignore``; this
script regenerates all three for reproducibility.

Usage::

    python scripts/make_sample_data.py [--data-dir DIR]
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "sample_data"

LOG_LINE_COUNT = 60

LOG_PATTERN: list[tuple[str, str, str]] = [
    ("INFO", "api-gateway", "healthcheck ok"),
    ("ERROR", "api-gateway", "upstream payment-service connection refused"),
    ("WARN", "monitoring", "disk usage {pct} percent on host-7 (threshold 90.0)"),
    ("ERROR", "payment-service", "payment upstream timeout after 3000 ms"),
    ("INFO", "auth-service", "token validation ok"),
    ("ERROR", "api-gateway", "502 returned to client after 3 retries"),
    ("WARN", "monitoring", "disk usage {pct} percent on host-7 (threshold 90.0)"),
    ("INFO", "notification-service", "queue depth 3"),
    ("ERROR", "payment-service", "connection refused while settling payment"),
    ("INFO", "order-service", "order accepted"),
]


def build_log_lines() -> list[str]:
    """Build the 60 log lines, one per minute, ending at 96.4 percent disk.

    The disk warnings climb from 91.0 percent to exactly 96.4 percent —
    the same value stored in ``metrics.db`` — so the log and the metrics
    database corroborate each other, which is the point of the exercise.
    """
    start = datetime(2026, 12, 19, 10, 0, 0, tzinfo=timezone.utc)
    lines: list[str] = []
    warning_count = 0
    for index in range(LOG_LINE_COUNT):
        level, service, message = LOG_PATTERN[index % len(LOG_PATTERN)]
        if "{pct}" in message:
            usage = min(91.0 + 0.5 * warning_count, 96.4)
            message = message.format(pct=f"{usage:.1f}")
            warning_count += 1
        timestamp = (start + timedelta(minutes=index)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        lines.append(f'{timestamp} {level} {service} "{message}"')
    return lines


def build_services() -> list[dict[str, str]]:
    """Build the 5 service status records (exactly one failed)."""
    return [
        {
            "name": "api-gateway",
            "state": "running",
            "details": (
                "Serving traffic; elevated 5xx rate since 10:15Z while "
                "payment-service is failing."
            ),
        },
        {
            "name": "payment-service",
            "state": "failed",
            "details": (
                "Crash-looping since 10:12Z; cannot reach its upstream "
                "payment provider."
            ),
        },
        {
            "name": "order-service",
            "state": "running",
            "details": "Healthy; order queue depth nominal.",
        },
        {
            "name": "auth-service",
            "state": "running",
            "details": "Healthy; token validation latency normal.",
        },
        {
            "name": "notification-service",
            "state": "stopped",
            "details": "Stopped for scheduled maintenance at 09:45Z.",
        },
    ]


def build_metric_rows() -> list[tuple[str, str, float, str, str]]:
    """Build metric rows for host-1..host-8, four metrics per host.

    Row shape: ``(host, metric, value, unit, recorded_at)``. host-7 is
    the outlier: disk 96.4 percent and error_rate 0.014.
    """
    recorded_at = "2026-12-19T11:00:00Z"
    rows: list[tuple[str, str, float, str, str]] = []
    for number in range(1, 9):
        host = f"host-{number}"
        rows.append(
            (host, "cpu", round(18.0 + 5.0 * (number % 4), 1), "percent", recorded_at)
        )
        rows.append(
            (host, "memory", round(41.0 + 3.0 * (number % 5), 1), "percent", recorded_at)
        )
        disk = 96.4 if host == "host-7" else round(38.0 + 4.0 * (number % 3), 1)
        rows.append((host, "disk", disk, "percent", recorded_at))
        error_rate = 0.014 if host == "host-7" else round(0.002 + 0.001 * (number % 3), 3)
        rows.append((host, "error_rate", error_rate, "ratio", recorded_at))
    return rows


def write_metrics_db(path: Path, rows: list[tuple[str, str, float, str, str]]) -> None:
    """Write (or overwrite) the SQLite metrics database.

    The database is deleted first, so re-running the script can never
    accumulate duplicate rows.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    connection = sqlite3.connect(path)
    try:
        with connection:
            connection.execute(
                "CREATE TABLE metrics ("
                "host TEXT NOT NULL, "
                "metric TEXT NOT NULL, "
                "value REAL NOT NULL, "
                "unit TEXT NOT NULL, "
                "recorded_at TEXT NOT NULL)"
            )
            connection.executemany(
                "INSERT INTO metrics (host, metric, value, unit, recorded_at) "
                "VALUES (?, ?, ?, ?, ?)",
                rows,
            )
    finally:
        connection.close()


def write_all(data_dir: Path) -> None:
    """Generate every sample data file inside ``data_dir``.

    Args:
        data_dir: Target directory (created if missing).
    """
    data_dir.mkdir(parents=True, exist_ok=True)

    log_lines = build_log_lines()
    (data_dir / "app.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    services = build_services()
    (data_dir / "services.json").write_text(
        json.dumps({"services": services}, indent=2) + "\n", encoding="utf-8"
    )

    metric_rows = build_metric_rows()
    write_metrics_db(data_dir / "metrics.db", metric_rows)

    (data_dir / ".gitkeep").write_text("", encoding="utf-8")

    print(f"wrote {data_dir / 'app.log'} ({len(log_lines)} lines)")
    print(f"wrote {data_dir / 'services.json'} ({len(services)} services)")
    print(f"wrote {data_dir / 'metrics.db'} ({len(metric_rows)} metric rows)")
    print(f"wrote {data_dir / '.gitkeep'}")


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns a process exit code."""
    parser = argparse.ArgumentParser(
        description=(
            "Generate the deterministic sample data for the Ops Assistant "
            "(app.log, services.json, metrics.db)."
        )
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help=(
            "Target directory "
            f"(default: {DEFAULT_DATA_DIR})."
        ),
    )
    args = parser.parse_args(argv)
    write_all(args.data_dir.expanduser().resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
