"""The Raw MCP client: pending-request table, _meta injection, dual-era connect.

Season 01 ended with an agent loop driving a local model; Season 02's client
drives an MCP *server* instead — and it is the Season 03 SDK client, written
by hand. Everything the official SDK will do for you is visible here:

* a **pending-request table** (id → future) so responses resolve in ANY
  order, however the server interleaves them;
* **_meta injection** — every modern request carries
  ``io.modelcontextprotocol/protocolVersion`` (required),
  ``clientCapabilities`` (required), and ``clientInfo`` (SHOULD), plus
  optional ``progressToken`` / ``logLevel``;
* **dual-era connect** (basic/transports/stdio.mdx § Backward Compatibility):
  probe with ``server/discover``; a DiscoverResult or a *recognized modern
  error* (``-32022``) means modern — retry with a supported version;
  anything else (implementation-defined error or silence) means legacy —
  fall back to the ``initialize`` handshake;
* **MRTR handling** (basic/patterns/mrtr.mdx): an ``input_required`` result
  is surfaced to a caller callback; the retry carries ``inputResponses``,
  echoes the opaque ``requestState`` verbatim, and uses a NEW JSON-RPC id;
* **cancellation**: ``request()`` is cancellable from the caller's side; the
  transport translates that into ``notifications/cancelled`` (stdio).

Usage sketch::

    transport = StdioTransport(command=[sys.executable, "-m", "raw_mcp", "server", "--transport", "stdio"])
    await transport.start()
    client = RawMCPClient(transport)
    await client.connect()           # era detection happens here
    response = await client.request("tools/list")
    await transport.close()
"""

from __future__ import annotations

import asyncio
from typing import Any, Callable, TypeVar

from raw_mcp.protocol import (
    JSONRPCErrorResponse,
    JSONRPCNotification,
    JSONRPCRequest,
    JSONRPCResultResponse,
    LEGACY_PROTOCOL_VERSION,
    LATEST_PROTOCOL_VERSION,
    META_CLIENT_CAPABILITIES,
    META_CLIENT_INFO,
    META_LOG_LEVEL,
    META_PROTOCOL_VERSION,
    META_PROGRESS_TOKEN,
    METHOD_NOT_FOUND,
    MCPError,
    UNSUPPORTED_PROTOCOL_VERSION,
    dumps,
    make_request,
    parse_jsonrpc_message,
)
from raw_mcp.transport import Transport, TransportClosed

T = TypeVar("T")

InputRequestCallback = Callable[[dict[str, Any]], Any]
"""Receives the ``inputRequests`` map; returns the ``inputResponses`` map."""


class InputRequiredError(Exception):
    """Raised when an input_required result arrives with no callback set."""

    def __init__(self, result: dict[str, Any]) -> None:
        super().__init__("server returned input_required and no on_input callback was provided")
        self.result = result


class RawMCPClient:
    """A transport-agnostic MCP client with a pending-request table."""

    def __init__(
        self,
        transport: Transport,
        *,
        name: str = "raw-mcp-client",
        version: str = "0.1.0",
        capabilities: dict[str, Any] | None = None,
        protocol_version: str = LATEST_PROTOCOL_VERSION,
        probe_timeout_seconds: float = 5.0,
    ) -> None:
        self.transport = transport
        self.name = name
        self.version = version
        self.capabilities = capabilities if capabilities is not None else {}
        self.protocol_version = protocol_version
        self.probe_timeout = probe_timeout_seconds
        self.era: str | None = None  # "modern" | "legacy" once connected
        self._pending: dict[Any, asyncio.Future[dict[str, Any]]] = {}
        self._reader_task: asyncio.Task[None] | None = None
        self._progress_handlers: dict[Any, Callable[[dict[str, Any]], Any]] = {}
        self._log_handlers: list[Callable[[dict[str, Any]], Any]] = []
        self._next_id_value = 0

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def connect(self) -> None:
        """Start the reader and detect the server era.

        Probe order (basic/transports/stdio.mdx § Backward Compatibility):

        1. POST ``server/discover`` with modern ``_meta``.
           - DiscoverResult → modern era.
           - ``-32022`` → modern era; pick a mutually supported version
             from ``error.data.supported`` and retry the probe with it.
           - any other error (commonly -32601/-32602 from a legacy server
             that rejects unknown pre-initialize methods) → legacy.
        2. Legacy: send ``initialize`` (2025-11-25 shape, metadata in the
           params body, NOT _meta), then ``notifications/initialized``.
        """
        self._reader_task = asyncio.create_task(self._read_loop())
        try:
            response = await self._probe_discover()
        except (MCPError, asyncio.TimeoutError):
            response = None
        if response is not None and "result" in response:
            self.era = "modern"
            return
        if response is not None and "error" in response:
            code = response["error"].get("code")
            if code == UNSUPPORTED_PROTOCOL_VERSION:
                # Recognized modern error: pick a supported version, retry.
                data = response["error"].get("data") or {}
                supported = data.get("supported") or []
                chosen = (
                    self.protocol_version
                    if self.protocol_version in supported
                    else (supported[0] if supported else LATEST_PROTOCOL_VERSION)
                )
                self.protocol_version = chosen
                retry = await self._probe_discover()
                if retry is not None and "result" in retry:
                    self.era = "modern"
                    return
        # Fall back to the legacy initialize handshake.
        await self._legacy_initialize()
        self.era = "legacy"

    async def close(self) -> None:
        if self._reader_task is not None:
            self._reader_task.cancel()
            try:
                await self._reader_task
            except (asyncio.CancelledError, Exception):
                pass
        await self.transport.close()

    # ------------------------------------------------------------------
    # Era probes
    # ------------------------------------------------------------------

    async def _probe_discover(self) -> dict[str, Any] | None:
        """Send server/discover with modern _meta; None means 'not modern'."""
        request_id = self._next_id()
        params: dict[str, Any] = {"_meta": self._build_meta()}
        future = self._register(request_id)
        await self.transport.send(make_request(request_id, "server/discover", params))
        return await self._await_response(future, self.probe_timeout)

    async def _legacy_initialize(self) -> dict[str, Any]:
        """Send the 2025-11-25 initialize + notifications/initialized pair.

        The initialize request carries its metadata in the params body —
        protocolVersion, capabilities, clientInfo — NOT in ``_meta``
        (the ``_meta`` mechanism did not exist in 2025-11-25; see
        basic/versioning.mdx § Backward Compatibility).
        """
        request_id = self._next_id()
        params = {
            "protocolVersion": LEGACY_PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": self.name, "version": self.version},
        }
        future = self._register(request_id)
        await self.transport.send(make_request(request_id, "initialize", params))
        response = await self._await_response(future, self.probe_timeout)
        if "error" in response:
            raise MCPError(
                response["error"].get("code", 0),
                f"initialize rejected: {response['error'].get('message', '')}",
            )
        # Legacy clients confirm with notifications/initialized (2025-11-25
        # handshake step 2); the server must not respond to a notification.
        notification = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        await self.transport.send(notification)
        return response

    # ------------------------------------------------------------------
    # Request/response core
    # ------------------------------------------------------------------

    def _next_id(self) -> int:
        self._next_id_value += 1
        return self._next_id_value

    def _register(self, request_id: Any) -> asyncio.Future[dict[str, Any]]:
        loop = asyncio.get_running_loop()
        future: asyncio.Future[dict[str, Any]] = loop.create_future()
        self._pending[request_id] = future
        return future

    def _build_meta(
        self,
        progress_token: Any = None,
        log_level: str | None = None,
    ) -> dict[str, Any]:
        """_meta for one modern request (basic/index.mdx § Per-request fields).

        protocolVersion + clientCapabilities are REQUIRED; clientInfo is a
        SHOULD; progressToken opts into progress notifications; logLevel
        opts into notifications/message (deprecated feature, taught anyway).
        """
        meta: dict[str, Any] = {
            META_PROTOCOL_VERSION: self.protocol_version,
            META_CLIENT_CAPABILITIES: self.capabilities,
            META_CLIENT_INFO: {"name": self.name, "version": self.version},
        }
        if progress_token is not None:
            meta[META_PROGRESS_TOKEN] = progress_token
        if log_level is not None:
            meta[META_LOG_LEVEL] = log_level
        return meta

    async def request(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        timeout_seconds: float | None = None,
        on_progress: Callable[[dict[str, Any]], Any] | None = None,
        log_level: str | None = None,
    ) -> dict[str, Any]:
        """Send one request and await its response (out-of-order safe).

        In modern era, ``_meta`` is injected (params._meta); in legacy era,
        params pass through untouched. Raises :class:`MCPError` when the
        response carries a JSON-RPC error object.
        """
        params = dict(params or {})
        progress_token = None
        if on_progress is not None:
            progress_token = f"progress-{self._next_id()}"
            self._progress_handlers[progress_token] = on_progress
        if self.era != "legacy":
            params["_meta"] = self._build_meta(progress_token, log_level)
        request_id = self._next_id()
        future = self._register(request_id)
        await self.transport.send(make_request(request_id, method, params))
        response = await self._await_response(future, timeout_seconds)
        if on_progress is not None:
            self._progress_handlers.pop(progress_token, None)
        if "error" in response:
            error = response["error"]
            raise MCPError(error.get("code", 0), error.get("message", ""), error.get("data"))
        return response

    async def _await_response(
        self, future: asyncio.Future[dict[str, Any]], timeout: float | None
    ) -> dict[str, Any]:
        try:
            if timeout is None:
                return await future
            return await asyncio.wait_for(future, timeout)
        except asyncio.TimeoutError:
            for key, pending in list(self._pending.items()):
                if pending is future:
                    self._pending.pop(key, None)
            raise

    async def cancel(self, method: str = "notifications/cancelled", request_id: Any = None) -> None:
        """Send notifications/cancelled (stdio cancellation path)."""
        if request_id is None:
            request_id = self._next_id()
        body: dict[str, Any] = {"jsonrpc": "2.0", "method": method, "params": {"requestId": request_id}}
        await self.transport.send(body)

    # ------------------------------------------------------------------
    # Tool wrappers
    # ------------------------------------------------------------------

    async def list_tools(self, **kwargs: Any) -> dict[str, Any]:
        return await self.request("tools/list", **kwargs)

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
        *,
        on_input: InputRequestCallback | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Call a tool; handle the MRTR round trip if the server asks.

        Flow (basic/patterns/mrtr.mdx § Client Requirements):
        1. Send tools/call with the tool name/arguments.
        2. If the result has ``resultType: "input_required"``, surface
           ``inputRequests`` to ``on_input`` (which returns responses).
        3. Retry the ORIGINAL request with ``inputResponses`` added to
           params, the server's ``requestState`` echoed EXACTLY (never
           parsed/modified), and a NEW JSON-RPC id (independent request).
        """
        params: dict[str, Any] = {"name": name, "arguments": arguments or {}}
        response = await self.request("tools/call", params, **kwargs)
        result = response.get("result") or {}
        result_type = result.get("resultType")
        if result_type is None:
            # Older server without resultType: treated as complete (spec).
            return response
        if result_type != "input_required":
            return response
        if on_input is None:
            raise InputRequiredError(result)
        input_requests = result.get("inputRequests") or {}
        responses = on_input(input_requests)
        if asyncio.iscoroutine(responses):
            responses = await responses
        retry_params: dict[str, Any] = dict(params)
        retry_params["inputResponses"] = responses
        if "requestState" in result:
            # MUST echo the exact value; MUST NOT include one if absent.
            retry_params["requestState"] = result["requestState"]
        # New id comes automatically: request() always allocates one.
        return await self.request("tools/call", retry_params, **kwargs)

    # ------------------------------------------------------------------
    # Reader loop / pending table
    # ------------------------------------------------------------------

    async def _read_loop(self) -> None:
        """Pull every incoming message and route it.

        Responses resolve the matching pending future by id — in whatever
        order they arrive (out-of-order safe). Notifications route to
        handlers: progress by token, log messages, resource updates.
        A malformed message must never kill the loop (the pending future
        it belongs to will time out instead).
        """
        try:
            while True:
                message = await self.transport.receive()
                try:
                    await self._handle_message(message)
                except MCPError:
                    continue  # malformed message: log-and-continue
        except TransportClosed:
            for future in self._pending.values():
                if not future.done():
                    future.set_exception(MCPError(-32000, "transport closed"))
        except asyncio.CancelledError:
            raise

    async def _handle_message(self, message: dict[str, Any]) -> None:
        parsed = parse_jsonrpc_message(message)
        if isinstance(parsed, (JSONRPCResultResponse, JSONRPCErrorResponse)):
            future = self._pending.pop(parsed.id, None)
            if future is not None and not future.done():
                future.set_result(message)
            return
        if isinstance(parsed, JSONRPCNotification):
            await self._handle_notification(parsed)
            return
        # A JSONRPCRequest from the server would be a server-initiated
        # request — removed in 2026-07-28 (MRTR replaces them); ignore.

    async def _handle_notification(self, notification: JSONRPCNotification) -> None:
        params = notification.params or {}
        if notification.method == "notifications/progress":
            token = params.get("progressToken")
            handler = self._progress_handlers.get(token)
            if handler is not None:
                result = handler(params)
                if asyncio.iscoroutine(result):
                    await result
        elif notification.method == "notifications/message":
            for handler in self._log_handlers:
                result = handler(params)
                if asyncio.iscoroutine(result):
                    await result
        # Other notifications (resources/updated, subscriptions/*) would be
        # routed to subscription callbacks in a fuller client.

    def on_log_message(self, handler: Callable[[dict[str, Any]], Any]) -> None:
        self._log_handlers.append(handler)
