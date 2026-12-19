"""Test package for the Ops Assistant.

Holds the shared, hermetic sample-data builder used by the tool and
agent-loop tests. Every test that needs sample data generates it into a
pytest ``tmp_path`` — the suite never depends on (or mutates) the
repository's committed ``sample_data/`` directory, so ``make test``
passes on a fresh checkout even before ``make data`` has run.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

SAMPLE_LOG_TEXT = "\n".join(
    [
        '2026-12-19T10:15:00Z ERROR api-gateway "upstream payment-service connection refused"',
        '2026-12-19T10:16:00Z WARN monitoring "disk usage 96.4 percent on host-7"',
        '2026-12-19T10:17:00Z INFO auth-service "token validation ok"',
        "this line is malformed and must be skipped",
        "",
        '2026-12-19T10:18:00Z ERROR payment-service "connection refused while settling payment"',
    ]
) + "\n"

SAMPLE_SERVICES = {
    "services": [
        {"name": "api-gateway", "state": "running", "details": "ok"},
        {"name": "payment-service", "state": "failed", "details": "crash-looping"},
    ]
}

SAMPLE_METRIC_ROWS: list[tuple[str, str, float, str, str]] = [
    ("host-7", "cpu", 33.0, "percent", "2026-12-19T11:00:00Z"),
    ("host-7", "memory", 47.0, "percent", "2026-12-19T11:00:00Z"),
    ("host-7", "disk", 96.4, "percent", "2026-12-19T11:00:00Z"),
    ("host-7", "error_rate", 0.014, "ratio", "2026-12-19T11:00:00Z"),
    ("host-1", "cpu", 23.0, "percent", "2026-12-19T11:00:00Z"),
]

HOST_7_DISK_METRIC = {
    "host": "host-7",
    "metric": "disk",
    "value": 96.4,
    "unit": "percent",
    "recorded_at": "2026-12-19T11:00:00Z",
}


def build_sample_data_dir(target: Path) -> Path:
    """Create a hermetic sample-data directory inside ``target``.

    Writes ``app.log``, ``services.json`` and ``metrics.db`` with the
    exact contents the tests assert against (host-7 disk 96.4 percent,
    payment-service failed). Returns ``target``.
    """
    target.mkdir(parents=True, exist_ok=True)
    (target / "app.log").write_text(SAMPLE_LOG_TEXT, encoding="utf-8")
    (target / "services.json").write_text(
        json.dumps(SAMPLE_SERVICES), encoding="utf-8"
    )
    write_metrics_db(target / "metrics.db")
    return target


def write_metrics_db(path: Path) -> None:
    """Write the small read-only metrics database used by the tests."""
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
                SAMPLE_METRIC_ROWS,
            )
    finally:
        connection.close()
