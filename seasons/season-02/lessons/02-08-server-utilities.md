# Chapter 02-08: Server Utilities — Logging, Completion, Pagination, Caching

```
Chapter:      02-08
Title:        Server Utilities — Logging, Completion, Pagination, Caching
Est. time:    4–6 hours
Prerequisites: Season 01 (JSON-RPC dispatcher, 01-03; asyncio HTTP/SSE, 01-04), Season 02 chapters 02-01..02-07
Lesson file:  seasons/season-02/lessons/02-08-server-utilities.md
Exercises:    seasons/season-02/exercises/exercise-02-08.md
Quiz:         assessments/season-02/quizzes/quiz-02-08.md
Spec revision: 2026-07-28 (primary), with 2025-11-25 legacy interop flagged
```

## 1. Chapter Introduction

Season 01 taught you that a production service is two systems: the request path and
everything you need to *operate* it — logs, metrics, backpressure, caching. MCP
formalizes a slice of that second system as **server utilities**: cross-cutting
capabilities that are not features on their own but make the features (tools,
resources, prompts) usable at scale. Revision `2026-07-28` ships four of them, and one
of them — logging — is simultaneously being deprecated. That makes this chapter a
double lesson: how the utilities work on the wire, and how a protocol retires a feature
without breaking the world (deprecation flags, migration paths, and the dual-mode
server that answers both old and new clients).

The four utilities:

1. **Logging** (deprecated in `2026-07-28`, SEP-2577) — per-request log-level
   selection via `_meta`, `notifications/message` delivery, and the stderr +
   OpenTelemetry migration path.
2. **Completion** — `completion/complete` for prompt and resource-template arguments.
3. **Pagination** — the general cursor pattern behind every list operation.
4. **Caching** — `ttlMs` and `cacheScope` hints on `CacheableResult`.

Plus one removal that touches all of them: **`ping` is gone** in `2026-07-28`
(SEP-2575), and we cover exactly what a dual-mode server does when a legacy client pings
it anyway.

You will implement each utility over raw JSON-RPC, on top of the dispatcher and
prompt server from earlier chapters — no SDK.

> **Spec sources for this chapter** (local corpus, downloaded 2026-12-19):
> `server__utilities__logging.mdx`, `server__utilities__completion.mdx`,
> `server__utilities__pagination.mdx`, `server__utilities__caching.mdx` (all rev
> `2026-07-28`), `changelog.mdx` (rev `2026-07-28`), `deprecated.mdx` (registry, rev
> `2026-07-28`), `basic__index.mdx` (`_meta` fields, rev `2026-07-28`),
> `basic__versioning.mdx` (rev `2026-07-28`), `schema.ts` (rev `2026-07-28`).

## 2. Learning Objectives

After completing this chapter you can:

1. State the `2026-07-28` logging model exactly: per-request log level via
   `io.modelcontextprotocol/logLevel` in `_meta`; servers MUST NOT emit
   `notifications/message` for requests without the field; request-scoped delivery.
2. Explain why `logging/setLevel` was REMOVED (SEP-2575) and why the whole Logging
   feature is deprecated (SEP-2577) — and implement the migration: stderr for stdio,
   OpenTelemetry for structured observability.
3. Implement `completion/complete` for both `ref/prompt` and `ref/resource` references,
   with `context.arguments` narrowing and the ≤100-value result shape.
4. Implement the general pagination pattern: opaque cursors, server-chosen page size,
   `nextCursor` as the only end-of-results signal.
5. Implement `CacheableResult` hints (`ttlMs`, `cacheScope`) with correct
   public/private scope semantics, and explain freshness, invalidation by
   notifications, and per-page caching.
6. Explain why `ping` was removed and how a dual-mode server still serves legacy pings.
7. Apply the utilities' security rules: log-content redaction, completion rate
   limiting, cursor integrity, cache-scope honesty.

## 3. Prerequisites

- **Season 01**: JSON-RPC dispatcher and error codes (`01-03`), asyncio HTTP/SSE server
  (`01-04`), and the Ops Assistant project (you will add utilities to a Season-01-style
  raw server).
- **Season 02**: `_meta` per-request model and `server/discover` (02-01..02-03);
  prompts with pagination and completion (02-07).
- Python 3.12, pydantic v2, httpx, jsonschema, pytest.

## 4. Theory: Detailed Explanation

### 4.1 Logging — the 2026-07-28 model, deprecated at birth

The Logging page opens with a deprecation warning (Logging, rev `2026-07-28`): the
feature is deprecated as of protocol version `2026-07-28` (SEP-2577). Under the feature
lifecycle policy it remains in the specification for at least twelve months before it
becomes eligible for removal; new implementations **SHOULD NOT** adopt it; existing
implementations **SHOULD** migrate to logging to `stderr` for stdio transports, or to
OpenTelemetry for structured observability. The deprecated-features registry
(deprecated.mdx, rev `2026-07-28`) lists it with earliest removal "first revision
released on or after 2027-07-28".

Why teach a deprecated feature? Two reasons. First, interop: every MCP server written
before July 2026 may emit `notifications/message`, and every client meeting one of those
servers must understand it. Second, the *replacement* model it introduced — per-request
log level — is still normative behavior for servers that do emit logs, and it is a
genuinely good design worth stealing for your own protocols.

**The model.** Clients control logging verbosity per-request via `_meta` (Logging, rev
`2026-07-28`). To receive log messages for a specific request, the client includes
`io.modelcontextprotocol/logLevel` in the request's `_meta`. The server **MUST NOT**
emit `notifications/message` for a request that does not include this field. When the
field is present, the server **MAY** send `notifications/message` notifications at or
above the requested level **on the response stream of that request, before the final
response**. The notification is request-scoped: the server **MUST NOT** deliver it on a
`subscriptions/listen` stream or on any stream other than the one carrying the response
to the request that set the log level.

Contrast with the removed design: before `2026-07-28`, `logging/setLevel` was a
client-to-server *request* that set a connection-wide level, and servers could emit
`notifications/message` at any time. SEP-2575 removed `logging/setLevel` along with
`ping` and `notifications/roots/list_changed` (changelog, rev `2026-07-28`, major
change 5). The per-request model is a direct consequence of the protocol's statelessness:
there is no connection state in which to store a level, so the level travels with each
request.

**Log levels.** The protocol follows syslog severities from RFC 5424 §6.2.1 (Logging,
rev `2026-07-28`): `debug`, `info`, `notice`, `warning`, `error`, `critical`, `alert`,
`emergency`. "At or above the requested level" means the standard severity ordering —
a request with `logLevel: "warning"` yields `warning`, `error`, `critical`, `alert`,
`emergency`.

**The message.**

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/message",
  "params": {
    "level": "error",
    "logger": "database",
    "data": { "error": "Connection failed", "details": { "host": "localhost", "port": 5432 } }
  }
}
```

`level` is the severity; `logger` is an optional logger name; `data` is arbitrary
JSON-serializable data. If the `logLevel` value is not a recognized level, the server
**SHOULD** reject the request with `-32602` (Invalid params).

**The migration path.** For stdio servers: write logs to `stderr` — the stdio binding
already reserves it ("The server **MAY** write UTF-8 strings to `stderr` for any logging
purposes", stdio transport, rev `2026-07-28`), and the client MAY capture, forward, or
ignore them. For HTTP servers and structured observability: OpenTelemetry. The base
spec (rev `2026-07-28`) reserves `_meta` keys `traceparent`, `tracestate`, and
`baggage` for W3C trace-context propagation, which is the wire-level hook for
distributed tracing. A `2026-07-28` server that wants to expose logs does it out of
band — stderr or OTel — not through `notifications/message`.

### 4.2 `ping` — removed, and the dual-mode answer

`ping` was removed in `2026-07-28` (SEP-2575; changelog major change 5: "Remove `ping`,
`logging/setLevel`, and `notifications/roots/list_changed`"). In the legacy revisions a
client could send `ping` at any time and expect an empty result back — a liveness
probe. The modern protocol is stateless and per-request; there is no connection to
probe, so the probe went away.

But legacy clients still ping. A dual-era server — one that supports both modern
(per-request `_meta`) clients and legacy (`initialize` handshake) clients — selects its
behavior from how the client opens (Versioning, rev `2026-07-28`): "An `initialize`
request selects legacy semantics, scoped to the stdio process (stdio) or the session
(HTTP)." A server that has answered `initialize` serves that client under the negotiated
legacy revision, and `ping` is part of that revision's method set. A modern-only server
receiving `ping` does what any dispatcher does with an unknown method that also lacks
the required `_meta` fields: it errors (the compatibility matrix in Versioning, rev
`2026-07-28`, notes the exact code is implementation-defined — `initialize` is an
unknown method and the request lacks required `_meta`). Our raw server implements
`ping` only on the legacy path, and the exercises have you wire exactly this.

### 4.3 Completion — argument autocompletion

Chapter 02-07 introduced `completion/complete` for prompt arguments. The full utility
(Completion, rev `2026-07-28`) covers both server features with user-supplied
arguments:

- `ref/prompt` — `{"type": "ref/prompt", "name": "code_review"}`: complete an argument
  of the named prompt.
- `ref/resource` — `{"type": "ref/resource", "uri": "file:///{path}"}`: complete an
  argument of a resource *URI template* (e.g., the `{path}` variable as the user types
  a file path).

The request carries `argument` (`name`, `value`) and optional `context.arguments` —
already-resolved argument values that let the server narrow later suggestions (choose
valid files *inside* a previously chosen directory; suggest frameworks for the chosen
language). The response is `completion.values` (max 100 items per schema.ts
`CompleteResult`), optional `total`, optional `hasMore`. Servers that support
completions **MUST** declare the `completions` capability. Error handling: method not
found → `-32601`; invalid prompt name or missing arguments → `-32602`; internal →
`-32603`. Implementation notes: servers SHOULD sort by relevance, implement fuzzy
matching where appropriate, rate-limit, and validate inputs; clients SHOULD debounce
and cache.

### 4.4 Pagination — the general list pattern

Pagination (rev `2026-07-28`) is one pattern applied to four operations: `resources/list`,
`resources/templates/list`, `prompts/list`, `tools/list`. The model:

- The **cursor** is an opaque string token representing a position in the result set.
- **Page size is determined by the server**, and clients **MUST NOT** assume a fixed
  page size.
- A response includes the current page and an optional `nextCursor` if more results
  exist. A missing `nextCursor` means end of results.
- To continue, the client re-issues the request with `cursor` set to the received
  `nextCursor`.

Client rules with teeth (Pagination, rev `2026-07-28`): clients **MUST** treat cursors
as opaque tokens — don't parse, don't modify, and don't make any determination based on
cursor value other than whether a non-null value was provided. The spec calls out the
trap explicitly: "an empty string is a valid cursor and thus **MUST NOT** be treated as
the end of results." Server rules: provide stable cursors, handle invalid cursors
gracefully; invalid cursors **SHOULD** produce `-32602`.

### 4.5 Caching — `ttlMs` and `cacheScope`

Caching (rev `2026-07-28`) lets clients avoid re-fetching unchanged data. Servers
**MUST** include caching hints on results with `resultType: "complete"` returned by
six operations: `server/discover`, `tools/list`, `prompts/list`, `resources/list`,
`resources/templates/list`, `resources/read`. Interim `input_required` results are not
cacheable and carry no hints.

**TTL.** `ttlMs` is an integer in milliseconds — how long the client **MAY** consider
the result fresh (semantics analogous to HTTP `Cache-Control: max-age`):

- `ttlMs: 0` → immediately stale; client MAY re-fetch every time.
- Positive → fresh for that many ms after receipt (`now < t_received + ttlMs`).
- Absent → clients SHOULD assume `0` (only older servers omit it).
- Negative → clients SHOULD ignore it and treat it as `0`.
- Servers **MUST** provide `ttlMs >= 0`.

TTL is a **freshness hint, not a guarantee** — servers may change data before it
expires. Clients SHOULD NOT treat TTL as a polling interval; implementations that do
poll **MUST** apply jitter and backoff. Clients MAY re-fetch early (e.g., after an
unexpected error hints the world changed) and MAY serve stale responses if re-fetching
fails.

**Scope.** `cacheScope` is `"public"` or `"private"`, analogous to HTTP
`Cache-Control: public/private`:

- `"public"` — no user-specific data; any client, shared gateway, or caching proxy MAY
  store and serve the response to any user.
- `"private"` — private data; caches MAY be reused for the same authorization context
  and **MUST NOT** be shared across authorization contexts (a different access token
  requires a different cache).

Choosing: `"public"` for tool/prompt/template lists identical for all users;
`"private"` for `resources/read` results that depend on the authenticated user or
filtered lists that vary per user.

**Cache key.** A cached response is identified by the request method plus the request
parameters that affect the result (the `uri` for `resources/read`, the `cursor` for
paginated lists). Clients **MUST NOT** serve a cached response for a request whose
method or parameters differ. Results produced by MRTR retries — requests carrying
`inputResponses` or `requestState` — **MUST NOT** be cached, as they depend on inputs
outside the cache key.

**Interaction with notifications.** TTL and `listChanged` notifications are
complementary: a server MAY provide `ttlMs` without advertising `listChanged`, or both.
A relevant notification received while a cached response is fresh **invalidates** it
immediately.

**Interaction with pagination.** Each page is an independently cacheable response with
its own `ttlMs` clock; servers MAY vary TTL per page; there is no cross-page
consistency guarantee (duplicates/gaps possible if data changes mid-walk); clients
needing a consistent snapshot SHOULD re-fetch from the beginning; if a cursor becomes
invalid, clients SHOULD discard all cached pages and restart. Servers **MUST** apply
the same `cacheScope` to all pages of a given list request.

**Security.** `cacheScope: "public"` means the response may be shared between callers
even from an authenticated endpoint — servers MUST NOT rely on `cacheScope` alone for
access control; per-primitive access controls are still REQUIRED (Caching, rev
`2026-07-28`, Security Considerations).

## 5. Fundamental Concepts

1. **Per-request everything** — log level, capabilities, version: all travel in
   `_meta` on each request; nothing is stored connection-wide (rev `2026-07-28`).
2. **Deprecation ≠ removal** — deprecated features stay normative for ≥12 months
   (SEP-2596 lifecycle; earliest removal for Logging is a revision on/after
   `2027-07-28`); the registry is the derived view, per-feature notices are normative.
3. **Request-scoped notifications** — `notifications/message` flows only on the
   response stream of the request that set the level, before the final response.
4. **Opaque cursors** — the client's only legal cursor operation is echo; the server's
   is mint-and-verify.
5. **Hints vs guarantees** — `ttlMs` is a MAY-freshness hint; `cacheScope` is an
   honesty declaration about content, not an access control.
6. **Completion is an interactive RPC** — debounce on the client, rate-limit and
   relevance-sort on the server, ≤100 values per response.
7. **Out-of-band observability** — the protocol's forward direction is stderr + OTel,
   with W3C trace context (`traceparent`/`tracestate`/`baggage`) as the wire hook.

## 6. Technical Architecture

How the utilities attach to a raw server:

```text
                        ┌───────────────────────────────────────────────┐
                        │           Raw MCP Server (2026-07-28)        │
                        │                                               │
  client POST ───────►  │  ┌─────────────────────────────────────────┐ │
                        │  │ _meta gate: protocolVersion,            │ │
                        │  │ clientCapabilities, logLevel?           │ │
                        │  └───────────────┬─────────────────────────┘ │
                        │                  │                           │
                        │        ┌─────────┴──────────┐                │
                        │        ▼                    ▼                 │
                        │  ┌────────────┐     ┌──────────────────┐      │
                        │  │ dispatcher │────►│ method registry  │      │
                        │  └────────────┘     │ server/discover │      │
                        │        │            │ tools/list      │      │
                        │        │            │ prompts/list    │      │
                        │        │            │ completion/...   │      │
                        │        │            └────────┬─────────┘      │
                        │        │                     │                │
                        │        ▼                     ▼                │
                        │  ┌──────────────┐   ┌──────────────────┐     │
                        │  │ log filter   │   │ CacheableResult  │     │
                        │  │ (level from  │   │ decorator:       │     │
                        │  │  _meta)      │   │ ttlMs+cacheScope │     │
                        │  └──────┬───────┘   └──────────────────┘     │
                        │         │ notifications/message              │
                        │         ▼ (response stream only)             │
                        │  ┌──────────────┐   ┌──────────────────┐     │
                        │  │ stderr sink  │   │ OTel hooks       │     │
                        │  │ (migration)  │   │ (traceparent...) │     │
                        │  └──────────────┘   └──────────────────┘     │
                        │                                               │
                        │  legacy path (dual-era): initialize ⇒ ping,   │
                        │  logging/setLevel answered per legacy rev      │
                        └───────────────────────────────────────────────┘
```

Design decisions worth naming:

- **The `_meta` gate runs before dispatch.** Missing required `_meta` fields are
  malformed requests (`-32602` per base spec rev `2026-07-28`), and the gate is where
  the log level is extracted and bound to the request context.
- **The log filter is a per-request object** — it holds the level, the sink (the
  response stream), and a rate limiter; it dies when the response is sent. No global
  state, which is what makes the design compatible with stateless, load-balanced
  deployments.
- **`CacheableResult` is a decorator**, not per-handler code: one function stamps
  `ttlMs`/`cacheScope` on the six cacheable operations so the values cannot drift
  between handlers.
- **The legacy path is a separate era**, entered by `initialize`, with its own method
  table (`ping`, `logging/setLevel`) — never mixed with the modern one.

## 7. Internal Execution Details

**Log filtering internals.** Severity ordering is an enum with numeric values
(`debug=0 … emergency=7`). A request with `logLevel: "notice"` installs a filter that
drops anything below 2. The handler calls `log(level, logger, data)`; the filter checks
the threshold, applies a token-bucket rate limit (the spec's SHOULD: rate limit log
messages), serializes, and enqueues on the request's response stream. Delivery order
matters: all `notifications/message` frames must precede the final response on that
stream (Logging, rev `2026-07-28`). Redaction runs before serialization — the spec's
security rules say log messages **MUST NOT** contain credentials, PII, or internal
system details that could aid attacks.

**Completion internals.** Two resolver flavors share one result builder. For
`ref/prompt`, the vocabulary is per-argument (service catalog, environment names). For
`ref/resource`, the URI template's variables are extracted (`file:///{path}` →
`path`), and the resolver completes against the filesystem — with the security caveat
that path completion is a directory-listing oracle: restrict to allowlisted roots.
`context.arguments` narrows the candidate space before prefix matching. The result
builder enforces the 100 cap and computes `total`/`hasMore` from the full match list.

**Pagination internals.** Chapter 02-07 built the signed-cursor encoder; the general
pattern adds one rule: every list handler shares it. The cursor payload records the
offset plus a digest of the *view* (the filtered set for the requesting credentials) —
so a cursor minted for one authorization context fails verification for another, which
prevents cross-tenant page-walking. Invalid cursor → `-32602` (the spec's SHOULD).

**Caching internals.** The decorator takes a per-operation policy: `tools/list` →
`ttlMs=300_000, cacheScope="public"`; `resources/read` → `ttlMs=30_000,
cacheScope="private"` (content may be user-scoped). The server MUST keep `cacheScope`
constant across pages of one list request — so the policy is computed once per request
and stamped on every page. MRTR retries (`inputResponses`/`requestState` present in
params) skip cache hints entirely: the decorator detects them and returns the plain
result — those results MUST NOT be cached by clients.

**Ping on the legacy path.** The dual-era dispatcher checks the era first: modern
requests (valid `_meta`) route to the modern registry; an `initialize` request flips
the connection into legacy mode, after which `ping` returns an empty result
(`{"resultType": "complete"}` in our dual-mode implementation — the legacy revision
had no `resultType`, and a legacy client ignores unknown fields, so this is safe) and
`logging/setLevel` sets the legacy connection-wide level. Modern requests never see
`ping` in the registry.

## 8. Diagrams

**Per-request logging flow (rev `2026-07-28`):**

```text
 Client                                        Server
   │ POST tools/call (id: 5)                    │
   │   params._meta: {                          │
   │     protocolVersion, clientCapabilities,   │
   │     "io.modelcontextprotocol/logLevel":    │
   │       "warning"                            │
   │   }                                        │
   │───────────────────────────────────────────►│ _meta gate extracts level
   │                                            │ handler runs; log() calls:
   │                                            │   debug("cache hit")    → dropped
   │                                            │   info("query ok")     → dropped
   │◄═══════════════════════════════════════════│   warning("slow query") → sent
   │   notifications/message {level:warning}   │   error("retry")        → sent
   │◄═══════════════════════════════════════════│
   │   notifications/message {level:error}      │
   │◄───────────────────────────────────────────│
   │   response (id: 5, result)  ← last message on this stream
   │                                            │
   │ POST tools/call (id: 6) — NO logLevel      │
   │───────────────────────────────────────────►│ MUST NOT emit any
   │◄───────────────────────────────────────────│ notifications/message
   │   response (id: 6, result)                 │
```

**Pagination + caching, end to end:**

```text
 Client                          Server                (shared cache, public scope)
   │ tools/list (no cursor)        │                        │
   │──────────────────────────────►│ page 1 (50 tools)     │
   │◄──────────────────────────────│ nextCursor, ttlMs=300k,│
   │  cache page 1 (fresh 5 min)    │ cacheScope="public"   │
   │ tools/list (cursor)           │                        │
   │──────────────────────────────►│ page 2 (13 tools)     │
   │◄──────────────────────────────│ no nextCursor → END   │
   │  cache page 2                 │                        │
   │  ... 2 minutes later ...      │                        │
   │  need tools list → both pages fresh → serve from cache │
   │  ... 6 minutes later ...      │                        │
   │  page 1 stale → re-fetch page 1 with its cursor         │
```

**Completion with context narrowing:**

```text
 User types "fla" in framework field (language="python" already chosen)
   │
   │ completion/complete {                        │
   │   ref: {ref/prompt, deploy_summary},         │
   │   argument: {framework, "fla"},              │
   │   context: {arguments: {language: "python"}} │
   │─────────────────────────────────────────────►  narrow: python frameworks
   │◄─────────────────────────────────────────────  values: ["flask"], total: 1
```

## 9. Code Examples

### 9.1 Per-request logging: the `_meta` gate, filter, and migration sink

```python
"""2026-07-28 logging model: per-request level, request-scoped delivery, stderr/OTel.
The protocol-level Logging feature is DEPRECATED (SEP-2577) — this module teaches the
legacy wire shape AND the migration path in one server."""
from __future__ import annotations

import sys
from collections.abc import Awaitable, Callable
from enum import IntEnum
from typing import Any

LOG_LEVELS: dict[str, int] = {
    "debug": 0, "info": 1, "notice": 2, "warning": 3,
    "error": 4, "critical": 5, "alert": 6, "emergency": 7,  # RFC 5424 §6.2.1 order
}


class RequestLogFilter:
    """Bound to one request. Dies with the response. No global state."""

    def __init__(self, level: int, sink: Callable[[dict[str, Any]], None]) -> None:
        self._level = level
        self._sink = sink          # enqueues on THIS request's response stream
        self._budget = 100         # token bucket: spec SHOULD rate-limit messages

    def emit(self, level: str, logger: str, data: Any) -> None:
        if LOG_LEVELS[level] < self._level or self._budget <= 0:
            return
        self._budget -= 1
        self._sink({
            "jsonrpc": "2.0",
            "method": "notifications/message",
            "params": {"level": level, "logger": logger, "data": data},
        })


def stderr_log(level: str, logger: str, data: Any) -> None:
    """Migration path #1 (stdio): stderr is reserved for logs; clients MAY ignore it."""
    print(f"[{level}] {logger}: {data!r}", file=sys.stderr, flush=True)


def extract_log_level(meta: dict[str, Any]) -> int:
    """Return the request's minimum level, or a sentinel meaning 'do not emit'.

    Logging spec (2026-07-28): servers MUST NOT emit notifications/message for a
    request that does not include io.modelcontextprotocol/logLevel.
    """
    raw = meta.get("io.modelcontextprotocol/logLevel")
    if raw is None:
        return len(LOG_LEVELS)  # higher than emergency → nothing passes
    if raw not in LOG_LEVELS:
        raise JsonRpcError(-32602, f"Invalid log level: {raw!r}")
    return LOG_LEVELS[raw]
```

### 9.2 Caching decorator: `CacheableResult` with scope policy

```python
"""ttlMs/cacheScope stamping per Caching spec (rev 2026-07-28)."""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

CachePolicy = Callable[[dict[str, Any]], tuple[int, str]]


def cacheable(policy: CachePolicy) -> Callable[..., Awaitable[dict[str, Any]]]:
    """Decorate a handler whose result is a CacheableResult.

    policy(params) -> (ttl_ms, cache_scope). Skips hints on MRTR retries: results
    carrying inputResponses/requestState MUST NOT be cached by clients.
    """
    def wrap(handler: Callable[..., Awaitable[dict[str, Any]]]) -> Callable[..., Awaitable[dict[str, Any]]]:
        async def inner(params: dict[str, Any], *args: Any, **kwargs: Any) -> dict[str, Any]:
            result = await handler(params, *args, **kwargs)
            if result.get("resultType") != "complete":
                return result  # input_required results are never cacheable
            if "inputResponses" in params or "requestState" in params:
                return result  # MRTR retry: outside the cache key
            ttl_ms, scope = policy(params)
            result["ttlMs"] = max(0, ttl_ms)      # servers MUST provide ttlMs >= 0
            result["cacheScope"] = scope
            return result
        return inner
    return wrap


# Per-operation policies. Same cacheScope on every page of one list request (MUST).
def list_policy(params: dict[str, Any]) -> tuple[int, str]:
    return 300_000, "public"     # tool/prompt/template lists: same for all users


def read_policy(params: dict[str, Any]) -> tuple[int, str]:
    return 30_000, "private"     # resources/read: may depend on the caller
```

### 9.3 Dual-era ping and legacy `logging/setLevel` (interop path)

```python
"""Dual-mode server: modern registry has no ping; the legacy era (entered via
initialize) answers ping and logging/setLevel per the negotiated legacy revision.
Modern removal per SEP-2575 (changelog, rev 2026-07-28)."""
from __future__ import annotations

from typing import Any


class DualEraServer:
    def __init__(self) -> None:
        self.modern_methods = {"server/discover", "tools/list", "prompts/list",
                               "prompts/get", "completion/complete", "tools/call"}
        self.legacy_mode = False          # flipped by `initialize` (legacy client)
        self.legacy_log_level: str | None = None  # legacy connection-wide level

    async def dispatch(self, message: dict[str, Any]) -> dict[str, Any] | None:
        method = message.get("method", "")
        if method == "initialize":        # legacy handshake selects legacy semantics
            self.legacy_mode = True       # (Versioning, rev 2026-07-28)
            return {"jsonrpc": "2.0", "id": message["id"], "result": {
                "protocolVersion": "2025-11-25",
                "capabilities": {"logging": {}, "prompts": {"listChanged": True}},
                "serverInfo": {"name": "dual-era-raw", "version": "1.0.0"},
            }}
        if self.legacy_mode:
            return self._dispatch_legacy(message)
        return self._dispatch_modern(message)  # ping absent here — removed in 2026-07-28

    async def _dispatch_legacy(self, message: dict[str, Any]) -> dict[str, Any] | None:
        method = message.get("method", "")
        if method == "ping":              # legacy liveness probe: empty result
            return {"jsonrpc": "2.0", "id": message["id"], "result": {}}
        if method == "logging/setLevel":  # removed in modern rev; still served here
            self.legacy_log_level = message["params"]["level"]
            return {"jsonrpc": "2.0", "id": message["id"], "result": {}}
        raise JsonRpcError(-32601, f"Unknown legacy method: {method}")

    async def _dispatch_modern(self, message: dict[str, Any]) -> dict[str, Any] | None:
        method = message.get("method", "")
        if method == "ping":
            # Modern-only behavior: unknown method + missing required _meta.
            # Exact code is implementation-defined (Versioning, rev 2026-07-28).
            raise JsonRpcError(-32601, "Method not found (ping removed in 2026-07-28)")
        if method not in self.modern_methods:
            raise JsonRpcError(-32601, f"Method not found: {method}")
        return await self._handle(method, message)  # type: ignore[arg-type]
```

### 9.4 Completion for resource templates (URI-variable completion)

```python
"""ref/resource completion: complete URI-template variables (Completion, rev 2026-07-28)."""
from __future__ import annotations

import os
from typing import Any

ALLOWED_ROOT = "/srv/shared/runbooks"   # path completion is a listing oracle — allowlist


def complete_resource_template(params: dict[str, Any]) -> dict[str, Any]:
    ref = params.get("ref", {})
    if ref.get("type") != "ref/resource":
        raise JsonRpcError(-32602, "ref.type must be ref/resource")
    template = ref.get("uri", "")        # e.g. "file:///{path}"
    if "{path}" not in template:
        raise JsonRpcError(-32602, "Template has no completable variables")
    typed = str(params.get("argument", {}).get("value", ""))

    base = os.path.join(ALLOWED_ROOT, typed) if typed else ALLOWED_ROOT
    if not os.path.realpath(base).startswith(ALLOWED_ROOT):
        return {"resultType": "complete", "completion": {"values": [], "total": 0,
                                                          "hasMore": False}}
    try:
        entries = sorted(os.listdir(base if os.path.isdir(base) else os.path.dirname(base)))
    except OSError:
        entries = []
    values = [e for e in entries][:100]   # schema cap: max 100 values
    return {"resultType": "complete", "completion": {
        "values": values, "total": len(values), "hasMore": False}}
```

## 10. Practical Engineering Scenarios

1. **Debugging a flaky tool call.** A `tools/call` against your deploy service fails
   intermittently. The client re-issues it with `io.modelcontextprotocol/logLevel:
   "debug"` in `_meta`; the server streams `notifications/message` frames (cache hit,
   retry, backoff decisions) on that request's response stream before the final
   result. One request, one debug stream, no server-side global level to reset — and
   nothing leaks to other concurrent requests.
2. **Migrating a pre-2026 server off protocol logging.** Your team's server used
   `logging/setLevel` + `notifications/message` since 2025. The migration: move logs
   to stderr (stdio deployment — the client's log pipeline already captures stderr)
   and add OTel spans with W3C `traceparent` propagation via `_meta`. Keep the
   `notifications/message` path only for legacy clients until the deprecation window
   closes (earliest removal ≥ 2027-07-28).
3. **A shared gateway caching tool lists.** Three hundred clients hit `tools/list`
   every minute. With `ttlMs: 300000, cacheScope: "public"`, your gateway serves the
   list from cache for 5 minutes; a `notifications/tools/list_changed` on the listen
   stream invalidates it instantly. Server load drops ~99%.
4. **Per-user resource reads.** `resources/read` returns a config file rendered per
   tenant. The decorator stamps `cacheScope: "private"` — the gateway MUST NOT share
   entries across authorization contexts (different token ⇒ different cache), while
   same-tenant repeats stay cheap for 30 seconds.
5. **Path completion for a runbook browser.** A prompt argument is a runbook path;
   `completion/complete` with `ref/resource` and `file:///{path}` turns the argument
   field into a directory browser — restricted to an allowlisted root because every
   completion request is a directory-listing probe.

## 11. Common Mistakes

1. **Emitting `notifications/message` without a log level on the request.** The
   server MUST NOT do it (Logging, rev `2026-07-28`). The bug typically appears as
   "helpful" always-on logging that floods clients that never asked.
2. **Delivering logs on the wrong stream.** Request-scoped means *that request's
   response stream* — never the `subscriptions/listen` stream, never another request's
   stream. Violating this breaks correlation and can interleave frames into the wrong
   JSON-RPC exchange.
3. **Implementing `logging/setLevel` on the modern path.** Removed in `2026-07-28`
   (SEP-2575). Modern clients will never send it; answering it for a modern client
   means you are mixing eras — the connection never ran `initialize`.
4. **Assuming a page size.** Clients MUST NOT assume fixed page sizes (Pagination, rev
   `2026-07-28`); servers may change page size between requests. Hard-coding "50 per
   page" client-side breaks the day the server tunes to 20.
5. **Treating `""` cursor as end-of-results.** The spec explicitly forbids it — an
   empty string is a valid cursor. The only end signal is a missing `nextCursor`.
6. **Caching MRTR retries.** Results from requests carrying `inputResponses` or
   `requestState` MUST NOT be cached (Caching, rev `2026-07-28`) — they depend on
   inputs outside the cache key. A client that caches them serves one user's answers
   to another.
7. **`cacheScope: "public"` on user-filtered lists.** If a list varies by caller, it
   is `"private"` — mislabeling it public lets a shared gateway serve tenant A's tool
   list to tenant B. The spec's security note: servers MUST NOT rely on `cacheScope`
   alone for access control, but they MUST label honestly.
8. **Negative or missing `ttlMs`.** Servers MUST provide `ttlMs >= 0`; clients treat
   negative as 0 and absent as 0. A server emitting `-1` to mean "forever" achieves the
   opposite.
9. **Unbounded completion responses.** The schema caps `values` at 100; returning 500
   suggestions is a spec violation and a UI-killer.

## 12. Security Implications

- **Log content is a disclosure channel.** The Logging spec's security rules
  (rev `2026-07-28`): log messages **MUST NOT** contain credentials or secrets, PII,
  or internal system details that could aid attacks; implementations SHOULD rate
  limit, validate data fields, control log access, and monitor for sensitive content.
  In practice: redact before serialize, and treat `data` as untrusted output that
  crosses to the client.
- **Completion is an enumeration oracle.** Every completion response reveals what
  exists (service names, file paths). The spec (Completion, rev `2026-07-28`) says
  implementations MUST validate inputs, rate limit, control access to sensitive
  suggestions, and prevent completion-based information disclosure. Allowlist roots
  for path completion; keep secret names out of vocabularies.
- **Cursors are attacker-controlled.** Sign them (HMAC) and bind them to the
  authorization view; a forged cursor should fail with `-32602`, not walk another
  tenant's list.
- **Cache poisoning via scope confusion.** `public` results may be shared across
  callers even from authenticated endpoints (Caching, rev `2026-07-28`) — the server
  MUST apply per-primitive access controls and MUST NOT rely on `cacheScope` alone.
  A `private` response cached by a shared intermediary is a data leak caused by your
  label.
- **Ping and era confusion.** A dual-era server must keep the eras separated: a
  modern request must never trigger legacy connection state (e.g., a `logging/setLevel`
  level set by another client), and a legacy client's `initialize` must not leak
  modern capabilities it cannot use.
- **OTel context is untrusted input too.** `traceparent`/`baggage` values arrive from
  the client; parse defensively (they MUST follow W3C formats per the base spec) and
  cap sizes before feeding them to your tracing backend.

## 13. Performance Considerations

- **Logging: budget per request, not per server.** The token bucket in §9.1 caps
  debug-flood damage per request; the spec's rate-limit SHOULD exists because a
  `logLevel: "debug"` request against a chatty handler can otherwise stream thousands
  of frames.
- **Completion: latency budget ~100 ms.** Interactive RPC. Keep vocabularies in
  memory; prefix-index large ones; the 100-value cap bounds serialization cost.
- **Pagination: O(page) serialization.** The expensive part of a 10,000-tool server
  is not the slice — it is JSON serialization and network. Page size is your tuning
  dial, and the spec lets you change it per request without breaking clients.
- **Caching: the cheapest request is the one not made.** `ttlMs` on the six cacheable
  operations is the single highest-leverage performance feature in the protocol for
  discovery-heavy fleets; pair it with deterministic list ordering (the changelog's
  SHOULD for `tools/list` ordering exists for prompt-cache hit rates — same logic
  applies to your lists).
- **TTL is not a polling interval.** Clients SHOULD NOT auto-refetch on TTL expiry;
  refetch on *need*, when stale. Pollers MUST jitter and backoff (Caching, rev
  `2026-07-28`) — a fleet of clients synchronized on a 5-minute TTL is a thundering
  herd.
- **stderr over the wire.** For stdio servers, stderr logging costs a pipe write —
  cheaper than serializing `notifications/message` frames, and it never competes
  with protocol traffic on stdout.

## 14. Engineering Trade-offs

- **Protocol logging vs stderr/OTel.** Protocol logs reach the user's client UI
  (great for interactive debugging of *their* request) but consume the response
  stream, require per-request opt-in, and are deprecated. stderr/OTel reaches your
  observability stack (great for fleet-wide debugging) but not the end user. The
  deprecation says: choose the second; keep the first only for legacy interop.
- **Per-request log level vs connection-wide level.** Per-request (the `2026-07-28`
  model) needs no state and composes with load balancing, but a client must repeat
  the field on every request it wants logged. Connection-wide (legacy) is one call,
  but it is exactly the session state the protocol removed. The statelessness win is
  worth the repetition.
- **Cursor opacity vs debuggability.** Opaque signed cursors are spec-compliant and
  tamper-proof, but when pagination breaks you cannot read a cursor in a bug report.
  Our compromise: base64 JSON payload (readable with the secret) + HMAC (integrity) —
  debuggable server-side, opaque client-side.
- **TTL length.** Long TTL = fewer refetches, staler data; short TTL = fresher, more
  load. The notification mechanism dissolves the dilemma when clients keep listen
  streams open; for clients that don't, bias short and let caching layers add slack.
- **Completion vocabulary size.** A 100-cap means large vocabularies need pagination
  *inside* completion (`hasMore` + client refines the prefix) — the spec gives you
  `total`/`hasMore` exactly for this; do not build a second RPC.
- **`cacheScope` granularity.** Per-operation (our decorator) is coarse but simple;
  per-result (compute scope from the content actually returned) is precise but easy
  to get wrong under deadline. Start per-operation; tighten `resources/read` first —
  it is the one that varies by user.

## 15. Official References

All URLs accessed 2026-12-19.

- Logging (server utility), revision `2026-07-28` — deprecation notice, per-request
  level, `notifications/message`:
  https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/logging
- Completion (server utility), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/completion
- Pagination (server utility), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/pagination
- Caching (server utility), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching
- Deprecated features registry, revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/deprecated
- Key changes (changelog), revision `2026-07-28` — ping/`logging/setLevel` removal,
  caching requirements:
  https://modelcontextprotocol.io/specification/2026-07-28/changelog
- Base protocol `_meta` (incl. `io.modelcontextprotocol/logLevel`, OTel keys),
  revision `2026-07-28`: https://modelcontextprotocol.io/specification/2026-07-28/basic/index
- Versioning and compatibility (dual-era behavior), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning
- stdio transport (stderr reserved for logs), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio
- Canonical TypeScript schema, revision `2026-07-28`:
  https://github.com/modelcontextprotocol/specification/blob/main/schema/2026-07-28/schema.ts
- SEP-2577 (deprecate Roots/Sampling/Logging):
  https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2577
- SEP-2575 (stateless protocol; remove ping, logging/setLevel):
  https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2575
- OpenTelemetry (migration target): https://opentelemetry.io/
- RFC 5424 (syslog severities): https://datatracker.ietf.org/doc/html/rfc5424#section-6.2.1

## 16. Practical Exercises

Work the exercises in `seasons/season-02/exercises/exercise-02-08.md`:

1. Implement the per-request logging gate + filter with rate limiting.
2. Build the caching decorator with per-operation policies and MRTR skip logic.
3. Wire the dual-era server: legacy `ping`/`logging/setLevel` behind `initialize`.
4. **Debug**: fix a client that caches `private` responses in a shared cache.
5. **Design**: choose TTL/scope values for five operations and defend them.

## 17. Knowledge Review

**Q1. In revision `2026-07-28`, how does a client request log messages for one
specific request, and what is the server forbidden from doing otherwise?**
A1. It includes `io.modelcontextprotocol/logLevel` in that request's `_meta`. The
server MUST NOT emit `notifications/message` for a request lacking the field; when
present, it MAY emit messages at or above the level on that request's response
stream, before the final response — and on no other stream (Logging, rev `2026-07-28`).

**Q2. What replaced `logging/setLevel`, and what is the long-term migration for the
whole Logging feature?**
A2. `logging/setLevel` was removed (SEP-2575, rev `2026-07-28`); the level now travels
per-request in `_meta`. The Logging feature itself is deprecated (SEP-2577): new
implementations SHOULD NOT adopt it; existing ones SHOULD migrate to stderr for stdio
transports or OpenTelemetry for structured observability; earliest removal is a
revision on or after 2027-07-28.

**Q3. Which six operations MUST carry caching hints on `complete` results, and which
results are never cacheable?**
A3. `server/discover`, `tools/list`, `prompts/list`, `resources/list`,
`resources/templates/list`, `resources/read`. Never cacheable: `input_required`
interim results, and results of MRTR retries (requests carrying `inputResponses` or
`requestState`) (Caching, rev `2026-07-28`).

**Q4. A client receives `nextCursor: ""` (empty string). What must it do?**
A4. Treat it as a valid cursor and continue paginating — the spec says an empty string
is a valid cursor and MUST NOT be treated as the end of results. Only a *missing*
`nextCursor` means end (Pagination, rev `2026-07-28`).

**Q5. What does `cacheScope: "private"` mean, and what MUST NOT happen to such
responses?**
A5. The response contains private data; caches MAY be reused for the same
authorization context, and MUST NOT be shared across authorization contexts (a
different access token requires a different cache). Servers MUST still apply real
access controls — `cacheScope` is not authorization (Caching, rev `2026-07-28`).

## 18. Chapter Examination

Take the chapter quiz: `assessments/season-02/quizzes/quiz-02-08.md` (10 questions:
the per-request logging model, deprecation timeline, completion result shape,
pagination client rules, TTL semantics, cache scope rules, ping removal and dual-era
behavior). Then proceed to chapter 02-09 — client features (sampling, roots,
elicitation) and the MRTR pattern that replaced server-initiated requests.
