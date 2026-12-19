# Chapter 02-11: Transports — STDIO and Streamable HTTP

```
Chapter:      02-11
Title:        Transports — STDIO and Streamable HTTP
Est. time:    5–7 hours
Prerequisites: Season 01 (process boundaries & STDIO framing 01-01; HTTP/SSE server 01-04; asyncio 01-06), Season 02 chapters 02-01..02-10
Lesson file:  seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md
Exercises:    seasons/season-02/exercises/exercise-02-11.md
Quiz:         assessments/season-02/quizzes/quiz-02-11.md
Spec revision: 2026-07-28 (primary); legacy Streamable HTTP (2025-03-26..2025-11-25) and HTTP+SSE (2024-11-05) flagged
```

## 1. Chapter Introduction

Everything in Season 02 so far has been messages. This chapter is about *carrying*
them: the two standard transport bindings of revision `2026-07-28` — **stdio** and
**Streamable HTTP**. A transport, says the spec, is a binding: it defines how messages
are framed and delivered, how request metadata is carried, and how cancellation and
termination are signaled. It "does not define what the messages mean" (Transports
Overview, rev `2026-07-28`). The patterns you built — MRTR, progress, pagination —
are identical on both.

You have already built both of these once. Season 01's `01-01` framed
newline-delimited JSON over pipes, and `01-04` built a raw asyncio HTTP server with
SSE. This chapter makes both *conformant*: the exact headers, the exact status codes,
the exact rules about who may write what, where. And it covers the version turbulence
that makes Streamable HTTP the most revision-sensitive part of the protocol:

- `2026-07-28` **removed protocol-level sessions** (`Mcp-Session-Id`) and the **GET
  stream endpoint**, and **removed SSE resumability** (`Last-Event-ID`) — a broken
  stream now loses the in-flight request, and clients MUST re-issue it with a new
  request ID (SEP-2575).
- The `2025-03-26`–`2025-11-25` shape (sessions, GET streams, resumability) is the
  **legacy interop path** — still deployed, still worth implementing in a dual-mode
  server, and explicitly requested in this chapter's exercises.
- The original `2024-11-05` **HTTP+SSE transport** is Deprecated (since
  `2025-03-26`, classified under SEP-2596) — you must recognize it, and know the
  client fallback dance.

By the end you will have one small raw server served over **both** transports — the
same dispatcher, two bindings — plus a client with legacy session handling and
modern reconnection.

> **Spec sources for this chapter** (local corpus, downloaded 2026-12-19):
> `basic__transports__index.mdx`, `basic__transports__stdio.mdx`,
> `basic__transports__streamable-http.mdx` (all rev `2026-07-28`),
> `basic__patterns__cancellation.mdx` (rev `2026-07-28`), `changelog.mdx` (rev
> `2026-07-28`), `deprecated.mdx` (registry, rev `2026-07-28`),
> `basic__versioning.mdx` (rev `2026-07-28`), `schema.ts` (rev `2026-07-28`).

## 2. Learning Objectives

After completing this chapter you can:

1. State what a transport binding must provide (deliver client requests/notifications
   to the server, server responses/notifications to the client — no other direction
   exists) and what it must not define (message meaning).
2. Implement stdio framing: newline-delimited single-line JSON-RPC messages, stderr
   reserved for logs, the message-kind rules per direction, EOF-driven shutdown with
   SIGTERM→SIGKILL escalation, and restart-on-crash semantics.
3. Explain why a modern stdio server may receive **any** first request with `_meta`
   — no `initialize` requirement — and implement the `server/discover` probe with
   its three outcomes.
4. Implement the `2026-07-28` Streamable HTTP server: single POST endpoint,
   `Accept: application/json, text/event-stream`, JSON-or-SSE responses, `202
   Accepted` for notifications, `MCP-Protocol-Version`/`Mcp-Method`/`Mcp-Name`
   headers, `-32020 HeaderMismatch` validation, `404 + -32601` for unknown methods,
   Origin validation and DNS-rebinding protections.
5. Explain what `2026-07-28` removed and why: sessions (`Mcp-Session-Id`), the GET
   stream, `Last-Event-ID` resumability — and the client consequence: re-issue with
   a NEW request id.
6. Implement the legacy Streamable HTTP shape (`2025-03-26`..`2025-11-25`) for
   interop: session assignment/echo, `404` on expired sessions → client
   re-establishes, GET stream (`405` when unsupported), stateless mode.
7. Recognize and interoperate with the deprecated HTTP+SSE transport
   (`2024-11-05`): the client's POST-then-GET fallback and the `endpoint` event.
8. Implement cancellation per transport: `notifications/cancelled` on stdio;
   closing the SSE response stream on HTTP.

## 3. Prerequisites

- **Season 01**: process boundaries and STDIO framing (`01-01`), the raw asyncio
  HTTP/SSE server (`01-04`), asyncio engineering (`01-06`).
- **Season 02**: the `_meta` per-request model (02-01..02-03); progress and
  cancellation patterns (02-10); MRTR (02-09) — needed to understand why the server
  never writes requests.
- Python 3.12, httpx (client), asyncio stdlib (server), pytest.

## 4. Theory: Detailed Explanation

### 4.1 What a binding must provide

MCP uses JSON-RPC; messages **MUST** be UTF-8 encoded. A binding **MUST** deliver
client-sent *requests* and *notifications* to the server, and server-sent *responses*
and *notifications* to the client. "No other message direction exists: per the
message patterns, servers do not initiate JSON-RPC requests and clients do not send
JSON-RPC responses" (Transports Overview, rev `2026-07-28`). That single sentence is
the design center of revision `2026-07-28`: a server that wants something from the
client embeds it in a *result* (MRTR, 02-09) — it never opens its own request
channel.

All protocol metadata travels in the message body (`_meta.io.modelcontextprotocol/*`).
A binding **MAY** additionally mirror selected body fields into envelope metadata —
Streamable HTTP mirrors them into headers so intermediaries can route without
parsing the body; the body remains the source of truth, and bindings that mirror
metadata define how mismatches are rejected. Custom transports **MAY** be built over
any bidirectional channel; those over reliable byte streams **SHOULD** reuse the
stdio framing.

### 4.2 STDIO — the subprocess binding

The client launches the MCP server as a subprocess; the two ends communicate over
the subprocess's standard streams (stdio, rev `2026-07-28`):

- The server reads JSON-RPC messages from `stdin` and writes JSON-RPC messages to
  `stdout`.
- Each message is a single JSON-RPC request, notification, or response.
- Messages are delimited by newlines and **MUST NOT** contain embedded newlines.
- The server **MAY** write UTF-8 strings to `stderr` for any logging purposes; the
  client **MAY** capture, forward, or ignore stderr and **SHOULD NOT** assume stderr
  output indicates error conditions.
- The server **MUST NOT** write anything to `stdout` that is not a valid MCP message;
  the client **MUST NOT** write anything to the server's `stdin` that is not a valid
  MCP message.

The framing is not stdin-specific: "nothing in this binding depends on them except
the process lifecycle" — the same newline-delimited format works over Unix domain
sockets or TCP, and custom transports over such streams SHOULD reuse it.

**Message directions.** The client sends requests and notifications to stdin — it
**MUST NOT** write responses. The server writes to stdout: (1) responses to client
requests, correlated by JSON-RPC `id`; (2) notifications related to an in-flight
request (`notifications/progress`, `notifications/message`); (3) notifications for an
active `subscriptions/listen` stream, correlated via
`io.modelcontextprotocol/subscriptionId` in `_meta`. The server **MUST NOT** write
JSON-RPC requests to stdout — server-to-client interactions ride
`InputRequiredResult` replies. All request metadata is inline in the body; "there is
no header layer."

**No initialize requirement.** Because the protocol is stateless with per-request
`_meta`, a modern server may receive *any* first request — `tools/call` works as an
opening move as long as its `_meta` carries the required fields. The legacy
(`2025-11-25` and earlier) model required an `initialize` handshake before anything
else. A dual-era client probes first (see §4.4).

**Cancellation.** stdio has no per-request stream to close: the client **MUST** send
a `notifications/cancelled` notification referencing the request ID; servers
**SHOULD** stop work as soon as practical and **MUST NOT** send any further messages
for it.

**Shutdown.** The client **SHOULD** initiate shutdown by (1) closing the input stream
to the child, (2) waiting for the server to exit, (3) if it does not exit within a
reasonable time, forcibly terminating — SIGTERM escalating to SIGKILL on POSIX;
`TerminateProcess` or Job Objects on Windows. Servers **SHOULD** exit promptly when
stdin closes or reads return EOF — "the primary graceful-shutdown signal and the
only portable one." The server **MAY** also initiate shutdown by closing its output
stream and exiting.

**Unexpected termination.** If the server process exits unexpectedly, the client
**SHOULD** restart it. Because the protocol is stateless, in-flight requests are
simply lost and can be retried against the fresh process; active
`subscriptions/listen` streams must be re-established after restart.

### 4.3 Streamable HTTP (2026-07-28) — the modern shape

Introduced in `2025-03-26` as the replacement for HTTP+SSE; **changed in
`2026-07-28`** (GET stream removed, protocol-level sessions removed). The server
operates as an independent process handling multiple clients:

- A single HTTP endpoint (the **MCP endpoint**) that accepts POST — e.g.
  `https://example.com/mcp`.
- The client sends every JSON-RPC request or notification as its own POST.
- The server answers each request with either a single JSON object or an SSE stream
  scoped to that request, carrying request-related notifications followed by the
  final response.
- Server-to-client interactions are embedded in results per MRTR.
- Long-lived change notifications ride the response stream of a
  `subscriptions/listen` request.

**Security & endpoint** (Streamable HTTP, rev `2026-07-28`):

1. Servers **MUST** validate the `Origin` header on all incoming connections to
   prevent DNS-rebinding attacks; if present and invalid, respond **HTTP 403
   Forbidden** (the body MAY comprise a JSON-RPC error response with no `id`).
2. When running locally, servers **SHOULD** bind only to localhost (127.0.0.1),
   not all interfaces.
3. Servers **SHOULD** implement proper authentication for all connections.

Without these, attackers can use DNS rebinding to interact with local MCP servers
from remote websites — a browser on your laptop resolving a name to 127.0.0.1 and
POSTing to your local server.

**Sending messages.** Every client message **MUST** be a new POST to the MCP
endpoint:

1. The client **MUST** use HTTP POST.
2. The client **MUST** include an `Accept` header listing both `application/json`
   and `text/event-stream`.
3. The client **MUST** include the request metadata headers (below) on each POST.
4. The body **MUST** be a single JSON-RPC request or notification; the client
   **MUST NOT** send JSON-RPC responses.
5. If the body is a *notification*: accepted → **`202 Accepted`** with no body;
   rejected → an HTTP error status (e.g. `400 Bad Request`, body MAY be a JSON-RPC
   error response with no `id`).
6. If the body is a *request*: the server **MUST** return either
   `Content-Type: application/json` (a single JSON object) or `Content-Type:
   text/event-stream` (an SSE response stream). The client **MUST** support both.

A note in the spec is easy to miss: this revision defines **no client-to-server
notifications over Streamable HTTP** — the only core client notification
(`notifications/cancelled`) is a stdio mechanism; on HTTP, closing the SSE response
stream *is* the cancellation signal.

**Receiving messages.** On an SSE response stream: the server **MAY** send
notifications (`notifications/progress`, `notifications/message`) before the final
response — they **MUST** relate to the originating request; the server **MUST NOT**
send independent JSON-RPC requests on the stream; the final response **SHOULD**
terminate the stream. Long-lived streams come from `subscriptions/listen` (its
response stream stays open and carries only opted-in change types; request-scoped
notifications never ride it). Servers **SHOULD** send `X-Accel-Buffering: no` when
initiating SSE (so reverse proxies like nginx do not buffer events), and are
encouraged to emit periodic SSE comment lines (`:...`) as keep-alives on long-lived
streams. And the sentence that reshaped client code: **"Resumable SSE streams via
`Last-Event-ID` are not supported."**

**Request metadata headers.** The body is the source of truth; HTTP mirrors it:

- `MCP-Protocol-Version` — **MUST** be on every POST; **MUST** match the body's
  `_meta["io.modelcontextprotocol/protocolVersion"]`; mismatch → `400 Bad Request`
  with a `HeaderMismatch` JSON-RPC error (`-32020`). Unsupported version → `400`
  with `UnsupportedProtocolVersionError` (`-32022`) listing supported versions.
  Unknown RPC method → `404 Not Found` with a JSON-RPC `-32601` error body (which
  distinguishes it from a legacy HTTP+SSE server's 404). Servers supporting
  pre-`2025-06-18` clients **MAY** treat a missing header as version `2025-03-26`;
  otherwise they **MUST** reject header-less requests.
- `Mcp-Method` — the request's `method`; **REQUIRED** for all requests.
- `Mcp-Name` — `params.name` or `params.uri`; **REQUIRED** for `tools/call`,
  `resources/read`, `prompts/get` requests. Values that cannot be plain ASCII use
  the Base64 sentinel `=?base64{...}?=`.
- `Mcp-Param-{Name}` — optional per-tool parameters annotated `x-mcp-header` in the
  tool's `inputSchema`; clients **MUST** support this feature; servers **MUST**
  validate that decoded header values match the body, rejecting with `400` +
  `-32020` otherwise.

Header names are case-insensitive; header *values* (like method names) are
case-sensitive. Server validation is a security feature: intermediaries route on
headers while the server executes on the body — a mismatch is a splitting attack
surface, hence the mandatory `400`.

**Cancellation.** Closing the SSE response stream **MUST** be treated by the server
as cancellation of that request; the server **SHOULD** stop work as soon as practical
and **MUST NOT** send further messages for it.

### 4.4 Backward compatibility — the era dance

**stdio probe.** A dual-era client **SHOULD** probe with `server/discover` before
anything else, setting its preferred modern version in `_meta`. Three outcomes
(stdio, rev `2026-07-28`):

1. `DiscoverResult` → modern server; pick a mutually supported version from
   `supportedVersions` and continue.
2. A recognized modern JSON-RPC error such as `UnsupportedProtocolVersionError` →
   modern server, wrong version; use one from its `supported` list; do **not** fall
   back to `initialize`.
3. Any other error, or no response within a reasonable timeout → legacy server; fall
   back to the `initialize` handshake.

The fallback **MUST NOT** be keyed to one specific error code — legacy servers
answer unknown pre-`initialize` requests with implementation-defined errors
(commonly `-32601` or `-32602`) or not at all. Even modern-only clients are
**RECOMMENDED** to probe: some legacy servers don't validate that a request arrives
after `initialize` and would process an era-ambiguous method under legacy semantics;
probing yields a deterministic failure instead.

**HTTP probe.** The client attempts a modern request first; on `400 Bad Request` it
**SHOULD** inspect the body before falling back: modern servers also use `400` for
`UnsupportedProtocolVersionError`, `MissingRequiredClientCapabilityError`, and
header-validation failures. A recognized modern error → retry with the advertised
`supported` versions; an empty or unrecognized body → fall back to `initialize` and
continue with the legacy version.

### 4.5 Legacy Streamable HTTP (2025-03-26..2025-11-25) — the interop shape

Protocol versions `2025-03-26` through `2025-11-25` also used Streamable HTTP, but
in a different shape (Streamable HTTP, rev `2026-07-28`, Backward Compatibility):

- Servers could assign a session via the **`Mcp-Session-Id`** header (terminated with
  HTTP **DELETE**). The server assigns the id on initialization; the client echoes
  it on every subsequent request; when the server deems the session expired it may
  respond **`404 Not Found`**, and the correct client behavior is to re-establish —
  re-run the `initialize` handshake and continue. Servers could also run
  **stateless mode** (no session id assigned).
- Clients could open a standalone SSE stream with **HTTP GET** to receive
  server-initiated messages; a server not supporting it could answer **`405 Method
  Not Allowed`**.
- Servers could send JSON-RPC *requests* on SSE streams (the pre-MRTR world).
- Streams were **resumable via `Last-Event-ID`**.

None of these mechanisms are part of `2026-07-28`. A modern-only server receiving
such traffic **SHOULD**: answer GET or DELETE with `405 Method Not Allowed`; ignore
an `Mcp-Session-Id` header (not minting or echoing session ids); ignore
`Last-Event-ID`. A dual-mode server implements the legacy shape for clients it
serves under a negotiated legacy revision — the exercise set builds exactly this.

### 4.6 HTTP+SSE (2024-11-05) — deprecated, still recognizable

The HTTP+SSE transport from `2024-11-05` has been deprecated since `2025-03-26` and
is classified Deprecated under the feature lifecycle policy (SEP-2596): new
implementations **SHOULD NOT** adopt it; existing ones **SHOULD** migrate to
Streamable HTTP (deprecated.mdx, rev `2026-07-28`). Its shape: a GET to the server
URL opens an SSE stream whose first event is `endpoint` (telling the client where to
POST); requests go to that endpoint; responses and server-initiated requests arrive
on the GET stream.

Client fallback (Streamable HTTP, rev `2026-07-28`): POST to the user-supplied URL
with the standard `Accept` header; if it fails with `400`, `404`, or `405` **and**
the body is not a recognized modern JSON-RPC error, issue a GET expecting an SSE
stream and an `endpoint` event — that is an old HTTP+SSE server; use that transport
for subsequent communication.

### 4.7 What `2026-07-28` removed — and the client consequence

The changelog (rev `2026-07-28`, major changes 1 and 9) records the two removals
that matter most for transport code:

1. **Protocol-level sessions and `Mcp-Session-Id` removed.** List endpoints no
   longer vary per-connection; servers needing cross-call state use explicit,
   server-minted handles passed as ordinary tool arguments (SEP-2567).
2. **SSE resumability and message redelivery removed** (`Last-Event-ID`, SSE event
   ids). "A broken response stream loses the in-flight request; clients **MUST**
   re-issue it as a new request with a new request ID" (SEP-2575).

The client consequence is the reconnection policy: on stream break you do not
resume — you replay. Combined with per-request `_meta` (no handshake to redo), a
reconnect is just: new POST, new id, same params (plus, for MRTR retries, the
`inputResponses`/`requestState` you still hold — see 02-09).

## 5. Fundamental Concepts

1. **Binding vs protocol** — semantics are transport-independent; the binding fixes
   framing, metadata carriage, cancellation, and termination.
2. **One-way request flow** — client→server: requests and notifications only;
   server→client: responses and notifications only. Never the reverse, in either
   direction (rev `2026-07-28`).
3. **Body is the source of truth** — HTTP headers are mirrors for intermediaries;
   mismatches are rejected (`-32020`), not tolerated.
4. **stderr is the log channel** — stdout is protocol-only; stderr is never a
   protocol signal and never an error indicator.
5. **EOF is the shutdown signal** — the only portable one; everything after it is
   escalation.
6. **Stateless means restartable** — a crashed stdio server is restarted and
   requests retried; nothing else survives.
7. **Sessions are gone** (rev `2026-07-28`) — cross-call state lives in explicit
   server-minted handles (task ids, `requestState`), not connections.
8. **No resumability** — a broken stream loses the request; the client re-issues
   with a NEW id. Design clients for replay, not resume.
9. **Local HTTP servers are attack surfaces** — Origin validation, localhost
   binding, and authentication are the DNS-rebinding defenses.

## 6. Technical Architecture

One dispatcher, two bindings:

```text
                        ┌──────────────────────────────┐
                        │        Core dispatcher        │
                        │  _meta gate → method registry │
                        │  (discover, tools, prompts,    │
                        │   tasks ext, MRTR, progress)  │
                        └───────────────┬──────────────┘
                    ┌───────────────────┴───────────────────┐
        ┌───────────▼───────────┐               ┌───────────▼────────────┐
        │     stdio binding      │               │  Streamable HTTP binding│
        │ stdin: line reader      │               │ POST /mcp:              │
        │  → dispatcher          │               │  headers validate       │
        │ stdout: line writer     │               │  → dispatcher           │
        │  (responses, notifs)    │               │ response: JSON or SSE   │
        │ stderr: log sink        │               │  (notifs, then result)  │
        │ EOF → graceful exit     │               │ notifications → 202     │
        │ cancel: notifications/  │               │ cancel: stream close    │
        │   cancelled             │               │ Origin check → 403       │
        └─────────────────────────┘               └─────────────────────────┘
                    ▲                                        ▲
        ┌───────────┴───────────┐               ┌───────────┴────────────┐
        │  stdio client          │               │  HTTP client            │
        │ spawns subprocess      │               │ httpx POST per message  │
        │ owns lifecycle         │               │ Accept: both types      │
        │ probe: server/discover │               │ headers from body       │
        │ cancel: notification   │               │ cancel: aclose() stream │
        └────────────────────────┘               └─────────────────────────┘
```

Binding-specific responsibilities:

- **stdio**: a line-oriented asyncio reader/writer pair over the subprocess pipes;
  a writer multiplexer that interleaves responses and notifications on one stream
  (correlation by `id` / token / `subscriptionId`); an EOF watcher; a process
  supervisor (restart with backoff).
- **HTTP**: a small ASGI-style app with one route; a header validator; a
  response-mode chooser (JSON for cheap requests; SSE when the handler wants to
  stream progress); a per-request stream registry so disconnects can cancel work
  (the cancellation signal); an Origin allowlist.
- **The client's HTTP layer** is the mirror image: per-request POSTs, both response
  types parsed, disconnect-on-cancel, and the reconnection policy (re-issue with a
  new id).

## 7. Internal Execution Details

**Line framing and the embedded-newline rule.** `json.dumps` with default settings
emits no literal newlines, but `ensure_ascii=False` plus exotic strings still cannot
produce a raw `\n` (JSON escapes control characters), so the rule is naturally
satisfied by `json.dumps` — the violation case is hand-crafted writes. On read,
split on `\n`, parse each non-empty line; a parse failure is a `-32700` response
with `id: null` (Season 01's parse-error path, now over a transport).

**stdout multiplexing.** One writer, three message kinds (responses,
request-scoped notifications, subscription notifications). Serialize writes with an
`asyncio.Lock` — interleaved partial lines from concurrent coroutines corrupt the
framing. This is the same lesson as Season 01's dispatcher, with the added rule that
the server never writes requests.

**EOF handling.** `readline()` returning `b""` is EOF: stop accepting work, finish
in-flight writes, exit promptly (SHOULD). Our server drains the writer and exits
within a bounded grace period so a well-behaved client never needs SIGKILL — but
the client still implements the escalation (close stdin → wait → SIGTERM → wait →
SIGKILL), because not every server is well-behaved.

**HTTP response-mode choice.** The handler returns either a plain result (→ JSON
response) or a "streaming" result (→ SSE). We model it as: if the request carries a
`progressToken` or the method is `subscriptions/listen`, open SSE; else JSON. The
SSE writer emits `event: message\ndata: {json}\n\n` frames (or plain `data:` frames
— the client parses `data:` lines), a `: keep-alive` comment every 15 s on
long-lived streams, `X-Accel-Buffering: no`, and the final response as the last
frame, then closes.

**Disconnect-as-cancellation.** The per-request stream registry maps request id →
(SSE writer, work task). When the client disconnects, the writer's transport closes
(`connection_lost` / the ASGI disconnect message): look up the request, cancel the
work task, mark cancelled (no further messages — MUST NOT). This is the same
watcher as 02-10 with a different trigger.

**Header validation order.** Validate `Origin` first (403 — a security boundary),
then required headers presence (`MCP-Protocol-Version`, `Mcp-Method`,
`Mcp-Name` where applicable) → `400 + -32020`; then version support → `400 +
-32022`; then header/body equality (decode Base64 sentinels for `Mcp-Name`/
`Mcp-Param-*`; compare integers numerically) → `400 + -32020`; only then dispatch.
Order matters: security checks precede protocol checks precede business logic.

**Legacy session lane (dual-mode server).** For clients that negotiated a legacy
revision via `initialize`: mint `Mcp-Session-Id` (uuid4) on initialize, store the
session, require it on subsequent requests, answer `404` when expired (client
re-initializes), accept DELETE to terminate, and support GET (either the SSE stream
or `405`). Modern requests ignore session headers entirely (the modern server
SHOULD ignore `Mcp-Session-Id`, not mint or echo ids).

## 8. Diagrams

**stdio lifecycle:**

```text
 Client                                Server (subprocess)
   │ spawn: python -m rawmcp            │
   │──────────────────────────────────►│
   │ stdin: server/discover (id 1)      │
   │──────────────────────────────────►│ stdout: response (id 1)
   │◄──────────────────────────────────│
   │ stdin: tools/call (id 2, _meta)   │
   │──────────────────────────────────►│ stdout: notifications/progress
   │◄──────────────────────────────────│ stdout: response (id 2)
   │ stdin: notifications/cancelled(2)  │ stderr: [info] logs (never protocol)
   │──────────────────────────────────►│ work cancelled; NO response for id 2
   │ close stdin                        │
   │──────────────────────────────────►│ EOF → drain → exit (promptly)
   │ wait; SIGTERM if slow; SIGKILL last│
```

**Streamable HTTP, modern (2026-07-28):**

```text
 Client                                        Server (POST /mcp)
   │ POST tools/call (id 9)                     │
   │   Accept: application/json, text/event-stream
   │   MCP-Protocol-Version: 2026-07-28         │ validate Origin, headers,
   │   Mcp-Method: tools/call                   │ version, header==body
   │   Mcp-Name: batch_redeploy                 │
   │───────────────────────────────────────────►│
   │◄── 200, text/event-stream ──────────────────│ SSE: notifications/progress
   │     event frames...                         │ SSE: notifications/progress
   │◄───────────────────────────────────────────│ SSE: final response (id 9)
   │                                             │ stream closes (SHOULD)
   │ POST notifications/cancelled?  ✗ not on HTTP│
   │ (cancel = close the SSE stream)             │
   │ × disconnect mid-stream                    │
   │                                             │ server: cancel work, send
   │                                             │ nothing further (MUST NOT)
   │ re-issue: POST tools/call (id 10) ← NEW id │
   │───────────────────────────────────────────►│ (no Last-Event-ID resume)
```

**Era detection (dual-mode client):**

```text
            ┌────────────────────────────┐
            │ send server/discover probe │
            └─────────────┬──────────────┘
        DiscoverResult │        │ any other error / timeout
     ┌─────────────────┘        └───────────────┐
     ▼                                          ▼
 modern server                    legacy server → initialize handshake
     │ UnsupportedProtocolVersionError (-32022)?
     ▼ yes → pick from supported[]; do NOT fall back
 (HTTP variant: modern request first; on 400 inspect body —
  recognized modern error → retry modern; else fall back to initialize;
  POST 400/404/405 + no modern error → GET → endpoint event → HTTP+SSE)
```

## 9. Code Examples

### 9.1 The stdio binding (server)

```python
"""stdio binding per basic__transports__stdio.mdx (rev 2026-07-28).
stdout: responses + notifications only (MUST NOT write requests).
stderr: logs. EOF: prompt exit."""
from __future__ import annotations

import asyncio
import json
import sys
from typing import Any


class StdioServer:
    def __init__(self, dispatcher: Any) -> None:
        self._dispatcher = dispatcher
        self._write_lock = asyncio.Lock()      # one line at a time — framing!
        self._cancelled: set[Any] = set()

    async def run(self) -> None:
        loop = asyncio.get_running_loop()
        reader = asyncio.StreamReader()
        await loop.connect_read_pipe(sys.stdin.buffer, reader)   # type: ignore[arg-type]
        writer = asyncio.StreamWriter(...)  # see exercise: wrap sys.stdout.buffer
        try:
            while True:
                line = await reader.readline()
                if not line:
                    break                    # EOF: primary graceful-shutdown signal
                asyncio.create_task(self._handle(line, writer))
        finally:
            await writer.drain()
            # Servers SHOULD exit promptly on EOF — no lingering tasks.

    async def _handle(self, line: bytes, writer: asyncio.StreamWriter) -> None:
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            await self._send(writer, {"jsonrpc": "2.0", "id": None,
                                      "error": {"code": -32700,
                                                "message": "Parse error"}})
            return
        method = message.get("method", "")
        if method == "notifications/cancelled":        # stdio cancellation channel
            self._cancelled.add(message["params"]["requestId"])
            return                                     # notifications: never reply
        if "id" not in message:
            return                                     # other notifications: no reply
        if message["id"] in self._cancelled:
            return                                     # SHOULD NOT respond to cancelled
        result = await self._dispatcher.dispatch(message)
        if message["id"] in self._cancelled:
            return                                     # race: cancelled while running
        await self._send(writer, {"jsonrpc": "2.0", "id": message["id"],
                                  "result": result})

    async def _send(self, writer: asyncio.StreamWriter, frame: dict[str, Any]) -> None:
        async with self._write_lock:
            writer.write(json.dumps(frame, separators=(",", ":")).encode() + b"\n")
            await writer.drain()
```

### 9.2 The stdio client: spawn, probe, cancel, shutdown

```python
"""stdio client: owns the process lifecycle; probes era; cancels by notification."""
from __future__ import annotations

import asyncio
import json
import signal
import subprocess
from typing import Any


class StdioClient:
    def __init__(self, command: list[str]) -> None:
        self._command = command
        self._proc: subprocess.Popen[bytes] | None = None

    async def start(self) -> None:
        self._proc = subprocess.Popen(          # client launches the server
            self._command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE)              # stderr: MAY capture/ignore

    async def request(self, method: str, params: dict[str, Any],
                      request_id: Any) -> dict[str, Any]:
        assert self._proc and self._proc.stdin and self._proc.stdout
        frame = {"jsonrpc": "2.0", "id": request_id, "method": method,
                 "params": params}
        self._proc.stdin.write(json.dumps(frame).encode() + b"\n")
        self._proc.stdin.flush()
        line = self._proc.stdout.readline()      # demo: sync read; real: asyncio
        return json.loads(line)

    async def cancel(self, request_id: Any) -> None:
        """stdio: no per-request stream → MUST send notifications/cancelled."""
        assert self._proc and self._proc.stdin
        frame = {"jsonrpc": "2.0", "method": "notifications/cancelled",
                 "params": {"requestId": request_id, "reason": "client abort"}}
        self._proc.stdin.write(json.dumps(frame).encode() + b"\n")
        self._proc.stdin.flush()

    async def shutdown(self) -> None:
        """SHOULD: close stdin → wait → SIGTERM → wait → SIGKILL."""
        assert self._proc
        self._proc.stdin.close()                  # EOF: the graceful signal
        try:
            self._proc.wait(timeout=5)
            return
        except subprocess.TimeoutExpired:
            pass
        self._proc.terminate()                    # SIGTERM on POSIX
        try:
            self._proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self._proc.kill()                     # SIGKILL — last resort
```

### 9.3 Streamable HTTP server (modern, rev `2026-07-28`) — raw asyncio

```python
"""Single-endpoint Streamable HTTP server: POST only; JSON or SSE; 202 for
notifications; header validation; Origin check; disconnect-as-cancellation."""
from __future__ import annotations

import asyncio
import json
from typing import Any

ALLOWED_ORIGINS = {"https://ops.internal"}     # DNS-rebinding defense


class StreamableHttpServer:
    def __init__(self, dispatcher: Any) -> None:
        self._dispatcher = dispatcher
        self._streams: dict[Any, tuple[Any, asyncio.Task[Any]]] = {}

    async def handle_post(self, headers: dict[str, str], body: bytes,
                         respond_json: Any, respond_sse: Any,
                         on_disconnect: Any) -> Any:
        origin = headers.get("origin")
        if origin is not None and origin not in ALLOWED_ORIGINS:
            # MUST validate Origin; invalid → 403 (body MAY be a no-id error).
            return respond_json(403, {"jsonrpc": "2.0",
                "error": {"code": -32000, "message": "Origin not allowed"}}, no_id=True)
        try:
            message = json.loads(body)
        except json.JSONDecodeError:
            return respond_json(400, {"jsonrpc": "2.0", "id": None,
                "error": {"code": -32700, "message": "Parse error"}}, no_id=True)

        is_request = "id" in message
        if not is_request:
            # Notification POST: accepted → 202 Accepted, no body.
            await self._dispatcher.dispatch_notification(message)
            return respond_json(202, None)

        # Header validation (REQUIRED for compliance):
        meta = message.get("params", {}).get("_meta", {})
        if headers.get("mcp-protocol-version") != meta.get(
                "io.modelcontextprotocol/protocolVersion"):
            return respond_json(400, {"jsonrpc": "2.0", "id": message["id"],
                "error": {"code": -32020, "message": "HeaderMismatch: version"}})
        if headers.get("mcp-method") != message.get("method"):
            return respond_json(400, {"jsonrpc": "2.0", "id": message["id"],
                "error": {"code": -32020, "message": "HeaderMismatch: method"}})
        name = message.get("params", {}).get("name") or \
               message.get("params", {}).get("uri")
        if message["method"] in ("tools/call", "resources/read", "prompts/get"):
            if headers.get("mcp-name") != name:
                return respond_json(400, {"jsonrpc": "2.0", "id": message["id"],
                    "error": {"code": -32020, "message": "HeaderMismatch: name"}})

        # Cheap requests → JSON; streaming requests → SSE (server's choice).
        if message["method"] == "subscriptions/listen" or \
                "progressToken" in meta:
            stream = await respond_sse()        # 200, text/event-stream
            self._streams[message["id"]] = (stream, asyncio.current_task())
            on_disconnect(lambda rid=message["id"]: self._cancel(rid))
            async for frame in self._dispatcher.dispatch_streaming(message):
                await stream.write(f"data: {json.dumps(frame)}\n\n")
            return stream.close()               # final response SHOULD end stream
        result = await self._dispatcher.dispatch(message)
        return respond_json(200, {"jsonrpc": "2.0", "id": message["id"],
                                  "result": result})

    def _cancel(self, request_id: Any) -> None:
        """Client closed the SSE stream → MUST treat as cancellation."""
        entry = self._streams.pop(request_id, None)
        if entry:
            entry[1].cancel()                   # stop work; MUST NOT send more
```

### 9.4 HTTP client: both response types, cancel-by-close, replay reconnect

```python
"""Raw-protocol HTTP client (rev 2026-07-28): per-request POSTs, JSON+SSE support,
cancellation by closing the stream, re-issue-with-new-id on break (no resumability)."""
from __future__ import annotations

import itertools
import json
from typing import Any

import httpx

_ids = itertools.count(1)


class HttpMcpClient:
    def __init__(self, url: str, version: str = "2026-07-28") -> None:
        self._url, self._version = url, version
        self._client = httpx.AsyncClient(timeout=httpx.Timeout(30.0))

    async def request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        request_id = next(_ids)
        body = {"jsonrpc": "2.0", "id": request_id, "method": method,
                "params": params}
        headers = {
            "Accept": "application/json, text/event-stream",   # MUST: both types
            "Content-Type": "application/json",
            "MCP-Protocol-Version": self._version,              # MUST match body
            "Mcp-Method": method,
        }
        if method in ("tools/call", "resources/read", "prompts/get"):
            headers["Mcp-Name"] = params.get("name") or params.get("uri", "")
        response = await self._client.post(self._url, json=body, headers=headers)
        if response.status_code == 404:
            error = response.json()
            if error.get("error", {}).get("code") == -32601:
                raise UnknownMethod(method)      # 404 + -32601: unknown method
        response.raise_for_status()
        if response.headers["content-type"].startswith("application/json"):
            return response.json()               # single JSON object
        return await self._read_sse(response, request_id)   # SSE: notifs + result

    async def _read_sse(self, response: httpx.Response, request_id: Any) -> dict[str, Any]:
        final: dict[str, Any] | None = None
        async for line in response.aiter_lines():
            if not line.startswith("data:"):
                continue                          # comments (":...") ignored
            frame = json.loads(line[5:].strip())
            if frame.get("id") == request_id:
                final = frame                     # final response ends the stream
            else:
                self._on_notification(frame)     # progress/message
        if final is None:
            # Stream broke before the response: the request is LOST (no
            # Last-Event-ID resumability, SEP-2575) → caller re-issues with a
            # NEW id (request() mints one per call).
            raise StreamLostError(request_id)
        return final

    async def cancel(self) -> None:
        """HTTP cancellation = close the SSE response stream (aclose the response).
        No notifications/cancelled is sent on this transport."""
        await self._client.aclose()
```

*(The legacy session lane — `Mcp-Session-Id` mint/echo, `404`-on-expired →
re-initialize, GET stream or `405`, DELETE termination — is exercise 4, built as a
wrapper around this client.)*

## 10. Practical Engineering Scenarios

1. **CLI tool as an MCP server.** Your `deployctl` becomes an MCP server overnight:
   stdio binding, launched by the desktop client, logs to stderr (visible in the
   client's log pane), zero network surface. The client owns the lifecycle — when
   the user closes the workspace, stdin closes and your server exits.
2. **Team-shared server behind nginx.** The same dispatcher gets the HTTP binding:
   one `POST /mcp` route, `X-Accel-Buffering: no` on SSE responses so progress
   frames are not buffered, Origin allowlist for the internal domain, mTLS for
   auth. Two bindings, one codebase — the whole point of the binding/protocol split.
3. **A proxy kills the connection mid-tool-call.** The SSE stream dies at 60 s
   (proxy idle timeout) before the response. There is no resume: the client
   re-issues `tools/call` with a new id; because the tool is task-backed (02-10),
   the *work* survives — the retry returns the task handle and the client keeps
   polling. This is the composition that makes no-resumability tolerable.
4. **Supporting last year's clients.** Your fleet includes clients speaking
   `2025-11-25` Streamable HTTP: they send `initialize`, expect `Mcp-Session-Id`,
   may GET for server-initiated streams. The dual-mode server answers `initialize`
   (legacy lane), mints sessions, `404`s expired ones so clients re-establish —
   while modern clients hit the same endpoint statelessly.
5. **Local server, remote attacker.** A laptop-local MCP server bound to
   127.0.0.1 without Origin validation is reachable by any website via DNS
   rebinding. The fix is the spec's: validate Origin (403 on mismatch), bind
   localhost only, and require auth even on loopback.

## 11. Common Mistakes

1. **Writing logs to stdout.** The server MUST NOT write anything to stdout that is
   not a valid MCP message — one stray `print()` corrupts the framing and the
   client's next parse fails with `-32700`. Logs go to stderr.
2. **Writing a JSON-RPC request from the server.** Rev `2026-07-28` forbids it on
   both transports (stdio: MUST NOT write requests to stdout; HTTP: MUST NOT send
   independent requests on streams). Server→client needs ride `InputRequiredResult`.
3. **Sending `notifications/cancelled` over HTTP.** This revision defines no
   client-to-server notifications on Streamable HTTP; closing the SSE stream is the
   signal. (On stdio the notification is mandatory — know which transport you are
   on.)
4. **Omitting `Accept: application/json, text/event-stream`.** The client MUST list
   both on every POST; listing only JSON makes the server's SSE upgrade impossible
   to negotiate.
5. **Trusting headers over body.** Server validation MUST reject header/body
   mismatches with `400 + -32020` — an intermediary routes on headers while you
   execute on the body; the mismatch is the attack.
6. **Trying to resume a broken stream.** `Last-Event-ID` is gone (SEP-2575). The
   in-flight request is lost; re-issue with a NEW id. Client code that waits for
   redelivery hangs forever.
7. **Minting session ids for modern clients.** Modern servers ignore
   `Mcp-Session-Id` (do not mint, do not echo); sessions exist only in the legacy
   lane. A modern server that assigns sessions has reintroduced state the protocol
   deleted.
8. **Keying the stdio fallback to one error code.** The probe fallback MUST NOT be
   keyed to a specific code — legacy servers answer with implementation-defined
   errors or silence; the spec's rule is "recognized modern error → modern;
   anything else → legacy."
9. **Skipping the Origin check because "it's localhost".** DNS rebinding is
   exactly the localhost attack. MUST validate Origin; SHOULD bind 127.0.0.1;
   SHOULD authenticate.
10. **Assuming stderr output means errors.** The client SHOULD NOT treat stderr as
    an error signal — it is a log channel the client MAY ignore entirely.

## 12. Security Implications

- **DNS rebinding is the headline threat for local HTTP servers.** A remote page
  rebinds a hostname to your loopback address and POSTs to your server with the
  user's browser as the network client. The spec's defenses are normative: MUST
  validate Origin (403 invalid), SHOULD bind localhost only, SHOULD authenticate
  all connections.
- **Header/body splitting.** Mirrored headers exist for intermediaries; a request
  whose `Mcp-Name` header says `tool_a` but body says `tool_b` is a routing/execution
  split. Servers MUST validate and reject (`-32020`); intermediaries enforcing
  policy on headers SHOULD reject when the version predates validation.
- **Base64 sentinel handling.** `Mcp-Name`/`Mcp-Param-*` values may be
  `=?base64...?=`-encoded; servers MUST decode before comparing, and MUST reject
  invalid characters — an unvalidated decode is an injection point into header
  comparisons.
- **stdout is a trust boundary.** Anything the server writes to stdout is parsed as
  protocol by the client; anything else is corruption. Conversely, the client MUST
  NOT write non-protocol data to the server's stdin — the pair of MUST NOTs is the
  framing contract.
- **Process-level trust.** stdio servers run with the user's credentials and are
  launched by the client: the command line is a code-execution grant. Signing,
  pinning, and reviewing server commands is the stdio equivalent of TLS validation.
- **Restart hygiene.** The client SHOULD restart a crashed server and retry — but
  a server that crashes on a specific request will crash again; bound retries and
  surface the failure instead of hot-looping a broken binary.
- **Session fixation (legacy lane only).** Legacy `Mcp-Session-Id` values are
  bearer capabilities for the session's state; mint them with a CSPRNG, bind them
  to the authenticated principal, and expire them — the `404`-and-reinitialize
  dance is the documented recovery, not a workaround to avoid.

## 13. Performance Considerations

- **One POST per message.** Streamable HTTP has no connection-level batching (the
  `2025-06-18` revision removed JSON-RPC batching); throughput = HTTP keep-alive +
  connection pooling. Reuse one `httpx.AsyncClient`; do not open a connection per
  request.
- **JSON vs SSE response choice.** JSON responses are one write and close; SSE
  holds a connection per streaming request. Reserve SSE for requests that actually
  stream (progress, listen) — a server that upgrades everything to SSE exhausts
  connection limits fast.
- **Keep-alives on long streams.** The spec encourages SSE comment lines on
  long-lived streams so intermediaries and clients do not idle-close; 15–30 s
  intervals are the usual compromise between noise and survival.
- **`X-Accel-Buffering: no` matters.** Behind nginx without it, your progress
  frames queue in the proxy buffer and arrive in a burst at stream end — the UI
  shows nothing for a minute, then everything. One header fixes it.
- **stdio framing cost is negligible.** Line-delimited JSON over pipes is
   millions of frames per second; the dispatcher, not the transport, is your
   bottleneck. The lock in §9.1 is about correctness, not throughput.
- **Restart storms.** Client restart policy (SHOULD restart on crash) needs
  exponential backoff + jitter, or a crashing server becomes a CPU bomb.
- **Polling vs streams.** For change notifications, one `subscriptions/listen`
  stream beats N clients polling `tools/list` — but each stream is a held
  connection; budget your listener capacity and set TTLs so clients can fall back
  to cache-based freshness (02-08).

## 14. Engineering Trade-offs

- **stdio vs Streamable HTTP.** stdio: zero network surface, client-owned
  lifecycle, perfect for local tools — but one client per process, no sharing, no
  remote access. HTTP: multi-client, remote-able, load-balancable — but a real
  service (auth, TLS, Origin policy, capacity). Ship stdio for personal tooling;
  HTTP the moment two clients or one network are involved.
- **Sessions vs statelessness (the `2026-07-28` decision).** Sessions gave
  legacy servers a place for connection state and gave clients a cheap re-auth
  story — at the cost of sticky routing, expiry handling (`404` → re-init), and
  server memory. The modern protocol moved all state into explicit handles
  (task ids, `requestState`) and per-request `_meta`; any server can now sit
  behind any balancer. The trade is more bytes per request for infinitely better
  horizontal behavior — the right call for a fleet protocol.
- **Resumability vs replay.** `Last-Event-ID` resumability (legacy) avoided
  duplicate work after a break but required servers to buffer event history and
  clients to track ids. The modern answer — lose the request, replay it — is
  simpler and stateless, and safe *because* operations are either idempotent or
  task-backed. If your tools are neither, make them so before shipping on
  `2026-07-28`.
- **JSON response vs SSE upgrade per request.** Upgrading everything to SSE
  gives uniform code; answering cheap requests with JSON gives back connections.
  The spec lets the server choose per request — exploit it.
- **Dual-mode server vs modern-only.** Dual-mode maximizes compatibility and
  doubles your surface (two eras, two method tables, session lane). Modern-only
  is simpler and the compatibility matrix says legacy clients then fail
  deterministically. Decide by audience: internal fleet with old clients →
  dual-mode; greenfield → modern-only with a clear error message for legacy
  callers.

## 15. Official References

All URLs accessed 2026-12-19.

- Transports overview, revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/transports
- stdio transport, revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio
- Streamable HTTP transport, revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http
- Cancellation (basic pattern), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/cancellation
- Key changes (changelog), revision `2026-07-28` — session removal (SEP-2567),
  SSE resumability removal (SEP-2575):
  https://modelcontextprotocol.io/specification/2026-07-28/changelog
- Versioning and compatibility (era detection, compatibility matrix), revision
  `2026-07-28`: https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning
- Deprecated features registry, revision `2026-07-28` — HTTP+SSE transport:
  https://modelcontextprotocol.io/specification/2026-07-28/deprecated
- Streamable HTTP as of `2025-11-25` (legacy shape: sessions, GET stream,
  `Last-Event-ID`):
  https://modelcontextprotocol.io/specification/2025-11-25/basic/transports
- HTTP+SSE transport (`2024-11-05`):
  https://modelcontextprotocol.io/specification/2024-11-05/basic/transports
- Canonical TypeScript schema, revision `2026-07-28`:
  https://github.com/modelcontextprotocol/specification/blob/main/schema/2026-07-28/schema.ts
- SEP-2567 (remove protocol-level sessions):
  https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2567
- SEP-2575 (stateless protocol; remove SSE resumability):
  https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2575
- Server-Sent Events (WHATWG): https://html.spec.whatwg.org/multipage/server-sent-events.html

## 16. Practical Exercises

Work the exercises in `seasons/season-02/exercises/exercise-02-11.md`:

1. Implement the stdio binding end to end (server + client) with the shutdown
   escalation ladder.
2. Implement the modern Streamable HTTP server with header validation and
   disconnect-as-cancellation.
3. Build the era-probing client (stdio + HTTP variants).
4. **Debug**: fix an HTTP server with framing, header, and cancellation bugs.
5. **Design**: transport choice + reconnection policy for three deployments.

## 17. Knowledge Review

**Q1. What may cross each stdio stream, and what is the role of stderr?**
A1. stdin carries client requests and notifications only (the client MUST NOT write
responses); stdout carries server responses and notifications only (the server MUST
NOT write requests, and MUST NOT write anything that is not a valid MCP message).
Messages are newline-delimited with no embedded newlines. stderr is a log channel:
the server MAY write UTF-8 logs there, and the client MAY capture/forward/ignore it
and SHOULD NOT treat it as an error signal (stdio, rev `2026-07-28`).

**Q2. What headers are REQUIRED on a `2026-07-28` Streamable HTTP POST, and what
happens on mismatch?**
A2. `Accept: application/json, text/event-stream`; `MCP-Protocol-Version` (must
match the body's `_meta` protocolVersion); `Mcp-Method` (all requests); `Mcp-Name`
(for `tools/call`, `resources/read`, `prompts/get`). Mismatches or missing required
headers → `400 Bad Request` with a `HeaderMismatch` JSON-RPC error (`-32020`).
Unsupported protocol version → `400` with `UnsupportedProtocolVersionError`
(`-32022`) listing supported versions; unknown method → `404` with `-32601`
(Streamable HTTP, rev `2026-07-28`).

**Q3. How does cancellation work on each transport in rev `2026-07-28`?**
A3. stdio: the client MUST send a `notifications/cancelled` notification referencing
the request ID (no per-request stream to close). Streamable HTTP: closing the SSE
response stream is the signal — the server MUST treat the disconnect as
cancellation; no `notifications/cancelled` is sent (the revision defines no
client-to-server notifications over HTTP).

**Q4. What did `2026-07-28` remove from Streamable HTTP, and what must a client do
when a response stream breaks mid-request?**
A4. Protocol-level sessions (`Mcp-Session-Id`, DELETE termination), the GET stream
endpoint, and SSE resumability (`Last-Event-ID`, event ids). A broken stream loses
the in-flight request; the client MUST re-issue it as a new request with a new
request ID (changelog, rev `2026-07-28`, major changes 1 and 9).

**Q5. Describe the stdio era probe and its three outcomes.**
A5. A dual-era client SHOULD send `server/discover` first with its preferred modern
version in `_meta`. (1) `DiscoverResult` → modern server; select a mutually
supported version. (2) A recognized modern error such as
`UnsupportedProtocolVersionError` → modern server, unsupported version; use one of
its `supported` versions and do NOT fall back to `initialize`. (3) Any other error
or a timeout → legacy server; fall back to the `initialize` handshake. The fallback
MUST NOT be keyed to one specific error code (stdio, rev `2026-07-28`).

## 18. Chapter Examination

Take the chapter quiz: `assessments/season-02/quizzes/quiz-02-11.md` (10 questions:
framing rules, message-direction rules, required headers and error codes, transport
removals, cancellation per transport, era detection, DNS-rebinding defenses, the
deprecated HTTP+SSE fallback). Then proceed to the season finale — chapter 02-12:
versioning, protocol errors, interoperability, and the SEP process.
