"""linux-ops-mcp — the Season 02 raw server, rebuilt on the Python SDK.

Run it
------
* ``python -m linux_ops_mcp`` (stdio, the default) or
  ``python -m linux_ops_mcp --transport streamable-http --port 8100``
* ``uv run mcp dev src/linux_ops_mcp/server.py --with-editable .`` (Inspector)
* ``make run-http`` / ``make inspect`` wrap those.

Season 02 → Season 03: what the SDK compiles for you
===================================================
Every decorator below is a handler you wrote by hand in
``seasons/season-02/season-project/raw-mcp/src/raw_mcp/server.py``:

* ``@server.tool()`` is your ``tools/list`` entry *plus* your ``tools/call``
  dispatch row, compiled: the function name becomes the tool name, the
  docstring the description, and the type hints the ``inputSchema``
  (docs: servers/tools.md). The return annotation becomes the
  ``output_schema`` and the ``structuredContent`` shape
  (docs: servers/structured-output.md).
* ``@server.resource("scheme://...")`` is your ``resources/list`` entry and
  ``resources/read`` handler; a ``{placeholder}`` in the URI makes it a
  template that moves to ``resources/templates/list``
  (docs: servers/resources.md).
* ``@server.prompt()`` is your ``prompts/list`` entry and ``prompts/get``
  renderer (docs: servers/prompts.md).
* The ``Context`` parameter is the per-request state you threaded through
  ``RequestContext`` by hand: ``ctx.request_id``, ``ctx.report_progress``,
  and ``ctx.request_context.lifespan_context`` (docs: handlers/context.md).

Logging (the verified model)
============================
Protocol logging through the Context (``ctx.info()`` etc.) is **deprecated**
by the 2026-07-28 revision (SEP-2577) and is not replaced; the SDK's answer
is the standard library (docs: handlers/logging.md). This server therefore:

* creates one module-level logger (``logging.getLogger(__name__)``),
* tags records with ``ctx.request_id`` so operators can filter one request
  out of a busy log,
* sets the level via the ``MCPServer(log_level=...)`` constructor argument
  (default ``"INFO"``; ``None`` disables the SDK's logging setup).

Never ``print()`` here: on stdio, stdout is the protocol stream
(docs: run/index.md).
"""

import argparse
import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal

import anyio
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from mcp.server.mcpserver.prompts.base import AssistantMessage, Message, UserMessage
from mcp.types import ToolAnnotations
from pydantic import Field

from linux_ops_mcp.data import (
    data_file,
    load_host_rows,
    load_log_entries,
    load_services,
    resolve_data_dir,
)
from linux_ops_mcp.schemas import (
    HostListResult,
    HostMetricsResult,
    HostSummary,
    LogParseResult,
    LogScanResult,
    ServiceStatusResult,
)

logger = logging.getLogger(__name__)

INSTRUCTIONS = (
    "Linux-ops tools for one fleet's incident data. Cheap reads first: "
    "list_hosts or service_status to orient, parse_log_file to read the log, "
    "host_metrics for one host's readings. scan_log_for_errors is the slow "
    "one — it reports progress; prefer parse_log_file unless you truly need "
    "the full sweep."
)

#: How long each simulated scan step sleeps (seconds). Small enough to keep
#: tests fast, big enough that a client timeout can land mid-scan.
SCAN_STEP_SECONDS = 0.05

READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)


@dataclass
class OpsState:
    """What the lifespan yields: the resolved, validated data directory.

    Every handler reaches this through
    ``ctx.request_context.lifespan_context`` (docs: handlers/lifespan.md).
    """

    data_dir: Path
    log_path: Path
    services_path: Path
    metrics_db_path: Path


def ops_lifespan(data_dir: Path):
    """Build a lifespan bound to ``data_dir``.

    The lifespan runs once, around the whole life of the server — entered
    before the first request, exited at shutdown (docs: handlers/lifespan.md).
    Season 02 bridge: this is your server's ``__aenter__``/``__aexit__``
    startup validation, now typed and shared by every handler.
    """

    @asynccontextmanager
    async def lifespan(server: MCPServer[OpsState]) -> AsyncIterator[OpsState]:
        state = OpsState(
            data_dir=data_dir,
            log_path=data_dir / "app.log",
            services_path=data_dir / "services.json",
            metrics_db_path=data_dir / "metrics.db",
        )
        missing = [p.name for p in (state.log_path, state.services_path, state.metrics_db_path) if not p.exists()]
        if missing:
            # Fail fast at startup, not on the first tools/call.
            raise RuntimeError(
                f"linux-ops-mcp: sample data missing in {data_dir}: {missing}. "
                "Generate it with `make data` (scripts/make_sample_data.py)."
            )
        logger.info("linux-ops-mcp ready; data dir %s", data_dir)
        try:
            yield state
        finally:
            logger.info("linux-ops-mcp shut down")

    return lifespan


def build_server(
    data_dir: str | Path | None = None,
    log_level: str | None = "INFO",
) -> MCPServer[OpsState]:
    """Construct a fully-registered linux-ops-mcp server.

    A factory (not a module-level singleton) so tests can build isolated
    servers over their own generated data directories. The module-level
    ``mcp`` below is this same factory with the default data dir, and is
    what ``mcp dev`` / ``mcp run`` / ``python -m linux_ops_mcp`` serve.

    ``log_level`` is handed to ``logging.basicConfig()`` by the SDK the
    moment the server is constructed (docs: run/index.md, "Server settings").
    """
    resolved = resolve_data_dir(data_dir)
    server: MCPServer[OpsState] = MCPServer(
        "linux-ops-mcp",
        instructions=INSTRUCTIONS,
        lifespan=ops_lifespan(resolved),
        log_level=log_level,
    )

    # ------------------------------------------------------------------
    # Tools
    # ------------------------------------------------------------------

    @server.tool(annotations=READ_ONLY)
    async def parse_log_file(
        path: Annotated[str, Field(description="Log file name inside the data directory, e.g. 'app.log'.")],
        ctx: Context[OpsState],
        level: Annotated[
            Literal["INFO", "WARN", "ERROR"] | None,
            Field(description="Optional level filter. The schema only accepts these three spellings."),
        ] = None,
        tail: Annotated[
            int,
            Field(default=50, ge=1, le=500, description="Return only the LAST N matching entries (default 50)."),
        ] = 50,
    ) -> LogParseResult:
        """Parse and filter the application log (ERROR, WARN or INFO lines).

        This is Season 02's ``parse_log_file`` handler. The difference is
        everything you no longer wrote: the SDK validated ``level`` against
        the ``Literal`` *before* this function ran (a model sending
        ``"error"`` gets a readable tool error and can retry), and the
        returned model is validated against the published ``output_schema``
        on the way out.
        """
        logger.info("[request %s] parse_log_file path=%r level=%r tail=%d", ctx.request_id, path, level, tail)
        try:
            log_path = data_file(ctx.request_context.lifespan_context.data_dir, path)
        except ValueError as exc:
            # Tool error, not protocol error: a smarter model could have sent
            # a valid file name, so the model gets to read and retry
            # (docs: servers/handling-errors.md, "could a smarter model have
            # avoided this? Yes -> ToolError").
            raise ToolError(
                f"{exc} Known files: app.log, services.json, metrics.db. "
                "Pass a plain name like 'app.log'."
            ) from exc
        if not log_path.is_file():
            raise ToolError(f"No log file named {path!r} in the data directory. Try 'app.log'.")
        entries = load_log_entries(log_path)
        if level is not None:
            entries = [e for e in entries if e.level == level]
        selected = entries[-tail:]
        return LogParseResult(entries=selected, count=len(selected))

    @server.tool(annotations=READ_ONLY)
    async def service_status(
        ctx: Context[OpsState],
        service: Annotated[
            str | None,
            Field(description="Optional service name filter, e.g. 'payment-service'. Omit for all services."),
        ] = None,
    ) -> ServiceStatusResult:
        """Lifecycle status of the platform's services (running/stopped/failed)."""
        logger.info("[request %s] service_status service=%r", ctx.request_id, service)
        services = load_services(ctx.request_context.lifespan_context.services_path)
        if service is not None:
            matches = [s for s in services if s.name == service]
            if not matches:
                known = ", ".join(s.name for s in services)
                raise ToolError(f"No service named {service!r}. Known services: {known}.")
            return ServiceStatusResult(services=matches)
        return ServiceStatusResult(services=services)

    @server.tool(annotations=READ_ONLY)
    async def host_metrics(
        host: Annotated[str, Field(description="Host name to query, e.g. 'host-7'.")],
        ctx: Context[OpsState],
        metric: Annotated[
            Literal["cpu", "memory", "disk", "error_rate"] | None,
            Field(description="Optional metric filter; omit for all four readings."),
        ] = None,
    ) -> HostMetricsResult:
        """Metric readings (cpu/memory/disk/error_rate) for one host."""
        logger.info("[request %s] host_metrics host=%r metric=%r", ctx.request_id, host, metric)
        rows = load_host_rows(ctx.request_context.lifespan_context.metrics_db_path)
        if not any(r.host == host for r in rows):
            raise ToolError(
                f"Unknown host {host!r}. Call list_hosts first; the fleet has hosts host-1 .. host-8."
            )
        selected = [r for r in rows if r.host == host and (metric is None or r.metric == metric)]
        return HostMetricsResult(metrics=selected)

    @server.tool(annotations=READ_ONLY)
    async def list_hosts(ctx: Context[OpsState]) -> HostListResult:
        """List the hosts the ops box knows about (from the metrics DB)."""
        logger.info("[request %s] list_hosts", ctx.request_id)
        rows = load_host_rows(ctx.request_context.lifespan_context.metrics_db_path)
        counts: dict[str, int] = {}
        for row in rows:
            counts[row.host] = counts.get(row.host, 0) + 1
        return HostListResult(
            hosts=[HostSummary(host=name, metric_count=count) for name, count in sorted(counts.items())]
        )

    @server.tool(annotations=READ_ONLY)
    async def scan_log_for_errors(
        ctx: Context[OpsState],
        level: Annotated[
            Literal["ERROR", "WARN", "ALL"],
            Field(description="Count ERROR lines, WARN lines, or both (ALL)."),
        ] = "ERROR",
        steps: Annotated[
            int,
            Field(default=6, ge=1, le=20, description="Scan iterations; each reports one progress update."),
        ] = 6,
    ) -> LogScanResult:
        """Slowly sweep the whole log, reporting progress (and cancellable).

        Season 02 bridge: this is your ``incident_scan`` — the tool that
        streamed ``notifications/progress`` and honoured cancellation.
        The SDK versions of those two mechanisms are
        ``await ctx.report_progress(...)`` (docs: handlers/progress.md) and
        plain ``finally`` cleanup (docs: handlers/cancellation.md): when the
        client gives up, the ``await`` this handler is parked on raises, the
        ``finally`` runs, and nothing it returns is sent.

        Progress is a no-op when the caller passed no ``progress_callback``,
        so we report unconditionally.
        """
        logger.info("[request %s] scan_log_for_errors level=%r steps=%d", ctx.request_id, level, steps)
        entries = load_log_entries(ctx.request_context.lifespan_context.log_path)
        error_lines = 0
        warn_lines = 0
        done = 0
        completed = False
        try:
            # Exactly `steps` iterations, rows split as evenly as possible
            # (step i covers [i*n//steps, (i+1)*n//steps)), so the promised
            # total in every progress report is the total that happens.
            count = len(entries)
            for index in range(steps):
                low = index * count // steps
                high = (index + 1) * count // steps
                for entry in entries[low:high]:
                    if entry.level == "ERROR":
                        error_lines += 1
                    elif entry.level == "WARN":
                        warn_lines += 1
                done = index + 1
                # Simulated slowness — the point is a client-visible,
                # cancellable wait, not CPU work.
                await anyio.sleep(SCAN_STEP_SECONDS)
                await ctx.report_progress(done, steps, f"scanned {high}/{count} lines")
            completed = True
            return LogScanResult(
                level=level,
                error_lines=error_lines,
                warn_lines=warn_lines,
                scanned_lines=len(entries),
                steps_completed=done,
            )
        finally:
            if completed:
                logger.info(
                    "[request %s] scan completed: %d error, %d warn lines",
                    ctx.request_id, error_lines, warn_lines,
                )
            else:
                # Reached on cancellation (and on unexpected failure): the
                # client is gone, so this line is for the operator only.
                logger.warning(
                    "[request %s] scan interrupted after step %d/%d", ctx.request_id, done, steps
                )

    # ------------------------------------------------------------------
    # Resources
    # ------------------------------------------------------------------

    @server.resource(
        "logs://app",
        name="app_log",
        title="Application log",
        mime_type="text/plain",
    )
    def app_log() -> str:
        """The full application log (app.log), verbatim.

        The function runs on ``resources/read`` only — never on
        ``resources/list`` (docs: servers/resources.md) — so listing stays
        cheap and the content is fresh on every read.

        Note: a *static* resource (no ``{placeholder}`` in the URI) cannot
        take a ``Context`` parameter — the SDK rejects the combination at
        import time. Templates, tools and prompts can. A static resource
        closes over what it needs instead.
        """
        return resolved.joinpath("app.log").read_text(encoding="utf-8")

    @server.resource(
        "services://registry",
        name="service_registry",
        title="Service registry",
        mime_type="application/json",
    )
    def service_registry() -> dict[str, Any]:
        """The service registry (services.json) as JSON.

        A ``dict`` return value is serialized to JSON text by the SDK; the
        ``mime_type`` above is how you label it, because the SDK never
        guesses from the value (docs: servers/resources.md, "What you
        return").
        """
        payload = json.loads(resolved.joinpath("services.json").read_text(encoding="utf-8"))
        return payload

    @server.resource(
        "logs://{service}",
        name="service_log",
        title="Log lines for one service",
        mime_type="text/plain",
    )
    def service_log(service: str, ctx: Context[OpsState]) -> str:
        """Every log line emitted by one service.

        A ``{placeholder}`` in the URI makes this a **template**: it is
        listed under ``resources/templates/list`` and one function serves
        every concrete URI (``logs://api-gateway``, ``logs://payment-service``).
        The template matches *any* single-segment service name — "the URI is
        well-formed" and "the service exists" are different questions, and
        only this function can answer the second
        (docs: servers/handling-errors.md, "A resource that doesn't exist").
        """
        logger.info("[request %s] read logs://%s", ctx.request_id, service)
        entries = load_log_entries(ctx.request_context.lifespan_context.log_path)
        lines = [f'{e.timestamp} {e.level} {e.service} "{e.message}"' for e in entries if e.service == service]
        if not lines:
            known = sorted({e.service for e in entries})
            raise ResourceNotFoundError(
                f"No log lines for service {service!r}. Services in the log: {', '.join(known)}."
            )
        return "\n".join(lines) + "\n"

    # ------------------------------------------------------------------
    # Prompts
    # ------------------------------------------------------------------

    @server.prompt(title="Incident report")
    async def incident_report(
        service: Annotated[
            str,
            Field(description="The service under investigation, e.g. 'payment-service'."),
        ],
        ctx: Context[OpsState],
        window_minutes: Annotated[
            int,
            Field(default=15, description="Look-back window in minutes for the investigation."),
        ] = 15,
    ) -> list[Message]:
        """Render an incident-report briefing for on-call.

        Season 02 bridge: this is your ``prompts/get`` renderer. The user
        (not the model) picks it from a menu and fills the arguments, which
        are a flat list of named strings — no JSON Schema here
        (docs: servers/prompts.md). Returning a list of ``UserMessage`` /
        ``AssistantMessage`` seeds a multi-turn conversation; the assistant
        turn steers the model's next reply without the user typing it.

        The briefing embeds live registry state read through the Context,
        so the rendered prompt always matches the data.
        """
        logger.info("[request %s] prompt incident_report service=%r", ctx.request_id, service)
        services = load_services(ctx.request_context.lifespan_context.services_path)
        match = next((s for s in services if s.name == service), None)
        state_line = (
            f"Registry state: {match.state} — {match.details}"
            if match is not None
            else "Registry state: not in the service registry (check the spelling with service_status)."
        )
        return [
            UserMessage(
                f"Investigate {service} over the last {window_minutes} minutes and produce an "
                f"incident report. {state_line}\n\n"
                "Suggested tools: parse_log_file (filter by ERROR), scan_log_for_errors (slow, "
                "reports progress), service_status, host_metrics for host-7."
            ),
            AssistantMessage(
                f"I'll correlate {service}'s log lines, its registry state, and host-7's "
                "metrics, then summarize impact and next steps."
            ),
        ]

    return server


def main(argv: list[str] | None = None) -> int:
    """Console-script entry point (``linux-ops-mcp`` / ``python -m linux_ops_mcp``).

    Transport options belong to ``run()``, never to the ``MCPServer``
    constructor (docs: run/index.md — "the constructor describes what your
    server *is*; ``run()`` describes how it is served").
    """
    parser = argparse.ArgumentParser(description="linux-ops-mcp server")
    parser.add_argument("--transport", choices=["stdio", "streamable-http"], default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8100)
    parser.add_argument("--data-dir", type=Path, default=None, help="Override the sample data directory.")
    parser.add_argument("--log-level", default="INFO", help="Root log level (SDK default: INFO).")
    args = parser.parse_args(argv)
    server = build_server(data_dir=args.data_dir, log_level=args.log_level)
    if args.transport == "stdio":
        server.run()
    else:
        server.run(transport="streamable-http", host=args.host, port=args.port)
    return 0


#: The module-level server object. ``mcp dev`` / ``mcp run`` import this
#: file and look for a module-level ``mcp``, ``server``, or ``app``
#: (docs: run/index.md, "The `mcp` command").
mcp = build_server()


if __name__ == "__main__":
    raise SystemExit(main())
