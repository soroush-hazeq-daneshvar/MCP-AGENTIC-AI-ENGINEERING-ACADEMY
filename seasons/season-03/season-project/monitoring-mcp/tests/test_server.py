"""In-process tests for the monitoring-mcp server.

Three groups the brief demands:

* **parameterized-query proof** — a SQL injection attempt is executed as a
  bound parameter and matches nothing; the executed SQL is echoed;
* **handle round-trip** — start_deep_scan → scan_status → scan_report →
  retired handle, plus every error branch (unknown, still-running);
* **progress observed / cancellation** — deep_scan streams ordered
  progress and its finally block logs when the client gives up.

Plus the SQL surface: top_hosts ordering, service_slo breach detection,
list_hosts shape.
"""

from __future__ import annotations

import asyncio
import logging

import pytest
from mcp import Client

from monitoring_mcp.schemas import MetricsQueryResult

# Deterministic expectations from monitoring_mcp.db (identical rows to the
# Season 01/02 generator): host-7 is the outlier.
HOSTS = tuple(f"host-{n}" for n in range(1, 9))
HOST7_DISK = 96.4
DISK_THRESHOLDS = {  # value = round(38.0 + 4.0 * (n % 3), 1) except host-7
    "host-1": 40.0,
    "host-2": 42.0,
    "host-3": 38.0,
    "host-4": 40.0,
    "host-5": 42.0,
    "host-6": 38.0,
    "host-8": 42.0,
}
PAYMENT_ERROR_RATE = 0.014
PAYMENT_TARGET = 0.005


# ---------------------------------------------------------------------------
# Parameterized SQL: the injection proof
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_query_metrics_round_trip_and_echoed_sql(client: Client) -> None:
    result = await client.call_tool("query_metrics", {"metric": "disk", "host": "host-7", "limit": 10})
    assert result.is_error is False
    parsed = MetricsQueryResult.model_validate(result.structured_content)
    assert parsed.row_count == 1
    assert parsed.rows[0].host == "host-7"
    assert parsed.rows[0].value == pytest.approx(HOST7_DISK)
    # The proof: every client-supplied value appears as a bound parameter.
    assert "host-7" in parsed.parameters
    assert "?" in parsed.sql
    assert "host-7" not in parsed.sql  # never interpolated into the statement


@pytest.mark.anyio
async def test_query_metrics_rejects_sql_injection_in_shape(client: Client) -> None:
    """The classic injection payload is data, not SQL.

    ``"host-1' OR '1'='1"`` is bound as a host-name parameter and matches
    exactly zero hosts. The row count proves the WHERE clause stayed a
    WHERE clause; the echoed SQL proves the payload never became SQL text.
    """
    payload = "host-1' OR '1'='1"
    result = await client.call_tool("query_metrics", {"host": payload, "limit": 100})
    assert result.is_error is False
    parsed = MetricsQueryResult.model_validate(result.structured_content)
    assert parsed.row_count == 0
    assert payload in parsed.parameters
    assert "OR" not in parsed.sql.replace("ORDER BY", "")
    assert "'" not in parsed.sql


@pytest.mark.anyio
async def test_query_metrics_limit_is_bound_not_interpolated(client: Client) -> None:
    result = await client.call_tool("query_metrics", {"limit": 3})
    parsed = MetricsQueryResult.model_validate(result.structured_content)
    assert parsed.row_count == 3
    assert parsed.sql.endswith("LIMIT ?")
    assert 3 in parsed.parameters


@pytest.mark.anyio
async def test_query_metrics_limit_is_schema_validated(client: Client) -> None:
    """le=500 is a schema constraint: 999 is rejected before the handler
    runs (docs: servers/tools.md — constraints are not decoration)."""
    result = await client.call_tool("query_metrics", {"limit": 999})
    assert result.is_error is True


# ---------------------------------------------------------------------------
# top_hosts / service_slo / list_hosts
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_top_hosts_highest_disk(client: Client) -> None:
    result = await client.call_tool("top_hosts", {"metric": "disk", "order": "highest", "limit": 3})
    parsed = MetricsQueryResult.model_validate(result.structured_content)
    # host-7 (96.4) first, then the 42.0 tier alphabetically:
    assert [r.host for r in parsed.rows] == ["host-7", "host-2", "host-5"]
    assert parsed.sql == (
        "SELECT host, metric, value, unit, recorded_at FROM metrics "
        "WHERE metric = ? ORDER BY value DESC, host LIMIT ?"
    )


@pytest.mark.anyio
async def test_top_hosts_lowest_cpu(client: Client) -> None:
    result = await client.call_tool("top_hosts", {"metric": "cpu", "order": "lowest", "limit": 2})
    parsed = MetricsQueryResult.model_validate(result.structured_content)
    # cpu = 18.0 + 5.0 * (n % 4): host-4 and host-8 tie at 18.0, the
    # lowest tier, ordered by host name.
    assert [r.host for r in parsed.rows] == ["host-4", "host-8"]
    assert "ASC" in parsed.sql  # direction came from the whitelist


@pytest.mark.anyio
async def test_service_slo_breach_for_payment(client: Client) -> None:
    result = await client.call_tool("service_slo", {"service": "payment-service"})
    data = result.structured_content
    assert data["hosts"] == ["host-7"]
    assert data["observed_error_rate"] == pytest.approx(PAYMENT_ERROR_RATE)
    assert data["target_error_rate"] == PAYMENT_TARGET
    assert data["breached"] is True
    assert data["headroom"] == pytest.approx(PAYMENT_TARGET - PAYMENT_ERROR_RATE)


@pytest.mark.anyio
async def test_service_slo_headroom_for_gateway(client: Client) -> None:
    result = await client.call_tool("service_slo", {"service": "api-gateway"})
    data = result.structured_content
    assert data["hosts"] == ["host-1", "host-5"]
    assert data["breached"] is False
    assert data["headroom"] > 0


@pytest.mark.anyio
async def test_service_slo_unknown_service_is_tool_error(client: Client) -> None:
    result = await client.call_tool("service_slo", {"service": "nope-service"})
    assert result.is_error is True
    assert "Known services" in result.content[0].text


@pytest.mark.anyio
async def test_list_hosts_monitoring_shape(client: Client) -> None:
    """The monitoring list_hosts carries latest_recorded_at — the shape the
    fleet-client's namespacing test distinguishes from linux-ops' tool."""
    result = await client.call_tool("list_hosts", {})
    hosts = result.structured_content["hosts"]
    assert [h["host"] for h in hosts] == list(HOSTS)
    assert all(h["metric_count"] == 4 for h in hosts)
    assert all(h["latest_recorded_at"] == "2026-12-19T11:00:00Z" for h in hosts)


# ---------------------------------------------------------------------------
# deep_scan: progress + cancellation
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_deep_scan_progress_and_result(client: Client) -> None:
    seen: list[tuple[float, float | None, str | None]] = []

    async def on_progress(progress: float, total: float | None, message: str | None) -> None:
        seen.append((progress, total, message))

    result = await client.call_tool(
        "deep_scan",
        {"metric": "disk", "threshold": 90.0, "steps": 3},
        progress_callback=on_progress,
    )
    assert result.is_error is False
    # Progress arrives in order, one report per step (docs:
    # handlers/progress.md — "the spec requires it to increase").
    assert [p for p, _, _ in seen] == [1, 2, 3]
    assert all(total == 3 for _, total, _ in seen)
    data = result.structured_content
    # Only host-7's disk (96.4) sits above 90:
    assert [(b["host"], b["value"]) for b in data["breaches"]] == [("host-7", HOST7_DISK)]
    assert data["hosts_scanned"] == 8
    assert data["steps_completed"] == 3


@pytest.mark.anyio
async def test_deep_scan_cancellation_runs_finally(client: Client, caplog) -> None:
    """Giving up cancels the handler; the finally block logs for the
    operator (docs: handlers/cancellation.md)."""
    with caplog.at_level(logging.WARNING, logger="monitoring_mcp.server"):
        with pytest.raises(asyncio.TimeoutError):
            await asyncio.wait_for(
                client.call_tool("deep_scan", {"steps": 20}),
                timeout=0.12,
            )
        await asyncio.sleep(0.05)
    assert any("deep_scan interrupted" in r.message for r in caplog.records)


@pytest.mark.anyio
async def test_deep_scan_progress_noop_without_callback(client: Client) -> None:
    """No progress_callback on the call → report_progress is a no-op and
    the call succeeds identically (docs: handlers/progress.md)."""
    result = await client.call_tool("deep_scan", {"steps": 2})
    assert result.is_error is False
    assert result.structured_content["steps_completed"] == 2


# ---------------------------------------------------------------------------
# The handle pattern: start → status → report → retired
# ---------------------------------------------------------------------------


async def _wait_for_completion(client: Client, handle: str, timeout: float = 5.0) -> None:
    """Poll scan_status until the scan completes (bounded, offline)."""
    deadline = asyncio.get_running_loop().time() + timeout
    while True:
        result = await client.call_tool("scan_status", {"handle": handle})
        if result.structured_content["status"] != "running":
            return
        if asyncio.get_running_loop().time() > deadline:
            raise AssertionError(f"scan {handle} did not complete in {timeout}s")
        await asyncio.sleep(0.01)


@pytest.mark.anyio
async def test_scan_handle_round_trip(client: Client) -> None:
    started = await client.call_tool(
        "start_deep_scan", {"metric": "disk", "threshold": 90.0, "steps": 3}
    )
    assert started.is_error is False
    handle = started.structured_content["handle"]
    assert handle.startswith("scan-")

    await _wait_for_completion(client, handle)

    status = await client.call_tool("scan_status", {"handle": handle})
    data = status.structured_content
    assert data["status"] == "complete"
    assert data["steps_done"] == 3
    assert data["breaches_found"] == 1

    report = await client.call_tool("scan_report", {"handle": handle})
    report_data = report.structured_content
    assert report_data["metric"] == "disk"
    assert [(b["host"], b["value"]) for b in report_data["breaches"]] == [("host-7", HOST7_DISK)]
    assert report_data["hosts_scanned"] == 8

    # Consume-once: the retired handle is an error the model can read.
    again = await client.call_tool("scan_report", {"handle": handle})
    assert again.is_error is True
    assert "already consumed" in again.content[0].text


@pytest.mark.anyio
async def test_scan_report_while_running_is_tool_error(client: Client) -> None:
    """Consuming a handle too early tells the caller to poll — the model
    can act on that, so it is a ToolError, not a protocol error."""
    started = await client.call_tool("start_deep_scan", {"metric": "cpu", "steps": 40})
    handle = started.structured_content["handle"]
    try:
        result = await client.call_tool("scan_report", {"handle": handle})
        assert result.is_error is True
        assert "still running" in result.content[0].text
    finally:
        # Let the client exit cleanly; the lifespan cancels the 40-step task.
        pass


@pytest.mark.anyio
async def test_scan_status_unknown_handle_is_tool_error(client: Client) -> None:
    result = await client.call_tool("scan_status", {"handle": "scan-does-not-exist"})
    assert result.is_error is True
    assert "Unknown scan handle" in result.content[0].text


@pytest.mark.anyio
async def test_scan_registry_is_per_connection_in_process(server, client: Client) -> None:
    """A transport fact worth knowing, asserted so it can't drift.

    Over HTTP the lifespan runs ONCE at startup and its state (including
    the scan registry) is shared by every connection for the life of the
    process (docs: whats-new.md, "The streamable HTTP lifespan runs once").
    In-process testing is different: each ``Client(server)`` connection
    enters and exits the server's lifespan, so each connection gets a
    FRESH registry. A handle minted on one in-process connection is
    therefore unknown on the next — the handle pattern's cross-connection
    story is an HTTP-mode property (see the project README).
    """
    started = await client.call_tool(
        "start_deep_scan", {"metric": "disk", "threshold": 90.0, "steps": 2}
    )
    handle = started.structured_content["handle"]

    async with Client(server, raise_exceptions=True) as client_b:
        status = await client_b.call_tool("scan_status", {"handle": handle})
        assert status.is_error is True
        assert "Unknown scan handle" in status.content[0].text
