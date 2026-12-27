"""The fleet bridge: a raw-JSON-RPC MCP client, per Season 02.

This module is the protocol layer between the agent and the fleet. It
is deliberately **not** the ``mcp`` SDK: Season 02 built the protocol by
hand — newline-framed JSON-RPC 2.0 with per-request ``_meta`` — and
Season 05 operates the fleet through exactly that protocol.

The revision taught here is ``2026-07-28``, whose headline (02-04) is
the *deletion* of the connection lifecycle: there is no handshake, no
session, no ``initialize``. Every request is self-negotiating — it
carries its protocol version, client capabilities and client identity
in ``params._meta``, and the server accepts or rejects each request
independently. Discovery (``server/discover``) is an RPC, not a
handshake.

What lives here:

* :class:`Transport` — the binding interface: one newline-delimited
  JSON-RPC message each way (02-11: the *binding* fixes framing and
  delivery; it does not define what the messages mean).
* :class:`StdioTransport` — the subprocess binding: stdin/stdout pipes,
  newline framing, stderr drained as the log channel, and the spec's
  shutdown ladder (close stdin → wait → SIGTERM → SIGKILL).
* :class:`InProcessChannel` — the same framing over an in-process
  handler object; the offline stand-in used by every test and by the
  scripted demo.
* :class:`FleetSimulator` — an in-process MCP server speaking the
  Season 02 protocol: ``server/discover``, ``tools/list``,
  ``tools/call`` over the Season 03/04 fleet data, with the Season 04
  server-side write gate (``restart_service`` requires the
  ``fleet:admin`` scope, presented per-request in ``_meta``).
* :class:`McpBridge` — the client: builds per-request ``_meta``,
  discovers the server, lists tools, calls tools, and retries once on
  ``-32022`` (``UnsupportedProtocolVersionError``) using the
  ``supported`` list the server returns.

Wire constants (spec revision 2026-07-28):

* ``-32022`` UnsupportedProtocolVersionError, with
  ``data.supported`` — the retry trigger (02-04 §4.1).
* ``-32602`` invalid params — the answer to a request whose ``_meta``
  is missing the required per-request fields.
* ``-32601`` method not found.

The one deliberate extension: ``io.modelcontextprotocol/scopes`` in
``_meta``. A real deployment presents credentials out of band (Season
04's bearer token); this simulator carries the caller's granted scopes
in ``_meta`` so the *server-side* gate of 04-08 §4.9 can be exercised
end-to-end offline. It is a bridge convention of this project, not a
spec field, and it is documented as such wherever it is read.
"""

from __future__ import annotations

import asyncio
import itertools
import json
import logging
from collections.abc import Iterable, Mapping
from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Protocol constants (revision 2026-07-28)
# ---------------------------------------------------------------------------

PROTOCOL_VERSION = "2026-07-28"
"""The modern MCP revision this bridge speaks (02-04: the stateless,
per-request-``_meta`` model)."""

META_PROTOCOL_VERSION = "io.modelcontextprotocol/protocolVersion"
"""Required on every request: the version this request speaks."""

META_CLIENT_INFO = "io.modelcontextprotocol/clientInfo"
"""Optional (clients SHOULD include it): the client's name + version."""

META_CLIENT_CAPABILITIES = "io.modelcontextprotocol/clientCapabilities"
"""Required on every request: what the client supports."""

META_SCOPES = "io.modelcontextprotocol/scopes"
"""*Project convention, not a spec field*: the scopes this client
presents on every request — the Season 04 identity, simulated in
``_meta`` so the fleet's server-side scope gate can run offline."""

META_SERVER_INFO = "io.modelcontextprotocol/serverInfo"
"""Self-reported server identity in the discover result. The spec's
warning stands: it is not verified by the protocol and MUST NOT back
any security decision (02-04 §4.2)."""

ERROR_INVALID_PARAMS = -32602
ERROR_METHOD_NOT_FOUND = -32601
ERROR_UNSUPPORTED_PROTOCOL_VERSION = -32022


# ---------------------------------------------------------------------------
# Wire models (parsed results)
# ---------------------------------------------------------------------------


class DiscoverResult(BaseModel):
    """The parsed ``server/discover`` result.

    ``supported_versions`` drives the version choice for every
    subsequent request; ``instructions`` is optional server guidance
    for LLMs — untrusted content like any other model-visible text.
    """

    supported_versions: list[str] = Field(default_factory=list)
    capabilities: dict[str, Any] = Field(default_factory=dict)
    instructions: str | None = None
    server_info: dict[str, Any] | None = None


class ToolDescriptor(BaseModel):
    """One entry of a ``tools/list`` result.

    ``description`` is model-facing documentation (02-05) — and an
    untrusted channel (04-05: the poisoned-catalog threat). The agent
    never auto-trusts it: the registry allowlist decides what the model
    may call, and annotations (``readOnlyHint`` et al.) are treated as
    hints, never as guarantees.
    """

    model_config = ConfigDict(populate_by_name=True)

    name: str
    description: str = ""
    input_schema: dict[str, Any] = Field(default_factory=dict, alias="inputSchema")
    annotations: dict[str, Any] | None = None


class ToolCallResult(BaseModel):
    """The parsed ``tools/call`` result.

    ``is_error`` is a *tool-level* failure inside a successful RPC
    (Season 03's ``ToolError`` path); a JSON-RPC-level failure raises
    :class:`McpBridgeError` instead. ``structured`` carries the typed
    ``structuredContent`` payload when the server publishes one — the
    shape constrains the channel (04-05, defense layer 2).
    """

    is_error: bool = False
    text: str = ""
    structured: dict[str, Any] | None = None


class McpBridgeError(RuntimeError):
    """A JSON-RPC-level failure on the MCP wire.

    Attributes:
        code: The JSON-RPC error code (e.g. ``-32602``).
        message: The server's error message.
        data: The optional ``data`` payload (e.g. ``{"supported": ...}``
            on ``-32022``).
    """

    def __init__(self, code: int, message: str, data: Any = None) -> None:
        self.code = code
        self.message = message
        self.data = data
        super().__init__(f"MCP error {code}: {message}")


# ---------------------------------------------------------------------------
# Transports
# ---------------------------------------------------------------------------


class TransportClosed(RuntimeError):
    """The transport ended (EOF on stdio, or the in-process peer died)."""


@runtime_checkable
class Transport(Protocol):
    """One newline-delimited JSON-RPC message each way (02-11 §4.1).

    The framing is the stdio binding's: each message is a single line
    and MUST NOT contain embedded newlines. Nothing else about the
    channel matters to the bridge — which is the spec's point that a
    binding fixes delivery, not meaning.
    """

    async def send_line(self, raw: str) -> None: ...

    async def receive_line(self) -> str: ...

    async def close(self) -> None: ...


class InProcessChannel:
    """Transport over an in-process handler object.

    Framing-accurate: one line in, one line out, exactly like a
    subprocess stdio pipe — but the "server" is a
    :class:`FleetSimulator` called directly, so tests run the full
    protocol (ids, ``_meta``, error codes) with zero processes.
    """

    def __init__(self, handler: FleetSimulator) -> None:
        self._handler = handler
        self._pending: str | None = None
        self.closed = False

    async def send_line(self, raw: str) -> None:
        """Stage one request line (the framing's write half)."""
        if self.closed:
            raise TransportClosed("in-process channel is closed")
        self._pending = raw

    async def receive_line(self) -> str:
        """Serve the staged request line and return the response line."""
        if self.closed:
            raise TransportClosed("in-process channel is closed")
        if self._pending is None:
            raise TransportClosed("no request staged")
        raw, self._pending = self._pending, None
        response = self._handler.handle(raw)
        if response is None:
            raise TransportClosed("the in-process server produced no response")
        return response

    async def close(self) -> None:
        self.closed = True


class StdioTransport:
    """The subprocess binding: spawn the server, speak over its pipes.

    Implements the stdio rules of 02-11 §4.2:

    * newline-delimited JSON-RPC on stdin/stdout; nothing else is ever
      written to a protocol stream;
    * stderr is the log channel — drained in a background task and
      forwarded to :mod:`logging`, never treated as a protocol signal
      and never as an error indicator;
    * the shutdown ladder on :meth:`close`: close stdin (the only
      portable graceful-shutdown signal is EOF) → wait → ``SIGTERM`` →
      wait → ``SIGKILL``.

    This transport is exercised by the optional live demo (and by the
    stdio test, which spawns a tiny local echo server — no network);
    the offline suite otherwise runs over :class:`InProcessChannel`.
    """

    def __init__(
        self,
        command: list[str],
        *,
        cwd: str | None = None,
        startup_timeout_s: float = 10.0,
        shutdown_grace_s: float = 5.0,
    ) -> None:
        self._command = [str(part) for part in command]
        self._cwd = cwd
        self._startup_timeout_s = startup_timeout_s
        self._shutdown_grace_s = shutdown_grace_s
        self._process: asyncio.subprocess.Process | None = None
        self._stderr_task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Spawn the server subprocess and its stderr drain task."""
        if self._process is not None:
            return
        self._process = await asyncio.create_subprocess_exec(
            *self._command,
            cwd=self._cwd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        if self._process.stderr is not None:
            self._stderr_task = asyncio.create_task(self._drain_stderr())

    async def _drain_stderr(self) -> None:
        """Forward the server's stderr to the log (the log channel rule)."""
        assert self._process is not None
        assert self._process.stderr is not None
        while True:
            line = await self._process.stderr.readline()
            if not line:
                return
            logger.info("[fleet stderr] %s", line.decode(errors="replace").rstrip())

    async def _ensure_started(self) -> asyncio.subprocess.Process:
        if self._process is None:
            await self.start()
        assert self._process is not None
        return self._process

    async def send_line(self, raw: str) -> None:
        """Write one request line to the server's stdin."""
        process = await self._ensure_started()
        assert process.stdin is not None
        process.stdin.write((raw + "\n").encode("utf-8"))
        await process.stdin.drain()

    async def receive_line(self) -> str:
        """Read one response line from the server's stdout."""
        process = await self._ensure_started()
        assert process.stdout is not None
        line = await asyncio.wait_for(
            process.stdout.readline(), timeout=self._startup_timeout_s
        )
        if not line:
            raise TransportClosed("the fleet server closed stdout (EOF)")
        return line.decode("utf-8").rstrip("\n")

    async def close(self) -> None:
        """The shutdown ladder: stdin EOF → wait → SIGTERM → SIGKILL."""
        if self._process is None:
            return
        process = self._process
        if process.stdin is not None and not process.stdin.is_closing():
            process.stdin.close()
        try:
            await asyncio.wait_for(process.wait(), timeout=self._shutdown_grace_s)
        except TimeoutError:
            process.terminate()
            try:
                await asyncio.wait_for(
                    process.wait(), timeout=self._shutdown_grace_s
                )
            except TimeoutError:
                process.kill()
                await process.wait()
        if self._stderr_task is not None:
            self._stderr_task.cancel()
            self._stderr_task = None
        self._process = None


# ---------------------------------------------------------------------------
# The fleet simulator: an in-process MCP server (Season 02 protocol)
# ---------------------------------------------------------------------------


class FleetSimulator:
    """The Season 03/04 fleet, speaking the Season 02 protocol in-process.

    Implements the modern (stateless) contract the way the 02-04
    reference server did:

    * every request must carry ``params._meta`` with
      ``protocolVersion`` and ``clientCapabilities`` — missing
      ``_meta`` is ``-32602``; an unsupported version is ``-32022``
      with ``data.supported``;
    * ``server/discover`` returns ``supportedVersions``,
      ``capabilities`` and the (self-reported) ``serverInfo``;
    * ``tools/list`` returns the fleet tool catalog with JSON-Schema
      ``inputSchema`` entries;
    * ``tools/call`` executes one tool; tool-level failures come back
      as ``isError: true`` results (never as JSON-RPC errors) so a
      smarter caller could retry.

    The write path demonstrates the Season 04 server-side gate:
    ``restart_service`` refuses unless the request's ``_meta`` presents
    the ``fleet:admin`` scope (the bridge convention documented on
    :data:`META_SCOPES`). Two independent controls protect the write:
    this server-side scope check, and the agent-side approval gate in
    :mod:`infrastructure_agent.safety`.

    Attributes:
        calls: Every ``(tool, arguments)`` pair actually executed — the
            assertion surface for "what reached the fleet".
        requests: Every raw JSON-RPC request received (for ``_meta``
            assertions).
    """

    SUPPORTED_VERSIONS: tuple[str, ...] = (PROTOCOL_VERSION,)

    def __init__(
        self,
        *,
        services: dict[str, dict[str, str]] | None = None,
        host_metrics: dict[str, dict[str, str]] | None = None,
        log_entries: list[dict[str, str]] | None = None,
        log_file_name: str = "app.log",
    ) -> None:
        self.services = services if services is not None else {
            "payment-service": {"state": "failed", "details": "exit code 1 since 14:02 UTC"},
            "api-gateway": {"state": "running", "details": "healthy"},
            "nginx": {"state": "running", "details": "healthy"},
        }
        self.host_metrics_data = host_metrics if host_metrics is not None else {
            "host-7": {"cpu": "96%", "memory": "63%", "disk": "41%", "error_rate": "0.14/s"},
            "host-1": {"cpu": "12%", "memory": "41%", "disk": "38%", "error_rate": "0.00/s"},
        }
        self.log_entries = log_entries if log_entries is not None else [
            {
                "timestamp": "2026-12-26T14:01:58Z",
                "level": "INFO",
                "service": "api-gateway",
                "message": "GET /health 200",
            },
            {
                "timestamp": "2026-12-26T14:02:11Z",
                "level": "ERROR",
                "service": "payment-service",
                "message": "connection refused downstream",
            },
        ]
        self.log_file_name = log_file_name
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.requests: list[dict[str, Any]] = []
        self.writes: list[dict[str, Any]] = []

    # -- request handling --------------------------------------------------

    def handle(self, raw: str) -> str | None:
        """Route one wire message; return the response line (or None)."""
        request = json.loads(raw)
        self.requests.append(request)
        if "method" not in request:
            # Responses to server-initiated traffic: not used by this server.
            return raw
        meta = self._validate_meta(request)
        if meta is None:
            return self._error(
                request.get("id"),
                ERROR_INVALID_PARAMS,
                "params._meta with protocolVersion and clientCapabilities is required",
            )
        method = request["method"]
        handlers = {
            "server/discover": self._discover,
            "tools/list": self._tools_list,
            "tools/call": self._tools_call,
        }
        handler = handlers.get(method)
        if handler is None:
            return self._error(
                request.get("id"), ERROR_METHOD_NOT_FOUND, f"Method not found: {method}"
            )
        return handler(request)

    def _validate_meta(self, request: dict[str, Any]) -> dict[str, Any] | None:
        """Enforce the per-request ``_meta`` contract (02-04 §4.1)."""
        params = request.get("params")
        if not isinstance(params, dict):
            return None
        meta = params.get("_meta")
        if not isinstance(meta, dict):
            return None
        if META_PROTOCOL_VERSION not in meta or META_CLIENT_CAPABILITIES not in meta:
            return None
        if meta[META_PROTOCOL_VERSION] not in self.SUPPORTED_VERSIONS:
            return None
        return meta

    # -- methods -------------------------------------------------------------

    def _discover(self, request: dict[str, Any]) -> str:
        return self._result(
            request.get("id"),
            {
                "resultType": "complete",
                "supportedVersions": list(self.SUPPORTED_VERSIONS),
                "capabilities": {"tools": {"listChanged": False}},
                "instructions": (
                    "Linux-ops tools for one fleet's incident data. Cheap reads "
                    "first: service_status to orient, parse_log_file to read the "
                    "log, host_metrics for one host's readings."
                ),
                "_meta": {
                    META_SERVER_INFO: {
                        "name": "fleet-simulator",
                        "version": "0.1.0",
                    }
                },
            },
        )

    def _tools_list(self, request: dict[str, Any]) -> str:
        tools = [
            {
                "name": "service_status",
                "description": "Lifecycle status of the platform's services "
                "(running/stopped/failed). Read-only.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "service": {"type": "string", "description": "Optional service name filter."}
                    },
                },
                "annotations": {"readOnlyHint": True},
            },
            {
                "name": "host_metrics",
                "description": "Metric readings (cpu/memory/disk/error_rate) for one "
                "host. Read-only.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "host": {"type": "string", "description": "Host name, e.g. 'host-7'."},
                        "metric": {
                            "type": "string",
                            "enum": ["cpu", "memory", "disk", "error_rate"],
                        },
                    },
                    "required": ["host"],
                },
                "annotations": {"readOnlyHint": True},
            },
            {
                "name": "parse_log_file",
                "description": "Parse and filter the application log. Read-only.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Log file name, e.g. 'app.log'."},
                        "level": {"type": "string", "enum": ["INFO", "WARN", "ERROR"]},
                        "tail": {"type": "integer", "minimum": 1, "maximum": 500},
                    },
                    "required": ["path"],
                },
                "annotations": {"readOnlyHint": True},
            },
            {
                "name": "restart_service",
                "description": "Restart a service. WRITE: requires the fleet:admin "
                "scope and a human approval on the calling agent.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "service": {"type": "string", "description": "Service name to restart."}
                    },
                    "required": ["service"],
                },
                "annotations": {"readOnlyHint": False, "destructiveHint": True},
            },
        ]
        return self._result(
            request.get("id"),
            {"resultType": "complete", "tools": tools},
        )

    def _tools_call(self, request: dict[str, Any]) -> str:
        params = request.get("params") or {}
        name = params.get("name", "")
        arguments = params.get("arguments") or {}
        meta = params.get("_meta") or {}
        scopes = set(meta.get(META_SCOPES, []))
        self.calls.append((name, dict(arguments)))
        try:
            payload = self._dispatch(name, arguments, scopes)
        except FleetToolError as exc:
            return self._result(
                request.get("id"),
                {
                    "resultType": "complete",
                    "isError": True,
                    "content": [{"type": "text", "text": str(exc)}],
                },
            )
        return self._result(
            request.get("id"),
            {
                "resultType": "complete",
                "isError": False,
                "content": [{"type": "text", "text": json.dumps(payload)}],
                "structuredContent": payload,
            },
        )

    def _dispatch(
        self, name: str, arguments: dict[str, Any], scopes: set[str]
    ) -> dict[str, Any]:
        """Execute one fleet tool; tool-level failures raise FleetToolError."""
        if name == "service_status":
            service = arguments.get("service")
            if service is None:
                return {"services": dict(self.services)}
            if service not in self.services:
                raise FleetToolError(
                    f"No service named {service!r}. Known: {', '.join(sorted(self.services))}."
                )
            return {"services": {service: self.services[service]}}

        if name == "host_metrics":
            host = arguments.get("host")
            if host not in self.host_metrics_data:
                raise FleetToolError(
                    f"Unknown host {host!r}. Known: "
                    f"{', '.join(sorted(self.host_metrics_data))}."
                )
            metrics = dict(self.host_metrics_data[host])
            metric = arguments.get("metric")
            if metric is not None:
                if metric not in metrics:
                    raise FleetToolError(f"Unknown metric {metric!r}.")
                return {"host": host, "metrics": {metric: metrics[metric]}}
            return {"host": host, "metrics": metrics}

        if name == "parse_log_file":
            path = arguments.get("path", "")
            if path != self.log_file_name:
                raise FleetToolError(
                    f"No log file named {path!r}. Try {self.log_file_name!r}."
                )
            level = arguments.get("level")
            tail = int(arguments.get("tail", 50))
            entries = self.log_entries
            if level is not None:
                entries = [e for e in entries if e["level"] == level]
            selected = entries[-tail:]
            return {"path": path, "count": len(selected), "entries": selected}

        if name == "restart_service":
            # The Season 04 server-side gate (04-08 §4.9): the WRITE is
            # refused unless the caller presents the admin scope.
            if "fleet:admin" not in scopes:
                raise FleetToolError(
                    "restart_service requires the fleet:admin scope"
                )
            service = arguments.get("service", "")
            if service not in self.services:
                raise FleetToolError(f"Unknown service {service!r}.")
            record = {"restarted": service, "by": "infrastructure-agent"}
            self.writes.append(record)
            return record

        raise FleetToolError(f"Unknown tool: {name}")

    # -- serialization helpers ------------------------------------------------

    @staticmethod
    def _result(request_id: Any, result: dict[str, Any]) -> str:
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "result": result})

    @staticmethod
    def _error(request_id: Any, code: int, message: str, data: Any = None) -> str:
        error: dict[str, Any] = {"code": code, "message": message}
        if data is not None:
            error["data"] = data
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "error": error})


class FleetToolError(Exception):
    """A tool-level failure inside the fleet simulator (→ ``isError``)."""


# ---------------------------------------------------------------------------
# The client
# ---------------------------------------------------------------------------


class McpBridge:
    """The raw-JSON-RPC MCP client over a :class:`Transport`.

    Stateless by construction: no session object exists, because the
    ``2026-07-28`` revision deleted the connection lifecycle (02-04).
    "Connecting" is just: send a request with a complete ``_meta``.
    Every request this client builds carries:

    * ``io.modelcontextprotocol/protocolVersion`` — the negotiated (or
      preferred, before discovery) version;
    * ``io.modelcontextprotocol/clientCapabilities`` — required;
    * ``io.modelcontextprotocol/clientInfo`` — the client's name and
      version (SHOULD);
    * ``io.modelcontextprotocol/scopes`` — the project convention that
      simulates Season 04's token scopes in-process.

    Version negotiation: ``discover()`` asks the server what it speaks;
    on ``-32022`` the client picks the first mutually supported version
    and retries the same logical request with a NEW id (a retry is a
    new request — 02-04 §7). Retries are bounded (one by default): the
    ``supported`` list is peer input, not gospel.
    """

    def __init__(
        self,
        transport: Transport,
        *,
        client_name: str = "infrastructure-agent",
        client_version: str = "0.1.0",
        preferred_versions: tuple[str, ...] = (PROTOCOL_VERSION,),
        scopes: Iterable[str] = ("fleet:read",),
        max_version_retries: int = 1,
    ) -> None:
        self._transport = transport
        self._client_info = {"name": client_name, "version": client_version}
        self._preferred = tuple(preferred_versions)
        self._scopes = sorted(set(scopes))
        self._max_version_retries = max_version_retries
        self._ids = itertools.count(1)
        self.negotiated_version: str = self._preferred[0]
        self.server_info: dict[str, Any] | None = None
        self.instructions: str | None = None
        self.discovered: DiscoverResult | None = None
        self._tools_cache: list[ToolDescriptor] | None = None

    # -- request machinery ---------------------------------------------------

    def _meta(self) -> dict[str, Any]:
        """Build the per-request ``_meta`` (the stateless contract)."""
        return {
            META_PROTOCOL_VERSION: self.negotiated_version,
            META_CLIENT_CAPABILITIES: {"tools": {}},
            META_CLIENT_INFO: dict(self._client_info),
            META_SCOPES: list(self._scopes),
        }

    async def _request(self, method: str, params: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Send one request and return the ``result`` object.

        Raises:
            McpBridgeError: On any JSON-RPC error response — after at
                most one version retry when the error is ``-32022``.
        """
        return await self._request_once(method, params, self._max_version_retries)

    async def _request_once(
        self, method: str, params: Mapping[str, Any] | None, retries_left: int
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": next(self._ids),
            "method": method,
            "params": {**(dict(params) if params else {}), "_meta": self._meta()},
        }
        await self._transport.send_line(json.dumps(body))
        line = await self._transport.receive_line()
        reply = json.loads(line)
        if "error" in reply:
            error = reply["error"]
            if error.get("code") == ERROR_UNSUPPORTED_PROTOCOL_VERSION and retries_left > 0:
                supported = list((error.get("data") or {}).get("supported", []))
                negotiated = _first_common(self._preferred, supported)
                if negotiated is None:
                    raise McpBridgeError(
                        error["code"], error.get("message", ""), error.get("data")
                    )
                self.negotiated_version = negotiated
                return await self._request_once(method, params, retries_left - 1)
            raise McpBridgeError(
                error["code"], error.get("message", ""), error.get("data")
            )
        result = reply.get("result")
        return dict(result) if isinstance(result, dict) else {}

    # -- the three RPCs the agent needs ---------------------------------------

    async def discover(self) -> DiscoverResult:
        """Call ``server/discover`` and pin the negotiated version.

        Discovery is optional for clients (any RPC may be invoked
        inline) — but probing first yields deterministic era behavior
        and one round trip of capabilities (02-04 §4.2).
        """
        result = await self._request("server/discover")
        supported = [str(v) for v in result.get("supportedVersions", [])]
        negotiated = _first_common(self._preferred, supported)
        if negotiated is None:
            raise McpBridgeError(
                ERROR_UNSUPPORTED_PROTOCOL_VERSION,
                "no mutually supported protocol version",
                {"supported": supported, "requested": list(self._preferred)},
            )
        self.negotiated_version = negotiated
        server_info = (result.get("_meta") or {}).get(META_SERVER_INFO)
        self.discovered = DiscoverResult(
            supported_versions=supported,
            capabilities=dict(result.get("capabilities") or {}),
            instructions=result.get("instructions"),
            server_info=dict(server_info) if isinstance(server_info, dict) else None,
        )
        self.server_info = self.discovered.server_info
        self.instructions = self.discovered.instructions
        return self.discovered

    async def list_tools(self, *, refresh: bool = False) -> list[ToolDescriptor]:
        """Call ``tools/list`` (cached: the catalog is data the server emits)."""
        if self._tools_cache is not None and not refresh:
            return self._tools_cache
        result = await self._request("tools/list")
        tools = [
            ToolDescriptor.model_validate(entry)
            for entry in result.get("tools", [])
            if isinstance(entry, dict)
        ]
        self._tools_cache = tools
        return tools

    async def call_tool(self, name: str, arguments: Mapping[str, Any]) -> ToolCallResult:
        """Call ``tools/call`` and parse the result.

        Tool-level failures (``isError: true``) are returned, not
        raised: the caller decides how to feed them back. JSON-RPC-level
        failures (unknown tool, protocol errors) raise
        :class:`McpBridgeError`.
        """
        result = await self._request(
            "tools/call", {"name": name, "arguments": dict(arguments)}
        )
        text_parts = [
            str(block.get("text", ""))
            for block in result.get("content", [])
            if isinstance(block, dict) and block.get("type") == "text"
        ]
        structured = result.get("structuredContent")
        return ToolCallResult(
            is_error=bool(result.get("isError", False)),
            text="\n".join(part for part in text_parts if part),
            structured=dict(structured) if isinstance(structured, dict) else None,
        )

    async def close(self) -> None:
        """Close the transport (stdio: the shutdown ladder)."""
        await self._transport.close()


def _first_common(
    preferred: tuple[str, ...], supported: list[str]
) -> str | None:
    """Return the first of ``preferred`` the server also supports."""
    for version in preferred:
        if version in supported:
            return version
    return None
