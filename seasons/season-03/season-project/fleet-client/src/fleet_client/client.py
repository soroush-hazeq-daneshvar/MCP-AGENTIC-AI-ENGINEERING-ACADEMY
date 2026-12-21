"""The fleet client: one ``Client`` per server, a namespaced registry, a router.

What this module is, in Season 02 terms
=======================================
The raw client in ``seasons/season-02/season-project/raw-mcp/`` taught you
what a client *is*: a pending-request table, ``_meta`` injection, era
detection, a dispatch loop. The SDK's ``Client`` (docs: client/index.md)
is all of that, compiled — ``async with`` connects and negotiates the
protocol version, ``call_tool`` correlates responses, and the connection
is era-neutral by default: it probes ``server/discover`` and falls back to
the legacy ``initialize`` handshake, so one client talks to any era of
server (docs: get-started/testing.md, "Era-neutral by default").

What the SDK gives you and what the fleet adds
==============================================
The SDK gives you one server per ``Client``. A fleet needs:

* **a namespaced tool registry** — every server's ``tools/list`` merged
  under ``"<server>.<tool>"`` so two servers can expose the same tool
  name (both of ours expose ``list_hosts``) without colliding;
* **a router** — pick the right server for a natural-language-ish query
  with deterministic keyword rules (no LLM, no network);
* **per-server timeout policies** — ``read_timeout_seconds`` is a
  ``Client`` constructor argument (docs: client/index.md, "Timeouts"),
  so each server gets its own ceiling; a timed-out call raises
  ``RequestTimeoutError`` and the client stays usable;
* **discovery caching** — one ``tools/list`` per server at connect, held
  in the registry; the SDK's own response cache (docs: client/caching.md)
  honors server ``ttlMs``/``cacheScope`` hints underneath, and
  ``rediscover()`` re-lists through it (``cache_mode="refresh"``).

Transports: in-process for tests and the demo (``Client(server_object)``),
streamable HTTP for real deployments (``Client("http://host:port/mcp")``)
— same ``FleetClient`` either way, because the transport is resolved from
the spec's shape (docs: client/transports.md, "What you can pass to
Client").
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from mcp import Client, RequestTimeoutError
from mcp.client import CacheConfig
from mcp.server import MCPServer
from mcp.types import CallToolResult, Tool


class FleetError(Exception):
    """Base class for fleet-level errors (routing and registry problems)."""


class UnknownToolError(FleetError):
    """No server in the fleet exposes the requested tool."""


class AmbiguousToolError(FleetError):
    """A bare tool name exists on more than one server — namespace it."""


class RouteNotFoundError(FleetError):
    """The router has no rule matching the query."""


@dataclass(frozen=True)
class ServerSpec:
    """One fleet member: a name (the namespace) and exactly one target.

    ``server`` is an in-process ``MCPServer`` (tests, demo); ``url`` is a
    streamable-HTTP endpoint (real deployments). They are mutually
    exclusive: the shape picks the transport, exactly like the SDK's own
    ``Client`` argument resolution (docs: client/transports.md).

    ``timeout_seconds`` becomes that server's ``read_timeout_seconds``
    policy on its ``Client``. ``None`` means no limit (the SDK default).
    """

    name: str
    server: MCPServer | None = None
    url: str | None = None
    timeout_seconds: float | None = None

    def __post_init__(self) -> None:
        if (self.server is None) == (self.url is None):
            raise ValueError(f"ServerSpec {self.name!r}: set exactly one of server= or url=")
        if not re.fullmatch(r"[a-z][a-z0-9-]*", self.name):
            raise ValueError(
                f"ServerSpec name {self.name!r} must be lowercase-with-dashes "
                "(it becomes the 'server' part of 'server.tool' keys)."
            )


@dataclass(frozen=True)
class ToolInfo:
    """One tool in the namespaced registry."""

    server: str
    name: str
    description: str = ""

    @property
    def namespaced(self) -> str:
        return f"{self.server}.{self.name}"


@dataclass(frozen=True)
class RouteDecision:
    """Where the router sends a query, and why (for the transcript)."""

    query: str
    server: str
    tool: str
    arguments: dict[str, Any]
    reason: str
    matched: tuple[str, ...] = ()

    @property
    def namespaced(self) -> str:
        return f"{self.server}.{self.tool}"


@dataclass
class _Connection:
    """Bookkeeping for one connected server."""

    spec: ServerSpec
    client: Client
    tools: list[Tool] = field(default_factory=list)


# ---------------------------------------------------------------------------
# The rule-based router (deterministic, offline, no LLM)
# ---------------------------------------------------------------------------

#: Value domains the router may extract from a query. A rule-based router
#: only works over a *known* fleet — that is the honest trade you make
#: when you refuse to put an LLM in the loop.
KNOWN_SERVICES = (
    "api-gateway",
    "payment-service",
    "order-service",
    "auth-service",
    "notification-service",
)
KNOWN_METRICS = ("cpu", "memory", "disk", "error_rate")

_HOST_RE = re.compile(r"\bhost-(\d+)\b")
_NUMBER_RE = re.compile(r"\b(\d+(?:\.\d+)?)\b")
_METRIC_RES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\berror[_ ]rate\b"), "error_rate"),
    (re.compile(r"\bcpu\b"), "cpu"),
    (re.compile(r"\bmemory\b"), "memory"),
    (re.compile(r"\bdisk\b"), "disk"),
)


def _extract_metric(query: str) -> str | None:
    for pattern, metric in _METRIC_RES:
        if pattern.search(query):
            return metric
    return None


def _extract_host(query: str) -> str | None:
    match = _HOST_RE.search(query)
    return f"host-{match.group(1)}" if match else None


def _extract_service(query: str) -> str | None:
    for service in KNOWN_SERVICES:
        if service in query:
            return service
    return None


def _extract_threshold(query: str, default: float) -> float:
    marker = query.find("threshold")
    if marker >= 0:
        match = _NUMBER_RE.search(query[marker:])
        if match:
            return float(match.group(1))
    return default


_HANDLE_RE = re.compile(r"\bscan-[0-9a-f]+\b")


def _extract_handle(query: str) -> str:
    match = _HANDLE_RE.search(query)
    if match is None:
        raise RouteNotFoundError("scan status/report needs a handle like 'scan-1a2b3c4d5e6f'")
    return match.group(0)


def _no_arguments(query: str) -> dict[str, Any]:
    return {}


@dataclass(frozen=True)
class _Rule:
    """One routing rule.

    ``groups`` is a list of keyword groups; **every group must match** and
    each group is OR-alternatives inside. ``[("start", "launch"), ("scan",)]``
    means "(start OR launch) AND scan". First rule whose groups all match
    wins — the table is the precedence.
    """

    groups: tuple[tuple[re.Pattern[str], ...], ...]
    server: str
    tool: str
    reason: str
    build_arguments: Any  # Callable[[str], dict[str, Any]]

    def match(self, query: str) -> tuple[str, ...] | None:
        matched: list[str] = []
        for group in self.groups:
            hits = tuple(p.pattern for p in group if p.search(query))
            if not hits:
                return None
            matched.extend(hits)
        return tuple(matched)


def _route_service_slo(query: str) -> dict[str, Any]:
    service = _extract_service(query)
    return {"service": service} if service else {}


def _route_deep_scan(query: str) -> dict[str, Any]:
    arguments: dict[str, Any] = {"threshold": _extract_threshold(query, 90.0)}
    metric = _extract_metric(query)
    if metric:
        arguments["metric"] = metric
    return arguments


def _route_top_hosts(query: str) -> dict[str, Any]:
    arguments: dict[str, Any] = {}
    metric = _extract_metric(query)
    if metric:
        arguments["metric"] = metric
    if re.search(r"\blowest\b|\bbottom\b", query):
        arguments["order"] = "lowest"
    return arguments


def _route_query_metrics(query: str) -> dict[str, Any]:
    arguments: dict[str, Any] = {}
    metric = _extract_metric(query)
    if metric:
        arguments["metric"] = metric
    host = _extract_host(query)
    if host:
        arguments["host"] = host
    return arguments


def _route_parse_log(query: str) -> dict[str, Any]:
    arguments: dict[str, Any] = {"path": "app.log"}
    level = re.search(r"\b(ERROR|WARN|INFO)\b", query, re.IGNORECASE)
    if level:
        arguments["level"] = level.group(1).upper()
    return arguments


def _route_scan_log(query: str) -> dict[str, Any]:
    arguments: dict[str, Any] = {}
    level = re.search(r"\b(ERROR|WARN|INFO)\b", query, re.IGNORECASE)
    if level:
        arguments["level"] = level.group(1).upper()
    return arguments


def _route_service_status(query: str) -> dict[str, Any]:
    service = _extract_service(query)
    return {"service": service} if service else {}


def _route_host_metrics(query: str) -> dict[str, Any]:
    arguments: dict[str, Any] = {}
    host = _extract_host(query)
    if host:
        arguments["host"] = host
    metric = _extract_metric(query)
    if metric:
        arguments["metric"] = metric
    return arguments


def _route_start_scan(query: str) -> dict[str, Any]:
    arguments: dict[str, Any] = {"threshold": _extract_threshold(query, 90.0)}
    metric = _extract_metric(query)
    if metric:
        arguments["metric"] = metric
    return arguments


def _route_handle(query: str) -> dict[str, Any]:
    return {"handle": _extract_handle(query)}


def _build_rules() -> tuple[_Rule, ...]:
    def g(*words: str) -> tuple[re.Pattern[str], ...]:
        return tuple(re.compile(w, re.IGNORECASE) for w in words)

    return (
        # (start OR launch) AND scan -> background scan handle
        _Rule((g(r"\bstart\b", r"\blaunch\b", r"\bkick off\b"), g(r"\bscan\b")),
              "monitoring", "start_deep_scan", "a background scan request", _route_start_scan),
        _Rule((g(r"\bscan status\b", r"\bstatus of the scan\b", r"\bprogress of the scan\b", r"\bpoll\b"),),
              "monitoring", "scan_status", "a scan-handle poll", _route_handle),
        _Rule((g(r"\bscan report\b", r"\breport of the scan\b", r"\bresult of the scan\b"),),
              "monitoring", "scan_report", "a scan-handle consume", _route_handle),
        _Rule((g(r"\bslo\b", r"\bbudget\b"),),
              "monitoring", "service_slo", "an error-budget question", _route_service_slo),
        _Rule((g(r"\bbreach\b", r"\bthreshold\b"),),
              "monitoring", "deep_scan", "a threshold breach sweep", _route_deep_scan),
        _Rule((g(r"\btop\b", r"\brank(ing)?\b", r"\bbusiest\b"),),
              "monitoring", "top_hosts", "a host ranking", _route_top_hosts),
        _Rule((g(r"\bsql\b", r"\bquery the\b", r"\bquery metrics\b"),),
              "monitoring", "query_metrics", "an arbitrary metrics query", _route_query_metrics),
        _Rule((g(r"\bscan the log\b", r"\bscan log\b", r"\bsweep the log\b", r"\bscan for errors\b"),),
              "linux-ops", "scan_log_for_errors", "a slow log sweep with progress", _route_scan_log),
        _Rule((g(r"\blog\b", r"\blogs\b"),),
              "linux-ops", "parse_log_file", "a log read", _route_parse_log),
        _Rule((g(r"\bstate\b", r"\bstatus\b", r"\bhealthy\b", r"\bfailing\b", r"\bservices?\b"),),
              "linux-ops", "service_status", "a service-state question", _route_service_status),
        # a host-N AND a metric word -> that host's readings
        _Rule((g(r"\bhost-\d+\b"), g(r"\bmetrics?\b")),
              "linux-ops", "host_metrics", "one host's readings", _route_host_metrics),
        _Rule((g(r"\bhosts\b", r"\binventory\b"),),
              "monitoring", "list_hosts", "the host inventory (DB view)", _no_arguments),
    )


RULES = _build_rules()


def route_query(query: str) -> RouteDecision:
    """Pick a server+tool for a query with deterministic keyword rules.

    First rule whose groups all match wins; the ordered table is the whole
    precedence. No match -> :class:`RouteNotFoundError`. The decision
    carries the matched keywords and a reason so a transcript can explain
    itself.
    """
    for rule in RULES:
        matched = rule.match(query)
        if matched is None:
            continue
        arguments = rule.build_arguments(query)
        return RouteDecision(
            query=query,
            server=rule.server,
            tool=rule.tool,
            arguments=arguments,
            reason=rule.reason,
            matched=matched,
        )
    raise RouteNotFoundError(
        "No routing rule matches the query. Known keywords: log(s), scan the log, "
        "start/launch + scan, scan status/report, slo/budget, breach/threshold, top/rank, "
        "sql/query, state/status/services, host-N + metric, hosts/inventory."
    )


# ---------------------------------------------------------------------------
# The fleet client
# ---------------------------------------------------------------------------


class FleetClient:
    """Connect to several MCP servers and call their tools through one API.

    Usage::

        specs = [ServerSpec("linux-ops", server=ops_server, timeout_seconds=10),
                 ServerSpec("monitoring", url="http://127.0.0.1:8200/mcp")]
        async with FleetClient(specs) as fleet:
            result = await fleet.call("linux-ops.parse_log_file", {...})
            decision = fleet.route("show me ERROR logs")
            answer = await fleet.ask("show me ERROR logs")

    Era safety: each per-server ``Client`` is era-neutral by default (it
    probes and negotiates); ``protocol_versions`` records what each
    connection actually agreed on.
    """

    def __init__(
        self,
        specs: list[ServerSpec] | tuple[ServerSpec, ...],
        *,
        cache_clock: Any | None = None,
        raise_exceptions: bool = True,
    ) -> None:
        """``cache_clock``: an injectable wall-clock (epoch seconds) for the
        SDK's response cache (docs: client/caching.md — CacheConfig.clock).
        Tests inject a fake clock so TTL expiry needs no sleeping.
        ``raise_exceptions`` is forwarded to each in-process ``Client``
        (docs: get-started/testing.md); it has no meaning over HTTP.
        """
        names = [s.name for s in specs]
        if len(names) != len(set(names)):
            raise ValueError(f"Duplicate server names in fleet: {names}")
        self._specs = list(specs)
        self._cache_clock = cache_clock
        self._raise_exceptions = raise_exceptions
        self._connections: dict[str, _Connection] = {}

    # -- lifecycle ------------------------------------------------------

    def _build_client(self, spec: ServerSpec) -> Client:
        if spec.server is not None:
            return Client(
                spec.server,
                read_timeout_seconds=spec.timeout_seconds,
                raise_exceptions=self._raise_exceptions,
                cache=CacheConfig(clock=self._cache_clock) if self._cache_clock else None,
            )
        assert spec.url is not None
        return Client(
            spec.url,
            read_timeout_seconds=spec.timeout_seconds,
            cache=CacheConfig(clock=self._cache_clock) if self._cache_clock else None,
        )

    async def connect(self) -> FleetClient:
        """Connect every spec and populate the registry (one tools/list each).

        Exception-safe: if a later server fails to connect, the ones
        already open are unwound in reverse order before the error
        propagates.
        """
        opened: list[_Connection] = []
        try:
            for spec in self._specs:
                client = self._build_client(spec)
                await client.__aenter__()
                tools = (await client.list_tools()).tools
                opened.append(_Connection(spec=spec, client=client, tools=list(tools)))
        except BaseException:
            for connection in reversed(opened):
                await connection.client.__aexit__(None, None, None)
            raise
        for connection in opened:
            self._connections[connection.spec.name] = connection
        return self

    async def close(self) -> None:
        """Disconnect every server.

        anyio discipline: the per-server Clients each hold an open cancel
        scope (their session's task group), and cancel scopes must be
        exited in the reverse of the order they were entered — the same
        rule nested ``async with`` blocks follow for free. Closing in
        FIFO order instead raises "Attempted to exit a cancel scope that
        isn't the current task's current cancel scope".
        """
        for connection in reversed(list(self._connections.values())):
            await connection.client.__aexit__(None, None, None)
        self._connections.clear()

    async def __aenter__(self) -> FleetClient:
        return await self.connect()

    async def __aexit__(self, *exc_info: object) -> None:
        await self.close()

    # -- registry --------------------------------------------------------

    @property
    def registry(self) -> dict[str, ToolInfo]:
        """The namespaced tool registry: ``"<server>.<tool>"`` -> info."""
        registry: dict[str, ToolInfo] = {}
        for server_name, connection in self._connections.items():
            for tool in connection.tools:
                registry[f"{server_name}.{tool.name}"] = ToolInfo(
                    server=server_name, name=tool.name, description=tool.description or ""
                )
        return registry

    def collisions(self) -> dict[str, list[str]]:
        """Bare tool names exposed by more than one server.

        These are the names that *must* be called namespaced; the fleet
        surfaces them instead of silently picking one.
        """
        by_bare: dict[str, list[str]] = {}
        for info in self.registry.values():
            by_bare.setdefault(info.name, []).append(info.server)
        return {name: servers for name, servers in by_bare.items() if len(servers) > 1}

    def resolve(self, tool: str) -> ToolInfo:
        """Resolve a ``server.tool`` key, or a bare name if unambiguous."""
        if "." in tool:
            info = self.registry.get(tool)
            if info is None:
                raise UnknownToolError(f"No tool {tool!r} in the fleet. Registry: {sorted(self.registry)}")
            return info
        candidates = [info for info in self.registry.values() if info.name == tool]
        if not candidates:
            raise UnknownToolError(f"No tool {tool!r} in the fleet. Registry: {sorted(self.registry)}")
        if len(candidates) > 1:
            raise AmbiguousToolError(
                f"Tool {tool!r} exists on multiple servers: "
                f"{', '.join(sorted(c.server for c in candidates))}. Use the namespaced form."
            )
        return candidates[0]

    async def list_tools(self, server: str) -> list[str]:
        """Re-list one server's tools through its ``Client`` (default
        ``cache_mode="use"``: a fresh cache entry is served without a round
        trip — docs: client/caching.md). Returns the bare tool names."""
        connection = self._connections[server]
        tools = (await connection.client.list_tools()).tools
        return [tool.name for tool in tools]

    async def rediscover(self) -> None:
        """Re-list tools on every server (``cache_mode="refresh"``).

        The refresh mode fetches and re-stores, replacing the cached entry
        (docs: client/caching.md); the SDK's response cache underneath
        still honors server TTL hints for ordinary traffic
        (``list_tools`` above).
        """
        for connection in self._connections.values():
            tools = (await connection.client.list_tools(cache_mode="refresh")).tools
            connection.tools = list(tools)

    # -- calls -----------------------------------------------------------

    async def call(
        self,
        tool: str,
        arguments: dict[str, Any] | None = None,
        *,
        timeout_seconds: float | None = None,
        progress_callback: Any | None = None,
    ) -> CallToolResult:
        """Call a tool by its namespaced (or unambiguous bare) name.

        The per-server timeout policy from the spec applies; a per-call
        ``timeout_seconds`` overrides it for one call (docs:
        client/index.md, "Timeouts"). A timeout raises
        ``RequestTimeoutError`` (re-exported here) and the client stays
        usable.
        """
        info = self.resolve(tool)
        connection = self._connections[info.server]
        return await connection.client.call_tool(
            info.name,
            arguments,
            read_timeout_seconds=timeout_seconds,
            progress_callback=progress_callback,
        )

    # -- routing ---------------------------------------------------------

    def route(self, query: str) -> RouteDecision:
        """Route a query to (server, tool, arguments) with keyword rules."""
        decision = route_query(query)
        if f"{decision.server}.{decision.tool}" not in self.registry:
            raise UnknownToolError(
                f"Router picked {decision.namespaced!r} but that server is not in the fleet. "
                f"Registry: {sorted(self.registry)}"
            )
        return decision

    async def ask(
        self,
        query: str,
        *,
        timeout_seconds: float | None = None,
        progress_callback: Any | None = None,
    ) -> CallToolResult:
        """Route a query and execute it: the one-liner for transcripts."""
        decision = self.route(query)
        return await self.call(
            decision.namespaced,
            decision.arguments,
            timeout_seconds=timeout_seconds,
            progress_callback=progress_callback,
        )

    # -- introspection ----------------------------------------------------

    @property
    def protocol_versions(self) -> dict[str, str | None]:
        """The negotiated protocol version per server (era-safety proof)."""
        return {
            name: connection.client.protocol_version
            for name, connection in self._connections.items()
        }

    @property
    def server_names(self) -> list[str]:
        return list(self._connections)


__all__ = [
    "AmbiguousToolError",
    "FleetClient",
    "FleetError",
    "RequestTimeoutError",
    "RouteDecision",
    "RouteNotFoundError",
    "ServerSpec",
    "ToolInfo",
    "UnknownToolError",
    "route_query",
]
