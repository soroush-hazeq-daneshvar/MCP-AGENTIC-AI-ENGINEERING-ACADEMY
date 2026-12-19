"""Command-line entry points for the Raw MCP server and client.

Two console scripts (see pyproject.toml)::

    raw-mcp-server --transport stdio|http [--host H] [--port P] [--data-dir DIR]
    raw-mcp-client --demo [--transport stdio|http] [--url URL]

and one module entry::

    python -m raw_mcp server --transport stdio
    python -m raw_mcp client --demo

The client demo runs a scripted end-to-end conversation against the server
and prints the transcript: discover → tools/list → three tool calls →
progress + cancellation → MRTR round trip → tasks polling → resources →
prompts. Everything runs offline over localhost or stdio.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from raw_mcp.client import RawMCPClient
from raw_mcp.protocol import LATEST_PROTOCOL_VERSION
from raw_mcp.transport import StdioServerTransport, StdioTransport

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "sample_data"


def _default_data_dir() -> Path:
    import os

    override = os.environ.get("RAW_MCP_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return DEFAULT_DATA_DIR


# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------


def build_server_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="raw-mcp-server", description="Raw MCP server (no SDKs)")
    parser.add_argument("--transport", choices=("stdio", "http"), default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--data-dir", type=Path, default=_default_data_dir())
    return parser


def server_main(argv: list[str] | None = None) -> int:
    args = build_server_parser().parse_args(argv)
    if args.transport == "stdio":
        asyncio.run(_serve_stdio(args.data_dir))
    else:
        from raw_mcp.http_transport import run_http_server

        asyncio.run(run_http_server(host=args.host, port=args.port, data_dir=args.data_dir))
    return 0


async def _serve_stdio(data_dir: Path) -> None:
    from raw_mcp.server import RawMCPServer

    server = RawMCPServer(data_dir=data_dir)
    transport = StdioServerTransport()
    print(f"[raw-mcp] stdio server ready (data: {data_dir})", file=sys.stderr)
    await server.serve(transport)


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------


def build_client_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="raw-mcp-client", description="Raw MCP client (no SDKs)")
    parser.add_argument("--demo", action="store_true", help="run the scripted end-to-end demo")
    parser.add_argument("--transport", choices=("stdio", "http"), default="stdio")
    parser.add_argument("--url", default="http://127.0.0.1:8000/mcp")
    parser.add_argument("--data-dir", type=Path, default=_default_data_dir())
    return parser


def client_main(argv: list[str] | None = None) -> int:
    args = build_client_parser().parse_args(argv)
    if not args.demo:
        print("nothing to do: pass --demo", file=sys.stderr)
        return 1
    asyncio.run(_run_demo(args))
    return 0


async def _run_demo(args: argparse.Namespace) -> None:
    if args.transport == "stdio":
        command = [
            sys.executable, "-m", "raw_mcp", "server",
            "--transport", "stdio", "--data-dir", str(args.data_dir),
        ]
        transport = StdioTransport(command=command)
        await transport.start()
    else:
        from raw_mcp.http_transport import StreamableHTTPClient

        http = StreamableHTTPClient(endpoint=args.url)
        await _demo_http(http)
        return

    client = RawMCPClient(transport)
    try:
        await _demo_conversation(client)
    finally:
        await client.close()


async def _demo_http(http: Any) -> None:
    """Scripted demo over Streamable HTTP."""
    print("=== Raw MCP demo (Streamable HTTP) ===")
    result = await http.request("server/discover")
    print("discover →", json.dumps(result.get("result", {}), indent=2)[:400])
    result = await http.request("tools/list")
    tools = result.get("result", {}).get("tools", [])
    print(f"tools/list → {[t['name'] for t in tools]}")
    result = await http.request(
        "tools/call",
        {"name": "service_status", "arguments": {}},
    )
    print("service_status →", json.dumps(result.get("result", {}).get("structuredContent", {}))[:300])
    print("=== demo complete ===")


async def _demo_conversation(client: RawMCPClient) -> None:
    """Scripted demo over a channel transport (stdio/in-memory)."""
    print("=== Raw MCP demo (stdio) ===")
    await client.connect()
    print(f"connected: era={client.era}, protocol={client.protocol_version}")

    # -- discover ---------------------------------------------------------
    response = await client.request("server/discover")
    result = response.get("result", {})
    print(f"discover → supportedVersions={result.get('supportedVersions')}")
    caps = result.get("capabilities", {})
    print(f"           capabilities: {sorted(caps.keys())}")

    # -- tools/list --------------------------------------------------------
    response = await client.request("tools/list")
    tools = response.get("result", {}).get("tools", [])
    print(f"tools/list → {[t['name'] for t in tools]}")

    # -- parse_log_file ----------------------------------------------------
    response = await client.request(
        "tools/call", {"name": "parse_log_file", "arguments": {"path": "app.log", "level": "ERROR", "tail": 3}}
    )
    result = response.get("result", {})
    sc = result.get("structuredContent", {})
    print(f"parse_log_file → {sc.get('count')} entries; last: {sc['entries'][-1]['message'] if sc.get('entries') else 'none'}")

    # -- service_status ------------------------------------------------------
    response = await client.request("tools/call", {"name": "service_status", "arguments": {}})
    sc = response.get("result", {}).get("structuredContent", {})
    failed = [s["name"] for s in sc.get("services", []) if s.get("state") == "failed"]
    print(f"service_status → {len(sc.get('services', []))} services; failed: {failed}")

    # -- host_metrics ---------------------------------------------------------
    response = await client.request("tools/call", {"name": "host_metrics", "arguments": {"host": "host-7"}})
    sc = response.get("result", {}).get("structuredContent", {})
    print(f"host_metrics(host-7) → {len(sc.get('metrics', []))} readings")

    # -- incident_scan with progress -------------------------------------------
    progress_seen: list[float] = []

    def on_progress(params: dict) -> None:
        progress_seen.append(params.get("progress", 0))

    response = await client.request(
        "tools/call",
        {"name": "incident_scan", "arguments": {"steps": 3}},
        on_progress=on_progress,
    )
    print(f"incident_scan → progress notifications: {progress_seen}")

    # -- confirm_incident (MRTR) ------------------------------------------------
    # The elicitation capability must be declared per-request in _meta
    # (MRTR server requirement: MUST NOT send inputRequests the client has
    # not declared support for). We set it on the client for this call.
    client.capabilities = {"elicitation": {}}

    def on_input(requests: dict) -> dict:
        print(f"  MRTR input requested: {list(requests.keys())}")
        return {"confirmation": {"action": "accept", "content": {"operator": "alice", "confirm": True}}}

    response = await client.call_tool(
        "confirm_incident", {"service": "payment-service"}, on_input=on_input,
    )
    sc = response.get("result", {}).get("structuredContent", {})
    print(f"confirm_incident → confirmed_by={sc.get('confirmed_by')}")
    client.capabilities = {}  # reset for subsequent calls

    # -- investigate (tasks) ------------------------------------------------
    response = await client.request(
        "tools/call", {"name": "investigate", "arguments": {"service": "payment-service"}}
    )
    sc = response.get("result", {}).get("structuredContent", {})
    task_id = sc.get("taskId")
    print(f"investigate → task {task_id} ({sc.get('status')})")
    for _ in range(6):
        response = await client.request("tasks/get", {"taskId": task_id})
        result = response.get("result", {})
        print(f"  tasks/get → status={result.get('status')} ({result.get('statusMessage')})")
        if result.get("status") == "input_required":
            response = await client.request(
                "tasks/update", {"taskId": task_id, "input": {"operator": "bob"}}
            )
            print(f"  tasks/update → {response.get('result', {}).get('status')}")
        if result.get("status") == "completed":
            print(f"  report → {json.dumps(result.get('result', {}))[:200]}")
            break

    # -- resources ----------------------------------------------------------
    response = await client.request("resources/list")
    resources = response.get("result", {}).get("resources", [])
    print(f"resources/list → {[r['uri'] for r in resources]}")
    response = await client.request("resources/read", {"uri": "ops://services/status"})
    contents = response.get("result", {}).get("contents", [])
    print(f"resources/read(ops://services/status) → {len(contents)} contents, {len(contents[0].get('text', ''))} chars")

    # -- prompts ---------------------------------------------------------------
    response = await client.request("prompts/get", {"name": "incident-report", "arguments": {"service": "payment-service"}})
    messages = response.get("result", {}).get("messages", [])
    print(f"prompts/get(incident-report) → {len(messages)} message(s), first 100 chars: {messages[0]['content']['text'][:100] if messages else 'none'}")

    print("=== demo complete ===")


def main(argv: list[str] | None = None) -> int:
    """python -m raw_mcp [server|client] ..."""
    parser = argparse.ArgumentParser(prog="raw-mcp", description="Raw MCP (no SDKs)")
    parser.add_argument("role", choices=("server", "client"))
    known, rest = parser.parse_known_args(argv)
    if known.role == "server":
        return server_main(rest)
    return client_main(rest)


if __name__ == "__main__":
    sys.exit(main())
