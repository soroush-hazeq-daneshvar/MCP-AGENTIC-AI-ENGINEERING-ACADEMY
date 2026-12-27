"""The bridge: the raw-JSON-RPC protocol, verified against the fleet simulator."""
from __future__ import annotations

from infrastructure_agent.bridge import (FleetSimulator, InProcessChannel,
                                         McpBridge)

from .conftest import run


def make_bridge(fleet: FleetSimulator) -> McpBridge:
    return McpBridge(InProcessChannel(fleet), scopes=("fleet:read",))


def test_discover_returns_versions_and_capabilities(fleet):
    bridge = make_bridge(fleet)
    result = run(bridge.discover())
    assert "2026-07-28" in result.supported_versions
    assert result.capabilities.get("tools") is not None


def test_list_tools_returns_the_fleet_catalog(fleet):
    bridge = make_bridge(fleet)
    tools = run(bridge.list_tools())
    names = {t.name for t in tools}
    assert {"service_status", "host_metrics", "parse_log_file"} <= names


def test_call_tool_returns_structured_content(fleet):
    bridge = make_bridge(fleet)
    result = run(bridge.call_tool("host_metrics", {"host": "host-7"}))
    assert not result.is_error
    assert result.structured is not None
    assert result.structured.get("host") == "host-7"


def test_call_tool_error_is_a_result_not_a_protocol_error(fleet):
    """02-05's distinction, live: the tool error is isError, not a JSON-RPC error."""
    bridge = make_bridge(fleet)
    result = run(bridge.call_tool("host_metrics", {"host": "no-such-host"}))
    assert result.is_error, "the tool error must be in the result"


def test_every_request_carries_the_meta(fleet):
    """The 2026-07-28 model: per-request _meta on every message."""
    bridge = make_bridge(fleet)
    run(bridge.call_tool("service_status", {}))
    assert fleet.requests, "the simulator must have received requests"
    for request in fleet.requests:
        meta = request.get("params", {}).get("_meta", {})
        assert "io.modelcontextprotocol/protocolVersion" in meta
        assert "io.modelcontextprotocol/clientCapabilities" in meta


def test_the_fleet_records_what_executed(fleet):
    bridge = make_bridge(fleet)
    run(bridge.call_tool("host_metrics", {"host": "host-7"}))
    executed = [c for c in fleet.calls if c[0] == "host_metrics"]
    assert executed
    assert executed[0][1]["host"] == "host-7"
