"""``fleet-client`` — the fleet's command line.

Two modes:

* ``fleet-client demo`` (default) — a scripted multi-server transcript,
  run **in-process**: both Python servers are constructed as objects in
  this process and connected via ``Client(server)`` (docs:
  client/transports.md, "In memory"). No network, no ports, deterministic
  output — the same mode the test suite uses.
* ``fleet-client demo --http linux-ops=http://127.0.0.1:8100/mcp
  monitoring=http://127.0.0.1:8200/mcp`` — the same transcript against
  real servers over streamable HTTP. Start them first::

      cd ../linux-ops-mcp  && make run-http   # 127.0.0.1:8100/mcp
      cd ../monitoring-mcp && make run-http   # 127.0.0.1:8200/mcp
"""

from __future__ import annotations

import argparse
import asyncio
import tempfile
from collections.abc import Callable
from pathlib import Path

from mcp.types import CallToolResult, TextContent

from fleet_client.client import FleetClient, RouteDecision, ServerSpec


def _format_result(result: CallToolResult, limit: int = 480) -> str:
    """Render a tool result compactly for the transcript.

    ``content`` is what a *model* would read (text blocks);
    ``structured_content`` is what an *application* reads (typed data).
    The transcript shows the structured half when there is one — the
    client side of the two-channel contract (docs:
    servers/structured-output.md).
    """
    if result.is_error:
        first = result.content[0] if result.content else None
        text = first.text if isinstance(first, TextContent) else "unknown error"
        return f"TOOL ERROR: {text}"
    if result.structured_content is not None:
        rendered = repr(result.structured_content)
        return rendered if len(rendered) <= limit else rendered[: limit - 3] + "..."
    first = result.content[0] if result.content else None
    text = first.text if isinstance(first, TextContent) else ""
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _demo_specs_in_process(data_dir: Path) -> list[ServerSpec]:
    """Build both Python servers in this process, bound to fresh sample data."""
    import io
    from contextlib import redirect_stdout

    from linux_ops_mcp.sample_data import write_all as write_ops_data
    from linux_ops_mcp.server import build_server as build_ops_server
    from monitoring_mcp.db import init_db
    from monitoring_mcp.server import build_server as build_monitoring_server

    ops_dir = data_dir / "linux-ops"
    with redirect_stdout(io.StringIO()):  # keep the transcript clean
        write_ops_data(ops_dir)
    mon_db = data_dir / "monitoring" / "metrics.db"
    mon_db.parent.mkdir(parents=True, exist_ok=True)
    init_db(mon_db)

    return [
        ServerSpec("linux-ops", server=build_ops_server(ops_dir, log_level=None), timeout_seconds=10.0),
        ServerSpec("monitoring", server=build_monitoring_server(mon_db, log_level=None), timeout_seconds=15.0),
    ]


async def _run_demo(specs: list[ServerSpec]) -> int:
    """The scripted transcript: connect, route, call, print."""
    step: int = 0

    def banner(text: str) -> None:
        nonlocal step
        step += 1
        print(f"\n=== [{step}] {text} " + "=" * max(0, 62 - len(text)))

    async with FleetClient(specs) as fleet:
        banner("Connected — the fleet")
        print(f"servers: {', '.join(fleet.server_names)}")
        print(f"protocol versions (era-safe, negotiated per connection): {fleet.protocol_versions}")
        for key in sorted(fleet.registry):
            print(f"  {key}")

        async def ask(query: str, *, progress_callback: Callable | None = None) -> CallToolResult:
            """Route, call, and print one transcript turn."""
            decision: RouteDecision = fleet.route(query)
            print(f"\nQ: {query}")
            print(f"  -> {decision.namespaced}  [{decision.reason}; matched {', '.join(decision.matched)}]")
            print(f"  -> arguments {decision.arguments}")
            result = await fleet.ask(query, progress_callback=progress_callback)
            print(f"  <- {_format_result(result)}")
            return result

        banner("Namespaced call, no ambiguity")
        # Both servers expose list_hosts; the fleet registry namespaces them.
        print(f"collisions (bare names needing a namespace): {fleet.collisions()}")
        ops_hosts = await fleet.call("linux-ops.list_hosts")
        mon_hosts = await fleet.call("monitoring.list_hosts")
        print(f"  linux-ops.list_hosts  <- {_format_result(ops_hosts, 200)}")
        print(f"  monitoring.list_hosts <- {_format_result(mon_hosts, 200)}")

        banner("Routing a service-state question (linux-ops)")
        await ask("What is the state of the platform's services?")

        banner("Routing a log read (linux-ops)")
        await ask("Show me ERROR logs from the application log")

        banner("Routing one host's readings (linux-ops)")
        await ask("What are host-7's disk metrics?")

        banner("Routing an error-budget question (monitoring)")
        await ask("Is payment-service within its error budget?")

        banner("Routing a breach sweep — with live progress (monitoring)")
        progress_lines: list[str] = []

        async def on_progress(progress: float, total: float | None, message: str | None) -> None:
            progress_lines.append(f"      progress {progress}/{total} — {message}")

        await ask("Which hosts breach a disk threshold of 90?", progress_callback=on_progress)
        print("\n".join(progress_lines))

        banner("Routing a ranking (monitoring)")
        await ask("Rank hosts by disk usage")

        banner("The handle pattern: start, poll, consume (monitoring)")
        started = await ask("Launch a background scan of disk with threshold 90")
        handle = started.structured_content["handle"] if started.structured_content else "?"
        for _ in range(50):
            status = await fleet.call("monitoring.scan_status", {"handle": handle})
            if status.structured_content and status.structured_content["status"] != "running":
                break
            await asyncio.sleep(0.05)
        print(f"  scan_status <- {_format_result(status, 200)}")
        await ask(f"Give me the scan report for {handle}")

        banner("Done")
        print("Every call above went through one FleetClient over per-server Clients.")
    return 0


async def _run_registry(specs: list[ServerSpec]) -> int:
    async with FleetClient(specs) as fleet:
        print(f"servers: {', '.join(fleet.server_names)}")
        print(f"protocol versions: {fleet.protocol_versions}")
        for key, info in sorted(fleet.registry.items()):
            description = (info.description or "").splitlines()[0] if info.description else ""
            print(f"{key:<40} {description}")
        if fleet.collisions():
            print(f"\nnames that need a namespace: {fleet.collisions()}")
    return 0


def _parse_http_specs(pairs: list[str]) -> list[ServerSpec]:
    specs: list[ServerSpec] = []
    for pair in pairs:
        name, sep, url = pair.partition("=")
        if not sep or not name or not url:
            raise SystemExit(f"--http expects name=url pairs, got {pair!r}")
        specs.append(ServerSpec(name, url=url, timeout_seconds=15.0))
    return specs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="fleet-client: one client, a fleet of MCP servers.")
    parser.add_argument(
        "command",
        nargs="?",
        default="demo",
        choices=["demo", "registry"],
        help="demo: the scripted multi-server transcript (default). registry: print the namespaced tool registry.",
    )
    parser.add_argument(
        "--http",
        action="append",
        default=[],
        metavar="NAME=URL",
        help="Run against real servers over streamable HTTP (repeatable). "
        "Example: --http linux-ops=http://127.0.0.1:8100/mcp. "
        "Default (omitted): in-process mode, fully offline.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Where demo sample data lives (in-process mode only). Default: a fresh temp dir.",
    )
    parser.add_argument(
        "--log-level",
        default="WARNING",
        choices=["WARNING", "INFO", "DEBUG"],
        help="Demo log verbosity (in-process mode). INFO shows the servers' per-request log lines on stderr.",
    )
    args = parser.parse_args(argv)

    async def runner() -> int:
        try:
            if args.http:
                specs = _parse_http_specs(args.http)
            else:
                # Importing either server module constructs its module-level
                # `mcp = build_server()`, which runs `logging.basicConfig()` at
                # INFO (docs: run/index.md — "MCPServer(...) already did"). For
                # a clean transcript the demo lifts the root level to WARNING
                # afterwards; pass --log-level INFO to keep the server chatter.
                import logging as _logging

                data_dir = (
                    args.data_dir.expanduser().resolve()
                    if args.data_dir is not None
                    else Path(tempfile.mkdtemp(prefix="fleet-demo-"))
                )
                specs = _demo_specs_in_process(data_dir)
                if args.log_level.upper() not in {"INFO", "DEBUG"}:
                    _logging.getLogger().setLevel(_logging.WARNING)
            if args.command == "registry":
                return await _run_registry(specs)
            return await _run_demo(specs)
        except* Exception as group:  # noqa: E722 — flatten for a readable message
            # Over streamable HTTP a dropped/refused connection surfaces as
            # an ExceptionGroup around the transport's own error (docs:
            # client/index.md, "Network errors").
            messages = "; ".join(
                f"{type(exc).__name__}: {exc}" for exc in group.exceptions if isinstance(exc, Exception)
            )
            raise SystemExit(
                f"fleet-client: could not run against the fleet ({messages}). "
                "For HTTP mode, start the servers first: cd ../linux-ops-mcp && make run-http, "
                "cd ../monitoring-mcp && make run-http."
            )

    return asyncio.run(runner())


if __name__ == "__main__":
    raise SystemExit(main())
