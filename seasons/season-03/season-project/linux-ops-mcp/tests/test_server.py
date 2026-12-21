"""In-process tests for the linux-ops-mcp server.

Every test connects with ``Client(server)`` — the SDK's in-memory test
transport (docs: get-started/testing.md) — so the suite runs offline and
deterministically. Tool errors are asserted as results (``is_error=True``),
never exceptions; protocol errors (unknown resource, missing prompt
argument) are asserted as raised ``MCPError`` (docs:
servers/handling-errors.md).
"""

from __future__ import annotations

import asyncio
import json
import logging

import pytest
from mcp import Client, MCPError
from mcp.types import TextContent

from linux_ops_mcp.schemas import HostListResult, LogParseResult, ServiceStatusResult

# Deterministic expectations for the generated sample data (see
# linux_ops_mcp/sample_data.py): 60 lines, a 10-line pattern repeated 6x
# with 4 ERROR + 2 WARN + 4 INFO lines per repetition.
TOTAL_LINES = 60
ERROR_LINES = 24
WARN_LINES = 12
SERVICES = ("api-gateway", "payment-service", "order-service", "auth-service", "notification-service")
HOSTS = tuple(f"host-{n}" for n in range(1, 9))


# ---------------------------------------------------------------------------
# Tool round-trips
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_parse_log_file_round_trip(client: Client) -> None:
    """Full round trip: call, content text, structuredContent, validation."""
    result = await client.call_tool("parse_log_file", {"path": "app.log", "level": "ERROR"})
    assert result.is_error is False
    # content is for the model: text blocks the SDK serialized from the model.
    assert all(isinstance(block, TextContent) for block in result.content)
    # structuredContent is for the application: it matches the tool's
    # published output_schema, so we can validate it against the very model
    # the server used as its return annotation.
    parsed = LogParseResult.model_validate(result.structured_content)
    assert parsed.count == ERROR_LINES == len(parsed.entries)
    assert all(entry.level == "ERROR" for entry in parsed.entries)


@pytest.mark.anyio
async def test_parse_log_file_tail_keeps_last_entries(client: Client) -> None:
    result = await client.call_tool("parse_log_file", {"path": "app.log", "tail": 3})
    parsed = LogParseResult.model_validate(result.structured_content)
    assert parsed.count == 3
    # tail keeps the LAST entries: timestamps are ascending, so the final
    # entry is the last line of the file (10:59Z).
    assert parsed.entries[-1].timestamp == "2026-12-19T10:59:00Z"


@pytest.mark.anyio
async def test_parse_log_file_level_is_schema_validated(client: Client) -> None:
    """A lowercase level is rejected by the input schema BEFORE the handler.

    The SDK turns the ``Literal["INFO", "WARN", "ERROR"]`` hint into an
    enum in the tool's inputSchema and refuses anything else with a tool
    error the model can read and retry (docs: servers/tools.md, "Richer
    schemas with Field"). We never wrote a validator for this.
    """
    result = await client.call_tool("parse_log_file", {"path": "app.log", "level": "error"})
    assert result.is_error is True
    assert result.structured_content is None
    assert "error" in result.content[0].text.lower()


@pytest.mark.anyio
async def test_parse_log_file_unknown_file_is_tool_error(client: Client) -> None:
    result = await client.call_tool("parse_log_file", {"path": "missing.log"})
    assert result.is_error is True
    assert "missing.log" in result.content[0].text
    assert "app.log" in result.content[0].text  # the message suggests a fix


@pytest.mark.anyio
async def test_parse_log_file_traversal_is_tool_error(client: Client) -> None:
    """A traversal attempt in a tool argument is our check to make.

    The SDK's path-safety layer guards resource *URI template* parameters
    (docs: servers/uri-templates.md) — tool arguments are not URIs, so the
    server validates the name itself (see data.data_file).
    """
    result = await client.call_tool("parse_log_file", {"path": "../app.log"})
    assert result.is_error is True
    assert "not a plain file name" in result.content[0].text


@pytest.mark.anyio
async def test_service_status_all(client: Client) -> None:
    result = await client.call_tool("service_status", {})
    parsed = ServiceStatusResult.model_validate(result.structured_content)
    assert [s.name for s in parsed.services] == list(SERVICES)
    assert next(s for s in parsed.services if s.name == "payment-service").state == "failed"


@pytest.mark.anyio
async def test_service_status_filter_and_unknown(client: Client) -> None:
    ok = await client.call_tool("service_status", {"service": "payment-service"})
    parsed = ServiceStatusResult.model_validate(ok.structured_content)
    assert len(parsed.services) == 1 and parsed.services[0].state == "failed"

    missing = await client.call_tool("service_status", {"service": "nope-service"})
    assert missing.is_error is True
    assert "Known services" in missing.content[0].text


@pytest.mark.anyio
async def test_host_metrics_host7_disk(client: Client) -> None:
    result = await client.call_tool("host_metrics", {"host": "host-7", "metric": "disk"})
    data = result.structured_content
    assert data["metrics"][0]["value"] == pytest.approx(96.4)


@pytest.mark.anyio
async def test_host_metrics_unknown_host_is_tool_error(client: Client) -> None:
    result = await client.call_tool("host_metrics", {"host": "host-99"})
    assert result.is_error is True
    assert "list_hosts" in result.content[0].text  # self-correcting hint


@pytest.mark.anyio
async def test_list_hosts(client: Client) -> None:
    result = await client.call_tool("list_hosts", {})
    parsed = HostListResult.model_validate(result.structured_content)
    assert [h.host for h in parsed.hosts] == list(HOSTS)
    assert all(h.metric_count == 4 for h in parsed.hosts)


@pytest.mark.anyio
async def test_unknown_tool_is_error_result(client: Client) -> None:
    """An unknown tool name is a result, not an exception (docs:
    client/index.md, "is_error covers more than your own raise")."""
    result = await client.call_tool("does_not_exist", {})
    assert result.is_error is True
    assert "Unknown tool" in result.content[0].text


# ---------------------------------------------------------------------------
# Schema shape (tools/list)
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_tools_list_schema_shape(client: Client) -> None:
    """The SDK published what the type hints promised — verify from outside."""
    tools = {t.name: t for t in (await client.list_tools()).tools}
    assert set(tools) >= {
        "parse_log_file",
        "service_status",
        "host_metrics",
        "list_hosts",
        "scan_log_for_errors",
    }

    parse = tools["parse_log_file"]
    assert parse.input_schema["type"] == "object"
    assert set(parse.input_schema["properties"]) == {"path", "level", "tail"}
    assert parse.input_schema["required"] == ["path"]
    # Defaults make arguments optional (docs: servers/tools.md).
    assert parse.input_schema["properties"]["tail"]["default"] == 50
    # The Literal became an enum:
    assert "enum" in parse.input_schema["properties"]["level"]["anyOf"][0]
    # The return annotation became an output_schema:
    assert parse.output_schema is not None
    assert "entries" in parse.output_schema["properties"]
    # Annotations are behavioural hints for clients, not security:
    assert parse.annotations is not None and parse.annotations.read_only_hint is True


# ---------------------------------------------------------------------------
# Progress + cancellation on the slow scan tool
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_scan_reports_progress_in_order(client: Client) -> None:
    """Every ctx.report_progress becomes one progress_callback call, in
    order (docs: handlers/progress.md). The in-process test connection runs
    the callback inline, so ordering is guaranteed."""
    seen: list[tuple[float, float | None, str | None]] = []

    async def on_progress(progress: float, total: float | None, message: str | None) -> None:
        seen.append((progress, total, message))

    result = await client.call_tool(
        "scan_log_for_errors",
        {"level": "ALL", "steps": 4},
        progress_callback=on_progress,
    )
    assert result.is_error is False
    assert [p for p, _, _ in seen] == [1, 2, 3, 4]
    assert all(total == 4 for _, total, _ in seen)
    data = result.structured_content
    assert data["error_lines"] == ERROR_LINES
    assert data["warn_lines"] == WARN_LINES
    assert data["scanned_lines"] == TOTAL_LINES


@pytest.mark.anyio
async def test_scan_cancellation_runs_finally(client: Client, caplog) -> None:
    """A client that gives up cancels the server-side handler: the awaited
    sleep raises, the finally block runs, nothing is returned
    (docs: handlers/cancellation.md). caplog is how the test sees the
    server's own log line (docs: servers/handling-errors.md — "the traceback
    of a crash is in the server's log, and pytest's caplog captures it")."""
    with caplog.at_level(logging.WARNING, logger="linux_ops_mcp.server"):
        with pytest.raises(asyncio.TimeoutError):
            await asyncio.wait_for(
                client.call_tool("scan_log_for_errors", {"steps": 20}),
                timeout=0.12,
            )
        # Give the cancelled handler's finally block a tick to log.
        await asyncio.sleep(0.05)
    assert any("scan interrupted" in r.message for r in caplog.records)


# ---------------------------------------------------------------------------
# Resources: fixed, template, path safety
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_read_fixed_resources(client: Client, data_dir) -> None:
    listing = await client.list_resources()
    by_uri = {str(r.uri): r for r in listing.resources}
    assert "logs://app" in by_uri
    assert "services://registry" in by_uri
    assert by_uri["services://registry"].mime_type == "application/json"

    log_read = await client.read_resource("logs://app")
    assert log_read.contents[0].text == (data_dir / "app.log").read_text(encoding="utf-8")

    registry_read = await client.read_resource("services://registry")
    payload = json.loads(registry_read.contents[0].text)
    assert [s["name"] for s in payload["services"]] == list(SERVICES)


@pytest.mark.anyio
async def test_resource_template_read(client: Client) -> None:
    """A template is listed separately and serves every concrete URI."""
    templates = (await client.list_resource_templates()).resource_templates
    assert any(t.uri_template == "logs://{service}" for t in templates)

    read = await client.read_resource("logs://payment-service")
    lines = read.contents[0].text.splitlines()
    assert lines and all("payment-service" in line for line in lines)


@pytest.mark.anyio
async def test_resource_template_unknown_service(client: Client) -> None:
    """The template matches any name; only the handler knows what exists.
    ResourceNotFoundError becomes -32602 with the URI in data (docs:
    servers/handling-errors.md)."""
    with pytest.raises(MCPError) as exc_info:
        await client.read_resource("logs://nope-service")
    assert exc_info.value.code == -32602
    assert exc_info.value.data == {"uri": "logs://nope-service"}


@pytest.mark.anyio
async def test_resource_template_path_traversal_blocked(client: Client) -> None:
    """The SDK's URI-template security layer rejects traversal before the
    handler ever runs (docs: servers/uri-templates.md, "What the SDK checks
    by default"). The client sees the same -32602 as for an unknown URI."""
    with pytest.raises(MCPError) as exc_info:
        await client.read_resource("logs://../etc/passwd")
    assert exc_info.value.code == -32602


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_prompt_listing_and_get(client: Client) -> None:
    prompts = {p.name: p for p in (await client.list_prompts()).prompts}
    assert "incident_report" in prompts
    args = {a.name: a.required for a in (prompts["incident_report"].arguments or [])}
    assert args == {"service": True, "window_minutes": False}

    rendered = await client.get_prompt(
        "incident_report", {"service": "payment-service", "window_minutes": "20"}
    )
    # A list[Message] return seeds a multi-turn conversation:
    assert [m.role for m in rendered.messages] == ["user", "assistant"]
    user_text = rendered.messages[0].content.text
    assert "payment-service" in user_text
    assert "20 minutes" in user_text
    assert "failed" in user_text  # live registry state, read through the Context
    assert rendered.messages[1].content.text.startswith("I'll correlate")


@pytest.mark.anyio
async def test_prompt_missing_required_argument_fails_request(client: Client) -> None:
    """Prompts have no tool-style error result: a missing required argument
    fails the whole request with -32602 (docs: servers/prompts.md)."""
    with pytest.raises(MCPError) as exc_info:
        await client.get_prompt("incident_report", {})
    assert exc_info.value.code == -32602


# ---------------------------------------------------------------------------
# Server identity + lifespan
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_server_identity_and_instructions(client: Client) -> None:
    assert client.server_info is not None and client.server_info.name == "linux-ops-mcp"
    assert client.protocol_version == "2026-07-28"
    assert client.instructions is not None and "scan_log_for_errors" in client.instructions


@pytest.mark.anyio
async def test_lifespan_fails_fast_on_missing_data(tmp_path) -> None:
    """No sample data -> the lifespan raises at startup with a fix-it hint,
    not on the first tools/call (docs: handlers/lifespan.md — startup runs
    before the first request)."""
    from linux_ops_mcp.server import build_server

    server = build_server(data_dir=tmp_path, log_level=None)
    with pytest.raises(RuntimeError, match="make data"):
        async with Client(server, raise_exceptions=True):
            pass
