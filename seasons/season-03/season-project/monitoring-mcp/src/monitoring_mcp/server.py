"""monitoring-mcp — a DB-backed MCP server on the Python SDK.

Run it
------
* ``python -m monitoring_mcp`` (stdio) or
  ``python -m monitoring_mcp --transport streamable-http --port 8200``
* ``uv run mcp dev src/monitoring_mcp/server.py --with-editable .`` (Inspector)
* ``make run-http`` / ``make inspect`` wrap those.

What this server teaches (each mapped to its SDK doc page)
==========================================================
* **Lifespan-held DB connection** — the sqlite connection is opened once
  at startup and closed at shutdown; every handler reaches it through
  ``ctx.request_context.lifespan_context`` (docs: handlers/lifespan.md).
  Season 02 bridge: your server's startup/shutdown hooks, typed.
* **Parameterized SQL** — every value travels as a bound ``?`` parameter;
  identifiers and SQL keywords that *cannot* be bound (ORDER BY direction)
  are whitelisted. The query tool echoes the executed SQL so clients can
  verify it.
* **Progress + cancellation** — ``deep_scan`` is the long-running,
  in-request scan: ``await ctx.report_progress(...)`` per step
  (docs: handlers/progress.md) and a ``finally`` block that runs when the
  client gives up mid-scan (docs: handlers/cancellation.md).
* **Server-minted scan handles** — 2026-07-28 serving is stateless (no
  sessions), and the SDK does not implement the tasks extension, so work
  that outlives a call takes the modern shape: ``start_deep_scan`` mints
  an opaque handle as structured output, ``scan_status`` polls it, and
  ``scan_report`` consumes it. Season 02 bridge: your tasks-extension
  demo, reborn as plain tools with a server-side registry.

  One transport fact to internalize: over HTTP the lifespan runs once at
  startup and the registry is shared by every connection for the life of
  the process; in-process test connections each run their own lifespan,
  so each ``Client(server)`` sees a fresh registry (docs: whats-new.md,
  "The streamable HTTP lifespan runs once").

Logging follows the verified model (docs: handlers/logging.md): one
module-level stdlib logger, ``ctx.request_id`` in the records, level set by
the ``MCPServer(log_level=...)`` constructor argument. Protocol logging
through the Context is deprecated (SEP-2577) and is not used here.
"""

import argparse
import asyncio
import logging
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Literal

import anyio
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from monitoring_mcp.db import DEFAULT_DB_PATH, connect, init_db
from monitoring_mcp.schemas import (
    Breach,
    DeepScanReport,
    DeepScanResult,
    HostListResult,
    HostSummary,
    MetricsQueryResult,
    MetricRow,
    ScanHandle,
    ScanStatus,
    ServiceSloResult,
)

logger = logging.getLogger(__name__)

INSTRUCTIONS = (
    "SQL-backed monitoring over the fleet's metrics DB. query_metrics for "
    "arbitrary parameterized reads, top_hosts for rankings, service_slo for "
    "error budgets, list_hosts for the inventory. deep_scan runs in-request "
    "with progress; start_deep_scan + scan_status + scan_report is the "
    "handle pattern for scans that outlive a call."
)

#: How long each simulated scan step sleeps (seconds).
SCAN_STEP_SECONDS = 0.05

READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)

#: ORDER BY direction cannot be a bound parameter (SQL binds *values*, not
#: keywords), so the client-facing word is mapped through a whitelist. A
#: ``Literal`` in the signature already stops anything else at the schema.
_ORDER_DIRECTIONS = {"highest": "DESC", "lowest": "ASC"}


@dataclass
class ScanRecord:
    """Server-side state for one background scan (lives in the lifespan)."""

    handle: str
    metric: str
    threshold: float
    total_steps: int
    steps_done: int = 0
    status: Literal["running", "complete", "failed"] = "running"
    breaches: list[Breach] = field(default_factory=list)
    hosts_scanned: int = 0
    error: str | None = None


@dataclass
class MonitoringState:
    """What the lifespan yields: the DB connection + the scan registry.

    The registry is in-memory, i.e. per-process — honest for a lab. In a
    real (stateless, load-balanced) deployment it moves behind the server:
    Redis or a table, keyed by handle, so any replica can serve the
    follow-up calls. The handle pattern itself does not change.
    """

    db: object  # sqlite3.Connection (typed loosely to avoid a runtime import cycle in annotations)
    scans: dict[str, ScanRecord] = field(default_factory=dict)
    tasks: set[asyncio.Task[None]] = field(default_factory=set)


def resolve_db_path(value: str | Path | None = None) -> Path:
    """Resolve the DB path: explicit arg > env var > project default."""
    import os

    if value is not None:
        return Path(value).expanduser().resolve()
    env = os.environ.get("MONITORING_DB_PATH")
    if env:
        return Path(env).expanduser().resolve()
    return DEFAULT_DB_PATH.resolve()


def monitoring_lifespan(db_path: Path):
    """Build a lifespan that opens (and closes) the DB connection.

    The connection is opened BEFORE the yield (startup) and closed in the
    finally (shutdown), and every request in between shares it
    (docs: handlers/lifespan.md). Pending background scans are cancelled
    here too — shutdown is where long-lived work gets reaped.
    """

    @asynccontextmanager
    async def lifespan(server: MCPServer[MonitoringState]) -> AsyncIterator[MonitoringState]:
        if not db_path.exists():
            raise RuntimeError(
                f"monitoring-mcp: metrics DB not found at {db_path}. "
                "Create + seed it with `make data` (python -m monitoring_mcp.db)."
            )
        db = connect(db_path, check_same_thread=False)
        state = MonitoringState(db=db)
        logger.info("monitoring-mcp ready; db %s", db_path)
        try:
            yield state
        finally:
            for task in list(state.tasks):
                task.cancel()
            for task in list(state.tasks):
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            db.close()
            logger.info("monitoring-mcp shut down; db connection closed")

    return lifespan


def _rows_for_metric(state: MonitoringState, metric: str) -> list[tuple]:
    """Fetch all rows for one metric (called from handlers)."""
    return state.db.execute(
        "SELECT host, metric, value, unit, recorded_at FROM metrics WHERE metric = ? ORDER BY host",
        (metric,),
    ).fetchall()


def _breaches_in(rows, threshold: float) -> list[Breach]:
    return [
        Breach(host=row["host"], value=row["value"], threshold=threshold)
        for row in rows
        if row["value"] > threshold
    ]


def build_server(
    db_path: str | Path | None = None,
    log_level: str | None = "INFO",
) -> MCPServer[MonitoringState]:
    """Construct a fully-registered monitoring-mcp server (see linux-ops-mcp)."""
    resolved = resolve_db_path(db_path)
    server: MCPServer[MonitoringState] = MCPServer(
        "monitoring-mcp",
        instructions=INSTRUCTIONS,
        lifespan=monitoring_lifespan(resolved),
        log_level=log_level,
    )

    # ------------------------------------------------------------------
    # Read tools over the DB (plain `def`: the SDK runs them in a worker
    # thread, so sync sqlite calls never block the event loop — docs:
    # servers/tools.md, "async def").
    # ------------------------------------------------------------------

    @server.tool(annotations=READ_ONLY)
    def query_metrics(
        ctx: Context[MonitoringState],
        metric: Annotated[
            Literal["cpu", "memory", "disk", "error_rate"] | None,
            Field(description="Optional metric filter; omit for all metrics."),
        ] = None,
        host: Annotated[
            str | None,
            Field(description="Optional exact host filter, e.g. 'host-7'. Bound as a SQL parameter — never interpolated."),
        ] = None,
        limit: Annotated[
            int,
            Field(default=50, ge=1, le=500, description="Maximum rows to return (default 50)."),
        ] = 50,
    ) -> MetricsQueryResult:
        """Run a parameterized SQL query over the metrics table.

        Every value (``metric``, ``host``, ``limit``) is bound as a ``?``
        parameter. A hostile ``host`` value like ``"host-1' OR '1'='1"`` is
        just a string that matches no host — it cannot change the query's
        shape. The executed SQL is echoed in the result so the proof is
        inspectable.
        """
        db = ctx.request_context.lifespan_context.db
        clauses: list[str] = []
        params: list[str | int] = []
        if metric is not None:
            clauses.append("metric = ?")
            params.append(metric)
        if host is not None:
            clauses.append("host = ?")
            params.append(host)
        sql = "SELECT host, metric, value, unit, recorded_at FROM metrics"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY recorded_at, host, metric LIMIT ?"
        params.append(limit)
        logger.info("[request %s] query_metrics sql=%r params=%r", ctx.request_id, sql, params)
        rows = db.execute(sql, params).fetchall()
        return MetricsQueryResult(
            rows=[
                MetricRow(host=r["host"], metric=r["metric"], value=r["value"], unit=r["unit"], recorded_at=r["recorded_at"])
                for r in rows
            ],
            row_count=len(rows),
            sql=sql,
            parameters=params,
        )

    @server.tool(annotations=READ_ONLY)
    def top_hosts(
        ctx: Context[MonitoringState],
        metric: Annotated[
            Literal["cpu", "memory", "disk", "error_rate"],
            Field(description="Metric to rank hosts by."),
        ] = "cpu",
        order: Annotated[
            Literal["highest", "lowest"],
            Field(description="Rank direction. Mapped through a whitelist — SQL keywords cannot be bound parameters."),
        ] = "highest",
        limit: Annotated[
            int,
            Field(default=5, ge=1, le=20, description="How many hosts to return (default 5)."),
        ] = 5,
    ) -> MetricsQueryResult:
        """Rank hosts by one metric (top-N or bottom-N).

        The ORDER BY direction is the one thing in this server that cannot
        be a bound parameter — SQL binds values, not keywords — so the
        client-facing ``Literal`` is mapped through a two-entry whitelist.
        Unknown directions are impossible by schema; nothing user-supplied
        is ever interpolated into the statement.
        """
        db = ctx.request_context.lifespan_context.db
        direction = _ORDER_DIRECTIONS[order]
        sql = (
            "SELECT host, metric, value, unit, recorded_at FROM metrics "
            f"WHERE metric = ? ORDER BY value {direction}, host LIMIT ?"
        )
        params: list[str | int] = [metric, limit]
        logger.info("[request %s] top_hosts sql=%r", ctx.request_id, sql)
        rows = db.execute(sql, params).fetchall()
        return MetricsQueryResult(
            rows=[
                MetricRow(host=r["host"], metric=r["metric"], value=r["value"], unit=r["unit"], recorded_at=r["recorded_at"])
                for r in rows
            ],
            row_count=len(rows),
            sql=sql,
            parameters=params,
        )

    @server.tool(annotations=READ_ONLY)
    def service_slo(
        ctx: Context[MonitoringState],
        service: Annotated[
            str,
            Field(description="Service to check, e.g. 'payment-service'. Must exist in slo_targets."),
        ],
    ) -> ServiceSloResult:
        """Check a service's error-rate budget against its SLO target.

        Joins ``slo_targets`` -> ``service_hosts`` -> the ``error_rate``
        rows. Even the IN-list is built from bound parameters — the number
        of ``?`` is derived from the host list, the values are bound.
        """
        db = ctx.request_context.lifespan_context.db
        logger.info("[request %s] service_slo service=%r", ctx.request_id, service)
        target_row = db.execute(
            "SELECT target_error_rate FROM slo_targets WHERE service = ?", (service,)
        ).fetchone()
        if target_row is None:
            known = [r["service"] for r in db.execute("SELECT service FROM slo_targets ORDER BY service").fetchall()]
            raise ToolError(f"No SLO target for service {service!r}. Known services: {', '.join(known)}.")
        hosts = [r["host"] for r in db.execute(
            "SELECT host FROM service_hosts WHERE service = ? ORDER BY host", (service,)
        ).fetchall()]
        placeholders = ", ".join("?" for _ in hosts)
        rate_rows = db.execute(
            f"SELECT value FROM metrics WHERE metric = 'error_rate' AND host IN ({placeholders})",
            hosts,
        ).fetchall() if hosts else []
        observed = sum(r["value"] for r in rate_rows) / len(rate_rows) if rate_rows else 0.0
        target = float(target_row["target_error_rate"])
        return ServiceSloResult(
            service=service,
            hosts=hosts,
            target_error_rate=target,
            observed_error_rate=round(observed, 6),
            breached=observed > target,
            headroom=round(target - observed, 6),
        )

    @server.tool(annotations=READ_ONLY)
    def list_hosts(ctx: Context[MonitoringState]) -> HostListResult:
        """List hosts known to the monitoring DB (with latest reading time).

        Note the shape difference from linux-ops-mcp's identically named
        tool: this one is a GROUP BY over the metrics table and carries
        ``latest_recorded_at``. Two servers exposing the same tool name is
        exactly what the fleet-client's namespacing exists for.
        """
        db = ctx.request_context.lifespan_context.db
        logger.info("[request %s] list_hosts", ctx.request_id)
        rows = db.execute(
            "SELECT host, COUNT(*) AS metric_count, MAX(recorded_at) AS latest_recorded_at "
            "FROM metrics GROUP BY host ORDER BY host"
        ).fetchall()
        return HostListResult(
            hosts=[
                HostSummary(
                    host=r["host"],
                    metric_count=r["metric_count"],
                    latest_recorded_at=r["latest_recorded_at"],
                )
                for r in rows
            ]
        )

    # ------------------------------------------------------------------
    # The long-running, in-request scan: progress + cancellation.
    # ------------------------------------------------------------------

    @server.tool(annotations=READ_ONLY)
    async def deep_scan(
        ctx: Context[MonitoringState],
        metric: Annotated[
            Literal["cpu", "memory", "disk", "error_rate"],
            Field(description="Metric to scan."),
        ] = "disk",
        threshold: Annotated[
            float,
            Field(default=90.0, description="Breach threshold; readings above it are reported."),
        ] = 90.0,
        steps: Annotated[
            int,
            Field(default=6, ge=1, le=20, description="Scan iterations; each reports one progress update."),
        ] = 6,
    ) -> DeepScanResult:
        """Scan one metric across all hosts, slowly, with progress updates.

        Cancellation-aware the documented way (docs:
        handlers/cancellation.md): when the client gives up, the ``await``
        this handler is parked on raises, the ``finally`` runs, and nothing
        it returns is sent. No cleanup needs awaiting here, so a plain
        ``finally`` is enough (a handler that must ``await`` during cleanup
        would shield it with ``anyio.move_on_after(seconds, shield=True)``).
        """
        logger.info("[request %s] deep_scan metric=%r threshold=%r", ctx.request_id, metric, threshold)
        state = ctx.request_context.lifespan_context
        rows = _rows_for_metric(state, metric)
        breaches: list[Breach] = []
        done = 0
        completed = False
        try:
            # Exactly `steps` iterations, rows split as evenly as possible
            # (step i covers [i*n//steps, (i+1)*n//steps)), so the promised
            # progress total is the total that happens.
            count = len(rows)
            for index in range(steps):
                low = index * count // steps
                high = (index + 1) * count // steps
                breaches.extend(_breaches_in(rows[low:high], threshold))
                done = index + 1
                await anyio.sleep(SCAN_STEP_SECONDS)
                await ctx.report_progress(done, steps, f"{done}/{steps} chunks scanned")
            completed = True
            return DeepScanResult(
                metric=metric,
                threshold=threshold,
                hosts_scanned=len({r["host"] for r in rows}),
                breaches=breaches,
                steps_completed=done,
            )
        finally:
            if completed:
                logger.info(
                    "[request %s] deep_scan completed: %d breaches", ctx.request_id, len(breaches)
                )
            else:
                logger.warning("[request %s] deep_scan interrupted after step %d/%d", ctx.request_id, done, steps)

    # ------------------------------------------------------------------
    # The handle pattern: one tool mints, others consume.
    # ------------------------------------------------------------------

    async def _run_background_scan(state: MonitoringState, record: ScanRecord, rows: list) -> None:
        """The scan engine behind start_deep_scan (no request Context).

        A background task outlives its request, so it cannot use
        ``ctx.report_progress`` — progress lives in the record, and
        ``scan_status`` is how a client watches it.
        """
        try:
            # Exactly `record.total_steps` iterations, rows split as evenly
            # as possible (step i covers [i*n//k, (i+1)*n//k)).
            count = len(rows)
            for index in range(record.total_steps):
                low = index * count // record.total_steps
                high = (index + 1) * count // record.total_steps
                record.breaches.extend(_breaches_in(rows[low:high], record.threshold))
                record.steps_done = index + 1
                await anyio.sleep(SCAN_STEP_SECONDS)
            record.hosts_scanned = len({r["host"] for r in rows})
            record.status = "complete"
            logger.info("scan %s complete: %d breaches", record.handle, len(record.breaches))
        except asyncio.CancelledError:
            record.status = "failed"
            record.error = "cancelled (server shutdown)"
            logger.info("scan %s cancelled", record.handle)
            raise
        except Exception as exc:  # noqa: BLE001 - the record carries the failure
            record.status = "failed"
            record.error = str(exc)
            logger.exception("scan %s failed", record.handle)

    @server.tool(annotations=READ_ONLY)
    async def start_deep_scan(
        ctx: Context[MonitoringState],
        metric: Annotated[
            Literal["cpu", "memory", "disk", "error_rate"],
            Field(description="Metric to scan in the background."),
        ] = "disk",
        threshold: Annotated[
            float,
            Field(default=90.0, description="Breach threshold; readings above it are reported."),
        ] = 90.0,
        steps: Annotated[
            int,
            Field(default=6, ge=1, le=40, description="Scan iterations the background task will run."),
        ] = 6,
    ) -> ScanHandle:
        """Start a background scan and return a handle immediately.

        The handle pattern for the stateless era: the call returns at once
        with an opaque handle (structured output), the work continues in a
        background task, and *other tools* — ``scan_status``,
        ``scan_report`` — consume the handle. Nothing about the work lives
        in a session, because 2026-07-28 connections have none.
        """
        state = ctx.request_context.lifespan_context
        handle = f"scan-{uuid.uuid4().hex[:12]}"
        record = ScanRecord(handle=handle, metric=metric, threshold=threshold, total_steps=steps)
        state.scans[handle] = record
        rows = _rows_for_metric(state, metric)
        task = asyncio.create_task(_run_background_scan(state, record, rows))
        state.tasks.add(task)
        task.add_done_callback(state.tasks.discard)
        logger.info("[request %s] start_deep_scan handle=%s", ctx.request_id, handle)
        return ScanHandle(handle=handle, metric=metric, threshold=threshold, total_steps=steps)

    @server.tool(annotations=READ_ONLY)
    async def scan_status(
        ctx: Context[MonitoringState],
        handle: Annotated[str, Field(description="Handle returned by start_deep_scan.")],
    ) -> ScanStatus:
        """Poll a background scan: how far along, how many breaches so far."""
        state = ctx.request_context.lifespan_context
        record = state.scans.get(handle)
        if record is None:
            raise ToolError(f"Unknown scan handle {handle!r}. Handles come from start_deep_scan and are consumed by scan_report.")
        logger.info("[request %s] scan_status handle=%s (%s)", ctx.request_id, handle, record.status)
        return ScanStatus(
            handle=handle,
            status=record.status,
            steps_done=record.steps_done,
            total_steps=record.total_steps,
            breaches_found=len(record.breaches),
        )

    @server.tool(annotations=READ_ONLY)
    async def scan_report(
        ctx: Context[MonitoringState],
        handle: Annotated[str, Field(description="Handle returned by start_deep_scan.")],
    ) -> DeepScanReport:
        """Consume a completed scan: return its report, then retire the handle.

        One-shot by design: a successful report deletes the record, so a
        second call with the same handle is an error. "Consume" is the
        contract — the caller owns the report from here on.
        """
        state = ctx.request_context.lifespan_context
        record = state.scans.get(handle)
        if record is None:
            raise ToolError(f"Unknown scan handle {handle!r} (never started, or already consumed by scan_report).")
        if record.status == "running":
            raise ToolError(
                f"Scan {handle!r} is still running ({record.steps_done}/{record.total_steps} steps). "
                "Poll scan_status until it completes."
            )
        if record.status == "failed":
            raise ToolError(f"Scan {handle!r} failed: {record.error}")
        report = DeepScanReport(
            handle=handle,
            metric=record.metric,
            threshold=record.threshold,
            hosts_scanned=record.hosts_scanned,
            breaches=record.breaches,
        )
        del state.scans[handle]
        logger.info("[request %s] scan_report consumed handle=%s", ctx.request_id, handle)
        return report

    return server


def main(argv: list[str] | None = None) -> int:
    """Console-script entry point (``monitoring-mcp`` / ``python -m monitoring_mcp``)."""
    parser = argparse.ArgumentParser(description="monitoring-mcp server")
    parser.add_argument("--transport", choices=["stdio", "streamable-http"], default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8200)
    parser.add_argument("--db-path", type=Path, default=None, help="Override the metrics DB path.")
    parser.add_argument("--init-db", action="store_true", help="Create + seed the DB before serving.")
    parser.add_argument("--log-level", default="INFO", help="Root log level (SDK default: INFO).")
    args = parser.parse_args(argv)
    db_path = resolve_db_path(args.db_path)
    if args.init_db:
        init_db(db_path)
    server = build_server(db_path=db_path, log_level=args.log_level)
    if args.transport == "stdio":
        server.run()
    else:
        server.run(transport="streamable-http", host=args.host, port=args.port)
    return 0


#: The module-level server object for ``mcp dev`` / ``mcp run``.
mcp = build_server()


if __name__ == "__main__":
    raise SystemExit(main())
