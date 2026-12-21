"""Tests for the fleet client: routing, namespacing, timeouts, caching.

All against synthetic in-process servers (see conftest.py) — the same
offline pattern the SDK's own docs use (docs: get-started/testing.md).
"""

from __future__ import annotations

import pytest

from fleet_client.client import (
    AmbiguousToolError,
    FleetClient,
    RequestTimeoutError,
    RouteNotFoundError,
    ServerSpec,
    UnknownToolError,
    route_query,
)

from conftest import FakeClock, count_list_tools, make_monitoring_like, make_ops_like

# ---------------------------------------------------------------------------
# Specs and construction
# ---------------------------------------------------------------------------


def test_server_spec_requires_exactly_one_target() -> None:
    with pytest.raises(ValueError, match="exactly one"):
        ServerSpec("bad")
    with pytest.raises(ValueError, match="exactly one"):
        ServerSpec("bad", server=object(), url="http://x/mcp")  # type: ignore[arg-type]


def test_server_spec_rejects_bad_namespace_names() -> None:
    with pytest.raises(ValueError, match="lowercase"):
        ServerSpec("LinuxOps", url="http://x/mcp")


def test_duplicate_server_names_are_rejected() -> None:
    specs = [
        ServerSpec("linux-ops", server=make_ops_like()),
        ServerSpec("linux-ops", server=make_ops_like()),
    ]
    with pytest.raises(ValueError, match="Duplicate"):
        FleetClient(specs)


# ---------------------------------------------------------------------------
# Namespacing: the collision case is the point
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_registry_namespaces_both_servers(fleet: FleetClient) -> None:
    """Both synthetic servers expose list_hosts — the registry keeps both
    under server-prefixed keys instead of one clobbering the other."""
    registry = fleet.registry
    assert "linux-ops.list_hosts" in registry
    assert "monitoring.list_hosts" in registry
    assert fleet.collisions() == {"list_hosts": ["linux-ops", "monitoring"]}


@pytest.mark.anyio
async def test_bare_collision_is_rejected_with_candidates(fleet: FleetClient) -> None:
    """A bare name that exists on two servers must not be guessed."""
    with pytest.raises(AmbiguousToolError) as exc_info:
        fleet.resolve("list_hosts")
    assert "linux-ops" in str(exc_info.value)
    assert "monitoring" in str(exc_info.value)


@pytest.mark.anyio
async def test_namespaced_calls_reach_the_right_server(fleet: FleetClient) -> None:
    """The namespaced key is the proof of which server answered: the two
    synthetic list_hosts return different shapes."""
    ops_result = await fleet.call("linux-ops.list_hosts")
    mon_result = await fleet.call("monitoring.list_hosts")
    ops_row = ops_result.structured_content["result"][0]
    mon_row = mon_result.structured_content["result"][0]
    assert "latest_recorded_at" not in ops_row  # the ops shape
    assert mon_row["latest_recorded_at"] == "2026-12-19T11:00:00Z"  # the DB shape


@pytest.mark.anyio
async def test_unique_bare_name_resolves(fleet: FleetClient) -> None:
    result = await fleet.call("query_metrics", {"host": "host-2"})
    assert result.structured_content["result"][0]["host"] == "host-2"


@pytest.mark.anyio
async def test_unknown_tool_error_lists_registry(fleet: FleetClient) -> None:
    with pytest.raises(UnknownToolError, match="Registry"):
        fleet.resolve("nope")


# ---------------------------------------------------------------------------
# Era safety
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_connections_negotiate_protocol_versions(fleet: FleetClient) -> None:
    """Each per-server Client is era-neutral: it probes the server and
    negotiates. In-process SDK servers speak 2026-07-28 (docs:
    get-started/testing.md, "Era-neutral by default")."""
    versions = fleet.protocol_versions
    assert set(versions) == {"linux-ops", "monitoring"}
    assert all(v == "2026-07-28" for v in versions.values())


# ---------------------------------------------------------------------------
# Per-server timeout policy
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_timeout_policy_enforced_per_server(ops_like, monitoring_like) -> None:
    """A slow server with a tight ceiling times out; the other server is
    unaffected and the fleet stays usable (docs: client/index.md —
    "RequestTimeoutError ... The client is still usable")."""
    specs = [
        ServerSpec("slow-ops", server=ops_like, timeout_seconds=0.15),
        ServerSpec("fast-monitoring", server=monitoring_like, timeout_seconds=5.0),
    ]
    async with FleetClient(specs) as fleet:
        with pytest.raises(RequestTimeoutError):
            await fleet.call("slow-ops.slow_scan")
        # The fleet's other server still answers after the timeout:
        result = await fleet.call("fast-monitoring.query_metrics")
        assert result.is_error is False
        # And the timed-out server's client is still usable for fast tools:
        result = await fleet.call("slow-ops.list_hosts")
        assert result.is_error is False


@pytest.mark.anyio
async def test_per_call_timeout_overrides_policy(ops_like) -> None:
    """A per-call timeout beats the spec's policy — even when the policy
    is 'no limit' (the SDK default)."""
    specs = [ServerSpec("linux-ops", server=ops_like, timeout_seconds=None)]
    async with FleetClient(specs) as fleet:
        # The spec allows unlimited waiting; only the per-call ceiling
        # stops the slow tool:
        with pytest.raises(RequestTimeoutError):
            await fleet.call("linux-ops.slow_scan", {}, timeout_seconds=0.05)


@pytest.mark.anyio
async def test_fleet_route_validates_against_registry(fleet: FleetClient) -> None:
    """Routing is validated against the live registry: a query the router
    likes but the fleet cannot serve is an error naming the registry."""
    decision = fleet.route("Show the host inventory")
    assert decision.namespaced == "monitoring.list_hosts"
    with pytest.raises(UnknownToolError, match="not in the fleet"):
        fleet.route("Show me ERROR logs")  # synthetic fleet has no log tool


# ---------------------------------------------------------------------------
# Discovery caching
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_discovery_costs_one_list_tools_per_server(ops_like, monitoring_like) -> None:
    """Connecting runs exactly one tools/list per server; tool calls after
    that do not re-list. Counted on the server side, so the proof is
    empirical, not internal."""
    ops_calls = count_list_tools(ops_like)
    mon_calls = count_list_tools(monitoring_like)
    specs = [
        ServerSpec("linux-ops", server=ops_like),
        ServerSpec("monitoring", server=monitoring_like),
    ]
    async with FleetClient(specs) as fleet:
        assert ops_calls() == 1
        assert mon_calls() == 1
        for _ in range(3):
            await fleet.call("linux-ops.list_hosts")
            await fleet.call("monitoring.query_metrics")
        await fleet.call("monitoring.list_hosts")
        assert ops_calls() == 1  # still exactly one
        assert mon_calls() == 1


@pytest.mark.anyio
async def test_registry_is_stable_between_calls(fleet: FleetClient) -> None:
    before = fleet.registry
    for _ in range(2):
        await fleet.call("linux-ops.list_hosts")
    assert fleet.registry == before


@pytest.mark.anyio
async def test_sdk_response_cache_honors_ttl_with_injected_clock() -> None:
    """The SDK's built-in response cache under the fleet: a server that
    hints tools/list TTL=60s has its listing served from the client cache
    (no server-side round trip) until the (fake) clock moves past the TTL
    (docs: client/caching.md — CacheConfig.clock: "Inject one ... and
    expiry tests need no sleeping")."""
    ops_server = make_ops_like("ops-like", cache_hint_ms=60_000)
    mon_server = make_monitoring_like("monitoring-like", cache_hint_ms=60_000)
    ops_calls = count_list_tools(ops_server)
    clock = FakeClock(now=1000.0)

    specs = [
        ServerSpec("linux-ops", server=ops_server),
        ServerSpec("monitoring", server=mon_server),
    ]
    async with FleetClient(specs, cache_clock=clock) as fleet:
        assert ops_calls() == 1  # the connect-time list (cache_mode="use" stores it)

        # An ordinary re-list inside the TTL is served from the client's
        # cache — no server-side tools/list:
        await fleet.list_tools("linux-ops")
        assert ops_calls() == 1

        # Advance the fake clock past the 60s TTL: the next ordinary list
        # is a real round trip (and is re-stored).
        clock.now += 61.0
        await fleet.list_tools("linux-ops")
        assert ops_calls() == 2
        # Fresh again: the re-stored entry serves until the next expiry.
        await fleet.list_tools("linux-ops")
        assert ops_calls() == 2


# ---------------------------------------------------------------------------
# The rule-based router
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "server", "tool"),
    [
        ("What is the state of the platform's services?", "linux-ops", "service_status"),
        ("Show me ERROR logs from the application log", "linux-ops", "parse_log_file"),
        ("What are host-7's disk metrics?", "linux-ops", "host_metrics"),
        ("Is payment-service within its error budget?", "monitoring", "service_slo"),
        ("Which hosts breach a disk threshold of 90?", "monitoring", "deep_scan"),
        ("Rank hosts by disk usage", "monitoring", "top_hosts"),
        ("Query the metrics table for host-7 disk", "monitoring", "query_metrics"),
        ("Show the host inventory", "monitoring", "list_hosts"),
        ("Please scan the log for errors", "linux-ops", "scan_log_for_errors"),
        ("Start a background disk scan with threshold 85", "monitoring", "start_deep_scan"),
    ],
)
def test_route_query_decisions(query: str, server: str, tool: str) -> None:
    decision = route_query(query)
    assert (decision.server, decision.tool) == (server, tool)
    assert decision.matched  # the transcript can always explain itself


def test_route_query_extracts_arguments() -> None:
    decision = route_query("Which hosts breach a disk threshold of 90?")
    assert decision.arguments == {"threshold": 90.0, "metric": "disk"}
    decision = route_query("What are host-7's disk metrics?")
    assert decision.arguments == {"host": "host-7", "metric": "disk"}
    decision = route_query("Is payment-service within its error budget?")
    assert decision.arguments == {"service": "payment-service"}
    decision = route_query("Show me ERROR logs")
    assert decision.arguments == {"path": "app.log", "level": "ERROR"}


def test_route_query_no_match_raises() -> None:
    with pytest.raises(RouteNotFoundError):
        route_query("tell me a joke")


@pytest.mark.anyio
async def test_ask_routes_and_calls(fleet: FleetClient) -> None:
    result = await fleet.ask("Query the metrics for host-2")
    assert result.is_error is False
    assert result.structured_content["result"][0]["host"] == "host-2"
