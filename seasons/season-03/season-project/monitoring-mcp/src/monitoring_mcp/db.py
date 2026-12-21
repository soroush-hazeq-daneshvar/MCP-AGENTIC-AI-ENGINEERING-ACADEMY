"""sqlite schema + deterministic seed for monitoring-mcp.

The ``metrics`` table is byte-compatible with Season 01/02's
``sample_data/metrics.db`` (same columns, same deterministic rows), so the
ops box and the monitoring box read the same fleet. Two tables are new in
Season 03 and belong to the monitoring domain:

* ``service_hosts`` — which hosts run which service (this is how the SLO
  tool joins services to metrics);
* ``slo_targets`` — one error-rate budget per service.

sqlite is the lab default: one file, zero services, fully offline. The
production path is PostgreSQL behind a container (see the project README);
only ``connect()`` changes — the SQL above is deliberately plain so the
same statements port.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

# Default location: <project root>/sample_data/metrics.db.
DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "sample_data" / "metrics.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS metrics (
    host        TEXT NOT NULL,
    metric      TEXT NOT NULL,
    value       REAL NOT NULL,
    unit        TEXT NOT NULL,
    recorded_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS service_hosts (
    service TEXT NOT NULL,
    host    TEXT NOT NULL,
    PRIMARY KEY (service, host)
);
CREATE TABLE IF NOT EXISTS slo_targets (
    service           TEXT PRIMARY KEY,
    target_error_rate REAL NOT NULL,
    description       TEXT NOT NULL
);
"""

#: Deterministic metric rows — identical to Season 01/02's generator
#: (linux_ops_mcp.sample_data.build_metric_rows): 8 hosts x 4 metrics,
#: host-7 as the outlier (disk 96.4, error_rate 0.014).
def build_metric_rows() -> list[tuple[str, str, float, str, str]]:
    recorded_at = "2026-12-19T11:00:00Z"
    rows: list[tuple[str, str, float, str, str]] = []
    for number in range(1, 9):
        host = f"host-{number}"
        rows.append((host, "cpu", round(18.0 + 5.0 * (number % 4), 1), "percent", recorded_at))
        rows.append((host, "memory", round(41.0 + 3.0 * (number % 5), 1), "percent", recorded_at))
        disk = 96.4 if host == "host-7" else round(38.0 + 4.0 * (number % 3), 1)
        rows.append((host, "disk", disk, "percent", recorded_at))
        error_rate = 0.014 if host == "host-7" else round(0.002 + 0.001 * (number % 3), 3)
        rows.append((host, "error_rate", error_rate, "ratio", recorded_at))
    return rows


#: service -> hosts. payment-service runs on host-7, the fleet's sick box,
#: so the SLO tool has a deterministic breach to find.
SERVICE_HOSTS: list[tuple[str, str]] = [
    ("api-gateway", "host-1"),
    ("api-gateway", "host-5"),
    ("payment-service", "host-7"),
    ("order-service", "host-2"),
    ("auth-service", "host-3"),
    ("notification-service", "host-4"),
]

#: service -> error-rate budget. payment-service's 0.014 observed on host-7
#: breaches its 0.005 target; everything else has headroom.
SLO_TARGETS: list[tuple[str, float, str]] = [
    ("api-gateway", 0.010, "Edge 5xx budget; p99 availability 99.9%."),
    ("payment-service", 0.005, "Payments error budget; strictest in the fleet."),
    ("order-service", 0.010, "Order pipeline budget."),
    ("auth-service", 0.005, "Auth failure budget."),
    ("notification-service", 0.020, "Best-effort notifications."),
]


def init_db(path: Path) -> int:
    """Create the schema and seed deterministic rows (fresh file expected).

    Returns the number of metric rows seeded. Idempotent for an existing
    database: ``CREATE TABLE IF NOT EXISTS`` + ``DELETE`` before seed.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        with connection:
            connection.executescript(SCHEMA_SQL)
            connection.execute("DELETE FROM metrics")
            connection.execute("DELETE FROM service_hosts")
            connection.execute("DELETE FROM slo_targets")
            connection.executemany(
                "INSERT INTO metrics (host, metric, value, unit, recorded_at) VALUES (?, ?, ?, ?, ?)",
                build_metric_rows(),
            )
            connection.executemany(
                "INSERT INTO service_hosts (service, host) VALUES (?, ?)",
                SERVICE_HOSTS,
            )
            connection.executemany(
                "INSERT INTO slo_targets (service, target_error_rate, description) VALUES (?, ?, ?)",
                SLO_TARGETS,
            )
    finally:
        connection.close()
    return len(build_metric_rows())


def connect(path: Path, *, check_same_thread: bool = True) -> sqlite3.Connection:
    """Open the metrics DB.

    ``check_same_thread=False`` matters for this server: plain ``def``
    tools run on SDK worker threads (docs: servers/tools.md, "async def"),
    while the connection is opened on the event-loop thread inside the
    lifespan. sqlite3 serializes access to one connection internally, and
    every statement here is a short read, so sharing one read-mostly
    connection across threads is safe for this workload. (The production
    path — PostgreSQL — replaces this with a real pool.)
    """
    connection = sqlite3.connect(path, check_same_thread=check_same_thread)
    connection.row_factory = sqlite3.Row
    return connection


def main(argv: list[str] | None = None) -> int:
    """``python -m monitoring_mcp.db`` — create + seed the sample DB."""
    parser = argparse.ArgumentParser(description="Create + seed the monitoring-mcp sample database.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    args = parser.parse_args(argv)
    rows = init_db(args.db_path.expanduser().resolve())
    print(f"seeded {args.db_path.expanduser().resolve()} ({rows} metric rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
