# Chapter 02-10: Progress, Cancellation, Pagination, and Tasks

```
Chapter:      02-10
Title:        Progress, Cancellation, Pagination, and Tasks
Est. time:    5–7 hours
Prerequisites: Season 01 (asyncio concurrency 01-05/01-06; JSON-RPC dispatcher 01-03), Season 02 chapters 02-01..02-09
Lesson file:  seasons/season-02/lessons/02-10-progress-cancellation-pagination-tasks.md
Exercises:    seasons/season-02/exercises/exercise-02-10.md
Quiz:         assessments/season-02/quizzes/quiz-02-10.md
Spec revision: 2026-07-28 (primary); tasks extension per SEP-2663; 2025-11-25 task shapes flagged legacy
```

## 1. Chapter Introduction

Season 01 taught you the two failure modes of long-running operations: the caller
either blocks forever or polls blind. MCP addresses both with three small protocol
patterns and one extension. The patterns — **progress** (the server narrates how far
along it is), **cancellation** (the caller abandons work in flight), and
**pagination** (already met in 02-07/02-08, generalized here) — are a handful of
messages with sharp edge conditions. The extension — **tasks** (`io.modelcontextprotocol/tasks`,
SEP-2663) — is the protocol's answer to "this tool call will take twenty minutes":
the server returns a *task handle* immediately, the client polls `tasks/get`, and the
result is retrieved when the task reaches a terminal state.

Tasks also give us a live case study in protocol evolution. Tasks entered the spec as
an experimental core feature in `2025-11-25`; in `2026-07-28` they were **moved out of
the core into an official extension** and redesigned: the blocking `tasks/result`
method was replaced with polling via `tasks/get`, a new `tasks/update` carries
client-to-server input, `tasks/list` was removed, and servers may now return task
handles **unsolicited** — no per-request opt-in (changelog, rev `2026-07-28`, major
change 6). We teach the current extension shape, using the `2025-11-25` experimental
document (in the local corpus) for the underlying concepts it inherits — the status
machine, TTL, and polling discipline — with every version dependency flagged.

The engineering payoff is concrete: by the end of this chapter you will have a
long-running tool (`batch_redeploy`) that streams progress, honors cancellation on
both transports, and hands back a task handle whose lifecycle a client can drive —
all raw JSON-RPC, no SDK.

> **Spec sources for this chapter** (local corpus, downloaded 2026-12-19):
> `basic__patterns__progress.mdx`, `basic__patterns__cancellation.mdx`,
> `basic__patterns__subscriptions.mdx` (context), `server__utilities__pagination.mdx`
> (all rev `2026-07-28`), `changelog.mdx` (rev `2026-07-28` — tasks redesign),
> `basic__versioning.mdx` (extensions capability, rev `2026-07-28`),
> `tasks-2025-11-25.mdx` (the experimental tasks design of `2025-11-25`, now an
> extension — concepts and legacy shapes), `schema.ts` (rev `2026-07-28`).

## 2. Learning Objectives

After completing this chapter you can:

1. Implement progress tracking: `progressToken` in request `_meta` (string or
   integer, unique across active requests), `notifications/progress` with
   monotonically increasing `progress`, optional `total` and `message`, and the
   MUST/SHOULD/MAY rules around tokens, frequency, and rate limiting.
2. Implement cancellation: `notifications/cancelled` (params: `requestId`, optional
   `reason`), the transport-specific signals (stdio: the notification; Streamable
   HTTP: closing the response stream), the race-condition rules, and the server's
   limited license to ignore.
3. State the timeout discipline the spec prescribes (SHOULD: timeouts on all
   requests; MAY: reset on progress; SHOULD: enforce a maximum regardless).
4. Apply the general pagination pattern to any list operation, including the
   end-of-results and empty-cursor rules.
5. Describe the tasks extension (`io.modelcontextprotocol/tasks`, SEP-2663): what
   moved out of core, what replaced `tasks/result` (polling via `tasks/get`), what
   `tasks/update` is for, what was removed (`tasks/list`), and the unsolicited-handle
   rule.
6. Explain the task status machine from the `2025-11-25` experimental design
   (`working` → `input_required` → terminal `completed`/`failed`/`cancelled`),
   TTL/pollInterval resource management, and the `io.modelcontextprotocol/related-task`
   correlation metadata — as the conceptual basis the extension inherits.
7. Decide when a tool call should return a task handle versus an immediate result.
8. Implement a long-running tool with progress + cancellation + task-handle
   lifecycle, and the client that drives it.

## 3. Prerequisites

- **Season 01**: asyncio task groups, cancellation, and timeouts (`01-05`, `01-06`) —
  Python's `asyncio.Task.cancel()` maps directly onto the protocol rules here; the
  JSON-RPC dispatcher (`01-03`).
- **Season 02**: `_meta` and per-request capabilities (02-01..02-03); pagination and
  caching (02-07, 02-08); MRTR (02-09) — task input in the extension replaces the
  old `input_required` + `tasks/result` dance.
- Python 3.12, pydantic v2, httpx, pytest.

## 4. Theory: Detailed Explanation

### 4.1 Progress — narrating long work

The server **MAY** send progress notifications to report the status of requests the
client has issued (Progress, rev `2026-07-28`). The client opts in per request by
including a `progressToken` in the request's `params._meta`:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "batch_redeploy",
    "arguments": { "services": ["api", "worker"] },
    "_meta": {
      "progressToken": "abc123",
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientCapabilities": {}
    }
  }
}
```

Rules for the token (Progress, rev `2026-07-28`):

- Tokens **MUST** be a string or integer value.
- The client chooses tokens by any means, but they **MUST** be unique across all
  active requests.

The server **MAY** then send `notifications/progress` carrying the original token,
the current `progress` value, an optional `total`, and an optional `message`:

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/progress",
  "params": { "progressToken": "abc123", "progress": 50, "total": 100,
              "message": "Reticulating splines..." }
}
```

Field semantics: the `progress` value **MUST** increase with each notification, even
if the total is unknown; `progress` and `total` **MAY** be floating point (0.2/1.0 is
legal); the `message` **SHOULD** provide relevant human-readable progress
information. Behavioral requirements: progress notifications **MUST** only reference
tokens that were provided in an active request and are associated with an in-progress
operation. A server receiving a request with a progress token **MAY** choose not to
send any notifications, send them at whatever frequency it deems appropriate, and
omit the total if unknown. Implementation notes: clients and servers **SHOULD**
track active progress tokens; both parties **SHOULD** implement rate limiting to
prevent flooding; progress notifications **MUST** stop after completion.

Note where the notifications flow: on the **response stream of that request** — on
Streamable HTTP, the SSE stream opened for the POST; on stdio, the shared stdout
channel (correlated by token). They are request-scoped, like the log messages of
02-08, and never ride the `subscriptions/listen` stream.

### 4.2 Cancellation — abandoning work in flight

A client **SHOULD** send a cancellation notification to indicate that a request it
previously issued should be terminated (Cancellation, rev `2026-07-28`):

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/cancelled",
  "params": { "requestId": "123", "reason": "User requested cancellation" }
}
```

`params.requestId` MUST correspond to the ID of a request the client previously
issued (schema.ts, `CancelledNotificationParams`); `reason` is an optional,
log/display-friendly string.

**Transport-specific signals** (Cancellation, rev `2026-07-28`):

- **Streamable HTTP**: closing the SSE response stream *is* the cancellation signal.
  The server **MUST** treat a client disconnect as cancellation of that request; no
  `notifications/cancelled` message is required or expected. (The transport page adds
  that this revision defines no client-to-server notifications over Streamable HTTP —
  the only core client notification, `notifications/cancelled`, is a stdio
  mechanism.)
- **stdio**: there is no per-request stream to close. The client **MUST** send a
  `notifications/cancelled` notification referencing the request ID.

**Server behavior on receiving a cancellation** (Cancellation, rev `2026-07-28`):
servers **SHOULD** stop processing the cancelled request, free associated resources,
and not send a response for it. Servers **MAY** ignore the notification if the
referenced request is unknown, processing has already completed, or the request
cannot be cancelled. The client **SHOULD** ignore any response to the cancelled
request that arrives afterward. Cancellation notifications **MUST** only reference
requests that were previously issued by the client and are believed to still be
in-progress; invalid cancellations (unknown IDs, already-completed requests,
malformed notifications) **SHOULD** be ignored — preserving the fire-and-forget
nature of notifications while tolerating races.

**The server's own use of `notifications/cancelled`** is narrow: a server **MUST**
send it referencing a `subscriptions/listen` request ID when it tears down that
subscription stream, and **MUST NOT** send it for any other purpose (Cancellation,
rev `2026-07-28`; schema.ts doc comment).

**Timeouts.** Implementations **SHOULD** establish timeouts for all sent requests to
prevent hung connections and resource exhaustion; when no success or error response
arrives within the timeout, the sender **SHOULD** cancel the request and stop waiting
(closing the stream on HTTP; sending `notifications/cancelled` on stdio).
Implementations **MAY** reset the timeout clock when a progress notification arrives
(work is demonstrably happening) but **SHOULD** always enforce a maximum timeout
regardless of progress — a misbehaving peer must not hold you forever. SDKs and
middleware **SHOULD** allow per-request timeout configuration.

**Race conditions.** Due to network latency, a cancellation may arrive after
processing completed — even after the response was sent. Both parties **MUST**
handle these races gracefully: the server's MAY-ignore rules above, the client's
SHOULD-ignore-late-responses rule. This is the same "response to a request you no
longer care about" discipline you implemented with the pending-request table in
Season 01 — now with a protocol-level trigger.

### 4.3 Pagination — the general list pattern (consolidated)

Chapter 02-07 built it for prompts; 02-08 generalized it. The complete contract
(Pagination, rev `2026-07-28`), restated once as the reference:

- Cursor-based, not page-numbered. The cursor is an **opaque string token**
  representing a position in the result set.
- Page size is determined by the server; clients **MUST NOT** assume a fixed page size.
- Responses carry the current page and an optional `nextCursor` if more results exist.
- The client continues by re-issuing the request with `cursor` set to the received
  `nextCursor`; a missing `nextCursor` is the end-of-results signal.
- Clients **MUST** treat cursors as opaque: don't parse, don't modify, and don't
  make any determination based on the value other than whether it is non-null —
  an **empty string is a valid cursor** and MUST NOT be treated as end-of-results.
- Servers **SHOULD** provide stable cursors and handle invalid cursors gracefully;
  invalid cursors **SHOULD** yield `-32602` (Invalid params).
- Operations supporting pagination: `resources/list`, `resources/templates/list`,
  `prompts/list`, `tools/list`.

With caching (02-08): each page is independently cacheable with its own `ttlMs`
clock; there is no cross-page consistency guarantee; a consistent snapshot requires
re-fetching from the beginning; invalid cursors invalidate all cached pages.

### 4.4 Tasks — the extension for long-running work

**What tasks are for.** Tasks are durable state machines that carry information
about the execution state of a request, intended for requestor polling and deferred
result retrieval; each task is identified by a receiver-generated **task ID**
(tasks-2025-11-25.mdx). They are "useful for representing expensive computations and
batch processing requests, and integrate seamlessly with external job APIs" — the
infra examples are obvious: fleet-wide redeploys, index rebuilds, bulk migrations,
report generation.

**The `2026-07-28` redesign (SEP-2663).** The changelog (rev `2026-07-28`, major
change 6) states it precisely: experimental tasks moved out of the core protocol and
into an official extension (`io.modelcontextprotocol/tasks`); the redesigned
extension **replaces the blocking `tasks/result` method with polling via `tasks/get`
and a new `tasks/update` for client-to-server input**, **removes `tasks/list`**, and
**allows servers to return task handles unsolicited without per-request opt-in**.

What each clause means:

- **Extension, not core.** A server advertises tasks via the `extensions` capability
  map (Versioning, rev `2026-07-28`):

  ```json
  {
    "capabilities": {
      "tools": {},
      "extensions": { "io.modelcontextprotocol/tasks": {} }
    }
  }
  ```

  Extension identifiers MUST follow the `_meta` key naming rules with the mandatory
  `io.modelcontextprotocol/`-style prefix; an empty settings object indicates
  support with no additional settings. A client that does not support the extension
  makes the server fall back to core behavior (immediate results) — extensions
  SHOULD document their fallback.

- **Polling via `tasks/get`.** The client polls task status; the server answers with
  the task object. The `2025-11-25` design (which the extension inherits
  conceptually) shaped `tasks/get` as `params: {taskId}` returning the task state
  (`taskId`, `status`, `statusMessage?`, `createdAt`, `lastUpdatedAt`, `ttl`,
  `pollInterval?`) — and prescribed that requestors **SHOULD** respect the
  server-suggested `pollInterval` and **SHOULD** keep polling until a terminal status.

- **`tasks/update` for client input.** New in the extension: when a task needs input
  from the client (the old `input_required` status + blocking `tasks/result`
  exchange), the client now sends the input with `tasks/update`. The exact parameter
  schema is defined by the extension document; conceptually it replaces the
  `2025-11-25` flow where the requestor discovered `input_required` via `tasks/get`,
  called `tasks/result` to receive the embedded input requests, and responded on
  that stream.

- **`tasks/list` removed.** The paginated task listing of `2025-11-25` is gone from
  the extension.

- **Unsolicited handles.** In `2025-11-25`, task augmentation was opt-in: the client
  added a `task` field to request params. The extension allows servers to return a
  task handle **without per-request opt-in** — a tool call may simply come back with
  a handle, and the client (if it advertised the extension) polls.

**The status machine (from the `2025-11-25` experimental design — the conceptual
basis).** Tasks MUST begin in `working`. Valid transitions: from `working` →
`input_required`, `completed`, `failed`, or `cancelled`; from `input_required` →
`working`, `completed`, `failed`, or `cancelled`. `completed`, `failed`, and
`cancelled` are terminal — tasks in a terminal state **MUST NOT** transition to any
other status. For tool calls, a tool result with `isError: true` reaches `failed`.
The `2026-07-28` extension keeps the polling model; the input leg changed shape
(`tasks/update`).

```text
            ┌─────────┐
      ┌────►│ working │────────────┐
      │     └────┬────┘            │
      │          │                 ▼
┌─────┴──────┐   │        terminal states:
│ input_     │◄──┘        completed / failed / cancelled
│ required   │───► back to working; terminal states absorb
└────────────┘
```

**Resource management (2025-11-25 rules, inherited as design discipline).**
Receivers MUST include ISO-8601 `createdAt` and `lastUpdatedAt` in task responses;
MAY override the requested TTL; MUST include the actual `ttl` (or `null` for
unlimited) in `tasks/get` responses; MAY delete tasks after their TTL lapses
regardless of status; MAY suggest a `pollInterval` (ms) that requestors SHOULD
respect.

**Correlation.** The `2025-11-25` design required `io.modelcontextprotocol/related-task`
metadata (`{"taskId": ...}`) in `_meta` on all task-related requests, responses, and
notifications — with carve-outs (`tasks/get`/`tasks/list`/`tasks/cancel` use the
`taskId` param as the source of truth; receivers ignore the metadata there). The
extension's exact metadata rules live in the extension document; the key concept —
explicit correlation of every task message with its task ID — carries over.

**Security (2025-11-25 rules, inherited as design discipline).** Task IDs are the
primary access mechanism: when an authorization context exists, receivers **MUST**
bind tasks to it and MUST reject `tasks/get`/`tasks/result`/`tasks/cancel` for tasks
outside the requestor's context. Without context binding (single-user tools),
receivers MUST generate cryptographically secure task IDs with enough entropy to
prevent guessing, SHOULD use shorter TTLs, and SHOULD NOT expose task listing
(which the extension removed anyway). Receivers SHOULD rate-limit task operations
and enforce per-requestor concurrency and maximum-TTL limits.

### 4.5 Task handle vs immediate result — the decision

When should `tools/call` return a handle instead of the answer?

**Return an immediate result when** the operation is bounded and fast relative to
the conversation: a metrics query, a config read, a single restart. The request/
response pattern is simpler, needs no polling, no TTL, no task store.

**Return a task handle when** the operation is expensive (minutes, not seconds),
batch-shaped (one call, N sub-operations), backed by an external job system, or
prone to outliving the connection. The `2025-11-25` design's guidance is explicit
about expensive computations and batch processing and about integrating with
external job APIs — your CI system, Kubernetes Job, or queue worker already *is* a
task system; the MCP task handle is the protocol-facing projection of it. The
design also noted (non-binding guidance) that hosts may want to return control to
the model while a task executes, using an immediate-response hint in the
`CreateTaskResult` `_meta` — i.e., the model can keep working while the task runs.

The costs of a handle: a task store with TTLs, a status machine you must keep
honest, polling traffic, and client support for the extension. Do not pay them for
a 200 ms tool.

## 5. Fundamental Concepts

1. **Opt-in narration** — progress flows only when the client sent a token; the
   server MAY stay silent even then. No token, no notifications.
2. **Monotonic progress** — `progress` MUST increase every notification; `total` is
   optional and both MAY be floats. Percent-like semantics without requiring
   percentages.
3. **Cancellation is best-effort by design** — the server SHOULD stop and free
   resources, MAY ignore (unknown/completed/uncancellable), and the client SHOULD
   ignore late responses. Races are expected and MUST be handled gracefully.
4. **The transport is the cancellation channel on HTTP** — closing the SSE stream
   cancels; `notifications/cancelled` is the stdio mechanism.
5. **Timeouts are the caller's job** — SHOULD on every request; MAY reset on
   progress; SHOULD always enforce a maximum.
6. **Opaque cursors, empty-string-legal** — the pagination contract is one pattern
   across all four list operations.
7. **Tasks are an extension** (`io.modelcontextprotocol/tasks`) — advertised via the
   `extensions` capability map, not core; clients without it get core behavior.
8. **Poll, don't block** — the `2026-07-28` redesign replaced blocking `tasks/result`
   with `tasks/get` polling and `tasks/update` input; unsolicited handles are legal.
9. **Terminal is terminal** — `completed`/`failed`/`cancelled` MUST NOT transition
   again; TTL bounds how long even a terminal task is retrievable.

## 6. Technical Architecture

A long-running tool server with task support:

```text
┌────────────────────────── CLIENT ──────────────────────────┐
│ call_tool("batch_redeploy", args, progressToken="p-7")    │
│   ├─ pending table {id → future, token → id}              │
│   ├─ progress handler: token → UI (rate-limited)          │
│   ├─ cancellation:                                        │
│   │    stdio → send notifications/cancelled {requestId}    │
│   │    HTTP → close the SSE response stream               │
│   └─ task driver:                                         │
│        poll tasks/get {taskId} every pollInterval         │
│        input needed → tasks/update                        │
│        terminal → done (result already in final state)    │
└───────────────────────────────────────────────────────────┘
             │ 1. tools/call (+progressToken)        ▲
             ▼                                     │ 4. notifications/progress
┌────────────────────────── SERVER ────────────────┴────────┐
│ dispatcher → tools/call handler                            │
│   ├─ fast path → immediate CallToolResult                 │
│   └─ long path → task store: create Task(working)         │
│        return task handle (unsolicited — no opt-in)      │
│ worker pool (asyncio task groups)                         │
│   ├─ per-service steps → progress(token, i, n, msg)      │
│   ├─ cancellation watcher → cancel asyncio task          │
│   └─ completion → status: completed|failed (+result)      │
│ tasks/get handler → snapshot of Task                      │
│ tasks/update handler → client input → back to working    │
│ extensions capability: {"io.modelcontextprotocol/tasks":{}}│
└───────────────────────────────────────────────────────────┘
```

Components on the server:

- **Task store** — `dict[taskId → Task]` with a janitor that deletes expired tasks
  (TTL); every mutation stamps `lastUpdatedAt`.
- **Worker pool** — the actual work runs as an `asyncio.Task` in a task group; the
  protocol handler returns the handle immediately, so the connection is free.
- **Cancellation watcher** — maps request IDs to running asyncio tasks; on
  `notifications/cancelled` (stdio) or stream disconnect (HTTP), it cancels the
  asyncio task and (if a task handle exists) transitions the task to `cancelled`.
- **Progress pump** — the worker calls `progress(token, value, total, message)`;
  the pump rate-limits (SHOULD) and writes `notifications/progress` on the right
  stream, and MUST stop after completion.

## 7. Internal Execution Details

**Binding token → request → stream.** On Streamable HTTP, progress frames go to the
SSE stream opened for that POST — the handler must hold a reference to the stream
writer, not to a global. On stdio there is one writer (stdout) and correlation is by
token. When the request completes, the pump is closed: the spec's MUST — progress
notifications MUST stop after completion — is enforced by the handler's `finally`
block.

**Cancellation plumbing (stdio).** The dispatcher registers `(requestId →
asyncio.Task)` before starting work. `notifications/cancelled` arrives on the same
stdin loop: look up the ID — unknown or completed → ignore (the MAY); found →
`task.cancel()`, free resources, and suppress the response (SHOULD not send one).
The suppressed response is the subtle part: the Season 01 dispatcher answered every
request; the cancellation path adds a "drop the answer" branch keyed by the
cancelled-ID set.

**Cancellation plumbing (HTTP).** The SSE stream's disconnect callback is the
signal (server MUST treat disconnect as cancellation). In raw asyncio: the reading
side of the response ends; the writer's `connection_lost` fires; from there the same
`task.cancel()` path runs. No `notifications/cancelled` is expected on HTTP — the
`2026-07-28` transport defines no client-to-server notifications at all.

**Timeout policy on the client.** Per-request timeout (SHOULD), reset on progress
(MAY), hard maximum (SHOULD): implement as `deadline = min(start + max_timeout,
now + per_request_timeout)` recomputed on each `notifications/progress`. When the
deadline passes: stdio → send `notifications/cancelled` and stop waiting; HTTP →
close the stream.

**Task lifecycle internals.** Creation: `taskId = secrets.token_urlsafe(16)` —
cryptographically secure IDs are a MUST when there is no authorization context to
bind to (2025-11-25 security rules); with an auth context, bind the task to it and
reject foreign `tasks/get`. The status machine is a transition table; every
transition validates against it (terminal states MUST NOT transition). The janitor
sweeps expired tasks (MAY delete after TTL regardless of status). Polling: the
client honors `pollInterval` (SHOULD) with jitter — a fleet of clients polling in
lockstep is a self-inflicted DDoS.

**Unsolicited handles.** The `2026-07-28` extension lets the server return a handle
without the client asking for one. The client's `tools/call` result handler must
therefore check for a task handle even when it sent no `task`-related opt-in — and
if the client never advertised the extension, the server MUST fall back to core
behavior (immediate result) rather than returning a handle the client cannot poll.

## 8. Diagrams

**Progress over a long tool call (Streamable HTTP):**

```text
 Client                                        Server
   │ POST tools/call (id: 9)                    │
   │   params._meta.progressToken = "p-7"       │
   │───────────────────────────────────────────►│ opens SSE stream
   │◄═══════════════════════════════════════════│
   │ SSE: notifications/progress               │
   │      {progressToken:"p-7", progress:1,     │
   │       total:4, message:"api restarted"}    │
   │◄═══════════════════════════════════════════│
   │ SSE: notifications/progress {2/4}          │
   │◄═══════════════════════════════════════════│
   │ SSE: notifications/progress {4/4}          │  progress MUST increase;
   │◄───────────────────────────────────────────│  MUST stop after completion
   │ SSE: response (id: 9, CallToolResult)     │  final response ends stream
```

**Cancellation race (stdio):**

```text
 Client                                        Server
   │ tools/call (id: 42)                        │
   │───────────────────────────────────────────►│ processing starts
   │ notifications/cancelled {requestId: 42,   │
   │   reason: "user changed mind"}              │
   │───────────────────────────────────────────►│ lookup: 42 → running?
   │                                            │  ├─ yes → cancel, free, NO response
   │                                            │  └─ no (already done) → ignore (MAY)
   │ (if a late response slips through anyway,  │
   │  client SHOULD ignore it)                  │
```

**Task lifecycle (extension, `2026-07-28` redesign):**

```text
 Client                                          Server
   │ tools/call (id: 1, batch_redeploy)            │
   │──────────────────────────────────────────────►│ creates Task(working)
   │◄──────────────────────────────────────────────│ result: task handle
   │  (unsolicited — no opt-in needed)             │ {taskId, status:"working",
   │                                               │  pollInterval, ttl, ...}
   │ tasks/get {taskId}        poll per pollInterval│
   │──────────────────────────────────────────────►│
   │◄──────────────────────────────────────────────│ status: working (1/3 done)
   │ tasks/get {taskId}                             │
   │──────────────────────────────────────────────►│
   │◄──────────────────────────────────────────────│ status: working
   │ tasks/get {taskId}                             │
   │──────────────────────────────────────────────►│
   │◄──────────────────────────────────────────────│ status: completed
   │  (terminal — MUST NOT transition again;       │
   │   result retrievable per the extension;       │
   │   task deleted after ttl)                     │
```

## 9. Code Examples

### 9.1 Progress pump with rate limiting (server)

```python
"""Progress per basic__patterns__progress.mdx (rev 2026-07-28)."""
from __future__ import annotations

import time
from typing import Any


class ProgressPump:
    """Bound to one request: token + response-stream writer. Dies with the request."""

    def __init__(self, token: str | int, sink: Any, min_interval_s: float = 0.1) -> None:
        self._token = token
        self._sink = sink
        self._min_interval = min_interval_s  # SHOULD rate limit to prevent flooding
        self._last = 0.0
        self._last_value = -1.0
        self._closed = False

    async def report(self, progress: float, total: float | None = None,
                     message: str | None = None) -> None:
        if self._closed:
            return
        if progress <= self._last_value:
            raise ValueError("progress MUST increase with each notification")
        now = time.monotonic()
        if now - self._last < self._min_interval:
            return  # rate limited; monotonicity is preserved by _last_value below
        self._last, self._last_value = now, progress
        params: dict[str, Any] = {"progressToken": self._token, "progress": progress}
        if total is not None:
            params["total"] = total          # MAY be floating point
        if message is not None:
            params["message"] = message      # SHOULD be human-readable
        await self._sink({"jsonrpc": "2.0", "method": "notifications/progress",
                          "params": params})

    def close(self) -> None:
        """MUST stop after completion."""
        self._closed = True
```

### 9.2 Cancellation watcher (stdio server) and the drop-the-response branch

```python
"""Cancellation per basic__patterns__cancellation.mdx (rev 2026-07-28)."""
from __future__ import annotations

import asyncio
from typing import Any


class CancellationWatcher:
    def __init__(self) -> None:
        self._running: dict[Any, asyncio.Task[Any]] = {}   # requestId → work task
        self._cancelled: set[Any] = set()

    def register(self, request_id: Any, task: asyncio.Task[Any]) -> None:
        self._running[request_id] = task

    def is_cancelled(self, request_id: Any) -> bool:
        return request_id in self._cancelled

    def handle_notification(self, params: dict[str, Any]) -> None:
        request_id = params.get("requestId")
        task = self._running.get(request_id)
        if task is None or task.done():
            return  # server MAY ignore: unknown or already completed
        task.cancel()          # SHOULD stop processing + free resources
        self._cancelled.add(request_id)
        self._running.pop(request_id, None)


async def dispatch_call(self, message: dict[str, Any]) -> dict[str, Any] | None:
    request_id = message["id"]
    work = asyncio.create_task(self._run_tool(message))
    self._watcher.register(request_id, work)
    try:
        result = await work
    except asyncio.CancelledError:
        return None            # SHOULD NOT send a response for the cancelled request
    if self._watcher.is_cancelled(request_id):
        return None            # race: cancelled while finishing — drop the answer
    return {"jsonrpc": "2.0", "id": request_id, "result": result}
```

### 9.3 Task store with the status machine, TTL janitor, and handle returns

```python
"""Task store per the tasks extension (SEP-2663; concepts from the 2025-11-25
experimental design). Status machine: working → input_required → terminal."""
from __future__ import annotations

import secrets
import time
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any


class TaskStatus(StrEnum):
    WORKING = "working"
    INPUT_REQUIRED = "input_required"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


TERMINAL = {TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED}
VALID: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.WORKING: {TaskStatus.INPUT_REQUIRED, *TERMINAL},
    TaskStatus.INPUT_REQUIRED: {TaskStatus.WORKING, *TERMINAL},
    TaskStatus.COMPLETED: set(),   # terminal states MUST NOT transition
    TaskStatus.FAILED: set(),
    TaskStatus.CANCELLED: set(),
}


def _iso_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Task:
    def __init__(self, ttl_ms: int, poll_interval_ms: int = 1000) -> None:
        self.task_id: str = secrets.token_urlsafe(16)  # high-entropy: MUST when
        self.status: TaskStatus = TaskStatus.WORKING   # no auth context binds tasks
        self.status_message: str | None = None
        self.created_at: str = _iso_now()
        self.last_updated_at: str = self.created_at
        self.expires_at: float = time.monotonic() + ttl_ms / 1000
        self.poll_interval_ms: int = poll_interval_ms
        self.result: dict[str, Any] | None = None
        self.principal: str | None = None             # auth-context binding

    def transition(self, new: TaskStatus, message: str | None = None) -> None:
        if new not in VALID[self.status]:
            raise ValueError(f"illegal transition {self.status} → {new}")
        self.status, self.status_message = new, message
        self.last_updated_at = _iso_now()

    def snapshot(self) -> dict[str, Any]:
        snap: dict[str, Any] = {
            "taskId": self.task_id, "status": self.status.value,
            "createdAt": self.created_at, "lastUpdatedAt": self.last_updated_at,
            "ttl": max(0, int((self.expires_at - time.monotonic()) * 1000)),
            "pollInterval": self.poll_interval_ms,
        }
        if self.status_message:
            snap["statusMessage"] = self.status_message
        return snap


class TaskStore:
    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}

    def create(self, ttl_ms: int, principal: str | None) -> Task:
        task = Task(ttl_ms)
        task.principal = principal
        self._tasks[task.task_id] = task
        return task

    def get(self, task_id: str, principal: str | None) -> Task | None:
        task = self._tasks.get(task_id)
        if task is None or task.expires_at < time.monotonic():
            return None                      # expired: MAY delete regardless of status
        if task.principal is not None and task.principal != principal:
            return None                      # MUST reject foreign tasks (auth ctx)
        return task

    def sweep(self) -> None:
        now = time.monotonic()
        for tid in [t for t, k in self._tasks.items() if k.expires_at < now]:
            del self._tasks[tid]
```

### 9.4 The long-running tool + client polling driver

```python
"""Server: batch_redeploy returns an unsolicited task handle (extension, 2026-07-28);
Client: polls tasks/get with jitter; input via tasks/update when required."""
from __future__ import annotations

import asyncio
import random
from typing import Any


async def batch_redeploy(self, params: dict[str, Any], principal: str | None) -> dict[str, Any]:
    services: list[str] = params["arguments"]["services"]
    task = self._tasks.create(ttl_ms=3_600_000, principal=principal)
    asyncio.create_task(self._run_redeploy(task, services))
    # Unsolicited handle: no client opt-in needed (SEP-2663 redesign). The client
    # advertised the extension via clientCapabilities.extensions; a client that did
    # not gets core behavior (immediate result) instead.
    return {"resultType": "complete", "task": task.snapshot(),
            "content": [{"type": "text", "text":
                         f"Redeploy started: poll tasks/get for {task.task_id}"}]}


async def _run_redeploy(self, task: Any, services: list[str]) -> None:
    try:
        for i, svc in enumerate(services, start=1):
            await asyncio.sleep(2)                      # the actual rollout
            if task.status.value == "cancelled":
                return
        task.transition(TaskStatus.COMPLETED, f"{len(services)} services redeployed")
        task.result = {"content": [{"type": "text", "text": "all green"}]}
    except Exception as exc:                            # noqa: BLE001
        task.transition(TaskStatus.FAILED, f"redeploy failed: {exc}")


async def poll_task(client: Any, task_id: str, max_polls: int = 600) -> dict[str, Any]:
    """Client-side driver: poll tasks/get; respect pollInterval; jitter; bound."""
    for _ in range(max_polls):
        snap = await client.request("tasks/get", {"taskId": task_id})
        if snap["status"] in ("completed", "failed", "cancelled"):
            return snap                                  # terminal — stop
        if snap["status"] == "input_required":
            # 2026-07-28 redesign: send the input with tasks/update (replaces the
            # 2025-11-25 input_required + blocking tasks/result exchange).
            await client.request("tasks/update",
                                 {"taskId": task_id, "input": {"confirm": True}})
            continue
        jitter = random.uniform(0.0, 0.25)               # no thundering herd
        await asyncio.sleep(snap.get("pollInterval", 1000) / 1000 + jitter)
    raise TimeoutError(f"task {task_id} did not reach a terminal state")
```

## 10. Practical Engineering Scenarios

1. **Fleet redeploy as a task.** `batch_redeploy` over 40 services takes 15 minutes.
   The tool returns a handle in 50 ms; the client polls `tasks/get` every 5 s
   (`pollInterval`), shows `statusMessage` in the UI, and the task store TTL (1 h)
   bounds retention. The alternative — a 15-minute HTTP request — dies at the first
   proxy timeout.
2. **Progress on a big export.** `export_metrics` streams
   `notifications/progress` (rows exported / total) so the UI shows a live bar; the
   same frames reset the client's timeout clock (MAY) so a slow-but-working export
   is not killed at the fixed deadline — while the hard maximum still applies.
3. **User hits Ctrl-C mid-deploy.** stdio client sends `notifications/cancelled`;
   the server cancels the asyncio task, frees the worker, sends no response; the
   client ignores the late response if one slips through. On HTTP the client just
   closes the SSE stream — same outcome, zero extra messages.
4. **Task needs confirmation at a checkpoint.** A migration task pauses at
   `input_required` ("apply 12 destructive DDL statements?"); the client sends the
   confirmation via `tasks/update`; the task returns to `working`. In the
   `2025-11-25` design this was a blocking `tasks/result` exchange — the redesign
   made it a plain request.
5. **External job systems.** Your redeploy is a Kubernetes Job. The MCP task store
   is a thin projection: `taskId` maps to the Job name; `tasks/get` reads Job status;
   `failed` mirrors Job failure; TTL mirrors your retention. The protocol's status
   machine is deliberately isomorphic to job systems — that is the integration
   point the `2025-11-25` design called out.

## 11. Common Mistakes

1. **Non-monotonic progress.** Sending `progress: 4` after `progress: 5` violates a
   MUST (progress MUST increase with each notification). It happens when two workers
   share a token — one pump per request, serialized.
2. **Progress after completion.** A background task that keeps emitting after the
   response is sent violates the MUST-stop rule and confuses clients that already
   cleaned up their token table. Close the pump in a `finally`.
3. **Answering a cancelled request.** The server SHOULD NOT send a response for a
   cancelled request; the client SHOULD ignore one anyway. Both rules exist because
   of the race — implement both, rely on neither.
4. **Sending `notifications/cancelled` over Streamable HTTP.** The `2026-07-28`
   transport defines no client-to-server notifications; closing the SSE stream is
   the signal. A client that sends the notification on HTTP is speaking stdio
   rules on the wrong transport.
5. **Cancelling unknown IDs loudly.** Invalid cancellation notifications SHOULD be
   ignored — unknown IDs, already-completed requests, malformed frames. Erroring
   back is itself a protocol violation (notifications have no response edge).
6. **Assuming page size or parsing cursors.** The consolidated pagination rules
   (02-08) apply everywhere: opaque cursors, no fixed page size, empty string is a
   valid cursor.
7. **Treating tasks as core.** In `2026-07-28`, `tasks/get`/`tasks/update` exist only
   under the `io.modelcontextprotocol/tasks` extension — a server that answers them
   without advertising the extension, or a client that polls without support,
   is off-contract. (In `2025-11-25` they were core — flag any legacy interop.)
8. **Implementing `tasks/result`/`tasks/list`.** Removed by the redesign
   (SEP-2663): `tasks/result` is replaced by `tasks/get` polling + `tasks/update`
   input; `tasks/list` is gone. New servers must not implement them; new clients
   must not call them.
9. **Requiring opt-in for handles.** The extension allows unsolicited handles —
   but only for clients that advertised the extension. Returning a handle to a
   client without extension support is a fallback violation.
10. **Low-entropy task IDs without auth binding.** If tasks are not bound to an
    authorization context, IDs MUST be cryptographically secure (guessing =
    access); and per the `2025-11-25` security rules, unauthenticated servers
    should not expose task listing (moot post-redesign — `tasks/list` is gone —
    but the entropy rule stands).

## 12. Security Implications

- **Progress messages leak operational detail.** `message` strings reach the client
  UI (and possibly the LLM): "rotating AWS keys for service X" is a disclosure.
  Treat progress text like log output — the redaction rules of 02-08 apply.
- **Cancellation is a denial-of-service lever.** A hostile client can spam
  `notifications/cancelled` with random IDs; the watcher's ignore path (unknown →
  drop) must be O(1) and unauthenticated noise must not cancel *other* clients'
  work — IDs are per-client namespaces on stdio; validate ownership where a
  transport allows multiplexing.
- **Task IDs are capabilities.** Whoever holds the ID can poll (and, depending on
  the extension's rules, update/cancel) the task. Bind tasks to the authorization
  context where one exists (MUST, per the inherited rules) and use high-entropy IDs
  where one does not (MUST). Rate-limit task operations to stop enumeration.
- **TTL bounds exposure.** A completed task's result sits in the store until TTL
  expiry; sensitive results (credentials in logs, PII in exports) argue for short
  TTLs and redaction before storage — the server MAY delete at any time after TTL.
- **Polling amplification.** A popular server with N clients polling at
  `pollInterval` without jitter synchronizes into load spikes; clients SHOULD
  respect `pollInterval` and add jitter, and servers SHOULD rate-limit `tasks/get`.
- **Unsolicited handles and confused deputy.** A server returning handles to clients
  that never advertised the extension forces fallback violations; check
  `clientCapabilities.extensions` before handing out a handle.

## 13. Performance Considerations

- **Rate-limit progress.** The SHOULD exists because a 10,000-step batch emitting a
  frame per step floods the stream and starves the final response. Batch updates
  (min-interval, as in §9.1) or percentage-step thresholds.
- **Cancellation frees capacity.** The SHOULD-stop-and-free rule is not just
  politeness: a server that keeps working on cancelled requests burns workers until
  it falls over. Wire `notifications/cancelled` to `asyncio.Task.cancel()` —
  Python's cancellation is cooperative and cheap.
- **Poll interval engineering.** `pollInterval` is the server's dial for balancing
  client latency vs. server load; per the inherited rules clients SHOULD respect it.
  Default 1–5 s for minute-scale tasks; expose a floor to prevent client-side
  tight-looping.
- **Task store sizing.** TTL × creation rate = steady-state store size. Sweep
  expired tasks promptly (the inherited SHOULD) — a janitor pass every few seconds
  is cheaper than unbounded growth.
- **Timeout arithmetic.** Reset-on-progress (MAY) plus a hard maximum (SHOULD)
  gives you adaptive liveness without unbounded waits; compute deadlines as
  `min(start + max, now + per_request)` on each progress frame.
- **Pagination page size** is your serialization-cost dial (02-08); for task-adjacent
  lists (tools, resources) the same reasoning applies.

## 14. Engineering Trade-offs

- **Progress vs polling.** Progress notifications give sub-second UX but require a
  live stream; task polling gives durable, resumable status but only at
  `pollInterval` granularity. They compose: a task's *handle* is durable, and its
  *progress* streams on the originating request while that request is still open.
- **Immediate result vs task handle.** The §4.5 decision: bounded-and-fast →
  immediate; expensive/batch/external → handle. The hidden cost of a handle is the
  task store + janitor + status discipline; the hidden cost of an immediate result is
  a request held open for the whole operation (timeout-prone, unresumable).
- **Blocking retrieval vs polling (the redesign's own trade-off).** The `2025-11-25`
  `tasks/result` blocked until terminal — one connection, instant delivery; the
  `2026-07-28` redesign chose polling (`tasks/get`) — more requests, but no
  long-held connections, no stream ambiguity, and clean client input via
  `tasks/update`. The protocol chose fleet-friendliness over connection economy.
- **Cancellation semantics: hard vs soft.** Python's cooperative cancellation means
  a worker mid-HTTP-call finishes that call before observing the cancel — a soft
  cancel. A hard cancel (kill the process) is simpler but loses cleanup. The spec's
  SHOULD-stop leaves you the choice; prefer soft with fast checkpoints.
- **TTL length.** Long TTL = retrievable results for late clients, larger store,
  longer exposure window. Short TTL = cheap store, but a client that polls late gets
  `-32602` "task not found" and must restart the operation. Match the operation:
  minutes-scale tasks get minutes-scale TTLs.

## 15. Official References

All URLs accessed 2026-12-19.

- Progress (basic pattern), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/progress
- Cancellation (basic pattern), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/cancellation
- Pagination (server utility), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/pagination
- Key changes (changelog), revision `2026-07-28` — tasks moved to the
  `io.modelcontextprotocol/tasks` extension, `tasks/result` replaced by
  `tasks/get` + `tasks/update`, `tasks/list` removed, unsolicited handles:
  https://modelcontextprotocol.io/specification/2026-07-28/changelog
- Versioning and compatibility — extension negotiation (`extensions` capability
  map), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning
- Tasks (experimental core design, revision `2025-11-25`) — status machine, TTL,
  pollInterval, related-task metadata, security rules; now the conceptual basis of
  the extension:
  https://modelcontextprotocol.io/specification/2025-11-25/server/tasks
- Tasks extension overview (current extension document):
  https://modelcontextprotocol.io/extensions/tasks/overview
- Subscriptions (basic pattern), revision `2026-07-28` — the listen stream that
  progress must not use:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/subscriptions
- Canonical TypeScript schema, revision `2026-07-28`:
  https://github.com/modelcontextprotocol/specification/blob/main/schema/2026-07-28/schema.ts
- SEP-2663 (tasks extension redesign):
  https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2663

## 16. Practical Exercises

Work the exercises in `seasons/season-02/exercises/exercise-02-10.md`:

1. Implement the progress pump with monotonicity + rate limiting.
2. Build the cancellation watcher with the drop-the-response branch and race tests.
3. Implement the task store: status machine, TTL janitor, auth binding.
4. **Debug**: fix a task server with an illegal transition and a leaked pump.
5. **Design**: immediate result vs task handle for five operations.

## 17. Knowledge Review

**Q1. How does a client opt into progress notifications, and what rules bind the
token?**
A1. It includes a `progressToken` in the request's `params._meta`. Tokens MUST be
string or integer, and MUST be unique across all active requests. The server MAY
send `notifications/progress` (token, increasing `progress`, optional `total`/
`message`), MAY stay silent, and MUST stop after completion (Progress, rev
`2026-07-28`).

**Q2. How does cancellation differ between stdio and Streamable HTTP in rev
`2026-07-28`?**
A2. stdio: the client MUST send a `notifications/cancelled` notification referencing
the request ID (no per-request stream to close). Streamable HTTP: closing the SSE
response stream is the cancellation signal — the server MUST treat the disconnect
as cancellation, and no `notifications/cancelled` is required or expected
(Cancellation, rev `2026-07-28`).

**Q3. What may a server do when it receives a cancellation for an unknown or
already-completed request, and what should the client do with a late response?**
A3. The server MAY ignore the notification (unknown ID, completed, or
uncancellable); invalid cancellations SHOULD be ignored. The client SHOULD ignore
any response to the cancelled request that arrives afterward. Both parties MUST
handle the race gracefully (Cancellation, rev `2026-07-28`).

**Q4. What happened to tasks in revision `2026-07-28`, and how does a server
advertise the extension?**
A4. Tasks moved out of the core protocol into the official extension
`io.modelcontextprotocol/tasks` (SEP-2663). The redesign replaced blocking
`tasks/result` with polling via `tasks/get` plus a new `tasks/update` for
client-to-server input, removed `tasks/list`, and allows servers to return task
handles unsolicited. The server advertises it in the `extensions` capability map:
`"extensions": {"io.modelcontextprotocol/tasks": {}}` (changelog + Versioning, rev
`2026-07-28`).

**Q5. Name the task statuses and the legal transitions (per the `2025-11-25`
experimental design the extension inherits).**
A5. Tasks MUST begin in `working`. From `working`: `input_required`, `completed`,
`failed`, or `cancelled`. From `input_required`: back to `working`, or any terminal.
`completed`/`failed`/`cancelled` are terminal and MUST NOT transition again
(tasks-2025-11-25.mdx).

## 18. Chapter Examination

Take the chapter quiz: `assessments/season-02/quizzes/quiz-02-10.md` (10 questions:
progress token rules, cancellation transport differences and races, timeout
discipline, pagination contract, the tasks redesign and extension advertisement,
status machine, task security). Then proceed to chapter 02-11 — implementing the
two standard transports (stdio and Streamable HTTP) for a raw server from scratch.
