"""Shared fixtures for the fleet-client test suite.

The fleet is exercised against **synthetic in-process servers** (not the
real linux-ops/monitoring pair): small ``MCPServer`` objects whose shapes
mirror the real ones. That keeps these tests about the *client*: routing,
namespacing, timeouts, caching. The end-to-end behavior against the real
servers is covered by each server's own suite plus ``fleet-client demo``.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import pytest
from mcp.server import CacheHint, MCPServer
from mcp.types import ToolAnnotations

from fleet_client.client import FleetClient, ServerSpec

#: How long the synthetic slow tool sleeps (seconds) — comfortably longer
#: than any timeout a test sets, comfortably shorter than pytest's patience.
SLOW_SECONDS = 2.0


def make_ops_like(name: str = "ops-like", *, cache_hint_ms: int | None = None) -> MCPServer:
    """A server shaped like linux-ops-mcp (tools: list_hosts, slow_scan)."""
    hints = {"tools/list": CacheHint(ttl_ms=cache_hint_ms)} if cache_hint_ms else None
    server: MCPServer = MCPServer(name, cache_hints=hints)

    @server.tool(annotations=ToolAnnotations(read_only_hint=True))
    def list_hosts() -> list[dict[str, Any]]:
        """List hosts (ops shape — no latest_recorded_at)."""
        return [{"host": "host-1", "metric_count": 4}]

    @server.tool(annotations=ToolAnnotations(read_only_hint=True))
    async def slow_scan(seconds: float = SLOW_SECONDS) -> str:
        """Sleep, then return (a timeout target)."""
        import anyio

        await anyio.sleep(seconds)
        return "scan done"

    return server


def make_monitoring_like(name: str = "monitoring-like", *, cache_hint_ms: int | None = None) -> MCPServer:
    """A server shaped like monitoring-mcp (tools: list_hosts, query_metrics)."""
    hints = {"tools/list": CacheHint(ttl_ms=cache_hint_ms)} if cache_hint_ms else None
    server: MCPServer = MCPServer(name, cache_hints=hints)

    @server.tool(annotations=ToolAnnotations(read_only_hint=True))
    def list_hosts() -> list[dict[str, Any]]:
        """List hosts (monitoring shape — with latest_recorded_at)."""
        return [{"host": "host-1", "metric_count": 4, "latest_recorded_at": "2026-12-19T11:00:00Z"}]

    @server.tool(annotations=ToolAnnotations(read_only_hint=True))
    def query_metrics(host: str | None = None, limit: int = 10) -> list[dict[str, Any]]:
        """Query metrics."""
        return [{"host": host or "host-1", "metric": "disk", "value": 96.4}]

    return server


def count_list_tools(server: MCPServer) -> Callable[[], int]:
    """Wrap an MCPServer's list_tools so tests can count server-side
    ``tools/list`` handling. The in-process dispatcher calls
    ``await self.list_tools()`` through the instance, so the wrapper sees
    every list request the SDK sends."""
    original = server.list_tools
    calls = {"n": 0}

    async def counting() -> Any:
        calls["n"] += 1
        return await original()

    server.list_tools = counting  # type: ignore[method-assign]
    return lambda: calls["n"]


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def ops_like() -> MCPServer:
    return make_ops_like("ops-like")


@pytest.fixture
def monitoring_like() -> MCPServer:
    return make_monitoring_like("monitoring-like")


FleetFactory = Callable[..., Awaitable[FleetClient]]


@pytest.fixture
def make_fleet(ops_like: MCPServer, monitoring_like: MCPServer) -> FleetFactory:
    """Build a two-server fleet (with default specs) as an async context.

    Accepts the same kwargs as FleetClient so individual tests can inject
    the fake cache clock.
    """

    async def factory(**kwargs: Any) -> FleetClient:
        specs = [
            ServerSpec("linux-ops", server=ops_like, timeout_seconds=1.0),
            ServerSpec("monitoring", server=monitoring_like, timeout_seconds=1.0),
        ]
        return await FleetClient(specs, **kwargs).__aenter__()

    return factory


@pytest.fixture
async def fleet(make_fleet: FleetFactory) -> AsyncIterator[FleetClient]:
    """A connected two-server fleet."""
    client = await make_fleet()
    yield client
    await client.close()


class FakeClock:
    """A controllable wall clock for the SDK's response cache (docs:
    client/caching.md — CacheConfig.clock, "Inject one ... and expiry
    tests need no sleeping")."""

    def __init__(self, now: float = 1000.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now
