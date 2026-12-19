# Chapter 01-03: JSON-RPC 2.0 — The Wire Protocol Beneath MCP

```
Chapter:      01-03
Title:        JSON-RPC 2.0
Est. time:    4–6 hours
Prerequisites: 01-01 (boundaries, STDIO framing), 01-02 (JSON, JSON Schema)
Lesson file:  seasons/season-01/lessons/01-03-json-rpc-2-0.md
Exercises:    seasons/season-01/exercises/exercise-01-03.md
Lab:          labs/season-01/lab-01-03-json-rpc-2-0.ipynb
Quiz:         assessments/season-01/quizzes/quiz-01-03.md
```

## 1. Chapter Introduction

The Model Context Protocol is not a new wire format. It is a set of conventions layered on **JSON-RPC 2.0** — a fifteen-year-old, four-page specification that defines requests, responses, notifications, and a small taxonomy of error codes. When an MCP client lists tools, calls a tool, or negotiates a capability, the bytes on the wire (or in the pipe) are JSON-RPC 2.0 messages.

This chapter makes you fluent in that substrate by implementing it from scratch: typed message models, a dispatch table, an async server loop that answers requests, correctly stays silent for notifications, and returns the right error code for every failure class. When Season 02 opens the MCP specification, you will recognize every message shape instantly — the SDKs will be automating something you have already built by hand.

## 2. Learning Objectives

After completing this chapter you can:

1. State the JSON-RPC 2.0 message structures exactly: Request, Response, Notification, Error.
2. Explain `id` semantics: correlation of concurrent requests, and why notifications have none.
3. Recite the reserved error codes and their meanings, and use the `-32000..-32099` server range correctly.
4. Implement a typed, async JSON-RPC dispatcher in Python with correct behavior for: parse errors, invalid requests, unknown methods, invalid parameters, and handler exceptions.
5. Frame JSON-RPC over STDIO (newline-delimited) and over HTTP (JSON bodies).
6. Explain batching in the base spec and why later protocol revisions (including MCP's 2025-06-18+ revisions) removed it.
7. Apply the security rules: method allowlists, strict parameter validation, ids as untrusted data.

## 3. Prerequisites

- 01-01 (process boundaries, STDIO framing, message semantics).
- 01-02 (JSON parsing, JSON Schema validation — parameters are validated with it).

## 4. Theory: Detailed Explanation

### 4.1 The four message shapes

JSON-RPC 2.0 defines exactly four message kinds (specification: https://www.jsonrpc.org/specification):

**Request** — the caller wants a result:

```json
{"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "disk_usage"}, "id": 42}
```

**Response (success)** — same `id`, `result` (any JSON value):

```json
{"jsonrpc": "2.0", "result": {"path": "/var", "free_gb": 12.4}, "id": 42}
```

**Response (error)** — same `id`, `error` object instead of `result`:

```json
{"jsonrpc": "2.0", "error": {"code": -32601, "message": "Method not found"}, "id": 42}
```

**Notification** — one-way; **no `id` key at all**; the receiver MUST NOT reply:

```json
{"jsonrpc": "2.0", "method": "notifications/initialized"}
```

Three structural rules with teeth:

1. A Response carries `result` **or** `error` — never both, never neither.
2. The response `id` **must equal** the request `id` — this is the correlation contract that makes concurrency possible (Section 4.2).
3. The `"jsonrpc": "2.0"` member is mandatory on every message — a receiver that sees a different version must reject it (`-32600`), which is the protocol's version firewall.

### 4.2 `id` semantics and concurrency

`id` may be a string, a number, or null. Its only job is correlation: a client with 50 requests in flight over one connection matches each response to its request by `id`. The rules that follow:

- The server **must echo it verbatim** (type and value) — normalizing `42` to `"42"` silently breaks correlation.
- The client chooses ids; **the server must never assume** they are unique, sequential, or meaningful — they are opaque. (A hostile or buggy client may reuse ids; your server just answers.)
- `id: null` in a *request* is legal per the spec but is a degenerate case you cannot correlate — avoid generating it; handle receiving it defensively.
- Notifications have **no id**: the sender has explicitly waived its right to a reply. Answering a notification is not "being helpful" — it is a protocol violation that can deadlock a strict client (it is not listening) and corrupt framing on transports where the reply would arrive unsolicited.

**Concurrency pattern you will reuse everywhere:** a pending-request table `{id: Future}`; send request → register future → await it; when a frame arrives, look up its `id`, resolve the future, remove the entry. Frames may arrive **out of order** relative to send order — the table, not the wire order, is the truth. This is exactly how the MCP SDK clients multiplex `tools/call` over one Streamable HTTP connection (Season 03).

### 4.3 The error taxonomy

The spec reserves these codes (memorize them — they appear in every MCP debugging session):

| Code | Name | Meaning | Who's at fault |
|---|---|---|---|
| -32700 | Parse error | Invalid JSON was received | Sender (malformed bytes) |
| -32600 | Invalid request | The JSON is valid but is not a valid Request/Response object | Sender (structural) |
| -32601 | Method not found | The method does not exist / is not available | Sender (wrong address) |
| -32602 | Invalid params | Invalid method parameter(s) | Sender (bad arguments) |
| -32603 | Internal error | Internal JSON-RPC error | Receiver (your bug) |
| -32000..-32099 | Server error | Reserved for implementation-defined server errors | Receiver (your domain) |

Two design disciplines follow. First, **fault ownership**: -32700 through -32602 are the caller's problem (log and move on); -32603 and the -32xxx range are yours (alert, fix). Second, **application errors are not protocol errors**: "the host you asked about does not exist" is a *successful execution* of `host_metrics` whose `result` describes the miss — or, if you prefer, a server-range code — but it is **not** -32602 (the parameters were valid; the world just didn't match them). MCP's `tools/call` embodies exactly this: tool execution failures come back inside a successful result with `isError: true` (Season 02), while -32602 is reserved for arguments that never validated.

The `data` field of the error object is optional, untyped escape space — use it for structured diagnostics (`{"field": "port", "violation": "maximum"}`), and remember it crosses trust boundaries (Section 12).

### 4.4 Building the dispatcher

The server-side anatomy every JSON-RPC service shares (including MCP servers):

```text
receive frame
   │
   ├─ json.loads fails ──────────────► respond {-32700, id: null}
   ├─ not a valid Request shape ────► respond {-32600, id: null or echoed}
   │    (missing method, wrong jsonrpc, non-object)
   ├─ no id ────────────────────────► NOTIFICATION path: dispatch, never respond
   ├─ method not in registry ───────► respond {-32601, id}
   ├─ params fail schema validation ► respond {-32602, id, data: details}
   ├─ handler raises ───────────────► respond {-32603, id} (+ log the traceback)
   └─ handler returns value ─────────► respond {result, id}
```

Note the parse/invalid-request responses use `id: null` — you cannot echo an id you never reliably had. Note also the notification branch: it shares validation and dispatch but **has no response edge**, and its errors are logged, not returned.

### 4.5 Framing over transports

JSON-RPC is message-oriented; transports are byte streams or request/response channels — someone must supply framing (01-01):

- **STDIO:** newline-delimited JSON — one message per line, `\n`-terminated. Human-debuggable (`tail -f | jq`), and unambiguous because JSON strings escape newlines. This is MCP's stdio transport framing.
- **HTTP:** one JSON document per request/response body (optionally a stream of JSON objects for server-push — 01-04's SSE). This is MCP's Streamable HTTP shape: POST a JSON-RPC message, receive a JSON response or an SSE stream of messages.

The dispatcher you build is transport-agnostic: it takes a message (str/dict) and returns a message or None. The transport's only jobs are framing, delivery, and lifecycle.

### 4.6 Batching — and why protocols dropped it

The base spec permits a *Batch*: an array of Request/Notification objects, answered by an array of Responses. It sounds efficient; in practice it complicates everything: partial failures (some members succeed), empty arrays (spec-mandated single error response), interleaving with non-batch traffic, and cancellation semantics. MCP's 2025-06-18 revision **removed batching support** — a deliberate simplification, and a lesson in protocol evolution: features that complicate the common path get cut even in successful protocols. **Always check the governing spec version of the protocol you implement** — "JSON-RPC allows it" is not "MCP allows it."

### 4.7 Versioning, briefly

JSON-RPC 2.0's version field is all-or-nothing (`"2.0"` literal). Real protocol evolution (like MCP's) layers richer negotiation on top: capability exchange and version selection at connection start (Season 02). The pattern to remember: **pin the wire format, negotiate the feature set**.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Request | Message with `method` (+`params`) and `id`, expecting a Response |
| Response | Message with `result` XOR `error`, echoing the request `id` |
| Notification | Request without `id`; sender MUST NOT expect a reply |
| Error object | `{code, message, data?}`; reserved codes -32700..-32603, server range -32000..-32099 |
| Correlation | Matching responses to in-flight requests by `id` (opaque, echoed verbatim) |
| Dispatcher | Method registry + validation + error mapping; transport-agnostic |
| Framing | Message boundaries on a byte stream (newline-delimited on STDIO; body-per-message on HTTP) |
| Batch | Array of messages in the base spec; removed by later revisions (incl. MCP 2025-06-18+) |
| Pending-request table | `{id: Future}` map enabling concurrent in-flight requests on one connection |

## 6. Technical Architecture

Where JSON-RPC sits in the stack you are building toward:

```
┌──────────────── MCP (Season 02) ────────────────┐
│  methods: initialize, tools/list, tools/call …  │
│  capability negotiation, lifecycle notifications│
├──────────────── JSON-RPC 2.0 (this chapter) ────┤
│  Request/Response/Notification/Error, id        │
│  correlation, error taxonomy, dispatcher        │
├──────────────── Transport (01-01, 01-04) ───────┤
│  STDIO (newline framing) / HTTP (body framing)  │
└─────────────────────────────────────────────────┘
```

## 7. Internal Execution Details

**The pending-request table, precisely.** Client-side: `id` (from a counter/UUID) → `Future`; send; `await future`. Reader task: parse frame → if it has `id` and `id` in table → resolve; else if it is a notification → handle event; else → protocol violation (log). Server-side: no table needed — each request is answered in place; but an *async* server may interleave handler execution: request A (slow) and request B (fast) can be in flight concurrently, and B's response legitimately hits the wire before A's. Order of responses ≠ order of requests. Clients that assume FIFO break here.

**Error mapping discipline.** Wrap dispatch so that *no* handler exception escapes as a crash: `try: result = await handler(params) except ValidationError → -32602; except Exception → -32603 + full server-side traceback`. The response the caller sees is small; your log entry is complete. Never leak tracebacks in `message`/`data` to untrusted callers (Section 12).

**Why `params` is `By-Positional` or `By-Name`.** The spec allows an array (positional) or an object (named). MCP uses **named params only** — and so will every server in this academy: named params are self-documenting, order-independent, and schema-validatable, which positional params are not.

## 8. Diagrams

```
ONE REQUEST, ALL ITS FATES
 client                             server
   │ {"method":"disk_usage",          │
   │  "params":{"path":"/var"},       │ parse ok, method found, params valid
   │  "id":42} ─────────────────────► │ handler runs
   │                                  │
   │ ◄─ {"result":{"free_gb":12.4},   │ SUCCESS
   │      "id":42}                    │
   │                                  │
   │ ◄─ {"error":{"code":-32602,…},   │ params failed schema
   │      "id":42}                    │
   │ ◄─ {"error":{"code":-32603,…},   │ handler crashed (receiver's fault)
   │      "id":42}                    │
   │                                  │
   │ {"method":"ping"}  (no id) ────► │ NOTIFICATION: dispatched,
   │ ◄────────────── nothing ─────────│ never answered

CONCURRENT CORRELATION (out-of-order is legal)
 send A(id=1, slow) → send B(id=2, fast)
 recv {"result":…, "id":2}   ← B first!
 recv {"result":…, "id":1}   ← A later; table matched both
```

## 9. Code Examples

### 9.1 Typed message models (pydantic v2)

```python
"""JSON-RPC 2.0 message types — the exact spec shapes, typed."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
# -32000..-32099: server-defined (reserved for implementations)


class JsonRpcError(BaseModel):
    code: int
    message: str
    data: Any | None = None


class JsonRpcRequest(BaseModel):
    jsonrpc: Literal["2.0"]
    method: str
    params: dict[str, Any] | list[Any] | None = None
    id: str | int | None = None          # absent ⇒ notification (see dispatcher)


class JsonRpcResponse(BaseModel):
    jsonrpc: Literal["2.0"]
    result: Any | None = None
    error: JsonRpcError | None = None
    id: str | int | None = None

    def is_success(self) -> bool:
        return self.error is None
```

### 9.2 The async dispatcher — every fate covered

```python
"""A transport-agnostic JSON-RPC dispatcher: the Season 02 server core, by hand."""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import ValidationError

from jsonrpc_types import (  # module with the models above
    INTERNAL_ERROR, INVALID_PARAMS, INVALID_REQUEST, METHOD_NOT_FOUND,
    PARSE_ERROR, JsonRpcError, JsonRpcRequest, JsonRpcResponse,
)

Handler = Callable[[dict[str, Any]], Awaitable[Any]]
log = logging.getLogger("jsonrpc")


class Dispatcher:
    def __init__(self) -> None:
        self._methods: dict[str, Handler] = {}

    def method(self, name: str) -> Callable[[Handler], Handler]:
        """Decorator registration — the shape every SDK generalizes."""
        def register(fn: Handler) -> Handler:
            self._methods[name] = fn
            return fn
        return register

    async def handle_raw(self, raw: str) -> JsonRpcResponse | None:
        """One framed message in; one response (or None for notifications) out."""
        # 1. Parse
        import json
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            return self._error(PARSE_ERROR, f"Parse error: {exc}", id=None)

        # 2. Structural validation
        try:
            request = JsonRpcRequest.model_validate(payload)
        except ValidationError as exc:
            return self._error(INVALID_REQUEST, f"Invalid Request: {exc}", id=None)

        is_notification = "id" not in payload or payload.get("id") is None
        reply_id = None if is_notification else request.id

        # 3. Method lookup
        handler = self._methods.get(request.method)
        if handler is None:
            if is_notification:
                log.warning("notification for unknown method %r", request.method)
                return None
            return self._error(METHOD_NOT_FOUND, f"Method not found: {request.method}", id=reply_id)

        # 4. Params validation (named params only — see §7)
        params = request.params if isinstance(request.params, dict) else {}
        # (schema-level validation happens per-method in production — Season 02
        #  validates every method's params against JSON Schema; here: type check)
        if request.params is not None and not isinstance(request.params, dict | list):
            if not is_notification:
                return self._error(INVALID_PARAMS, "params must be object or array", id=reply_id)

        # 5. Execute — no exception escapes
        try:
            result = await handler(params)
        except ValidationError as exc:
            if not is_notification:
                return self._error(INVALID_PARAMS, f"Invalid params: {exc}",
                                   id=reply_id, data=exc.errors())
            log.warning("notification %r failed validation", request.method)
            return None
        except Exception:
            log.exception("handler %r crashed", request.method)   # full traceback server-side
            if not is_notification:
                return self._error(INTERNAL_ERROR, "Internal error", id=reply_id)
            return None

        # 6. Success (notifications still get no reply)
        if is_notification:
            return None
        return JsonRpcResponse(jsonrpc="2.0", result=result, id=reply_id)

    @staticmethod
    def _error(code: int, message: str, *, id: Any, data: Any | None = None) -> JsonRpcResponse:
        return JsonRpcResponse(jsonrpc="2.0",
                               error=JsonRpcError(code=code, message=message, data=data),
                               id=id)
```

### 9.3 Using it — a mini tool server (Season 02's dry run)

```python
"""Register methods, drive the dispatcher through every fate."""
import asyncio
import json

from dispatcher import Dispatcher


async def main() -> None:
    d = Dispatcher()

    @d.method("disk_usage")
    async def disk_usage(params: dict) -> dict:
        path = params["path"]                       # validated upstream in production
        return {"path": path, "free_gb": 12.4}

    @d.method("ping")
    async def ping(params: dict) -> str:
        return "pong"

    cases = [
        json.dumps({"jsonrpc": "2.0", "method": "ping", "id": 1}),
        json.dumps({"jsonrpc": "2.0", "method": "disk_usage",
                    "params": {"path": "/var"}, "id": 2}),
        json.dumps({"jsonrpc": "2.0", "method": "nope", "id": 3}),        # -32601
        "{not json",                                                        # -32700
        json.dumps({"jsonrpc": "1.0", "method": "ping", "id": 4}),         # -32600
        json.dumps({"jsonrpc": "2.0", "method": "ping"}),                  # notification
    ]
    for raw in cases:
        response = await d.handle_raw(raw)
        print("→", raw[:60])
        print("←", response.model_dump_json(exclude_none=True) if response else "(no reply — notification)")


asyncio.run(main())
```

Output shows each fate: `pong`, the disk result, `-32601`, `-32700`, `-32600`, and silence for the notification — the complete behavioral contract, in ~30 lines of driving code.

## 10. Practical Engineering Scenarios

**Scenario — out-of-order responses on one connection.** Your client sends `tools/call` (slow, 4 s) then `ping` (fast, 5 ms) on the same Streamable HTTP session. The server answers ping first. A junior implementation that reads responses in send order hangs for 4 s and then mismatches results. The pending-request table is the fix — and the exercise set makes you build it.

**Scenario — the silent notification bug.** A team wires an MCP lifecycle notification (`notifications/initialized`) to a handler that "helpfully" returns `{"ok": true}`. On STDIO, that reply hits the wire unsolicited; the client's reader parses it as a response to *nothing* and either logs protocol violations or — worse — matches it against a coincidental id. The rule is absolute: **notifications never get replies**, and the dispatcher's type system should make a reply unrepresentable.

## 11. Common Mistakes

1. **Answering notifications** — protocol violation, framing corruption (Scenario above).
2. **Echoing ids after type normalization** (`42` → `"42"`) — breaks correlation silently.
3. **Using -32603 for application failures** — "host not found" is a *result*, not an internal error; reserving -32603 for real bugs keeps your alerting honest.
4. **Leaking tracebacks in error `message`/`data`** to untrusted callers — information disclosure (Section 12).
5. **Assuming response order equals request order** — concurrency makes FIFO false.
6. **Forgetting `id: null` on parse-error responses** — you never parsed the id; inventing one corrupts correlation.
7. **Implementing batching because the base spec allows it** — check the governing protocol version first (MCP removed it, 2025-06-18+).

## 12. Security Implications

- **Method allowlists are your attack surface control.** The dispatcher's registry *is* the allowlist — dynamic method dispatch (`getattr(service, method_name)`) on untrusted method strings is remote-code-execution-by-design. Never derive handler lookup from anything but the registry.
- **`params` are untrusted input** — schema-validate every method's parameters (01-02) before the handler touches them; handlers receive typed, validated data only.
- **`id` is untrusted data.** It is echoed into responses — treat it as user-controlled content: never `eval`/format it into logs unsafely, never use it as a database key without validation, and cap its size (a 10 MB `id` is a memory attack).
- **Error `data` leaks.** `exc.errors()` from pydantic reveals your schema's shape — fine for internal/dev surfaces, deliberate decision for public ones; tracebacks never cross.
- **Resource bounds per request:** method handlers must enforce their own limits (timeouts, output sizes) — the dispatcher enforces protocol limits, not domain ones (01-05/01-06 provide the tools).

## 13. Performance Considerations

- One connection, many in-flight requests: the pending table plus a reader task is the whole client pattern — connection reuse dwarfs every other optimization (01-04).
- Keep frames small: JSON encode/decode dominates dispatch cost at high rates; avoid embedding megabyte blobs in `params` (pass references/URIs — the pattern MCP resources formalize in Season 02).
- Handler concurrency: `await` inside handlers lets the server interleave (01-06) — a slow `tools/call` must not block `ping`.
- Log the slow ones: per-method latency histograms (Prometheus) turn "the server is slow" into "method X p99 is 4 s" (Season 04).

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| JSON-RPC vs REST for a tool protocol | Action-shaped fit; typed params; bidirectional notifications | No HTTP caching semantics; needs framing discipline |
| Named vs positional params | Self-documenting, order-independent, schema-validatable | Slightly more verbose |
| Application errors in `result` vs server-range codes | Keeps -32xxx meaning "protocol/server health" | Callers must check result-level error fields (MCP does exactly this with `isError`) |
| Pending-table client vs request-per-connection | Connection reuse; low latency | More client state; harder cancellation |
| Batching (base spec) | Fewer round trips | Removed by modern revisions; complexity — don't |

## 15. Official References

- JSON-RPC 2.0 specification: https://www.jsonrpc.org/specification — stable; verified 2026-12-19.
- MCP specification (context: the layered protocol; deep treatment in Season 02): https://modelcontextprotocol.io/specification/2026-07-28 — verified 2026-12-19 via the official GitHub mirror `github.com/modelcontextprotocol/modelcontextprotocol` (site unreachable from the authoring environment).
- RFC 8259 (JSON — the payload format): https://www.rfc-editor.org/rfc/rfc8259 — stable; verified 2026-12-19.
- pydantic v2 (message models and validation): https://docs.pydantic.dev/latest/ — stable; verified 2026-12-19.
- MCP specification changelog for the 2025-06-18 revision (batching removal — cited as the concrete example of version-dependent behavior): see the official changelog in the specification repository, https://github.com/modelcontextprotocol/modelcontextprotocol — verified 2026-12-19.

## 16. Practical Exercises

Full set in `seasons/season-01/exercises/exercise-01-03.md`:

1. **Dispatcher fates** — drive all five error paths plus success and notification; assert each response.
2. **Pending-request table** — build the concurrent client core; test out-of-order arrival.
3. **Framing over pipes** — run the dispatcher between two processes over STDIO.
4. **Debugging** — a dispatcher that answers notifications; find and fix the violation.
5. **Design** — decide result-vs-error placement for five real failure cases.

## 17. Knowledge Review

1. **Q:** Which message has no `id`, and what is the receiver's obligation? **A:** A notification; dispatch it (or log it) and never send any response.
2. **Q:** Client sends two requests; the second response arrives first — bug? **A:** No: responses correlate by `id`, not by order; the pending table resolves each correctly.
3. **Q:** Handler raises "host not found" — which error code? **A:** None of the reserved ones: the *protocol* succeeded; the domain outcome belongs in `result` (or a -32000..-32099 server code at most) — never -32602/-32603.
4. **Q:** Why must parse-error responses use `id: null`? **A:** The request never parsed, so its id is unknowable; echoing a fabricated id would corrupt correlation.
5. **Q:** Why doesn't MCP support JSON-RPC batching even though the base spec does? **A:** MCP's 2025-06-18 revision removed it — protocol versions govern; always check the revision you implement.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-01/quizzes/quiz-01-03.md` (100 points, pass ≥ 80). Lab: `labs/season-01/lab-01-03-json-rpc-2-0.ipynb`.
