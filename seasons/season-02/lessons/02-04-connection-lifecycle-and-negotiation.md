# Chapter 02-04 — Connection Lifecycle and Negotiation (2026-07-28 Model)

```yaml
chapter_code: "02-04"
title: "Connection Lifecycle and Negotiation: Per-Request Model, Discovery, Dual-Era Interop"
season: "Season 02 — MCP Architecture and Official Specifications"
estimated_time: "5–6 hours"
prerequisites:
  - "Chapters 02-01..02-03 (revision timeline; roles; message layer with _meta and resultType)"
  - "Season 01: 01-06-python-asyncio-engineering (subprocess/async patterns)"
spec_revision: "2026-07-28 (primary); 2025-11-25 legacy initialize path taught for interop"
exercise_file: "exercises/exercise-02-04.md"
quiz_file: "assessments/season-02/quizzes/quiz-02-04.md"
```

## 1. Chapter Introduction

Ask any SRE what a protocol's "lifecycle" costs them, and the answer involves session affinity, connection pools, reconnect storms, and version-skew incidents during rolling deploys. MCP's `2026-07-28` revision takes that pain seriously: it deleted the protocol's connection lifecycle. The versioning page states it in the second sentence: "There is no negotiation handshake. Every request carries its protocol version, and the server accepts or rejects each request independently" (spec: *Versioning and Compatibility*, revision `2026-07-28`).

That deletion is the headline of this chapter. In the modern model, "connecting" is just: send a request with a complete `_meta` (protocol version, client capabilities, optionally client identity). Optionally, first send `server/discover` to learn what the server speaks. If your version is unsupported, you get `-32022` `UnsupportedProtocolVersionError` with a `supported` list, and you retry. There is no session state, no initialized notification, nothing to tear down.

But "deleted" is not "irrelevant." The world still runs servers written against `2025-11-25` and earlier, which *do* have an `initialize` handshake and connection-scoped sessions. The spec's own answer is the **dual-era** implementation: "A server that wishes to support both legacy clients (which expect an `initialize` handshake) and modern clients (which use per-request metadata) **MAY** implement both behaviors" (versioning page, § Backward Compatibility). This chapter teaches both sides of that seam in full — the modern negotiation flow, the legacy handshake as the interop path, and the detection mechanics that decide which path to take — and then makes you build a modern `server/discover`-capable server and a dual-mode client, both in raw JSON-RPC.

This is where Season 02 stops being reading and starts being running code.

**Sources used in this chapter** (local corpus, verified 2026-12-19): `basic__versioning.mdx`, `server__discover.mdx`, `basic__index.mdx` (§ `_meta`, § Statelessness), `basic__transports__stdio.mdx`, `basic__transports__streamable-http.mdx` (§ Backward Compatibility, § Protocol Version Header), `basic__transports__index.mdx`, `schema.ts`, `changelog.mdx`.

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **Implement the 2026-07-28 negotiation flow**: required `_meta` on every request, `server/discover`, `-32022` with `data.supported`, client retry with a mutually supported version.
2. **Distinguish modern / legacy / dual-era** using the spec's terminology and reproduce its compatibility matrix.
3. **Implement era detection**: stdio probe with `server/discover` (three outcomes); HTTP modern-first with `400` body inspection; era caching per server process/origin.
4. **Implement the legacy `initialize` handshake** (`2025-11-25` and earlier: `initialize` request carrying protocol version, capabilities, and client info; server response with its capabilities and identity; `notifications/initialized` completing the handshake) as the interop path.
5. **Negotiate extensions** via the `extensions` field of capabilities on both sides.
6. **Manage shutdown** correctly: stdio close-input → wait → escalate; HTTP stream closure; subscription graceful closure; re-establishment rules after restart.
7. **Build** a dual-mode server and a dual-mode client in raw JSON-RPC, and verify them against the compatibility matrix in pytest.

## 3. Prerequisites

- **Chapters 02-01 through 02-03** of this season — especially the message models (`_meta` required fields, `resultType`, error codes).
- **Season 01 artifacts**: asyncio subprocess handling (`seasons/season-01/lessons/01-06-python-asyncio-engineering.md`) and your JSON-RPC dispatcher (`01-03-json-rpc-2-0.md`).
- **Software**: Python 3.12, `pydantic` v2, `pytest`. No MCP SDKs.

## 4. Theory: Detailed Explanation

### 4.1 The modern (2026-07-28) lifecycle: there isn't one

The word "connection" survives only as a transport concept. Protocol-wise:

- **Every request is self-negotiating.** `params._meta` carries `io.modelcontextprotocol/protocolVersion` (required), `io.modelcontextprotocol/clientCapabilities` (required), and `io.modelcontextprotocol/clientInfo` (optional; clients **SHOULD** include it). Servers **MUST NOT** rely on prior requests for context (spec: *Base Protocol / Overview*, § `_meta` / § Statelessness).
- **Discovery is an RPC, not a handshake.** "Servers **MUST** implement [`server/discover`]. Clients **MAY** call it before sending any other requests to learn the server's supported versions up front, but are not required to: a client is free to invoke any RPC inline and handle `UnsupportedProtocolVersionError` if its preferred version is not supported" (versioning page, § Protocol Version Negotiation).
- **Rejection is per-request.** Unknown or unsupported version ⇒ the server **MUST** respond with `UnsupportedProtocolVersionError` (`-32022`) listing the versions it supports. The client **SHOULD** select a mutually supported version and retry, or surface an error if none exists.
- **Missing required `_meta`** ⇒ malformed: reject with `-32602`; on HTTP, status **MUST** be `400 Bad Request` (base protocol page, § Per-request protocol fields).

On Streamable HTTP, the version is mirrored into the `MCP-Protocol-Version` header on every POST, and "the header value **MUST** match the `io.modelcontextprotocol/protocolVersion` field carried in the request body's `_meta`. If the values do not match, the server **MUST** reject the request with `400 Bad Request` and a `HeaderMismatch` JSON-RPC error" (`-32020`) (streamable HTTP page, § Protocol Version Header). Unknown method on HTTP ⇒ `404` with `-32601` in the body.

### 4.2 `server/discover` in detail

The request carries no body parameters beyond `_meta`. The result (discover page, `2026-07-28`):

- `supportedVersions`: protocol versions the server supports; the client should choose one for subsequent requests.
- `capabilities`: the server's capability object (tools/resources/prompts, plus `extensions`).
- `_meta['io.modelcontextprotocol/serverInfo']`: name + version; servers **SHOULD** include it; it is self-reported, "not verified by the protocol … Clients **SHOULD NOT** use it to change their behavior, and **SHOULD NOT** rely on it for security decisions."
- `instructions`: optional natural-language guidance for LLMs on using the server.
- Caching hints: the operation supports caching; the example shows `ttlMs` and `cacheScope`.

When to call it (discover page, § When to Call): it is optional, but useful (1) to present server identity/capabilities in one round trip instead of probing `tools/list`, `prompts/list`, `resources/list` separately, and (2) as the **stdio backward-compatibility probe** — "On stdio, there is no per-request HTTP status code to drive fallback. A client that supports both modern and legacy servers **SHOULD** send `server/discover` first."

### 4.3 Extension negotiation

Extensions ride the capabilities objects on both sides (versioning page, § Extension Negotiation):

- Client: `io.modelcontextprotocol/clientCapabilities` → `extensions` map, e.g. `{"io.modelcontextprotocol/ui": {"mimeTypes": ["text/html;profile=mcp-app"]}}`.
- Server: `server/discover` result → `capabilities.extensions` map, e.g. `{"io.modelcontextprotocol/tasks": {}}`.
- Identifiers **MUST** follow the `_meta` key naming rules with a mandatory prefix; an empty settings object means support with no settings.
- Mismatch policy: "If one party supports an extension but the other does not, the supporting party **MUST** either revert to core protocol behavior or reject the request with an appropriate error. Extensions **SHOULD** document their expected fallback behavior."

### 4.4 Terminology: modern, legacy, dual-era

The versioning page fixes vocabulary for the whole season:

- **Modern** — versions that convey version, identity, and capabilities as per-request metadata (`2026-07-28` and later).
- **Legacy** — versions that establish a session with an `initialize` handshake (`2025-11-25` and earlier).
- **Dual-era** — an implementation supporting both.

### 4.5 The legacy `initialize` handshake (2025-11-25 and earlier)

Taught as the interop path. In legacy revisions, the client opened the connection by sending an `initialize` request carrying the requested protocol version, its capabilities, and its client info; the server answered with the negotiated protocol version, its own capabilities, and its identity; the client then sent the `notifications/initialized` notification, completing the handshake. From that point the negotiated state applied to the whole session — connection-scoped capabilities, connection-scoped version. The `2026-07-28` changelog records the removal: "Make MCP stateless: remove the `initialize`/`notifications/initialized` handshake" (SEP-2575).

Two interop rules from the modern spec that bind dual-era implementations:

- A server that supports only modern versions **SHOULD** name the protocol versions it supports in any error it returns to an `initialize` request — "legacy clients have no fall-forward mechanism, and this message may be the only diagnostic they can surface to users" (versioning page, § Backward Compatibility).
- A dual-era server selects behavior from how the client opens: "A request carrying modern per-request `_meta` is served statelessly according to this revision. An `initialize` request selects legacy semantics, scoped to the stdio process (stdio) or the session (HTTP)." A dual-era server **MAY** serve both eras concurrently on the same endpoint or process.

### 4.6 Era detection mechanics

**stdio** (stdio page, § Backward Compatibility): a dual-capable client **SHOULD** probe with `server/discover`, setting its preferred modern version in `_meta`. Three outcomes:

1. `DiscoverResult` returns ⇒ server is modern; select a mutually supported version from `supportedVersions` and continue.
2. A *recognized modern* JSON-RPC error (e.g. `UnsupportedProtocolVersionError`) returns ⇒ server is modern but not at your version; use its `supported` list; do **not** fall back to `initialize`.
3. Any other error, or no response within a reasonable timeout ⇒ legacy; fall back to `initialize`.

"The fallback **MUST NOT** be keyed to one specific error code: legacy servers respond to unknown pre-`initialize` requests with implementation-defined errors (commonly `-32601` or `-32602`) or not at all." Even modern-only clients benefit from probing: "some legacy servers do not validate that a request arrives after `initialize` and would process an era-ambiguous method (such as `tools/call`) under legacy semantics. Probing yields a deterministic failure instead."

**Streamable HTTP** (streamable HTTP page, § Backward Compatibility): attempt a modern request first. On `400 Bad Request`, inspect the response body *before* falling back — modern servers also use `400` for `UnsupportedProtocolVersionError`, `MissingRequiredClientCapabilityError`, and header-validation failures. Recognized modern error in the body ⇒ modern server (retry/correct); empty or unrecognized body ⇒ fall back to `initialize`.

**Era caching**: "The era determination is a property of the server, not of an individual request. Clients **SHOULD** cache the result for the lifetime of the server process (stdio) or origin (HTTP), and **MAY** persist it across restarts of the same server configuration, re-probing if the cached assumption later fails."

**The compatibility matrix** (versioning page) — the outcomes this chapter's code reproduces:

| Client | Server | Outcome |
|---|---|---|
| Modern | Modern | Works; discover optional; `-32022` → retry with supported version |
| Modern | Legacy | **Fails**; on stdio, probe first to fail deterministically |
| Modern | Dual-era | Works; server serves statelessly per that version |
| Dual-era | Modern | Works; probe returns `DiscoverResult` (or `-32022`); client stays modern |
| Dual-era | Legacy | Works; probe fails/times out (stdio) or `4xx` w/o modern body (HTTP) → fall back to `initialize` |
| Dual-era | Dual-era | Works; mutually supported modern version wins |
| Legacy | Modern | **Fails**; server rejects `initialize` (unknown method, no `_meta`); legacy clients have no fall-forward |
| Legacy | Dual-era | Works; server answers `initialize`, serves legacy revision |
| Legacy | Legacy | Works per legacy revision; out of scope |

### 4.7 Shutdown and teardown

**stdio** (stdio page, § Shutdown): the client **SHOULD** (1) close the input stream to the child process, (2) wait for the server to exit, (3) if it does not exit within a reasonable time, forcibly terminate — on POSIX escalating from `SIGTERM` to `SIGKILL`. Servers **SHOULD** exit promptly when stdin closes or reads return EOF ("the primary graceful-shutdown signal and the only portable one"). A server **MAY** initiate shutdown by closing its output stream and exiting.

**Unexpected termination**: the client **SHOULD** restart the server; because the protocol is stateless, in-flight requests are simply lost and can be retried against the fresh process — but active `subscriptions/listen` streams must be re-established; the server holds no subscription state across reconnections (stdio page, § Unexpected Termination; subscriptions page, § Cancellation).

**Subscriptions closure**: when the *server* ends a subscription on its own initiative, it **SHOULD** respond to the original `subscriptions/listen` request with a completion result (graceful closure) before closing the stream; a transport drop without it signals an unexpected disconnect (subscriptions page, § Graceful Closure).

**HTTP**: closing the SSE response stream **MUST** be treated by the server as cancellation of that request (streamable HTTP page, § Cancellation) — this replaces the `notifications/cancelled` message on HTTP, which is stdio-only in core.

## 5. Fundamental Concepts

1. **No handshake** — every request self-negotiates via `_meta`.
2. **`server/discover`** — the only mandatory RPC; optional for clients to call.
3. **`-32022` with `supported`** — the version-negotiation payload and retry trigger.
4. **`MCP-Protocol-Version` header** — must match body `_meta` on HTTP; mismatch ⇒ `400` + `-32020`.
5. **Modern / legacy / dual-era** — the interop vocabulary.
6. **stdio probe** — `server/discover` first; three outcomes; fallback not keyed to one code.
7. **HTTP era detection** — modern request first; inspect `400` body before falling back.
8. **Era caching** — per server process/origin, persistable, re-probe on failure.
9. **Extension maps** — `capabilities.extensions` on both sides; fallback-or-reject on mismatch.
10. **Shutdown escalation** — close stdin, wait, SIGTERM→SIGKILL; subscriptions need re-establishment.

## 6. Technical Architecture

The dual-era state machine a client runs before first real use:

```
                      ┌─────────────────────────────┐
                      │  state: UNKNOWN era         │
                      └──────────────┬──────────────┘
                                     │  (stdio: server/discover probe)
                                     │  (HTTP: modern request first)
              ┌──────────────────────┼───────────────────────────┐
              ▼                      ▼                           ▼
     DiscoverResult /          recognized modern           other error /
     2xx modern response       error (-32022/-32021/       timeout
              │                -32020 in 400 body)                │
              ▼                      │                           ▼
     pick version from        retry w/ supported          LEGACY: initialize
     supportedVersions ──────► version (stay modern)      handshake, session-
              │                      │                    scoped semantics
              ▼                      ▼                           │
        ┌─────────────────────────────────────────┐                │
        │ MODERN: every request carries _meta     │                │
        │ (protocolVersion, clientCapabilities,   │                │
        │  clientInfo) — stateless dispatch       │                │
        └─────────────────────────────────────────┘                │
                                     │                             │
                                     ▼                             ▼
                          cache era (per process/origin), route all traffic accordingly
```

Server-side, a dual-era server branches on the *first* message it sees: modern `_meta`-bearing requests take the stateless path; an `initialize` request flips the connection into legacy semantics for its lifetime (stdio process or HTTP session).

## 7. Internal Execution Details

**Modern negotiation, request by request:**

1. Client builds request; `_meta` must include `protocolVersion` + `clientCapabilities` (pydantic-enforced — Chapter 02-03 models).
2. (Optional) client previously cached a `DiscoverResult`; it pins `protocol_version = first_common(client_preferred, server.supportedVersions)`.
3. Server validates: `_meta` present (else `-32602`), version supported (else `-32022` with `data = {supported, requested}`), capabilities sufficient for the method (else `-32021`).
4. On `-32022`, the client **SHOULD** pick from `data.supported`, cache it, and retry *the same logical request* (new ID — it is a new request) with the corrected version.

**The stdio probe, concretely:**

1. Spawn subprocess (`asyncio.create_subprocess_exec`), wire stdin/stdout.
2. Write one line: `server/discover` request with `_meta` set to preferred modern version.
3. Await the next line with a timeout (e.g. 2–5 s):
   - `DiscoverResult` ⇒ modern; also parse `capabilities`, `instructions`, `ttlMs`.
   - JSON-RPC *error* — classify: if code is `-32022` (or other recognized modern codes `-32021`/`-32020`) ⇒ modern, wrong version; retry with `data.supported`. Any other code ⇒ legacy.
   - Timeout/EOF/garbage ⇒ legacy.
4. Cache the era. Legacy path: send `initialize` (legacy shape), await the response, send `notifications/initialized`, then operate session-scoped.

**HTTP variant:** POST a modern request with `Accept: application/json, text/event-stream`, `MCP-Protocol-Version` header matching `_meta`, and required `Mcp-Method` (+ `Mcp-Name` where applicable). On `400`, read the body: a JSON-RPC error with a spec-reserved code ⇒ modern; anything else ⇒ legacy fallback. On `404` with a `-32601` body ⇒ modern server, unknown method (distinct from a legacy HTTP+SSE server's plain `404`, per the streamable HTTP page).

**Shutdown walk-through (stdio):** `process.stdin.close()`; `await process.wait()` with a `wait_for` timeout; on timeout `process.terminate()` (SIGTERM), wait again, finally `process.kill()` (SIGKILL). Drain and log stderr before reaping. Mark the era cache "stale" so the next spawn re-probes.

## 8. Diagrams

**Modern version negotiation with retry (mermaid-equivalent from the versioning page):**

```
Client                                   Server (modern)
  │  request (_meta: protocolVersion=V)     │
  │────────────────────────────────────────►│
  │                                          ├─ V supported? ── yes ─► result
  │◄─────────────────────────────────────────│ result (resultType:"complete")
  │  ...                                     │
  │  request (_meta: protocolVersion=W)      │  no:
  │────────────────────────────────────────►│
  │◄─────────────────────────────────────────│ error -32022
  │                                           │   data:{supported:[V,...], requested:W}
  │  retry SAME RPC, new id, version=V        │
  │────────────────────────────────────────►│
  │◄─────────────────────────────────────────│ result
```

**Dual-era server branch:**

```
                first message on connection
                            │
             ┌──────────────┴────────────────┐
             ▼                              ▼
   method == "initialize"          params._meta has
   (legacy shape)                  protocolVersion+clientCapabilities
             │                              │
             ▼                              ▼
   LEGACY MODE: session state      MODERN MODE: stateless,
   (capabilities, version cached)  per-request validation,
   until process/session ends      -32022/-32101-style errors
```

**Shutdown ladder (stdio):**

```
close stdin ──► await exit ──timeout──► SIGTERM ──timeout──► SIGKILL ──► reap
     (server SHOULD exit on EOF)        (graceful)          (last resort)
     mark era cache stale; re-probe on next spawn;
     re-send subscriptions/listen after restart.
```

## 9. Code Examples

Python 3.12, pydantic v2, raw JSON-RPC over an in-process asyncio channel (the same framing you would put on a subprocess's stdin/stdout — Chapter 02-03's models reused).

### 9.1 A modern, dual-era server

```python
"""lifecycle_server.py — raw-JSON-RPC MCP server: modern discover + legacy initialize.

Implements (spec: Server Features / Discovery + Versioning and Compatibility,
revision 2026-07-28):
  - server/discover (MUST implement): supportedVersions, capabilities, serverInfo
  - per-request _meta validation: -32602 malformed, -32022 unsupported version
  - legacy initialize handshake (2025-11-25 semantics) for dual-era interop
  - tools/list + tools/call with resultType-carrying results
"""
from __future__ import annotations

import asyncio
import json
from typing import Any

from mcp_messages import (
    INVALID_PARAMS, UNSUPPORTED_PROTOCOL_VERSION, PV, CC,
    Implementation, MCPNotification, MCPRequest,
)

MODERN = "2026-07-28"
LEGACY = "2025-11-25"


class LifecycleServer:
    def __init__(self) -> None:
        self.server_info = Implementation(name="infra-server", version="2.3.0")
        self.supported = (MODERN, LEGACY)
        self.capabilities: dict[str, Any] = {
            "tools": {"listChanged": True},
            "resources": {"listChanged": True},
            "extensions": {"io.modelcontextprotocol/tasks": {}},
        }
        self.tools = [
            {"name": "drain_node", "description": "Drain a k8s node",
             "inputSchema": {"type": "object", "properties": {"node": {"type": "string"}},
                             "required": ["node"]}},
        ]
        self.legacy_session: dict[str, Any] | None = None  # set only in legacy mode

    async def handle(self, raw: str) -> str | None:
        """Route one wire message. Returns the response line, or None for
        notifications (which MUST NOT be answered)."""
        value = json.loads(raw)
        if "method" not in value:
            return raw  # responses to server-initiated traffic: not used here
        method: str = value["method"]
        if "id" not in value:
            return await self._handle_notification(MCPNotification.model_validate(value))
        request = MCPRequest.model_validate(value)
        return self._serialize(await self._handle_request(request))

    # --- era selection ----------------------------------------------------

    async def _handle_request(self, request: MCPRequest) -> dict[str, Any]:
        if request.method == "initialize":
            return self._legacy_initialize(request)
        meta = self._validate_meta(request)
        if isinstance(meta, dict):  # error response
            return meta
        handlers = {
            "server/discover": self._discover,
            "tools/list": self._tools_list,
            "tools/call": self._tools_call,
        }
        handler = handlers.get(request.method)
        if handler is None:
            return self._error(request.id, -32601, f"Method not found: {request.method}")
        return await handler(request)

    def _validate_meta(self, request: MCPRequest) -> dict[str, Any] | RequestMeta:
        if request.params is None:
            return self._error(request.id, INVALID_PARAMS, "params._meta is required")
        meta = request.params._meta
        if meta is None:
            return self._error(request.id, INVALID_PARAMS, "params._meta is required")
        if meta.protocol_version not in self.supported:
            return self._error(
                request.id, UNSUPPORTED_PROTOCOL_VERSION, "Unsupported protocol version",
                data={"supported": list(self.supported), "requested": meta.protocol_version},
            )
        return meta

    # --- modern methods ----------------------------------------------------

    async def _discover(self, request: MCPRequest) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0", "id": request.id,
            "result": {
                "resultType": "complete",
                "supportedVersions": list(self.supported),
                "capabilities": self.capabilities,
                "instructions": "Infra utilities. Prefer drain_node before reboot_tool.",
                "_meta": {"io.modelcontextprotocol/serverInfo": self.server_info.model_dump()},
                "ttlMs": 3_600_000,
                "cacheScope": "public",
            },
        }

    async def _tools_list(self, request: MCPRequest) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0", "id": request.id,
            "result": {
                "resultType": "complete", "tools": self.tools,
                "ttlMs": 300_000, "cacheScope": "public",
                "_meta": {"io.modelcontextprotocol/serverInfo": self.server_info.model_dump()},
            },
        }

    async def _tools_call(self, request: MCPRequest) -> dict[str, Any]:
        name = request.params.model_dump().get("name", "") if request.params else ""
        if name != "drain_node":
            return self._error(request.id, -32602, f"Unknown tool: {name}")
        args = (request.params.model_dump() if request.params else {}).get("arguments", {})
        node = args.get("node", "?")
        return {
            "jsonrpc": "2.0", "id": request.id,
            "result": {
                "resultType": "complete",
                "content": [{"type": "text", "text": f"drained {node}"}],
                "isError": False,
            },
        }

    # --- legacy path -------------------------------------------------------

    def _legacy_initialize(self, request: MCPRequest) -> dict[str, Any]:
        """2025-11-25 semantics: negotiate once, session-scoped thereafter."""
        params = request.params.model_dump(by_alias=True) if request.params else {}
        requested = params.get("protocolVersion", LEGACY)
        negotiated = requested if requested in self.supported else LEGACY
        self.legacy_session = {
            "protocolVersion": negotiated,
            "clientCapabilities": params.get("capabilities", {}),
            "clientInfo": params.get("clientInfo"),
        }
        return {
            "jsonrpc": "2.0", "id": request.id,
            "result": {
                "protocolVersion": negotiated,
                "capabilities": self.capabilities,
                "serverInfo": self.server_info.model_dump(),
                "instructions": "Infra utilities (legacy session mode).",
            },
        }

    async def _handle_notification(self, notification: MCPNotification) -> None:
        if notification.method == "notifications/initialized":
            # Legacy handshake completion marker; session already recorded.
            return None
        return None  # log-and-drop for unknown notifications

    # --- helpers -------------------------------------------------------------

    def _error(self, request_id: Any, code: int, message: str, data: Any = None) -> dict[str, Any]:
        error: dict[str, Any] = {"code": code, "message": message}
        if data is not None:
            error["data"] = data
        return {"jsonrpc": "2.0", "id": request_id, "error": error}

    @staticmethod
    def _serialize(response: dict[str, Any]) -> str:
        return json.dumps(response, separators=(",", ":"))


from mcp_messages import RequestMeta  # noqa: E402  (kept at bottom for the type hint)
```

### 9.2 A dual-mode client with era detection

```python
"""dual_mode_client.py — raw-JSON-RPC MCP client: probe, negotiate, fall back.

Implements (spec: Versioning and Compatibility + stdio Backward Compatibility,
revision 2026-07-28):
  - stdio-style probe: server/discover first (SHOULD for dual-mode clients)
  - three probe outcomes: DiscoverResult / recognized modern error / other→legacy
  - -32022 retry with a mutually supported version
  - legacy initialize handshake + notifications/initialized
  - era caching per server (process/origin)
"""
from __future__ import annotations

import asyncio
import itertools
import json
import time
from typing import Any, Protocol

MODERN = "2026-07-28"
PV = "io.modelcontextprotocol/protocolVersion"
CI = "io.modelcontextprotocol/clientInfo"
CC = "io.modelcontextprotocol/clientCapabilities"
MODERN_ERROR_CODES = {-32020, -32021, -32022}


class Channel(Protocol):
    """One request in, one line out — mirrors a subprocess stdio pipe."""

    async def send(self, raw: str) -> None: ...
    async def recv(self) -> str: ...


class Era:
    MODERN = "modern"
    LEGACY = "legacy"

    def __init__(self, kind: str, supported: tuple[str, ...] = ()) -> None:
        self.kind = kind
        self.supported = supported
        self.detected_at = time.monotonic()

    def choose_version(self, preferred: tuple[str, ...]) -> str:
        for version in preferred:
            if not self.supported or version in self.supported:
                return version
        return self.supported[-1] if self.supported else preferred[-1]


class DualModeClient:
    def __init__(self, channel: Channel, name: str = "ops-host", version: str = "1.0.0") -> None:
        self._channel = channel
        self._client_info = {"name": name, "version": version}
        self._ids = itertools.count(1)
        self.era: Era | None = None
        self.negotiated_version: str = MODERN

    def _next_id(self) -> int:
        return next(self._ids)

    def _modern_request(self, method: str, params: dict[str, Any] | None = None) -> str:
        body_params: dict[str, Any] = dict(params or {})
        body_params["_meta"] = {
            PV: self.negotiated_version,
            CI: self._client_info,
            CC: {},
        }
        return json.dumps({"jsonrpc": "2.0", "id": self._next_id(), "method": method,
                           "params": body_params}, separators=(",", ":"))

    # --- era detection (the stdio probe) -----------------------------------

    async def detect_era(self, timeout: float = 2.0) -> Era:
        probe = self._modern_request("server/discover")
        await self._channel.send(probe)
        try:
            reply = json.loads(await asyncio.wait_for(self._channel.recv(), timeout))
        except (asyncio.TimeoutError, json.JSONDecodeError):
            self.era = Era(Era.LEGACY)
            return self.era

        if "result" in reply:  # DiscoverResult ⇒ modern
            result = reply["result"]
            supported = tuple(result.get("supportedVersions", ()))
            self.era = Era(Era.MODERN, supported)
        elif "error" in reply and reply["error"]["code"] in MODERN_ERROR_CODES:
            # Recognized modern error ⇒ modern server, wrong version.
            data = reply["error"].get("data") or {}
            self.era = Era(Era.MODERN, tuple(data.get("supported", ())))
        else:
            # Any other error ⇒ legacy (fallback MUST NOT key on one code).
            self.era = Era(Era.LEGACY)
        return self.era

    # --- modern path ---------------------------------------------------------

    async def call(self, method: str, params: dict[str, Any] | None = None,
                   max_version_retries: int = 1) -> dict[str, Any]:
        if self.era is None:
            await self.detect_era()
        if self.era and self.era.kind == Era.LEGACY:
            return await self._legacy_call(method, params or {})

        raw = self._modern_request(method, params)
        await self._channel.send(raw)
        reply = json.loads(await self._channel.recv())
        error = reply.get("error")
        if error and error.get("code") == -32022 and max_version_retries > 0:
            supported = tuple((error.get("data") or {}).get("supported", ()))
            self.negotiated_version = supported[0] if supported else MODERN
            return await self.call(method, params, max_version_retries - 1)
        return reply

    # --- legacy path -----------------------------------------------------------

    async def _legacy_call(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        await self._initialize_legacy()
        payload: dict[str, Any] = dict(params)
        raw = json.dumps({"jsonrpc": "2.0", "id": self._next_id(), "method": method,
                          "params": payload}, separators=(",", ":"))
        await self._channel.send(raw)
        return json.loads(await self._channel.recv())

    async def _initialize_legacy(self) -> dict[str, Any]:
        raw = json.dumps({
            "jsonrpc": "2.0", "id": self._next_id(), "method": "initialize",
            "params": {
                "protocolVersion": "2025-11-25",
                "capabilities": {},
                "clientInfo": self._client_info,
            },
        }, separators=(",", ":"))
        await self._channel.send(raw)
        reply = json.loads(await self._channel.recv())
        if "result" in reply:
            self.negotiated_version = reply["result"].get("protocolVersion", "2025-11-25")
            initialized = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
            await self._channel.send(initialized)
        return reply
```

### 9.3 Verifying the compatibility matrix (pytest)

```python
"""test_lifecycle.py — reproduce the spec's compatibility-matrix outcomes."""
from __future__ import annotations

import asyncio
import json

import pytest

from dual_mode_client import DualModeClient
from lifecycle_server import LifecycleServer, MODERN, LEGACY


class InProcessChannel:
    """Single-request/response pipe against LifecycleServer (framing-accurate:
    one newline-delimited JSON message per exchange, like stdio)."""

    def __init__(self, server: LifecycleServer) -> None:
        self._server = server
        self.pending: list[str] = []

    async def send(self, raw: str) -> None:
        self.pending.append(raw)

    async def recv(self) -> str:
        raw = self.pending.pop(0)
        return await self._server.handle(raw)


class LegacyOnlyServer(LifecycleServer):
    """Simulates a pre-2026-07-28 server: rejects modern requests with an
    implementation-defined error (not a recognized modern code)."""

    async def handle(self, raw: str) -> str | None:
        value = json.loads(raw)
        if value.get("method") and "id" in value and value.get("method") != "initialize":
            return json.dumps({
                "jsonrpc": "2.0", "id": value["id"],
                "error": {"code": -32601, "message": "Must initialize first"},
            })
        return await super().handle(raw)


@pytest.mark.asyncio
async def test_modern_client_modern_server_works() -> None:
    client = DualModeClient(InProcessChannel(LifecycleServer()))
    era = await client.detect_era()
    assert era.kind == "modern"
    assert MODERN in era.supported
    reply = await client.call("tools/list")
    assert reply["result"]["resultType"] == "complete"
    assert any(t["name"] == "drain_node" for t in reply["result"]["tools"])


@pytest.mark.asyncio
async def test_dual_mode_client_legacy_server_falls_back() -> None:
    client = DualModeClient(InProcessChannel(LegacyOnlyServer()))
    era = await client.detect_era()
    assert era.kind == "legacy"           # -32601 is NOT a recognized modern code
    reply = await client.call("tools/list")
    assert reply["result"]["protocolVersion"] == LEGACY or "tools" in reply.get("result", {})


@pytest.mark.asyncio
async def test_version_negotiation_retry_on_32022() -> None:
    client = DualModeClient(InProcessChannel(LifecycleServer()))
    client.negotiated_version = "2024-11-05"  # provoke -32022
    reply = await client.call("tools/list")
    assert reply["result"]["resultType"] == "complete"  # retried with supported version
    assert client.negotiated_version in (MODERN, LEGACY)


@pytest.mark.asyncio
async def test_initialize_selects_legacy_semantics() -> None:
    server = LifecycleServer()
    channel = InProcessChannel(server)
    client = DualModeClient(channel)
    reply = await client._initialize_legacy()
    assert server.legacy_session is not None
    assert reply["result"]["serverInfo"]["name"] == "infra-server"
```

## 10. Practical Engineering Scenarios

- **Fleet rollout of a new client.** You ship a modern-only client to 200 users; three of them point it at `2025-11-25` servers. Modern client + legacy server **fails** — the matrix says so. Decision: build the dual-mode probe now (one code path), or accept the support tickets. The probe is ~50 lines; choose the probe.
- **Rolling server upgrade.** Your dual-era server takes traffic from both eras concurrently ("a dual-era server **MAY** serve both eras concurrently on the same endpoint or process"). You upgrade hosts one at a time; legacy clients keep their sessions; modern clients never notice — no session affinity to drain.
- **Discovery-driven UX.** On connect, your host calls `server/discover` once and renders capabilities + `instructions` in the tool picker — one round trip instead of three list calls, and cacheable for an hour with `ttlMs`.
- **Restart storm handling.** A stdio server OOM-loops. Your client restarts it and replays in-flight requests with new IDs — legal because stateless — then re-establishes `subscriptions/listen` streams, which the restarted server no longer remembers.
- **Version skew in a gateway.** Two upstreams advertise `["2026-07-28"]` and `["2025-11-25"]`. Your gateway pins per-upstream versions from `supported` and rewrites `_meta` per hop — the same trick as TLS version pinning per backend.

## 11. Common Mistakes

1. **Keying the fallback on one error code.** "The fallback **MUST NOT** be keyed to one specific error code" — legacy servers answer pre-initialize traffic with implementation-defined codes or silence. Classify: recognized modern codes ⇒ modern; everything else ⇒ legacy.
2. **Falling back on `-32022`.** That error *proves* the server is modern. Falling back to `initialize` after it is exactly wrong — retry with `data.supported` instead.
3. **Treating discovery as a handshake.** Clients that *require* `server/discover` before any RPC are non-conformant in spirit — the spec explicitly permits inline invocation; servers that only implement discovery are non-conformant in letter (it is a **MUST**).
4. **Caching era per request.** Era is a property of the server; cache per process/origin, and re-probe only when the cached assumption fails.
5. **Forgetting the HTTP `MCP-Protocol-Version` header.** Body `_meta` alone gets you a `400` + `-32020` `HeaderMismatch` on Streamable HTTP — header and body **MUST** match.
6. **Sending `notifications/cancelled` over HTTP.** Core defines it for stdio; on Streamable HTTP, closing the SSE response stream *is* cancellation.
7. **Killing the stdio child immediately.** Escalate: close stdin, wait, SIGTERM, wait, SIGKILL. The spec's ladder exists so servers can flush state and exit cleanly on EOF.

## 12. Security Implications

- **Origin validation is a transport obligation.** Streamable HTTP servers **MUST** validate the `Origin` header (DNS-rebinding defense) and **SHOULD** bind localhost when local, plus real authentication (streamable HTTP page, § Security & Endpoint). Your gateway must not strip `Origin` before the MCP hop.
- **Era detection must be bounded.** An unauthenticated "server" can stall your probe forever — the timeout in `detect_era` is a security control, not just UX. Without it, a hostile endpoint wedges client workers.
- **`-32022` data is input, not gospel.** The `supported` list comes from the peer; a hostile server can advertise a version and then misbehave. Retry once, then surface to the user — do not loop.
- **Legacy sessions widen attack surface.** A legacy-mode connection carries cached capabilities and version; anyone who can inject messages into that channel inherits the session. Prefer modern mode wherever possible; this is one more reason the deprecation clock is ticking.
- **`requestState` is attacker-controlled on retry** (MRTR page). If your dual-era server encodes session continuity into `requestState`, integrity-protect it (HMAC/AEAD) and reject failures — the spec **MUST**s this.
- **Probes are fingerprintable.** `clientInfo` is self-reported and visible; a scanner can enumerate client versions. That is accepted (display/logging use), but never authorize on it.

## 13. Performance Considerations

- **Probe cost is one round trip, once per server.** Cache the era; amortized cost ≈ zero. On HTTP you can even skip the probe — first real request doubles as the probe via its `400` body.
- **`ttlMs` on discovery.** The spec's discover example uses `ttlMs: 3600000` (1 h). Honor it: re-discovery frequency should be measured in hours, not per-request.
- **Retry budget.** One version-retry per request (`max_version_retries=1` in the client) bounds worst-case latency at 2×RTT; combined with era+version caching, steady state is 1×RTT per call.
- **Legacy mode is slower to establish.** `initialize` + `notifications/initialized` costs two round trips before the first useful request; modern mode costs zero. During migrations, keep modern-path counts high.
- **Don't serialize per-connection setup that doesn't exist.** Modern mode means you can `gather` 10 servers' first requests concurrently — there is no ordering constraint between them.

## 14. Engineering Trade-offs

- **Probe-first vs. inline-first (stdio).** Probe-first costs one RTT but yields deterministic era detection; inline-first saves the RTT but risks an era-ambiguous method being processed under legacy semantics. The spec **SHOULD**s probe-first for dual-mode clients — take the spec's side.
- **Dual-era support vs. modern-only.** Dual-era maximizes interop at the cost of maintaining the legacy handshake (and its session state) — a real complexity tax on the server. Modern-only is simpler but locks out legacy clients with no fall-forward. For infrastructure with unknown clients, dual-era wins; for greenfield internal services, modern-only is defensible.
- **Era cache persistence.** Persisting across restarts (spec: clients **MAY**) makes cold starts faster but can pin a stale era after a server upgrade. Persist with a "re-probe on failure" escape hatch, exactly as the spec frames it.
- **Extension fallback vs. rejection.** The spec allows either when extension support is asymmetric. Rejection surfaces mismatches immediately (better for correctness); fallback degrades silently (better for availability). Choose per extension criticality, and document it — extensions **SHOULD** document their fallback.

## 15. Official References

All URLs accessed 2026-12-19.

- Versioning and Compatibility (negotiation flow, `-32022`, extensions, compatibility matrix): https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning
- Server Features / Discovery (`server/discover` request/result, when to call): https://modelcontextprotocol.io/specification/2026-07-28/server/discover
- Base Protocol / Overview (`_meta` per-request fields, malformed-request handling): https://modelcontextprotocol.io/specification/2026-07-28/basic
- stdio transport (probe rules, shutdown ladder, restart semantics): https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio
- Streamable HTTP (protocol-version header, `MCP-Method`/`Mcp-Name`, era detection, `404`/`405` behavior): https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http
- Transports overview (custom transports, backward compatibility): https://modelcontextprotocol.io/specification/2026-07-28/basic/transports
- Key Changes (changelog) — SEP-2575 lifecycle removals: https://modelcontextprotocol.io/specification/2026-07-28/changelog
- Canonical schema: https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.ts

## 16. Practical Exercises

Work through `exercises/exercise-02-04.md` (est. 4–6 h). Highlights:

- **E1 (basic):** drive the in-process server through `server/discover` → `tools/list` → `tools/call` and assert every result carries `resultType`.
- **E2 (intermediate):** wrap the client's channel in a real subprocess (`asyncio.create_subprocess_exec`) and reproduce the probe over true stdio.
- **E3 (design):** specify era-cache persistence (key, TTL, invalidation) for a client that restarts daily.
- **E4 (debugging):** a dual-mode client intermittently "hangs" on legacy servers — the probe timeout and the fallback-code classification are both subtly wrong; find both bugs.
- **E5 (advanced):** implement the HTTP-era variant: modern-first POST, `400`-body classification, and `HeaderMismatch` (`-32020`) handling on mismatched `MCP-Protocol-Version`.

## 17. Knowledge Review

1. **Q: Is a client required to call `server/discover` before other requests?**
   A: No — clients **MAY** call it first for up-front version selection or as a stdio probe, or invoke any RPC inline and handle `UnsupportedProtocolVersionError` (versioning page, § Protocol Version Negotiation).
2. **Q: What distinguishes a modern server during a stdio probe, and what must you never do?**
   A: A `DiscoverResult` or a *recognized modern error* (e.g. `-32022`) — both prove modern. Never key the legacy fallback on one specific error code; legacy servers reply with implementation-defined errors or silence.
3. **Q: On Streamable HTTP, what happens if `MCP-Protocol-Version` and `_meta`'s `protocolVersion` disagree?**
   A: The server **MUST** reject with `400 Bad Request` and a `HeaderMismatch` JSON-RPC error (`-32020`).
4. **Q: How does a dual-era server choose its behavior?**
   A: From how the client opens: a request with modern per-request `_meta` is served statelessly per `2026-07-28`; an `initialize` request selects legacy semantics scoped to the process/session. Both eras **MAY** be served concurrently.
5. **Q: After a stdio server crash-restart, what must the client redo?**
   A: Retry in-flight requests with new request IDs (stateless, so nothing else is lost) and re-send `subscriptions/listen` — the server holds no subscription state across reconnections.

## 18. Chapter Examination

Take the graded quiz at `assessments/season-02/quizzes/quiz-02-04.md` (10 MCQ + 2 short-answer, 70% pass mark): the modern negotiation flow, `server/discover` semantics, the compatibility matrix, era-detection mechanics, extension negotiation, and shutdown rules. Next: Chapter 02-05 — tools, the primitive your LLM will actually be calling.
