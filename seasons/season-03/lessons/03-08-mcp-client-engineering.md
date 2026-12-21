# Chapter 03-08: MCP Client Engineering

```
Chapter:      03-08
Title:        MCP Client Engineering — the Python Client, Discovery, Subscriptions, Callbacks
Est. time:    5–7 hours
Prerequisites: Season 01 (asyncio 01-06; httpx 01-04), Season 02 (lifecycle & negotiation 02-04; client features 02-09; subscriptions 02-10; transports 02-11; the Raw MCP project), Season 03 chapters 03-01..03-07
Lesson file:  seasons/season-03/lessons/03-08-mcp-client-engineering.md
Exercises:    seasons/season-03/exercises/exercise-03-08.md
Quiz:         assessments/season-03/quizzes/quiz-03-08.md
SDK pin:      Python mcp 2.4.0 (PyPI; requires Python ≥3.11) — `uv add "mcp[cli]"`; Python 3.12, pydantic v2, httpx2, pytest
Spec revision: 2026-07-28 (primary; 2025-11-25 interop)
```

## 1. Chapter Introduction

Seasons 01–02 made you the *client* author twice: the Season 01 fake-model
client that drove a raw dispatcher, and the Season 02 Raw MCP client with its
pending-request table, `_meta` envelope injection, era probe, and
`subscriptions/listen` loop. This chapter is about never writing that
scaffolding again — and about what an SDK client still leaves to *you*, the
engineer assembling an agent.

The Python SDK's `Client` (pinned **mcp 2.4.0**) is "one object with one
lifecycle: construct it, enter `async with`, call methods. Every protocol verb
(list the tools, call one, read a resource, render a prompt) is an `async`
method on it that returns a typed result" ([docs/client/index.md]). Underneath
it is exactly your Season 02 machinery: the v2 rebuild put the client and the
server on "a dispatcher engine" that replaced the v1 `BaseSession` receive loop
([docs/whats-new.md]) — the pending-request table and era handling are in
there.

But an agent host is more than one connection. It is *many servers*, each with
its own era, timeout budget, cache policy, and namespace; a *watcher* keeping
caches and UIs current; and *callbacks* answering the questions servers ask
back. Those four concerns — multi-server composition, discovery caching,
subscriptions, callbacks — are the client patterns Season 08's agents will
assume, and none of them are one-liners. This chapter builds them.

> **Doc sources for this chapter** (local corpus, downloaded 2026-12-21):
> `py/docs_client_index.md`, `py/docs_client_transports.md`,
> `py/docs_client_caching.md`, `py/docs_client_callbacks.md`,
> `py/docs_client_subscriptions.md`, `py/docs_protocol-versions.md`,
> `py/docs_get-started_testing.md`, `py/docs_whats-new.md`. Every SDK claim
> below is quoted or paraphrased from those files.

## 2. Learning Objectives

After completing this chapter you can:

1. Construct a `Client` against all four transports — a URL string
   (Streamable HTTP), `StdioServerParameters` (a subprocess), any transport
   context manager, and an `MCPServer` object (in-process, for tests) — and
   explain why construction is free and `async with` is the whole lifecycle.
2. Read a connected client's facts (`server_info`, `server_capabilities`,
   `protocol_version`, `instructions`) and use `client.session` as the
   low-level escape hatch.
3. Explain the SDK's era handling: `mode="auto"` (probe `server/discover`,
   fall back to `initialize`), `mode="legacy"` (handshake, push-style
   features), a version pin (`mode="2026-07-28"`, no negotiation traffic,
   `server_info` is `None`), and reconnecting with `prior_discover=`.
4. Apply the 1:1 rule from Season 02 in SDK terms: **one `Client` per server**,
   and compose multiple servers with a client manager rather than shared
   connections.
5. Use the built-in response cache: what the server's `ttlMs`/`cacheScope`
   hints mean, `cache_mode="use"/"refresh"/"bypass"`, `CacheConfig` knobs
   (`default_ttl_ms`, `partition`, `store`, `share_public`), and the ten
   things the cache never does.
6. Open a `subscriptions/listen` stream with `client.listen(...)`, run the
   watcher beside the main flow, treat events as cues to refetch, and recover
   from both stream endings (graceful close and `SubscriptionLost`).
7. Answer server-initiated requests with callbacks — elicitation (form and
   URL mode), the deprecated sampling/roots pair — and state the rule that
   **registering a callback is declaring the capability**.
8. Build the Season 08 client layer: discovery caching with `prior_discover`,
   per-server timeout policy, and tool namespacing across servers.

## 3. Prerequisites

- **Season 01**: asyncio engineering (`01-06`), HTTP and httpx (`01-04`).
- **Season 02**: connection lifecycle and negotiation (`02-04`), client
  features (`02-09`), subscriptions (`02-10`), transports (`02-11`); the Raw
  MCP project's client (`seasons/season-02/season-project/raw-mcp/`) — you
  built the pending-request table and era probe by hand.
- **Season 03**: chapters 03-01..03-07 (SDK server fundamentals; the Rust
  client's lifecycle modes in 03-07 are the same design in a different
  language).
- Python 3.12, `mcp` 2.4.0 (`uv add "mcp[cli]"`), pydantic v2, httpx2,
  pytest. No paid APIs; everything runs in-process or on localhost.

## 4. Theory: Detailed Explanation

### 4.1 Construction and the lifecycle

`Client` takes one positional argument and resolves the transport from its
type ([docs/client/index.md, "What you can pass to `Client`"]):

- **A URL string** — `Client("http://localhost:8000/mcp")` — Streamable HTTP,
  "the transport you deploy behind". Add `auth=` for a token.
- **A `StdioServerParameters`** — the command to launch as a local
  subprocess, spoken to over its stdin and stdout.
- **A transport** — anything you can `async with ... as (read, write)`, such
  as `streamable_http_client(url, http_client=...)` around your own HTTP
  client.
- **An `MCPServer` (or low-level `Server`) instance** — connected
  in-process, no subprocess and no port; "that one is for tests".

Everything else is identical across the four. The lifecycle is the block:

```python
async with Client("http://localhost:8000/mcp") as client:
    ...
```

"Entering it connects and negotiates; leaving it disconnects. There is no
`connect()` / `close()` pair, and a `Client` cannot be reused after the block
ends." And construction is deliberately inert: "A `Client` you have
constructed is **not** connected. Construction only picks the transport;
`async with` is what opens it" — reach for the connection before entering and
the SDK raises `RuntimeError: Client must be used within an async context
manager` ([docs/client/transports.md]).

Inside the block, four read-only properties are already populated:
`client.server_info` (the server's identity, or `None` for a 2026-era server
that does not report one), `client.server_capabilities` (a capability the
server doesn't have is `None`; unknown ones live in `model_extra`),
`client.protocol_version` (here `"2026-07-28"`), and `client.instructions`.
`client.session` is "the underlying `ClientSession`, the low-level escape
hatch."

### 4.2 The verbs, and the three-part tool result

`list_tools()` returns a `ListToolsResult`; each tool carries `name`, `title`
(optional — `from mcp.shared.metadata_utils import get_display_name` picks
`title` or `name`), `description`, and `input_schema` ("everything a UI needs
to render an argument form, and everything a model needs to produce valid
arguments"). `call_tool(name, arguments)` returns a `CallToolResult` with
three readable parts:

- **`content`** — a list of content blocks; the union is `TextContent`,
  `ImageContent`, `AudioContent`, `ResourceLink`, or `EmbeddedResource`.
  "Narrow with `isinstance(block, TextContent)` before touching `block.text`"
  — the union is honest, and so is your code.
- **`structured_content`** — the tool's return value as JSON, matching the
  declared `output_schema`. `call_tool` checks it and "raises a `RuntimeError`
  if it doesn't match"; skip the check with
  `Client(url, validate_tool_results=False)`.
- **`is_error`** — "A tool that raises does **not** raise in your client. It
  comes back as an ordinary result with `is_error=True`." A `ToolError`'s
  message lands in `content` where the model can read it and retry; a
  `does_not_exist` tool name is also `is_error=True` with `Unknown tool: ...`
  in `content`. "A `Client` method raises `MCPError` when the server answers
  with a JSON-RPC **error** instead of a result."

Resources come in pairs — `list_resources()` (concrete URIs) and
`list_resource_templates()` (parameterized; "a template isn't readable until
you fill it in") — plus `read_resource(uri)` which takes a plain `str` and
works on both. Prompts: `list_prompts()`, `get_prompt(name, arguments)` with
`str -> str` arguments. Completions: `complete(ref, argument)`. Every `list_*`
method takes a `cursor=` keyword and every result carries `next_cursor`;
`list_all_tools` is "correct against every server" (it loops until
`next_cursor is None`).

### 4.3 Era detection and the four modes

"You never picked a protocol version. By default the `Client` probes the
server and falls back to the classic handshake on older ones" — that is
`mode="auto"`, and it is the default ([docs/protocol-versions.md]):

- **`mode="auto"`** — "Entering `async with` sends a single `server/discover`
  probe at the newest version this SDK speaks." A modern server answers; an
  older one "has never heard of `server/discover` and returns an error. The
  client falls back to the classic `initialize` handshake." `MCPServer`
  answers `server/discover` on every transport, so against your own server
  `auto` always lands on `2026-07-28`.
- **`mode="legacy"`** — never probes; runs the `initialize` handshake. You
  want it "for the **push-style** features": a server-initiated request
  (sampling, push elicitation, `message_handler`) "only exists on a
  handshake-era session. At 2026-07-28 it is gone. The server *returns* its
  questions and you retry the call with the answers."
- **A version pin** — `mode="2026-07-28"`: "A pin sends **nothing**. No probe,
  no handshake." The trade: `client.server_info` is `None` (the client never
  asked), and every capability is `None`. Only modern versions are pinnable;
  a handshake-era string is rejected at construction.
- **`prior_discover=`** — the fix for the pin's cost: after an `auto`
  connection, `client.session.discover_result` holds the exact
  `DiscoverResult`; hand it back on the next connection and "The second
  connection made **zero** negotiation round trips and still knows exactly
  who it is talking to." `DiscoverResult.model_dump_json()` persists it;
  `model_validate_json` brings it back in the next process. `prior_discover=`
  "only does anything when `mode` is a version pin."

| You write | Negotiation traffic | You get |
| --- | --- | --- |
| `Client(target)` | one `server/discover` probe; `initialize` if it fails | newest mutual version, either era |
| `Client(target, mode="legacy")` | the `initialize` handshake | handshake era; server-initiated requests work |
| `Client(target, mode="2026-07-28")` | none | that version, pinned; `server_info` is `None` |
| `Client(target, mode="2026-07-28", prior_discover=saved)` | none | pinned, *and* the identity you saved |

### 4.4 One Client per server

Season 02's 1:1 session rule — a connection is a session is a server —
carries into the SDK unchanged, and the transports page makes it concrete for
the multi-user case: "When your application calls a server on behalf of many
users, give each user their own `Client`. They can still share one
**connection pool**, an `httpx2.AsyncHTTPTransport`" ([docs/client/
transports.md]). The same structure serves the multi-*server* case: one
`Client` per server, each with its own era, cache, and timeouts. What you
compose is *clients*, not connections.

Two operational rules from the same page: "Don't swap tokens on one shared
`Client`. It has one **cache**, and the cache doesn't look at headers: a
resource read for Alice can be served to Bob." And the pool owns the block:
"Here `async with` goes on the **pool**, not on each `httpx2.AsyncClient`."

### 4.5 Discovery caching: the server declares, the client honors

The 2026-07-28 caching hints ([docs/client/caching.md]): every result for
`tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`,
`resources/read`, and `server/discover` carries `ttlMs` (how long the client
may treat it as fresh) and `cacheScope` (`"public"` = shareable across users,
`"private"` = one authorization context). "The server doesn't cache anything.
The fields are a *declaration*." Defaults are always safe: "Out of the box
every result says `ttlMs: 0, cacheScope: "private"`: immediately stale, never
shared."

On the client side the hints are honored for you: "`Client` honors the hints
for you: it has a built-in response cache, on by default. A result that
arrives carrying a `ttlMs` is stored, and an identical call within that TTL is
served from the cache with no round trip. A result that carries *no* hint is
not cached." Per call, `cache_mode=` on the five caching verbs:

- `"use"` (default) — serve a fresh entry if there is one, store the fetch
  if not.
- `"refresh"` — never serve; fetch and store, replacing what was cached.
- `"bypass"` — round trip with no cache read or write.

"One rule sits above `"use"`: **calls carrying `meta` always reach the
server**" — a request with `meta` set (a progress token, tracing fields)
expects a wire request, so under `"use"` it is treated as `"refresh"`.

`CacheConfig` knobs: `default_ttl_ms` (TTL for hint-less results; default
`0`), `store` (swap in a Redis-backed `ResponseCacheStore`; the contract
types are importable from `mcp.client`), `partition` (the
authorization-context label — "Derive `partition` from a **verified
credential**... Never derive it from request-supplied data, and never from the
server URL"), `target_id` (name an in-process server), `share_public`
(serve server-asserted-public entries across partitions — off by default,
constructor-level only), and `clock` (inject a wall clock so expiry tests
need no sleeping). Cache keys carry the server's identity — the URL "byte-
exact" (no normalization), sha256-hashed before entering key material.

The cache's "never" list is engineering-relevant, so it is worth internalizing:
session-tier calls (`client.session.list_tools()`) bypass it; `server/discover`
stays out of it; continuation pages are never cached; multi-round-trip reads
are never cached (a spec MUST); eviction needs notifications (and the modern
in-process path "does not deliver standalone notifications today"); eviction
is eventual, not instantaneous; **no stale-if-error** ("An expired entry is
never served because the refetch failed; the error propagates"); no early
re-fetch; no coalescing ("Two concurrent identical calls are two fetches");
no TTL beyond 24 hours (`mcp.client.caching.MAX_TTL_MS`); and no serving
across protocol eras.

### 4.6 Subscriptions from the client side

"A subscription is one context manager. Entering it sends the request, with
your keyword arguments as the subscription filter, and waits for the server's
acknowledgment, so the stream is live by the time the block starts"
([docs/client/subscriptions.md]). Iteration yields four typed events:
`ToolsListChanged`, `PromptsListChanged`, `ResourcesListChanged`, and
`ResourceUpdated(uri=...)`.

The mental model is the Season 02 one: "An event says *what changed*, never
*how*. That is why `follow_board` calls `read_resource` and `list_tools`: the
event is a cue to refetch." Duplicate unconsumed events collapse into one;
only identical events collapse. `sub.honored` is the filter the server
acknowledged (a server that supports fewer kinds acknowledges less);
`sub.subscription_id` is the listen request's id, "stamped on every frame of
this stream. Several subscriptions can be open at once, each demultiplexed by
its own id."

The order is the point: "Nothing is replayed, so an event published before
your stream existed is missed. Entering `client.listen(...)` waits for the
acknowledgment, so every change from that moment on reaches your watcher, and
the snapshot you take inside the block cannot miss one." Open the
subscription, then start the watcher as a task; requests run freely beside an
open stream on the same client.

Streams end two ways, "both ordinary control flow. A graceful server close
ends the `async for`; an abrupt drop raises `SubscriptionLost`." The
difference "is diagnostic, not a difference in what to do next: the stream is
gone, nothing was replayed, and a watcher that still cares re-listens and
refetches" — and "Back off before re-listening." One local cause:
`SubscriptionLost` also fires when "The client holds at most 1024 unconsumed
events" — keep the loop body short. Entering `listen()` can also raise
`MCPError`, `TimeoutError`, and `ListenNotSupportedError` ("a pre-2026
connection... the last never heals"). "Leaving the block is the
unsubscribe."

### 4.7 Callbacks: answering the server

"A server can also ask the **client** for things: to put a question to the
user, to sample the user's model, to list the user's workspace folders. You
answer those requests by passing **callbacks** to `Client(...)`"
([docs/client/callbacks.md]).

The elicitation callback is `async (context, params) -> ElicitResult`:
`params.message` is the question, `params.requested_schema` the JSON Schema of
the answer (form mode); a `"url"` request carries `params.url` instead — "One
callback handles both; branch on `params.mode`." Return
`ElicitResult(action="accept", content={...})`, `"decline"`, or `"cancel"`;
`ErrorData(...)` refuses the request and fails the whole call.

The rule that bites everyone: **registering a callback is the declaration.**

| you pass | the client declares |
| --- | --- |
| `elicitation_callback=` | `"elicitation": {"form": {}, "url": {}}` |
| `sampling_callback=` | `"sampling": {}` |
| `list_roots_callback=` | `"roots": {"listChanged": true}` |
| none of them | `{}` |

Connect without `elicitation_callback` and call a tool that elicits anyway:
"The server's `elicitation/create` request still reaches your client, and the
SDK answers it for you, with an error... That error sinks the whole call" —
`MCPError: Elicitation not supported` (a `-32600` protocol error, "not a tool
error: there is nothing for the model to read and retry"). Declare only form
mode (`elicitation_capabilities` with `form=FormElicitationCapability()`)
and a URL request is refused with `-32602`: `MCPError: Elicitation mode 'url'
not supported`.

Era note, straight from the docs: "`mode="legacy"` on the `Client(...)` call
is doing real work. By default `Client(...)` negotiates the modern protocol
path, and that path has no back-channel for server-to-client requests:
`ctx.elicit` fails before your callback ever runs... On a 2026-07-28 session
the callback isn't dead, it's fed differently: when a tool returns an
`InputRequiredResult` carrying an `ElicitRequest`, `Client` dispatches that
entry to the same `elicitation_callback` and retries the call for you." So:
push-style callbacks need `mode="legacy"`; MRTR-fed callbacks work on the
modern path automatically.

The deprecated pair — `sampling_callback` (receives
`CreateMessageRequestParams`, returns `CreateMessageResult`; "You run the
model, however you like; the SDK only carries the request") and
`list_roots_callback` (no params, returns `ListRootsResult`) — "serve RPCs the
2026-07-28 spec removes"; they are still dispatched from
`InputRequiredResult` entries on modern connections. Two more callbacks
handle notifications and declare nothing: `logging_callback` (deprecated
protocol logging; on 2026-era connections "pass `log_level=` to `Client(...)`
to stamp that opt-in on every request") and `message_handler` — the catch-all
for "every server notification the session surfaces... and on a stream-backed
transport so does every transport-level `Exception`". The one pattern worth
knowing: `if isinstance(message, Exception): raise message`, "so a broken
connection fails loudly instead of vanishing."

### 4.8 Timeouts and failure classes (the client half of 03-09)

"By default a call has **no time limit**. If a tool hangs, `call_tool` keeps
waiting. Set one with `read_timeout_seconds`" — on the `Client` (per
connection) and overridable per `call_tool`. On expiry: "`RequestTimeoutError`
with a message like `Request 'tools/call' timed out`. The client is still
usable." Two warnings: "Progress notifications don't reset the timeout, so
set it long enough for the whole call", and "On a timeout the client also
cancels the request, but the tool may finish anyway, so be careful about
retrying one that changes something."

Three exceptions, "all imported from `mcp`": `RequestTimeoutError`,
`ConnectionClosedError` ("a stdio server exited, or an open SSE stream
ended"), `SessionNotFoundError` ("only 2025-era HTTP connections have a
session... Leave the `async with` block and connect with a new `Client`").
"All three are subclasses of `MCPError`, so catch them first. Check the
exception's **class**, not `error.code`." Network errors over Streamable HTTP
close the whole client unless the server had started streaming; opt out with
`keep_open_on_network_error=True` — "The call raises `ConnectionClosedError`,
with the `httpx2` error as its `__cause__`. The client stays open... Nothing
is retried." Chapter 03-09 builds the retry policy on top of these classes.

## 5. Fundamental Concepts

- **`Client(x)` resolves the transport by type** — URL string, subprocess
  params, transport context manager, or server object. One API, four wires.
- **`async with` is the lifecycle** — connect + negotiate on enter,
  disconnect on exit; construction is inert; no reuse after the block.
- **Era handling is a constructor argument** — `mode=` with `auto`/`legacy`/
  pin, plus `prior_discover=` to skip negotiation on reconnects.
- **One `Client` per server (and per principal)** — the Season 02 1:1 rule;
  compose clients, share pools, never swap tokens on a live client.
- **The response cache** — server-declared freshness (`ttlMs`/`cacheScope`),
  client-honored, per-call `cache_mode`, `CacheConfig` for stores and
  partitions.
- **`listen()` streams** — one long-lived `subscriptions/listen` request whose
  response *is* the stream; events are cues, not payloads; acknowledgment
  gates the snapshot.
- **Callbacks are capabilities** — registering one declares it; the SDK
  refuses undeclared server requests on your behalf, and the whole call
  fails.
- **Typed failure classes** — `RequestTimeoutError` / `ConnectionClosedError`
  / `SessionNotFoundError` under `MCPError`; class, not code.

## 6. Technical Architecture

A production agent's client layer, in layers:

```
┌───────────────────────────────────────────────────────────────┐
│ Agent core (Season 08): planner, tool selection, context budget │
├───────────────────────────────────────────────────────────────┤
│ ClientManager (yours, §9.1):                                   │
│  server registry → one Client per server                        │
│  namespaced tool index:  "github.create_issue" → (client, tool)│
│  per-server policy: timeout, cache_mode, era pin, callbacks     │
├───────────────────────────────────────────────────────────────┤
│ mcp.Client (SDK): dispatcher engine, era probe/fallback,        │
│  response cache (CacheConfig), pending-request table,           │
│  listen() demux by subscription_id, callback dispatch           │
├───────────────────────────────────────────────────────────────┤
│ Transport (SDK or yours): streamable_http_client / stdio_client │
│  / in-process — yields (read, write) message streams            │
└───────────────────────────────────────────────────────────────┘
```

The `ClientManager` layer is the part the SDK does not give you, and the part
every host eventually writes: it owns the *fan-out* (which servers), the
*naming* (which tool on which server), and the *policy* (per-server timeouts
and cache modes). Everything below it is SDK. Season 02's Raw MCP client was
the middle two layers by hand; you are now only writing the top one.

## 7. Internal Execution Details

- **The dispatcher engine.** The v2 client "runs on the new dispatcher
  engine" that replaced v1's `BaseSession` ([docs/whats-new.md]); it is what
  makes "a timed-out client request now actually cancels the server-side
  handler" possible on in-process connections.
- **HTTP client defaults.** Passing a URL wraps `streamable_http_client(...)`
  "on top of an `httpx2.AsyncClient` configured the way MCP needs: a 30-second
  timeout for connect/write/pool, and a 300-second read timeout because the
  server may hold a response stream open." If you build your own
  `httpx2.AsyncClient`, keep a `timeout=` — the default is httpx2's 5 seconds.
- **No `headers=` anymore.** `streamable_http_client`'s parameters are
  `url`, `http_client`, `terminate_on_close`, `max_sse_event_size`, and
  `keep_open_on_network_error`; "Headers, authentication, proxies, and
  timeouts live on the one `httpx2.AsyncClient` you pass in." Per-request
  headers (correlation IDs) go through a `ContextVar` + httpx2 request hook.
- **Redirect policy.** "The transport connects to the URL you gave it, and
  only that origin" — same-origin `307`/`308` and `http→https` on the same
  host are followed; anything else fails with `Redirect to … not followed`.
- **stdio subprocess hygiene.** Entering the block spawns the process;
  leaving "shuts the subprocess down: close stdin, wait, kill if it
  lingers." The child's stderr goes to yours (`stdio_client(server,
  errlog=...)` to redirect). "The child does **not** inherit your
  environment. It gets a minimal allow-list (`HOME`, `LOGNAME`, `PATH`,
  `SHELL`, `TERM` and `USER` on POSIX)... Pass it explicitly with `env=`."
- **SSE event cap.** `max_sse_event_size` defaults to 1 MiB per event;
  an oversized event fails that request (or, on the background GET stream,
  is logged and the stream retried).
- **Cache eviction mechanics.** `list_changed` evicts the matching cached
  listing; `resources/updated` evicts "exactly its URI" — a sub-resource URI
  does not evict a cached read of its parent; refetch the parent with
  `cache_mode="refresh"`. Eviction is eventual (wire-path notifications are
  dispatched from spawned tasks).
- **Subscription capacity.** 1024 unconsumed events client-side; exceeding
  loses the subscription (`SubscriptionLost`) rather than growing.

## 8. Diagrams

**Connect-time era decision (`mode="auto"`):**

```
        async with Client(url) as client:
                     │ enter
                     ▼
        send server/discover probe (newest SDK version)
                     │
        ┌────────────┴────────────────┐
   DiscoverResult                error (older server)
        │                            │
        ▼                            ▼
 adopt result; protocol_version   initialize handshake
 = "2026-07-28"                   → 2025-era version
 (no further negotiation)         → notifications/initialized
        │                            │
        └────────────┬───────────────┘
                     ▼
   connected: server_capabilities / server_info / instructions populated
```

**The MRTR-fed callback on a modern session:**

```
 client                          server
   │ tools/call ────────────────────▶
   │                                │ tool needs input
   │ ◀───────── result: resultType "input_required",
   │             inputRequests { q1: ElicitRequest }, requestState
   │
   │ Client dispatches q1 to your elicitation_callback
   │ (same function you registered; no mode="legacy" needed)
   │
   │ tools/call (retry, fresh id) ─▶
   │   inputResponses { q1: ... }, requestState echoed verbatim
   │ ◀───────── final CallToolResult
```

**Watcher beside the main flow:**

```
   open subscription first        then, concurrently
   ───────────────────────        ─────────────────────────
   async with client.listen(      task A: watcher
     tools_list_changed=True,       async for event in sub:
     resource_uris=[...]):            refetch (event is a cue)
     snapshot = list_tools()       task B: agent loop
     start watcher task              result = await client.call_tool(...)
     ... run agent ...              (requests flow beside the open stream)
   leave block = unsubscribe
```

## 9. Code Examples

### 9.1 The Season 08 client layer: one Client per server, namespacing, per-server policy

The flagship example. A `ClientManager` that owns one `Client` per server,
builds a namespaced tool index, applies per-server timeout and cache policy,
and persists discovery results for fast reconnects.

```python
"""client_manager.py — multi-server client layer for an agent host."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mcp import Client
from mcp.types import CallToolResult, Tool


@dataclass
class ServerPolicy:
    """Per-server knobs the SDK exposes, gathered in one place."""
    # No time limit by default in the SDK; an agent host should set one.
    read_timeout_seconds: float = 30.0
    # "refresh" forces refetch+store; "bypass" skips the cache entirely.
    default_cache_mode: str = "use"
    # None → mode="auto" (probe + fallback). "legacy" for push-style
    # callbacks; "2026-07-28" to pin (pair with prior_discover below).
    mode: str | None = None


@dataclass
class ManagedServer:
    name: str            # namespace prefix, e.g. "github"
    target: Any          # URL str | StdioServerParameters | transport
    policy: ServerPolicy = field(default_factory=ServerPolicy)
    client: Client | None = None
    tools: list[Tool] = field(default_factory=list)


class ClientManager:
    """One Client per server (the Season 02 1:1 rule), composed."""

    def __init__(self, cache_dir: Path | None = None) -> None:
        self._servers: dict[str, ManagedServer] = {}
        self._index: dict[str, tuple[ManagedServer, Tool]] = {}
        self._cache_dir = cache_dir

    def register(self, name: str, target: Any, policy: ServerPolicy | None = None) -> None:
        self._servers[name] = ManagedServer(
            name=name, target=target, policy=policy or ServerPolicy()
        )

    def _discover_path(self, name: str) -> Path | None:
        if self._cache_dir is None:
            return None
        p = self._cache_dir / f"{name}.discover.json"
        return p if p.exists() else None

    async def connect(self, name: str) -> Client:
        srv = self._servers[name]
        kwargs: dict[str, Any] = {
            "read_timeout_seconds": srv.policy.read_timeout_seconds,
        }
        if srv.policy.mode:
            kwargs["mode"] = srv.policy.mode
            saved = self._discover_path(name)
            if srv.policy.mode != "legacy" and saved:
                # Pin + prior_discover: zero negotiation round trips,
                # and server_info is populated from the saved DiscoverResult.
                kwargs["prior_discover"] = _load_discover(saved)
        client = Client(srv.target, **kwargs)
        await client.__aenter__()          # the manager owns the lifecycle
        srv.client = client
        await self.refresh_tools(name)
        return client

    async def refresh_tools(self, name: str) -> None:
        srv = self._servers[name]
        assert srv.client is not None
        result = await srv.client.list_tools(
            cache_mode=srv.policy.default_cache_mode
        )
        srv.tools = result.tools
        for tool in result.tools:
            # Namespacing: the index the agent sees is "server.tool".
            self._index[f"{srv.name}.{tool.name}"] = (srv, tool)

    def lookup(self, namespaced: str) -> tuple[ManagedServer, Tool]:
        try:
            return self._index[namespaced]
        except KeyError:
            raise KeyError(f"unknown tool {namespaced!r}; "
                           f"known: {sorted(self._index)}") from None

    async def call(self, namespaced: str, arguments: dict[str, Any]) -> CallToolResult:
        srv, tool = self.lookup(namespaced)
        assert srv.client is not None
        result = await srv.client.call_tool(tool.name, arguments)
        if result.is_error:
            # Tool errors are part of the conversation: surface them to the
            # model, don't raise. Protocol errors raise MCPError on their own.
            return result
        return result

    async def disconnect(self, name: str) -> None:
        srv = self._servers[name]
        if srv.client is not None:
            await srv.client.__aexit__(None, None, None)
            srv.client = None

    async def aclose(self) -> None:
        for name in list(self._servers):
            await self.disconnect(name)


def _load_discover(path: Path):
    from mcp.types import DiscoverResult
    return DiscoverResult.model_validate_json(path.read_text())
```

Usage — three servers, three eras, one index:

```python
from mcp import StdioServerParameters

manager = ClientManager(cache_dir=Path(".cache"))

# Streamable HTTP, default era handling, tight timeout.
manager.register("github", "https://mcp.internal.example.com/mcp",
                 ServerPolicy(read_timeout_seconds=10))

# A local stdio server: subprocess launch, env allow-list applies.
manager.register(
    "fsops",
    StdioServerParameters(command="uv", args=["run", "fsops-server"],
                         env={"FSOPS_ROOT": "/srv/data"}),
)

# A pinned modern server with a saved discovery result.
manager.register("ci", "https://ci.internal.example.com/mcp",
                 ServerPolicy(mode="2026-07-28"))

await manager.connect("github")
result = await manager.call("github.create_issue",
                            {"title": "flaky e2e", "repo": "acme/api"})
```

Design notes, each traceable to the docs: the per-server timeout exists
because "By default a call has **no time limit**"; the `cache_mode` default
comes from the five caching verbs; `prior_discover` is only meaningful with a
version pin; and the namespaced index (`github.create_issue`) is the pattern
Season 08's tool selection will consume — the SDK gives you `tool.name` per
server, and *you* own collision-free naming across servers.

### 9.2 The watcher: `listen()` beside the main flow

Straight from the subscriptions page's shape: open the stream first, snapshot
inside the block, then run the watcher as a task while the agent works.

```python
"""watcher.py — keep the tool index current via subscriptions/listen."""
from __future__ import annotations

import anyio
# SubscriptionLost is named by the subscriptions docs ("an abrupt drop
# raises SubscriptionLost"); the client's other typed exceptions are
# documented as "all imported from mcp" — verify the exact path against
# your installed SDK version.
from mcp import Client, SubscriptionLost


async def watch_tools(client: Client, on_change) -> None:
    """Re-list tools whenever the server says the list changed."""
    async with client.listen(tools_list_changed=True) as sub:
        # Entering waited for the acknowledgment: this snapshot cannot
        # miss an event published from this moment on.
        await on_change(await client.list_tools())
        async for event in sub:
            # Events are cues to refetch, never payloads — and the docs'
            # own pattern is attribute dispatch, not isinstance: "Read
            # `event.uri` rather than assuming which resource moved."
            uri = getattr(event, "uri", None)
            if uri is not None:                    # a ResourceUpdated event
                await on_change(await client.read_resource(uri))
            else:                                  # a list-changed event
                await on_change(await client.list_tools())
            # Leaving the block is the unsubscribe.


async def keep_following(client: Client, on_change) -> None:
    """A watcher that survives both stream endings, with backoff."""
    delay = 0.5
    while True:
        try:
            await watch_tools(client, on_change)
            # Graceful close: the server shed us (maybe a big backlog).
            # Not a signal to stop watching.
        except SubscriptionLost:
            pass  # abrupt drop OR we fell >1024 events behind: same response
        await anyio.sleep(delay)
        delay = min(delay * 2, 30)  # back off before re-listening
```

Rules encoded: the snapshot goes inside the block ("Nothing is replayed");
the loop body stays short (the 1024-event cap); both endings re-listen and
refetch; the backoff grows. `ListenNotSupportedError` (a pre-2026 connection)
is deliberately *not* caught — "the last never heals."

### 9.3 Callbacks: one elicitation handler, both eras

The same callback serves a legacy push request and a modern MRTR round; the
era decides how it is fed, and the client declares only what it can do.

```python
"""callbacks.py — answer the server's questions."""
from __future__ import annotations

from mcp import Client
from mcp.types import ElicitResult, IncomingMessage


async def elicit(context, params) -> ElicitResult:
    """async (context, params) -> ElicitResult — one callback, both modes."""
    if params.mode == "form":
        # params.requested_schema describes the answer; a real host renders
        # a form from it. Auto-answering for the lab:
        return ElicitResult(action="accept", content={"name": "Ada Lovelace"})
    # params.mode == "url": open params.url, wait, then report the action.
    return ElicitResult(action="decline")


async def on_message(message: IncomingMessage) -> None:
    """Catch-all for notifications and transport-level exceptions."""
    if isinstance(message, Exception):
        raise message          # fail loudly instead of vanishing
    # else: a ServerNotification; log or route as needed.


def make_client(target, *, legacy: bool = False) -> Client:
    return Client(
        target,
        # Push-style server requests only exist on a handshake-era session;
        # pin it when the server is known to elicit mid-call the old way.
        mode="legacy" if legacy else None,
        elicitation_callback=elicit,   # registers → declares the capability
        message_handler=on_message,    # notifications declare nothing
    )
```

The failure modes to remember, both from the docs: connect *without*
`elicitation_callback` and an eliciting tool fails the whole call with
`MCPError: Elicitation not supported` (the SDK answered for you, with an
error); declare only form mode and a URL request is refused with
`Elicitation mode 'url' not supported` (`-32602`). On a modern session the
same callback is fed from `InputRequiredResult` entries — "when a tool
returns an `InputRequiredResult` carrying an `ElicitRequest`, `Client`
dispatches that entry to the same `elicitation_callback` and retries the call
for you."

## 10. Practical Engineering Scenarios

1. **The agent host.** Your Season 08 agent needs five servers (VCS, CI,
   docs, DB, ticketing). The `ClientManager` pattern (§9.1) gives you one
   connection each, a namespaced index, and a single place to set
   `read_timeout_seconds` per server — the VCS server gets 10 s, the DB
   report server gets 120 s.
2. **Fast cold starts.** A CLI agent reconnects to known servers on every
   invocation. Save each `DiscoverResult` after the first `auto` connection
   (`client.session.discover_result.model_dump_json()`), reconnect with
   `mode="2026-07-28", prior_discover=saved`, and pay zero negotiation round
   trips.
3. **A shared gateway, many users.** One `httpx2.AsyncHTTPTransport` pool,
   one `Client` per user, `CacheConfig(partition=<verified subject>)` —
   "Never derive it from request-supplied data, and never from the server
   URL." A Redis-backed `ResponseCacheStore` shares cache entries across
   processes; `share_public=True` only if you trust every server's `public`
   stamps fleet-wide.
4. **A UI that stays current.** The watcher (§9.2) keeps a tool list and a
   config resource fresh; the agent's tool-selection prompt is rebuilt on
   `ToolsListChanged`, and the UI refetches on `ResourceUpdated`.
5. **Talking to an old server.** A vendor server still elicits mid-call with
   a push request: `mode="legacy"` plus the callbacks. A modern server with
   the same tool needs no flag — the MRTR auto-loop feeds the same callback.

## 11. Common Mistakes

- **Using a `Client` outside its block** (or reusing it after). The SDK
  raises `RuntimeError: Client must be used within an async context manager`;
  construction resolved nothing.
- **Sharing one `Client` across users or servers.** One cache, one era, one
  authorization context: "a resource read for Alice can be served to Bob."
  One `Client` per server, per principal.
- **Expecting `is_error` results to raise.** "A tool that raises does **not**
  raise in your client" — check `is_error` before trusting
  `structured_content`.
- **Reading `block.text` without narrowing.** `content` is a union; the type
  checker is right to stop you.
- **Catching `error.code` instead of the class.** "A server can use the same
  codes for its own errors"; catch `RequestTimeoutError` /
  `ConnectionClosedError` / `SessionNotFoundError` before `MCPError`.
- **Omitting callbacks and hoping.** Registering is declaring; without the
  declaration the SDK refuses the server's request *for you* and the call
  fails with a protocol error the model cannot read.
- **Forgetting `mode="legacy"` for push-style servers** — and forgetting to
  *drop* it for modern ones, where the same callbacks are MRTR-fed.
- **Treating subscription events as payloads.** They are cues; refetch.
- **Retrying a timed-out mutation.** "The tool may finish anyway, so be
  careful about retrying one that changes something."
- **Assuming the cache coalesces or serves stale.** It does neither: two
  concurrent identical calls are two fetches, and an expired entry is never
  served because the refetch failed.

## 12. Security Implications

- **The cache partition is a security boundary.** "Derive `partition` from a
  **verified credential**... The SDK is a library with no authentication of
  its own: the trust anchor is whoever constructs the `CacheConfig`." A
  multi-tenant gateway mints one `CacheConfig` per authenticated principal.
- **`share_public=True` trusts the server fleet-wide.** "A server that
  stamps `"public"` on per-tenant data (by bug or by malice) then leaks one
  tenant's response to the others." Default off; enable only with a server
  you control.
- **`cacheScope` is a label, not a lock.** "Mark a result `"public"` only
  when it is identical for every caller, and never use `cacheScope` as
  access control."
- **stdio children get an allow-listed environment by design** — "so nothing
  sensitive leaks into a process you may not have written." Pass secrets
  explicitly with `env=`; do not widen the allow-list reflexively.
- **Redirects are pinned to the origin.** A cross-origin redirect fails
  loudly instead of silently following an attacker-controlled hop; configure
  the final URL.
- **`_meta` is not a secret channel.** "Never put a secret in any part of a
  tool result" — and the same discipline applies to what you let callbacks
  return: elicitation content goes into the conversation.
- **URLs enter cache keys hashed, but don't log the pre-hash form.** "a URL
  carrying secrets in its query string never appears in store keys. Don't
  log the pre-hash form yourself, either."

## 13. Performance Considerations

- **The response cache is the cheapest win.** On by default; costs nothing
  against servers that send no hints; `default_ttl_ms` opts hint-less
  servers in deliberately.
- **`prior_discover` removes the probe from every cold start.** One saved
  JSON blob per server; "The second connection made **zero** negotiation
  round trips."
- **Timeouts are load control.** No default limit means one hung server can
  pin agent tasks forever; `read_timeout_seconds` per server (and per call)
  bounds the blast radius. Remember: progress does not reset the clock.
- **The connection pool is shared, clients are not.** "Each new `Client`
  costs a few extra requests, so keep it open while that user has calls to
  make"; the pool amortizes the sockets.
- **Watcher economics.** Duplicate events collapse; refetch on event, not
  on timer. The 1024-event cap means a slow consumer loses the stream —
  do slow work outside the loop body.
- **No coalescing** means thundering-herd refetches after a `list_changed`:
  batch your refetches, and let `cache_mode="refresh"` write once per
  server rather than once per concurrent task.

## 14. Engineering Trade-offs

- **`Client(mcp)` in-process vs a real transport.** In-process is the test
  and embedding path — "no subprocess, no port, no bytes on a wire" — but it
  hides transport bugs (framing, headers, redirects) that only a real HTTP
  or stdio run will show. Test both; the docs' own pattern is in-process for
  logic, HTTP for the wire.
- **`mode="auto"` vs pinning.** Auto costs one probe per cold start and
  works against any era; a pin + `prior_discover` costs zero but is "a
  promise *you* make" — a server that upgraded or vanished is discovered
  only when a call fails.
- **Push callbacks (`mode="legacy"`) vs MRTR.** Legacy push gives you
  mid-call server requests on a live session; the modern path returns
  questions and retries. MRTR is the future (2026-07-28 has no back-channel),
  but stateless retries carry `requestState` — and stateless retries do not
  hold a connection open per waiting human.
- **Built-in cache vs your own store.** The default in-memory store is per
  client; a shared Redis store amortizes across processes at the cost of
  "up to two sequential store `get`s" per lookup and a partition discipline
  you must get right.
- **`keep_open_on_network_error=True`** buys call-level failure isolation at
  the cost of a client that may be half-broken; the docs' guidance is to pair
  it with timeouts and to remember "Nothing is retried."

## 15. Official References

All URLs accessed 2026-12-21. Local copies verified against the SDK doc
corpus downloaded the same day (Python SDK `mcp` 2.4.0 docs).

- Python SDK repository: https://github.com/modelcontextprotocol/python-sdk
- Client docs (local): `.../mcp-sdks/py/docs_client_index.md`,
  `docs_client_transports.md`, `docs_client_caching.md`,
  `docs_client_callbacks.md`, `docs_client_subscriptions.md` — served at
  https://py.sdk.modelcontextprotocol.io/ (client section).
- Protocol versions (`mode=`, `prior_discover=`):
  https://modelcontextprotocol.io/specification/2026-07-28 (spec) and the
  SDK's protocol-versions page (local:
  `.../mcp-sdks/py/docs_protocol-versions.md`).
- Testing in-process (`Client(mcp, raise_exceptions=True)`):
  local `.../mcp-sdks/py/docs_get-started_testing.md`.
- What's new in v2 (dispatcher engine, client rebuild):
  local `.../mcp-sdks/py/docs_whats-new.md`.
- MCP specification, rev `2026-07-28` (lifecycle, subscriptions, MRTR,
  caching): https://modelcontextprotocol.io/specification/2026-07-28
- SEP-2549 (cache hints) and SEP-2322 (MRTR) — referenced from the caching
  and multi-round-trip docs:
  https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching
- httpx2 (the SDK's HTTP client): https://www.python-httpx.org/

## 16. Practical Exercises

Work the exercises in `seasons/season-03/exercises/exercise-03-08.md`:

1. Build the `ClientManager` (one Client per server, namespaced index,
   per-server timeouts) and test it in-process.
2. Implement discovery persistence with `prior_discover` and measure the
   saved round trips.
3. Build the resilient watcher (both stream endings, backoff, capacity
   discipline).
4. **Debug**: fix a client that shares connections, misses capability
   declarations, and mishandles `is_error`.
5. **Design**: the multi-tenant caching layer (partitions, stores,
   `share_public`) for a gateway.

## 17. Knowledge Review

**Q1. What can you pass to `Client(...)`, and when does the connection
actually open?**
A1. One positional argument, resolved by type: a URL string (Streamable
HTTP), a `StdioServerParameters` (a launched subprocess), any transport
context manager (something you can `async with ... as (read, write)`), or an
`MCPServer`/`Server` object (in-process, for tests and embedding).
Construction only picks the transport — nothing is resolved, fetched, or
spawned; `async with` opens the connection, negotiates, and populates
`server_info`, `server_capabilities`, `protocol_version`, and `instructions`.
There is no `connect()`/`close()` pair, and a `Client` cannot be reused after
the block ends.

**Q2. Name the four `mode=` behaviors and what each costs.**
A2. Default/auto: one `server/discover` probe, falling back to the
`initialize` handshake on older servers — works against any era, one extra
round trip on legacy. `mode="legacy"`: always the handshake; required for
push-style server-initiated requests (sampling, push elicitation,
`message_handler`). A version pin (`mode="2026-07-28"`): sends nothing, adopts
the version locally — but `server_info` and capabilities are `None` because
the client never asked. A pin plus `prior_discover=saved`: still zero
negotiation traffic, and the identity and capabilities come from the saved
`DiscoverResult` (persist with `model_dump_json`, restore with
`model_validate_json`).

**Q3. How does the built-in response cache decide what to serve, and what
are its three per-call modes?**
A3. The server declares freshness: cacheable results carry `ttlMs` and
`cacheScope`; the client stores a result that arrives with a positive
`ttlMs` and serves an identical call from cache within the TTL. Results with
no hint get `CacheConfig.default_ttl_ms` (default `0` — never cached), so
hint-less servers see identical traffic. Per call: `"use"` (serve fresh,
store misses), `"refresh"` (always fetch and re-store), `"bypass"` (no cache
read or write). Calls carrying `meta` always reach the server (treated as
`"refresh"` under `"use"`). Notifications beat TTL: `list_changed` and
`resources/updated` evict matching entries however fresh they were.

**Q4. What does registering a callback declare, and what happens when the
server asks for something you did not declare?**
A4. Registering is the declaration: `elicitation_callback=` declares
`"elicitation": {"form": {}, "url": {}}`; `sampling_callback=` declares
`"sampling": {}`; `list_roots_callback=` declares
`"roots": {"listChanged": true}`; none declares `{}`. If the server sends a
request you did not declare, the SDK answers it on your behalf with an error
and the whole call fails — e.g. `MCPError: Elicitation not supported`
(`-32600`), a protocol error with nothing for the model to read. Declaring
only one elicitation mode gets an undeclared mode refused with `-32602`
(`Elicitation mode 'url' not supported`).

**Q5. Describe the two ways a `listen()` stream ends and the correct response
to each.**
A5. A graceful server close ends the `async for` normally (the server may be
shedding a subscriber whose backlog grew); an abrupt drop raises
`SubscriptionLost` — as does falling more than 1024 unconsumed events behind
locally. The response is the same for both: the stream is gone, nothing was
replayed, so a watcher that still cares re-listens and refetches, backing off
first. Entering `listen()` can also raise `MCPError` (connection failed or
method not served), `TimeoutError` (no acknowledgment), and
`ListenNotSupportedError` (a pre-2026 connection — never heals). Leaving the
block is the unsubscribe.

## 18. Chapter Examination

Take the chapter quiz: `assessments/season-03/quizzes/quiz-03-08.md` (10
questions: transport resolution, lifecycle semantics, era modes and
`prior_discover`, the 1:1 rule, cache modes and `CacheConfig`, listen-stream
semantics, callback-as-capability, failure classes). Then continue to
chapter 03-09: errors, timeouts, retries, and cancellation — the failure
grammar of everything this chapter built.
