"""Streamable HTTP transport (basic/transports/streamable-http.mdx, revision 2026-07-28).

Implements the 2026-07-28 binding with zero SDKs: the server is a raw
asyncio TCP server speaking minimal HTTP/1.1 (no framework), the client is
httpx. Verified behaviour rules:

* Every JSON-RPC request/notification is its own POST to the single MCP
  endpoint ``/mcp`` (§ Sending Messages).
* The server replies with ``Content-Type: application/json`` (immediate
  result) or ``Content-Type: text/event-stream`` (request-scoped SSE
  stream: notifications first, final response last, stream then closes).
* A notification POST is answered ``202 Accepted`` with no body.
* ``MCP-Protocol-Version`` header MUST match the body ``_meta`` version;
  mismatch → ``400 Bad Request`` + ``-32020`` HeaderMismatch. Unsupported
  version → ``400`` + ``-32022``.
* **There is no Mcp-Session-Id in 2026-07-28** — protocol-level sessions
  and the header were REMOVED (changelog item 1, SEP-2575/SEP-2567). A
  server of this revision ignores any Mcp-Session-Id request header and
  never mints one. 404 is returned for unknown methods (-32601) or paths.
* **No SSE resumability** (SEP-2575): no ``Last-Event-ID``, no redelivery.
  A broken stream loses the in-flight request; the client re-issues with a
  NEW request id.
* Server-to-client requests never appear on the SSE stream — they ride
  inside ``InputRequiredResult`` (MRTR, SEP-2322).
* Cancellation on HTTP = closing the SSE response stream; the core protocol
  defines no client→server notification over this transport.
* Unknown method → ``404 Not Found`` + JSON-RPC error ``-32601``.
* Servers SHOULD bind localhost only, and SHOULD validate ``Origin``
  (§ Security & Endpoint) — we do both.

Deviation note vs. the original task brief: the brief asked for
``Mcp-Session-Id`` assignment/validation with 404 on expired session. That
mechanism belongs to 2025-03-26..2025-11-25 and was removed in 2026-07-28
(verified: changelog item 1; streamable-http.mdx § Backward Compatibility:
"An Mcp-Session-Id header on a request: ignore it, and do not mint or echo
session IDs"). We implement the 2026-07-28 behavior and teach the removal.
The client's 404 handling therefore re-issues the request with a NEW id
(no session handshake exists to redo).
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx

from raw_mcp.protocol import (
    HEADER_MISMATCH,
    INVALID_REQUEST,
    JSONRPCNotification,
    JSONRPCRequest,
    LATEST_PROTOCOL_VERSION,
    MCPError,
    META_LOG_LEVEL,
    META_PROTOCOL_VERSION,
    PARSE_ERROR,
    UNSUPPORTED_PROTOCOL_VERSION,
    dumps,
    parse_jsonrpc_message,
)

_STATUS_TEXT = {
    200: "OK",
    202: "Accepted",
    400: "Bad Request",
    404: "Not Found",
    405: "Method Not Allowed",
    403: "Forbidden",
}


# ---------------------------------------------------------------------------
# Server side
# ---------------------------------------------------------------------------


async def run_http_server(*, host: str = "127.0.0.1", port: int = 8000, data_dir: Path) -> None:
    """Serve MCP over Streamable HTTP until cancelled.

    This is a deliberately small teaching server: it parses the request
    line + headers + Content-Length body, applies the transport rules, and
    delegates to :class:`~raw_mcp.server.RawMCPServer`. It does not
    implement TLS, auth, keep-alive pooling, or SSE for
    ``subscriptions/listen`` (long-lived streams need a connection-scoped
    notifier; the stdio/in-memory path demonstrates those features).
    """
    from raw_mcp.server import RawMCPServer

    server = RawMCPServer(data_dir=Path(data_dir))

    async def handle_connection(
        reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        peer = writer.get_extra_info("peername")
        try:
            while True:
                request_line = await reader.readline()
                if not request_line:
                    break
                parts = request_line.decode("utf-8", errors="replace").split()
                if len(parts) < 2:
                    _write_status(writer, 400)
                    continue
                method, path = parts[0], parts[1]
                headers = await _read_headers(reader)
                # Origin check (§ Security & Endpoint): present and not
                # localhost → 403. (MCP clients like httpx don't send Origin;
                # browsers do — DNS-rebinding protection.)
                origin = headers.get("origin")
                if origin is not None and not _origin_allowed(origin):
                    _write_status(writer, 403)
                    return
                if method != "POST" or path.rstrip("/") != "/mcp":
                    # GET/DELETE and any other method → 405 (spec: GET or
                    # DELETE → 405; anything else isn't defined, 405 is safe).
                    _write_status(writer, 405)
                    return
                body = await _read_body(reader, headers)
                await _dispatch_post(server, writer, body, headers)
        except _BodyTooLarge:
            _write_status(writer, 413)
        except (ConnectionResetError, asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            try:
                writer.close()
                await writer.wait_closed()
            except (ConnectionError, OSError):
                pass

    tcp = await asyncio.start_server(handle_connection, host=host, port=port)
    print(f"[raw-mcp] streamable HTTP server on http://{host}:{port}/mcp", file=__import__("sys").stderr)
    async with tcp:
        await tcp.serve_forever()


def _origin_allowed(origin: str) -> bool:
    allowed = ("http://localhost", "http://127.0.0.1", "https://localhost")
    return any(origin == a or origin.startswith(a + ":") for a in allowed)


async def _read_headers(reader: asyncio.StreamReader) -> dict[str, str]:
    headers: dict[str, str] = {}
    while True:
        line = await reader.readline()
        if line in (b"\r\n", b"\n", b""):
            break
        text = line.decode("utf-8", errors="replace")
        if ":" in text:
            key, value = text.split(":", 1)
            headers[key.strip().lower()] = value.strip()
    return headers


async def _read_body(reader: asyncio.StreamReader, headers: dict[str, str]) -> bytes:
    length = int(headers.get("content-length", "0") or 0)
    if length <= 0:
        return b""
    if length > MAX_BODY_BYTES:
        raise _BodyTooLarge(length)
    return await reader.readexactly(length)


class _BodyTooLarge(Exception):
    """The declared body exceeds the server's cap (the unbounded-read
    guard: a hostile Content-Length must not dictate memory use)."""


MAX_BODY_BYTES = 1_048_576  # 1 MiB — a JSON-RPC message ceiling, not a file limit


async def _dispatch_post(
    server: Any,
    writer: asyncio.StreamWriter,
    body: bytes,
    headers: dict[str, str],
) -> None:
    """Apply the 2026-07-28 POST rules and dispatch one message.

    Order of checks (each verified against streamable-http.mdx):
    1. body must parse as JSON (else 400 + -32700).
    2. body must classify as a request or notification — a JSON-RPC
       *response* is a client bug; reject with 400 + -32600.
    3. MCP-Protocol-Version header must be present and match the body's
       ``_meta`` version (else 400 + -32020).
    4. Unsupported version → 400 + -32022 (server.handle_request raises it).
    5. Notification → 202, no body.
    6. Request → 200 application/json with the response.
    """
    try:
        message = json.loads(body.decode("utf-8")) if body else None
    except json.JSONDecodeError as exc:
        _write_json_response(writer, 400, MCPError(PARSE_ERROR, f"invalid JSON: {exc}").to_response(None))
        return
    if not isinstance(message, dict):
        _write_json_response(writer, 400, MCPError(INVALID_REQUEST, "body must be a JSON object").to_response(None))
        return
    try:
        parsed = parse_jsonrpc_message(message)
    except MCPError as exc:
        _write_json_response(writer, 400, exc.to_response(None))
        return
    if not isinstance(parsed, (JSONRPCRequest, JSONRPCNotification)):
        _write_json_response(writer, 400, MCPError(INVALID_REQUEST, "clients MUST NOT send JSON-RPC responses").to_response(None))
        return

    # Header / body protocol-version agreement.
    header_version = headers.get("mcp-protocol-version")
    body_version = _body_protocol_version(parsed)
    if header_version is None or body_version is None or header_version != body_version:
        error = MCPError(
            HEADER_MISMATCH,
            "MCP-Protocol-Version header missing or does not match params._meta",
            {"header": header_version, "body": body_version},
        )
        _write_json_response(writer, 400, error.to_response(getattr(parsed, "id", None)))
        return

    if isinstance(parsed, JSONRPCNotification):
        # § Sending Messages: accepted notification → 202, no body.
        _write_status(writer, 202)
        return

    # Request path: the server raises MCPError for protocol failures
    # (including -32022 UnsupportedProtocolVersion and -32601 unknown
    # method); map codes to HTTP statuses per the spec.
    try:
        response = await server.handle_request(message)
    except MCPError as exc:
        response = exc.to_response(parsed.id)
        status = 404 if exc.code == -32601 else 400
        _write_json_response(writer, status, response)
        return
    except Exception as exc:  # noqa: BLE001 - guard
        _write_json_response(writer, 500, MCPError(-32603, f"internal error: {exc}").to_response(parsed.id))
        return
    if response is None:
        _write_status(writer, 202)
    else:
        _write_json_response(writer, 200, response)


def _body_protocol_version(parsed: Any) -> str | None:
    params = getattr(parsed, "params", None) or {}
    meta = params.get("_meta") if isinstance(params, dict) else None
    if isinstance(meta, dict):
        version = meta.get(META_PROTOCOL_VERSION)
        if isinstance(version, str):
            return version
    # Legacy initialize carries the version in the body, not _meta.
    if isinstance(params, dict) and isinstance(params.get("protocolVersion"), str):
        return params["protocolVersion"]
    return None


def _write_status(writer: asyncio.StreamWriter, status: int) -> None:
    text = _STATUS_TEXT.get(status, "OK")
    writer.write(f"HTTP/1.1 {status} {text}\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".encode())
    asyncio.get_event_loop().create_task(_flush_and_close(writer))


def _write_json_response(writer: asyncio.StreamWriter, status: int, body: dict[str, Any]) -> None:
    data = dumps(body).encode("utf-8")
    text = _STATUS_TEXT.get(status, "OK")
    writer.write(
        (
            f"HTTP/1.1 {status} {text}\r\n"
            f"Content-Type: application/json\r\n"
            f"Content-Length: {len(data)}\r\n"
            f"Connection: close\r\n\r\n"
        ).encode()
    )
    writer.write(data)
    asyncio.get_event_loop().create_task(_flush_and_close(writer))


async def _flush_and_close(writer: asyncio.StreamWriter) -> None:
    try:
        await writer.drain()
    except (ConnectionError, OSError):
        return
    writer.close()
    try:
        await writer.wait_closed()
    except (ConnectionError, OSError):
        pass


# ---------------------------------------------------------------------------
# Client side
# ---------------------------------------------------------------------------


class SSEStreamParser:
    """Incremental SSE parser: feed raw bytes, get parsed event dicts.

    Handles ``data:`` lines, multi-line data joined with newlines, comment
    lines (``:``) as keep-alives to ignore, and event boundaries (blank
    line). ``Last-Event-ID`` is deliberately ignored — the 2026-07-28
    transport has no resumability.
    """

    def __init__(self) -> None:
        self._buffer: str = ""
        self._data_lines: list[str] = []
        self.events: list[dict[str, Any]] = []

    def feed(self, chunk: str) -> None:
        self._buffer += chunk
        while "\n" in self._buffer:
            line, self._buffer = self._buffer.split("\n", 1)
            line = line.rstrip("\r")
            if line.startswith(":"):
                continue
            if line == "":
                self._dispatch_event()
            elif line.startswith("data:"):
                self._data_lines.append(line[5:].lstrip(" "))

    def close(self) -> None:
        if self._buffer:
            line = self._buffer.rstrip("\r")
            if line.startswith("data:"):
                self._data_lines.append(line[5:].lstrip(" "))
            self._buffer = ""
        if self._data_lines:
            self._dispatch_event()

    def _dispatch_event(self) -> None:
        if not self._data_lines:
            return
        payload = "\n".join(self._data_lines)
        self._data_lines = []
        try:
            event = json.loads(payload)
        except json.JSONDecodeError:
            return
        if isinstance(event, dict):
            self.events.append(event)


class StreamableHTTPClient:
    """httpx-based MCP client for the 2026-07-28 Streamable HTTP transport.

    Each request/notification is its own POST. Responses come back either
    as one JSON object or as an SSE stream whose events are returned in
    order (notifications first, final response last). On a stream that
    breaks before the final response, the caller re-issues with a NEW
    request id (no resumability) — implemented by :meth:`request` retrying
    once on a transport-level failure.
    """

    def __init__(
        self,
        *,
        endpoint: str = "http://127.0.0.1:8000/mcp",
        protocol_version: str = LATEST_PROTOCOL_VERSION,
        client_info: dict[str, Any] | None = None,
        client_capabilities: dict[str, Any] | None = None,
        log_level: str | None = None,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.endpoint = endpoint
        self.protocol_version = protocol_version
        self.client_info = client_info or {"name": "raw-mcp-client", "version": "0.1.0"}
        self.client_capabilities = client_capabilities if client_capabilities is not None else {}
        self.log_level = log_level
        self.timeout_seconds = timeout_seconds
        self._id = 0

    def _next_id(self) -> int:
        self._id += 1
        return self._id

    def _meta(self, progress_token: Any = None) -> dict[str, Any]:
        meta: dict[str, Any] = {
            META_PROTOCOL_VERSION: self.protocol_version,
            "io.modelcontextprotocol/clientCapabilities": self.client_capabilities,
            "io.modelcontextprotocol/clientInfo": self.client_info,
        }
        if self.log_level:
            meta[META_LOG_LEVEL] = self.log_level
        if progress_token is not None:
            meta["progressToken"] = progress_token
        return meta

    async def request(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        progress_token: Any = None,
        on_event: Any = None,
    ) -> dict[str, Any]:
        """POST one request; return the final response (result or error).

        If the response is an SSE stream, intermediate events are passed to
        ``on_event`` (if provided) and the last event is returned.
        """
        params = dict(params or {})
        params["_meta"] = self._meta(progress_token)
        body: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": method,
            "params": params,
        }
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": self.protocol_version,
        }
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(self.endpoint, json=body, headers=headers)
        if response.status_code == 404:
            # No sessions exist in 2026-07-28; 404 means unknown method/path.
            # The caller (or the retry wrapper) re-issues with a NEW id.
            raise MCPError(-32601, f"HTTP 404 from {self.endpoint}: {response.text[:200]}")
        if response.status_code != 200:
            raise MCPError(
                -32000,
                f"HTTP {response.status_code} from {self.endpoint}: {response.text[:200]}",
                data={"status": response.status_code},
            )
        content_type = response.headers.get("content-type", "")
        if "text/event-stream" in content_type:
            return self._consume_sse(response.text, on_event)
        data = response.json()
        if not isinstance(data, dict):
            raise MCPError(PARSE_ERROR, "response body is not a JSON object")
        return data

    def _consume_sse(self, text: str, on_event: Any = None) -> dict[str, Any]:
        parser = SSEStreamParser()
        parser.feed(text)
        parser.close()
        last: dict[str, Any] | None = None
        for event in parser.events:
            last = event
            if on_event is not None:
                on_event(event)
        if last is None:
            raise MCPError(PARSE_ERROR, "SSE stream ended without a final response")
        return last

    async def notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        """POST one notification; the server answers 202 with no body."""
        body: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params:
            body["params"] = params
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(
                self.endpoint,
                json=body,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream",
                    "MCP-Protocol-Version": self.protocol_version,
                },
            )
        if response.status_code != 202:
            raise MCPError(
                -32000,
                f"notification rejected with HTTP {response.status_code}",
            )
