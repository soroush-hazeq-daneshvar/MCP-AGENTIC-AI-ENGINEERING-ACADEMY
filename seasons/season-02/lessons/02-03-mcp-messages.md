# Chapter 02-03 — MCP Messages: JSON-RPC 2.0 as Constrained by MCP

```yaml
chapter_code: "02-03"
title: "MCP Messages: JSON-RPC 2.0 as Constrained by MCP"
season: "Season 02 — MCP Architecture and Official Specifications"
estimated_time: "4–6 hours"
prerequisites:
  - "Season 01: 01-02-json-and-json-schema, 01-03-json-rpc-2-0 (dispatcher with pydantic models and -32700..-32603)"
  - "Chapters 02-01, 02-02 of this season"
spec_revision: "2026-07-28 (current stable); 2025-06-18 batching removal cited"
exercise_file: "exercises/exercise-02-03.md"
quiz_file: "assessments/season-02/quizzes/quiz-02-03.md"
```

## 1. Chapter Introduction

You already own the core of this chapter. In Season 01 (`seasons/season-01/lessons/01-03-json-rpc-2-0.md`) you built a JSON-RPC 2.0 dispatcher: pydantic request/response/notification models, the reserved error codes `-32700` through `-32603`, and a method registry. MCP is built on exactly that foundation — "All messages between MCP clients and servers **MUST** follow the JSON-RPC 2.0 specification" (spec: *Base Protocol / Overview*, § Messages, revision `2026-07-28`) — and then constrains it in ways that matter on the wire.

The constraints are the chapter. MCP forbids `null` IDs, uses named parameters only, dropped batch arrays entirely (removed in `2025-06-18`), requires a `_meta` object on every request carrying the protocol version and client capabilities, requires a `resultType` discriminator on every result, and partitions the JSON-RPC server-error range `-32000..-32099` into a legacy sub-range and a specification-reserved sub-range with three defined codes. Each constraint exists because someone got burned: request-ID reuse breaks correlation, batch arrays break stream framing, absent capability declarations break stateless dispatch.

By the end of this chapter your Season 01 dispatcher will have evolved into an MCP-message-shaped one: pydantic v2 models for requests, notifications, results, and errors with the `2026-07-28` rules enforced at parse time, plus a dispatcher that emits `resultType` and validates `_meta` before any method handler runs. This is the message layer that Chapters 02-04 through 02-06 build upon.

**Sources used in this chapter** (local corpus, verified 2026-12-19): `basic__index.mdx`, `schema.ts` (lines 26–605: message types, meta objects, error codes), `changelog.mdx`, `basic__patterns__mrtr.mdx`.

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **State MCP's constraints on JSON-RPC 2.0** — ID rules, named params, no batching, notification rules — with spec citations.
2. **Map the method namespace**: `tools/*`, `resources/*`, `prompts/*`, `server/discover`, `subscriptions/listen`, `notifications/*`, `completion/complete`, and reserved `_meta` keys under `io.modelcontextprotocol/*`.
3. **Model the three `_meta` variants** (`RequestMetaObject`, `NotificationMetaObject`, `ResultMetaObject`) and enforce their required/optional fields exactly as `schema.ts` defines them.
4. **Apply `resultType` semantics**: `"complete"`, `"input_required"`, extension values, the absent-field-equals-`"complete"` backward-compatibility rule, and the unrecognized-value-is-invalid rule.
5. **Use the error-code allocation policy**: reserved `-32700..-32603`, legacy `-32000..-32019`, spec-reserved `-32020..-32099` with `-32020`/`-32021`/`-32022`, and the forbidden `-32002`/`-32042`.
6. **Evolve the Season 01 dispatcher** into a raw-protocol MCP message core with parse-time validation and a method registry, verified by pytest.

## 3. Prerequisites

- **Season 01 artifacts**:
  - JSON-RPC 2.0 dispatcher — `seasons/season-01/lessons/01-03-json-rpc-2-0.md`
  - JSON Schema validation — `seasons/season-01/lessons/01-02-json-and-json-schema.md`
- **Chapters 02-01, 02-02** (revision timeline; host/client/server roles and the per-request capability flow).
- **Software**: Python 3.12, `pydantic` v2, `pytest`, `jsonschema`. No MCP SDKs — raw protocol only.

## 4. Theory: Detailed Explanation

### 4.1 Requests, as MCP shapes them

The base protocol page defines the request shape and tightens it beyond JSON-RPC 2.0 (spec: *Base Protocol / Overview*, § Requests, `2026-07-28`):

- Requests **MUST** include a string or integer ID.
- "Unlike base JSON-RPC, the ID **MUST NOT** be `null`."
- "The request ID **MUST NOT** match the ID of any other request the sender has issued and not yet received a response for." — in-flight uniqueness, not global uniqueness. After a response arrives, the ID may be reused (the MRTR retry flow *requires* a new ID, see §4.5).

Parameters: MCP defines every request's `params` as a JSON object with named members — in `schema.ts`, `RequestParams` is `{ _meta: RequestMetaObject }` and each typed request (e.g. `CallToolRequestParams` with `name` and `arguments`) extends it with named fields. JSON-RPC's "by-position" array params are not used anywhere in the MCP schema. Your dispatcher should reject array params as invalid (`-32600` Invalid Request / `-32602` Invalid params per your layering).

Batching: JSON-RPC 2.0 permits an array of messages as one unit. MCP removed it — the `2025-06-18` revision deleted batching (revision timeline, changelog-derived). One JSON document equals one message. On stdio this is reinforced by framing: "Messages are delimited by newlines, and **MUST NOT** contain embedded newlines" (spec: *Transports / stdio*, `2026-07-28`).

### 4.2 Result responses and `resultType`

Result responses **MUST** include the same ID as the request, **MUST** include a `result` field, the result **MAY** follow any JSON object structure, and it **MUST** include a `resultType` field (spec: *Base Protocol / Overview*, § Responses, `2026-07-28`). `ResultType` in `schema.ts` is `"complete" | "input_required" | string` — the `string` tail exists because "Extensions **MAY** add additional `ResultType` values" (base protocol page, § ResultType).

The semantics table:

| Value | Meaning |
|---|---|
| `"complete"` | Request completed; result holds the final content. |
| `"input_required"` | Request incomplete; result is an `InputRequiredResult` with `inputRequests` and/or `requestState`. |
| any other string | Only legal if both parties negotiated the extension that defines it. |

Two rules clients must implement exactly:

- "A `resultType` of any value unrecognized by the client **MUST** be considered invalid." — fail, do not guess.
- "For backward compatibility with servers implementing earlier protocol versions, which do not include `resultType`, clients **MUST** treat an absent `resultType` as `"complete"`." (both: base protocol page, § ResultType; also encoded in the `Result` interface comment in `schema.ts`).

### 4.3 Error responses and the code allocation policy

Error responses **MUST** echo the request ID (except when the ID itself could not be read from a malformed request), **MUST** carry an `error` object with integer `code` and `message`, and **MAY** carry `data` of any type (spec: *Base Protocol / Overview*, § Responses, `2026-07-28`).

MCP uses the standard JSON-RPC codes `-32700`, `-32600`..`-32603` for general protocol failures. JSON-RPC reserves `-32000` to `-32099` for implementation-defined server errors; MCP partitions it (base protocol page, § Error Codes):

- **`-32000` to `-32019` — legacy.** Allocated by implementations before the policy existed. New codes **MUST NOT** be allocated here; new implementations **SHOULD NOT** use codes from this sub-range at all; receivers **MUST NOT** assume any meaning for them (apart from `-32002`, below).
- **`-32020` to `-32099` — reserved for the MCP specification.** Defined exclusively by the spec and recorded in the schema. Implementations **MUST NOT** emit any code from this sub-range that the spec does not define, and **MUST** use defined codes only with their specified meanings.

Defined today: `-32020` `HeaderMismatch`, `-32021` `MissingRequiredClientCapability`, `-32022` `UnsupportedProtocolVersion`. Two codes from earlier versions "remain reserved and will not be reused" and **MUST NOT** be emitted by `2026-07-28` implementations: `-32002` (resource not found, `2025-11-25` and earlier, replaced by `-32602` — clients **SHOULD** still accept it from older servers) and `-32042` (URL elicitation required, `2025-11-25` only).

For your own application errors: "New error codes … **SHOULD** be allocated outside the JSON-RPC reserved range (`-32768` to `-32000`); the remainder of the integer space is available for application-defined errors" (same page). And local errors — "for example, a request timeout raised inside an SDK" — have no assigned codes; keep them out of JSON-RPC-shaped structures so peers cannot mistake them for wire errors.

### 4.4 Notifications

Notifications are one-way messages: `jsonrpc`, `method`, optional object `params`. "The receiver **MUST NOT** send a response" and "Notifications **MUST NOT** include an ID" (spec: *Base Protocol / Overview*, § Notifications, `2026-07-28`). In `schema.ts`, `NotificationParams._meta` is optional (`_meta?: NotificationMetaObject`) — unlike requests, where it is required. Server notifications include `notifications/progress`, `notifications/message` (deprecated feature), the list-changed family, `notifications/resources/updated`, `notifications/subscriptions/acknowledged`, and `notifications/cancelled`. The only client notification in core is `notifications/cancelled` (and per the Streamable HTTP page, it is stdio-only in practice — HTTP cancellation is stream closure).

### 4.5 The three message patterns

The base protocol page names three patterns (§ Message Patterns): **request/response**, **multi round-trip requests (MRTR)**, and **subscribe and notify**. MRTR matters here for one message-level rule: the retry is a *new request*. "The JSON-RPC `id` **MUST** be different between the initial request and the retry" (spec: *Multi Round-Trip Requests*, § Client Requirements, `2026-07-28`), and the retry carries the original parameters plus `inputResponses` and the opaque `requestState` echoed back verbatim. The dispatcher you build below must therefore never assume "same id = same logical call."

### 4.6 Method namespacing

Method names are slash-namespaced by feature area (from `schema.ts`, `ClientRequest`/`ServerNotification` unions):

| Namespace | Methods (`2026-07-28`) | Direction |
|---|---|---|
| `server/` | `server/discover` | client → server |
| `tools/` | `tools/list`, `tools/call` | client → server |
| `resources/` | `resources/list`, `resources/read`, `resources/templates/list` | client → server |
| `prompts/` | `prompts/list`, `prompts/get` | client → server |
| `subscriptions/` | `subscriptions/listen` | client → server |
| `completion/` | `completion/complete` | client → server |
| `notifications/` | `notifications/cancelled`, `notifications/progress`, `notifications/message` (deprecated), `notifications/tools/list_changed`, `notifications/prompts/list_changed`, `notifications/resources/list_changed`, `notifications/resources/updated`, `notifications/subscriptions/acknowledged` | bidirectional (mostly server → client) |

The `io.modelcontextprotocol/*` namespace is *not* a method namespace — it is the reserved `_meta` key prefix: `protocolVersion`, `clientInfo`, `clientCapabilities`, `logLevel`, `serverInfo`, `subscriptionId`. (OpenTelemetry's `traceparent`/`tracestate`/`baggage` are the one exception to the prefix grammar.)

### 4.7 `_meta`, precisely

`_meta` is "used by MCP to allow clients and servers to attach additional metadata to their interactions" (base protocol page, § `_meta`). The three variants from `schema.ts`:

- **`RequestMetaObject`** (extends `MetaObject = Record<string, unknown>`): `progressToken?`, `"io.modelcontextprotocol/protocolVersion": string` (required), `"io.modelcontextprotocol/clientInfo"?`, `"io.modelcontextprotocol/clientCapabilities": ClientCapabilities` (required), `"io.modelcontextprotocol/logLevel"?` (deprecated feature). Crucially, `RequestParams` declares `_meta: RequestMetaObject` — **required, not optional**, on request params in `2026-07-28`.
- **`NotificationMetaObject`**: optional `io.modelcontextprotocol/subscriptionId` for correlation on subscription streams.
- **`ResultMetaObject`**: optional `io.modelcontextprotocol/serverInfo`.

Key-naming grammar (base protocol page, § `_meta`): prefix = dot-separated labels followed by `/`, labels start with a letter and end alphanumeric; implementations **SHOULD** use reverse DNS; any prefix whose second label is `modelcontextprotocol` or `mcp` is reserved; names begin/end alphanumeric with `-`, `_`, `.` allowed inside. Implementations **MUST NOT** make assumptions about values at reserved keys.

### 4.8 Malformed-request handling

From the base protocol page (§ Per-request protocol fields): "A request missing any required field is malformed; the server **MUST** reject it with JSON-RPC error code `-32602` (Invalid params). On HTTP, the response status **MUST** be `400 Bad Request`." Combine with the ID rules: if the request was so malformed the ID could not be read, the error response may omit the ID; otherwise echo it.

## 5. Fundamental Concepts

1. **One message per JSON document** — batching removed (`2025-06-18`); one line per message on stdio.
2. **ID discipline** — string or integer, never `null`, never reused while in flight, always new on MRTR retry.
3. **Named params only** — every MCP `params` is a JSON object; positional arrays are invalid.
4. **`_meta` on every request** — `RequestParams._meta` is required; `protocolVersion` and `clientCapabilities` required inside it.
5. **`resultType` on every result** — `"complete"` or `"input_required"` (or a negotiated extension value); absent ⇒ `"complete"`.
6. **Error-code ranges** — `-32700..-32603` standard; `-32000..-32019` legacy (avoid); `-32020..-32099` spec-only; application errors outside `-32768..-32000`.
7. **Forbidden legacy codes** — `-32002`, `-32042` **MUST NOT** be emitted in `2026-07-28`.
8. **Notifications are fire-and-forget** — no ID, no response, `_meta` optional.
9. **`_meta` key grammar** — prefixed reserved namespace, reverse-DNS vendor prefixes.
10. **Messages vs. patterns** — the message layer carries request/response, MRTR, and subscribe-and-notify alike.

## 6. Technical Architecture

The message layer sits between transport framing and method handlers:

```
wire bytes (newline JSON / HTTP POST body)
      │
      ▼
┌───────────────────────── codec ──────────────────────────┐
│ json.loads → discriminator (request? response? notif?)   │
│ pydantic parse: MCPRequest | MCPResultResponse |         │
│                 MCPErrorResponse | MCPNotification       │
│   - id: str|int (never null)        - no batching arrays │
│   - params: object (named only)     - _meta required on  │
│   - notifications: no id             requests            │
└───────────────────────┬──────────────────────────────────┘
                        ▼
┌──────────────────── dispatcher ──────────────────────────┐
│ 1. _meta validation: protocolVersion, clientCapabilities │
│    → -32602 malformed / -32022 unsupported version       │
│ 2. capability gate → -32021 if method needs undeclared   │
│ 3. method registry: server/discover, tools/*, resources/*│
│    → -32601 method not found                            │
│ 4. handler(...) → Result(resultType="complete"|          │
│    "input_required", _meta={serverInfo})                │
└──────────────────────────────────────────────────────────┘
```

The codec is transport-agnostic: the same models serve stdio framing (Chapter 02-04 uses them over subprocess pipes) and HTTP bodies. Only the framing differs.

## 7. Internal Execution Details

What strict validation catches, message by message:

**Request parsing.** Discriminate on keys: has `method` and `id` ⇒ request; `method` without `id` ⇒ notification; `id` with `result` ⇒ result response; `id` with `error` ⇒ error response; an array at the top level ⇒ invalid (batching removed). Then: `id` must be `str | int` (reject `None` — JSON-RPC would allow it); `params` must be an object if present; `params._meta` must exist and contain both `io.modelcontextprotocol/protocolVersion` (string) and `io.modelcontextprotocol/clientCapabilities` (object). Any failure ⇒ `-32600` (Invalid Request) for envelope-level problems or `-32602` (Invalid params) for `_meta`-level problems, echoing the ID when readable.

**Result parsing (client side).** Check `result.resultType`: `"complete"` ⇒ parse method-specific fields (`tools`, `contents`, `content`…); `"input_required"` ⇒ parse `inputRequests`/`requestState` and prepare the retry (new ID); absent ⇒ treat as `"complete"` (older server); anything else ⇒ invalid result — surface an error, never guess. `result._meta` is optional; if present, `serverInfo` is display/log-only.

**Error parsing.** Map `code` to a typed error. `-32602` from a modern server on `resources/read` means "resource not found" *since `2026-07-28`* (renumbered from `-32002` by SEP-2164); clients **SHOULD** still accept `-32002` from older servers. `-32022` carries `data.supported` + `data.requested` — the version negotiation payload. `-32021` carries `data.requiredCapabilities`.

**ID correlation.** Keep a pending-map keyed by ID. On response, pop the ID, resolve the future. Because IDs may be reused after resolution, never key long-lived state by request ID — key it by server-minted handles or subscription IDs instead.

## 8. Diagrams

**Message taxonomy (discriminator logic):**

```
                 top-level JSON value
                        │
        ┌───────────────┼────────────────────┐
        ▼               ▼                    ▼
     array           object                not-JSON → -32700 Parse error
        │               │
   INVALID:            has "method"?
   batching removed ┌────┴─────┐
   (2025-06-18)     ▼          ▼
              has "id"?    notification (MUST NOT respond;
              │            _meta optional)
       ┌──────┴───────────┐
       ▼                  ▼
   request            response: "result" vs "error"
   (id: str|int;       result → resultType required?
    params._meta        complete | input_required | other→invalid
    REQUIRED)           error  → code in allowed ranges?
```

**An MRTR exchange at message level:**

```
C → S {"jsonrpc":"2.0","id":7,"method":"tools/call",
       "params":{"name":"restart_pod","arguments":{...},
                  "_meta":{...protocolVersion/clientCapabilities...}}}
S → C {"jsonrpc":"2.0","id":7,"result":{
          "resultType":"input_required",
          "inputRequests":{"confirm":{"method":"elicitation/create","params":{...}}},
          "requestState":"<opaque>"}}
C → S {"jsonrpc":"2.0","id":8,          ← NEW id, mandatory
       "method":"tools/call",
       "params":{"name":"restart_pod","arguments":{...},
                  "inputResponses":{"confirm":{"action":"accept","content":{...}}},
                  "requestState":"<opaque, echoed verbatim>",
                  "_meta":{...}}}
S → C {"jsonrpc":"2.0","id":8,"result":{"resultType":"complete","content":[...]}}
```

**Error-code map (ranges to owners):**

```
-32768 ......... -32000 │ -31999 ....... 0 ...... positives
  JSON-RPC reserved      │  application-defined (RECOMMENDED zone)
  -32700 parse           │
  -32600 invalid request │
  -32601 method nf       │  ── and inside the server range ──
  -32602 invalid params  │  -32000..-32019  legacy: don't touch
  -32603 internal        │  -32020..-32099  SPEC-RESERVED:
                         │    -32020 HeaderMismatch
                         │    -32021 MissingRequiredClientCapability
                         │    -32022 UnsupportedProtocolVersion
                         │  forbidden now: -32002, -32042
```

## 9. Code Examples

Python 3.12, pydantic v2, no MCP SDKs. This is the evolved Season 01 dispatcher.

### 9.1 The message models

```python
"""mcp_messages.py — MCP message layer, 2026-07-28, raw protocol.

Evolves the Season 01 JSON-RPC models: IDs never null, params are objects
with a REQUIRED _meta, results carry resultType, error codes obey the
MCP allocation policy, and batching arrays are rejected.
"""
from __future__ import annotations

from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, Tag

JSONRPC_VERSION = "2.0"
PROTOCOL_VERSION = "2026-07-28"

# --- _meta ---------------------------------------------------------------

PV = "io.modelcontextprotocol/protocolVersion"
CI = "io.modelcontextprotocol/clientInfo"
CC = "io.modelcontextprotocol/clientCapabilities"
SI = "io.modelcontextprotocol/serverInfo"
SUB = "io.modelcontextprotocol/subscriptionId"


class Implementation(BaseModel):
    model_config = ConfigDict(extra="allow")
    name: str
    version: str


class RequestMeta(BaseModel):
    """schema.ts RequestMetaObject — _meta is REQUIRED on request params."""
    model_config = ConfigDict(extra="allow")

    progressToken: str | int | None = None
    protocol_version: str = Field(alias=PV)
    client_info: Implementation | None = Field(default=None, alias=CI)
    client_capabilities: dict[str, Any] = Field(alias=CC)
    # io.modelcontextprotocol/logLevel exists but is a deprecated feature.


class NotificationMeta(BaseModel):
    """schema.ts NotificationMetaObject — optional on notifications."""
    model_config = ConfigDict(extra="allow")

    subscription_id: str | int | None = Field(default=None, alias=SUB)


class ResultMeta(BaseModel):
    """schema.ts ResultMetaObject — optional on results."""
    model_config = ConfigDict(extra="allow")

    server_info: Implementation | None = Field(default=None, alias=SI)


# --- envelope pieces ------------------------------------------------------

RequestId = Annotated[Union[str, int], Field(union_mode="smart")]


class RequestParams(BaseModel):
    model_config = ConfigDict(extra="allow")

    _meta: RequestMeta  # REQUIRED — schema.ts RequestParams


class NotificationParams(BaseModel):
    model_config = ConfigDict(extra="allow")

    _meta: NotificationMeta | None = None


class Result(BaseModel):
    """schema.ts Result: resultType REQUIRED for 2026-07-28 servers.

    Absent resultType (older servers) is normalized to "complete" by the
    parsing layer via normalize_result_type(); this model requires it.
    """
    model_config = ConfigDict(extra="allow")

    _meta: ResultMeta | None = None
    resultType: str

    @property
    def is_complete(self) -> bool:
        return self.resultType == "complete"


class ErrorObject(BaseModel):
    model_config = ConfigDict(extra="allow")

    code: int
    message: str
    data: Any | None = None


# --- envelopes ------------------------------------------------------------

class MCPRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jsonrpc: Literal["2.0"]
    id: RequestId
    method: str
    params: RequestParams | None = None  # None only for no-arg methods is
    # tolerated at parse; the dispatcher demands _meta-bearing params.


class MCPNotification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jsonrpc: Literal["2.0"]
    method: str
    params: NotificationParams | None = None


class MCPResultResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jsonrpc: Literal["2.0"]
    id: RequestId
    result: Result


class MCPErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jsonrpc: Literal["2.0"]
    id: RequestId | None = None  # None only when the request ID was unreadable
    error: ErrorObject


MCPMessage = Union[
    Annotated[MCPRequest, Tag("request")],
    Annotated[MCPNotification, Tag("notification")],
    Annotated[MCPResultResponse, Tag("result")],
    Annotated[MCPErrorResponse, Tag("error")],
]


# --- error codes ----------------------------------------------------------

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603

HEADER_MISMATCH = -32020
MISSING_REQUIRED_CLIENT_CAPABILITY = -32021
UNSUPPORTED_PROTOCOL_VERSION = -32022

LEGACY_RANGE = range(-32019, -31999)      # -32000..-32019: avoid
SPEC_RANGE = range(-32099, -32019)        # -32020..-32099: spec-defined only


def is_valid_outgoing_code(code: int) -> bool:
    """Emission-side policy for 2026-07-28 implementations."""
    if code in (PARSE_ERROR, INVALID_REQUEST, METHOD_NOT_FOUND, INVALID_PARAMS, INTERNAL_ERROR):
        return True
    if code in (HEADER_MISMATCH, MISSING_REQUIRED_CLIENT_CAPABILITY, UNSUPPORTED_PROTOCOL_VERSION):
        return True
    if code in LEGACY_RANGE:
        return False                       # includes forbidden -32002
    if code in SPEC_RANGE:
        return False                       # undefined spec-range codes
    return not (-32768 <= code <= -32000)  # JSON-RPC reserved range
```

### 9.2 The codec: parse, discriminate, normalize

```python
"""mcp_codec.py — wire JSON ⇄ models, with 2026-07-28 rules enforced."""
from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from mcp_messages import (
    INVALID_REQUEST, MCPErrorResponse, MCPMessage, MCPNotification,
    MCPRequest, MCPResultResponse, Result,
)


class WireError(Exception):
    """Local parse failure — never serialized as a peer error."""

    def __init__(self, code: int, message: str, request_id: Any | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.request_id = request_id


def parse_message(raw: str | bytes) -> MCPMessage:
    """One JSON document = one message. Batching arrays are rejected
    (removed 2025-06-18). Absent resultType normalizes to "complete"."""
    try:
        value = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise WireError(-32700, f"Parse error: {exc}") from exc

    if isinstance(value, list):
        raise WireError(INVALID_REQUEST, "Batching is not supported (removed 2025-06-18)")
    if not isinstance(value, dict):
        raise WireError(INVALID_REQUEST, "Message must be a JSON object")

    kind = "request" if "method" in value and "id" in value else \
           "notification" if "method" in value else \
           "result" if "result" in value else \
           "error" if "error" in value else None
    if kind is None:
        raise WireError(INVALID_REQUEST, "Cannot classify message")

    if kind == "result":
        # Backward compatibility: older servers omit resultType ("complete").
        result_obj = value.get("result")
        if isinstance(result_obj, dict) and "resultType" not in result_obj:
            result_obj = {**result_obj, "resultType": "complete"}
            value = {**value, "result": result_obj}

    try:
        if kind == "request":
            return MCPRequest.model_validate(value)
        if kind == "notification":
            return MCPNotification.model_validate(value)
        if kind == "result":
            return MCPResultResponse.model_validate(value)
        return MCPErrorResponse.model_validate(value)
    except ValidationError as exc:
        # Echo the ID only when it was readable.
        request_id = value.get("id") if isinstance(value.get("id"), (str, int)) else None
        code = INVALID_REQUEST if kind in ("request", "notification") else -32603
        raise WireError(code, f"Invalid {kind}: {exc.errors()[:2]}", request_id) from exc


def validate_result_type(result: Result, known_extensions: frozenset[str] = frozenset()) -> None:
    """Unrecognized resultType MUST be considered invalid (spec: § ResultType)."""
    if result.resultType in ("complete", "input_required"):
        return
    if result.resultType in known_extensions:
        return
    raise WireError(-32603, f"Invalid resultType: {result.resultType!r}")


def serialize(message: MCPMessage) -> str:
    """Compact JSON, no embedded newlines (stdio framing rule)."""
    return json.dumps(message.model_dump(by_alias=True, exclude_none=True), separators=(",", ":"))
```

### 9.3 The evolved dispatcher

```python
"""mcp_dispatcher.py — Season 01 dispatcher, upgraded to MCP message rules."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from pydantic import BaseModel

from mcp_messages import (
    INVALID_PARAMS, METHOD_NOT_FOUND, PV, CC, UNSUPPORTED_PROTOCOL_VERSION,
    ErrorObject, Implementation, MCPErrorResponse, MCPNotification,
    MCPRequest, MCPResultResponse, RequestMeta, Result, ResultMeta,
    SI,
)

Handler = Callable[[MCPRequest], Result]


class DispatchError(Exception):
    def __init__(self, code: int, message: str, data: Any | None = None) -> None:
        super().__init__(message)
        self.error = ErrorObject(code=code, message=message, data=data)


class MCPDispatcher:
    """Raw-protocol dispatcher: validates _meta, routes methods, emits
    resultType-carrying results. Handlers return Result; errors raise."""

    def __init__(self, server_info: Implementation, supported_versions: tuple[str, ...] = ("2026-07-28",)) -> None:
        self.server_info = server_info
        self.supported_versions = supported_versions
        self._handlers: dict[str, Handler] = {}
        self._capabilities: dict[str, Any] = {}

    def register(self, method: str, handler: Handler) -> None:
        self._handlers[method] = handler

    @property
    def capabilities(self) -> dict[str, Any]:
        return self._capabilities

    def _validate_meta(self, request: MCPRequest) -> RequestMeta:
        if request.params is None or request.params._meta is None:
            raise DispatchError(INVALID_PARAMS, "params._meta is required on every request")
        meta = request.params._meta
        if meta.protocol_version not in self.supported_versions:
            raise DispatchError(
                UNSUPPORTED_PROTOCOL_VERSION,
                "Unsupported protocol version",
                data={"supported": list(self.supported_versions), "requested": meta.protocol_version},
            )
        return meta

    def dispatch(self, request: MCPRequest) -> MCPResultResponse | MCPErrorResponse:
        try:
            self._validate_meta(request)
            handler = self._handlers.get(request.method)
            if handler is None:
                raise DispatchError(METHOD_NOT_FOUND, f"Method not found: {request.method}")
            result = handler(request)
            return MCPResultResponse(
                jsonrpc="2.0", id=request.id,
                result=Result(
                    **{k: v for k, v in result.model_dump().items() if k != "_meta"},
                    _meta=result._meta or ResultMeta(server_info=self.server_info),
                ),
            )
        except DispatchError as exc:
            return MCPErrorResponse(jsonrpc="2.0", id=request.id, error=exc.error)

    def dispatch_notification(self, notification: MCPNotification) -> None:
        # Notifications get no response — ever. Log-and-drop is the correct
        # behavior for unknown notification methods.
        return None


def make_tools_list_result(tools: list[dict[str, Any]]) -> Result:
    """A spec-shaped tools/list result: resultType + caching hints."""
    return Result(
        resultType="complete",
        tools=tools,
        ttlMs=300_000,
        cacheScope="public",
    )


if __name__ == "__main__":
    server = MCPDispatcher(server_info=Implementation(name="ops-server", version="0.1.0"))
    server.register("tools/list", lambda req: make_tools_list_result([
        {"name": "restart_pod", "description": "Restart one pod", "inputSchema": {"type": "object"}},
    ]))

    ok = MCPRequest.model_validate({
        "jsonrpc": "2.0", "id": 1, "method": "tools/list",
        "params": {"_meta": {PV: "2026-07-28", CC: {}}},
    })
    bad_version = MCPRequest.model_validate({
        "jsonrpc": "2.0", "id": 2, "method": "tools/list",
        "params": {"_meta": {PV: "2024-11-05", CC: {}}},
    })
    for response in (server.dispatch(ok), server.dispatch(bad_version)):
        dumped = response.model_dump(by_alias=True, exclude_none=True)
        import json
        print(json.dumps(dumped, indent=2))
```

### 9.4 Round-trip drills (pytest)

```python
"""test_mcp_messages.py — wire-level drills for the message layer."""
from __future__ import annotations

import json

import pytest

from mcp_codec import parse_message, serialize, WireError
from mcp_messages import MCPRequest, PV, CC

VALID_REQUEST = json.dumps({
    "jsonrpc": "2.0", "id": 1, "method": "tools/list",
    "params": {"_meta": {PV: "2026-07-28", CC: {}}},
})


def test_request_round_trip() -> None:
    message = parse_message(VALID_REQUEST)
    assert isinstance(message, MCPRequest)
    assert message.params._meta.protocol_version == "2026-07-28"
    assert serialize(message)  # no embedded newlines by construction


def test_batching_rejected() -> None:
    with pytest.raises(WireError) as excinfo:
        parse_message(f"[{VALID_REQUEST},{VALID_REQUEST}]")
    assert "Batching" in excinfo.value.message


def test_null_id_rejected() -> None:
    payload = json.loads(VALID_REQUEST)
    payload["id"] = None
    with pytest.raises(WireError):
        parse_message(json.dumps(payload))


def test_missing_meta_rejected() -> None:
    payload = json.loads(VALID_REQUEST)
    payload["params"] = {}
    with pytest.raises(WireError):
        parse_message(json.dumps(payload))  # params without _meta → ValidationError


def test_absent_result_type_treated_as_complete() -> None:
    raw = json.dumps({"jsonrpc": "2.0", "id": 5, "result": {"tools": []}})
    message = parse_message(raw)
    assert message.result.resultType == "complete"  # normalized


def test_unrecognized_result_type_is_invalid() -> None:
    from mcp_codec import validate_result_type
    raw = json.dumps({"jsonrpc": "2.0", "id": 5, "result": {"resultType": "banana"}})
    message = parse_message(raw)
    with pytest.raises(WireError):
        validate_result_type(message.result)


def test_positional_params_rejected() -> None:
    payload = json.loads(VALID_REQUEST)
    payload["params"] = ["positional"]
    with pytest.raises(WireError):
        parse_message(json.dumps(payload))
```

## 10. Practical Engineering Scenarios

- **Debugging a production integration.** A vendor client "sometimes" hangs. Capture the wire: you find `{"jsonrpc":"2.0","id":null,…}` — null ID, invalid since MCP forbids it; the client is reusing a Season-01-era model. Your codec rejects it in dev instead of your load balancer timing out in prod.
- **Gateway policy on error codes.** You front many MCP servers. A server emits `-32015` (legacy range). Per the allocation policy, you **MUST NOT** assume any meaning; route it as an opaque server error. When another emits `-32045` (spec-reserved, undefined), that is a spec violation — alert the vendor.
- **Version skew at the message layer.** A partner sends `resultType`-less results. Your client normalizes absent ⇒ `"complete"` and keeps working — the exact backward-compat rule the spec mandates — while logging the partner's vintage for the upgrade ticket.
- **Log triage.** `-32602` on `resources/read` in your `2026-07-28` fleet means "not found" (renumbered from `-32002` by SEP-2164); your runbooks must carry both codes until every pre-`2026-07-28` server is retired.

## 11. Common Mistakes

1. **Reusing IDs while in flight.** The in-flight-uniqueness rule is easy to break with a counter that resets per batch or per reconnect. Use a monotonic counter or UUID-per-request, and remember MRTR retries need *new* IDs.
2. **Emitting `-32002` for missing resources.** That code is `2025-11-25`-and-earlier; modern servers return `-32602` (SEP-2164). Clients accept both; servers emit only the new one.
3. **Treating `_meta` as optional on requests.** It is optional on notifications and results, **required** on request params (`schema.ts` `RequestParams`). Servers must reject with `-32602`.
4. **Guessing on unknown `resultType`.** The spec says unrecognized values are invalid — surface an error, don't fall through to `"complete"` handling.
5. **Wrapping local timeouts in JSON-RPC error envelopes.** The spec explicitly leaves local errors uncoded so they cannot be mistaken for peer errors (base protocol page, § Error Codes).
6. **Allowing embedded newlines in serialized messages.** stdio framing is one message per line; `json.dumps` with default separators is fine, but never pretty-print onto a stdio channel.
7. **Silently ignoring malformed notifications.** No response is correct; *logging nothing* is not. Dropped notifications are the classic invisible outage.

## 12. Security Implications

- **Parse before dispatch, always.** Pydantic validation is your request firewall: reject unknown fields (`extra="forbid"` on envelopes), null IDs, array params, batch arrays. Malformed input never reaches a handler.
- **`_meta` is attacker-controlled.** `clientInfo`/`serverInfo` are self-reported and unverified — never authorize, route, or bill on them. `requestState` from a client is "attacker-controlled input" per the MRTR page; integrity-protect it (HMAC/AEAD) if it influences logic.
- **Error bodies leak.** `data` may be any JSON — pydantic's validation errors (in `WireError`) can echo schema internals. In production, log full details server-side, return concise messages to peers.
- **Code-range discipline prevents spoofing.** By refusing to emit undefined `-32020..-32099` codes and treating legacy codes as opaque, your gateway cannot be tricked into mapping a server's made-up code onto a protocol meaning.
- **Notification flooding.** Notifications get no response and no backpressure at the message layer; cap rates and drop unknown methods fast (log-and-drop), or a chatty server becomes a DoS.

## 13. Performance Considerations

- **Validation cost is bounded and worth it.** Pydantic v2 parse of a typical request is tens of microseconds; compare to the network RTT. The win is failing cheap and early.
- **`model_dump(by_alias=True)` on the hot path.** Serialize once; cache `Implementation`/`RequestMeta` fragments (client side) and re-merge per request rather than rebuilding from scratch — the `_meta` content is nearly constant.
- **No batching means N round trips.** The `2025-06-18` removal traded throughput for stream-safety. Recover the throughput with connection reuse (HTTP) and parallelism (`asyncio.gather`), not with arrays.
- **Compact separators.** `separators=(",", ":")` cuts 10–20% off message size — real money on per-token-priced context when results flow into model prompts.
- **ID map hygiene.** Pop pending IDs on response; a leaking pending-map is a slow memory leak plus false "ID reuse" violations.

## 14. Engineering Trade-offs

- **Discriminated parse vs. per-method models.** Parsing generic envelopes first (then validating per-method params in handlers) keeps the codec small and the registry typed; the cost is two validation passes. The alternative — full per-method union at the codec — catches more at parse time but couples codec and feature surface. This chapter picks the first; Chapter 02-05 tightens the second layer for `tools/*`.
- **Strict `extra="forbid"` vs. forward compatibility.** Rejecting unknown fields catches typos and injection; allowing them survives future revisions. MCP's own escape hatch is `_meta` (extra keys allowed there by design) — mirror that split: strict envelopes, tolerant `_meta`.
- **Normalizing absent `resultType` in the codec vs. in handlers.** Codec-level normalization (chosen here) centralizes the compat rule; handler-level keeps the codec pure. With one rule and many handlers, centralize.
- **Error taxonomy granularity.** Rich `data` payloads (like `-32022`'s `supported` list) enable automation but couple you to the spec's data shapes. Emit the spec-defined payloads exactly, and put proprietary detail in non-reserved codes outside the JSON-RPC range.

## 15. Official References

All URLs accessed 2026-12-19.

- Base Protocol / Overview — messages, responses, `resultType`, error codes, `_meta`: https://modelcontextprotocol.io/specification/2026-07-28/basic
- Multi Round-Trip Requests — retry semantics, new request IDs: https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr
- Key Changes (changelog) — batching removal context, error-code renumbering (SEP-2164, SEP-2322): https://modelcontextprotocol.io/specification/2026-07-28/changelog
- Canonical TypeScript schema — `RequestParams`, `Result`, error constants, method unions: https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.ts
- JSON-RPC 2.0 specification (the base MCP constrains): https://www.jsonrpc.org/specification
- RFC 3986 / JSON Schema 2020-12 background used by the message layer: https://json-schema.org/draft/2020-12/schema

## 16. Practical Exercises

Work through `exercises/exercise-02-03.md` (est. 3–5 h). Highlights:

- **E1 (basic):** port your Season 01 dispatcher's test suite onto `mcp_messages.py` — which tests still pass, which must change, and why.
- **E2 (intermediate):** implement `wire fuzzing` — property-style tests that throw mutated JSON at `parse_message` and assert it never raises anything but `WireError`.
- **E3 (design):** decide and document where your organization allocates application error codes, honoring "outside `-32768..-32000`".
- **E4 (debugging):** a captured session transcript contains five planted protocol violations (null ID, batch array, missing `_meta`, legacy `-32002` emission, unknown `resultType`) — find them all with your codec.
- **E5 (advanced):** add an MRTR-aware client retry driver that enforces new-IDs and verbatim `requestState` echo, with a fake server in-process.

## 17. Knowledge Review

1. **Q: May an MCP request use `params` as a positional array?**
   A: No. Every MCP request params type is an object with named members (per `schema.ts`, e.g. `CallToolRequestParams`); array params are a JSON-RPC feature MCP does not use.
2. **Q: What are the three spec-defined codes in `-32020..-32099`, and what do they mean?**
   A: `-32020` `HeaderMismatch`, `-32021` `MissingRequiredClientCapability`, `-32022` `UnsupportedProtocolVersion` (base protocol page, § Error Codes).
3. **Q: A result arrives without `resultType`. What must a client do?**
   A: Treat it as `"complete"` — the mandated backward-compatibility rule for pre-`2026-07-28` servers.
4. **Q: Why must the MRTR retry use a different JSON-RPC `id`?**
   A: The retry is an independent request; the ID rules prohibit matching an in-flight ID, and the spec states the id **MUST** be different between initial request and retry (MRTR page, § Client Requirements).
5. **Q: Your server needs an application-specific error code. Which ranges are legal?**
   A: Outside the JSON-RPC reserved range `-32768..-32000` — i.e., avoid the entire reserved block including both MCP sub-ranges; `-32000..-32019` is legacy (SHOULD NOT use) and `-32020..-32099` is spec-only.

## 18. Chapter Examination

Take the graded quiz at `assessments/season-02/quizzes/quiz-02-03.md` (10 MCQ + 2 short-answer, 70% pass mark): envelope rules, `_meta` required fields, `resultType` semantics, the error-code allocation policy, and notification discipline. Next: Chapter 02-04 — putting this message layer to work in the connection lifecycle: discovery, negotiation, and the legacy handshake.
