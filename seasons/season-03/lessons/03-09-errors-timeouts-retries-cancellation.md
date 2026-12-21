# Chapter 03-09: Errors, Timeouts, Retries, and Cancellation

```
Chapter:      03-09
Title:        Errors, Timeouts, Retries, and Cancellation — the Failure Grammar of SDK Services
Est. time:    5–7 hours
Prerequisites: Season 01 (asyncio engineering 01-06 — backoff/jitter/circuit-breaker patterns; JSON-RPC 01-03), Season 02 (errors & interoperability 02-12; cancellation 02-10), Season 03 chapters 03-01..03-08
Lesson file:  seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md
Exercises:    seasons/season-03/exercises/exercise-03-09.md
Quiz:         assessments/season-03/quizzes/quiz-03-09.md
SDK pin:      Python mcp 2.4.0 (PyPI) — `uv add "mcp[cli]"`; Python 3.12, pydantic v2, httpx2, pytest, anyio
Spec revision: 2026-07-28 (primary; 2025-11-25 interop)
```

## 1. Chapter Introduction

Season 02's chapter 02-12 taught the protocol's error model from the wire up:
JSON-RPC error objects, `isError` results, the standardized codes (`-32020`
header mismatch, `-32021` missing capability, `-32022` unsupported version).
This chapter is the engineering discipline that sits on top of that model
when you use an SDK: **which failure type do you produce, which do you
catch, how long do you wait, what do you retry, and how do you stop work that
nobody is waiting for anymore.**

The Python SDK (pinned **mcp 2.4.0**) makes the core distinction unusually
crisp. A tool can fail in three ways, and "the SDK treats each differently.
Raise `ToolError` and the **model** sees your message. Raise `MCPError` and
the **protocol** sees it. Raise anything else and it is a crash: the model
learns only that the call failed, and your log gets the traceback"
([docs/servers/handling-errors.md]). On the client, the same taxonomy
reappears as shapes in your code: `is_error=True` results, raised `MCPError`s,
and typed transport exceptions (`RequestTimeoutError`, `ConnectionClosedError`,
`SessionNotFoundError`).

Around that taxonomy we will build the three operational systems every
production service needs — timeouts, retries, circuit breakers — using the
Season 01 `01-06` patterns (exponential backoff with jitter, cooperative
cancellation, the "never block the loop" rules), and the failure-injection
testing discipline that keeps them honest. The SDK gives you the *signals*;
the *policies* are yours.

> **Doc sources for this chapter** (local corpus, downloaded 2026-12-21):
> `py/docs_servers_handling-errors.md`, `py/docs_handlers_cancellation.md`,
> `py/docs_handlers_progress.md`, `py/docs_client_index.md` (Timeouts,
> Timeout/connection/session errors, Network errors),
> `py/docs_client_transports.md`, `py/docs_whats-new.md`. Every SDK claim
> below is quoted or paraphrased from those files.

## 2. Learning Objectives

After completing this chapter you can:

1. Classify every failure an SDK service can produce into **tool errors**
   (result with `is_error=True`, message in `content`), **protocol errors**
   (`MCPError` → JSON-RPC error object), and **crashes** (unexpected
   exception → sanitized `is_error=True` + server-side traceback), and choose
   between them with the deciding question: *could a smarter model have
   avoided this?*
2. Never `return` an error message from a tool (a returned string has
   `is_error=False` and looks like success), and never re-validate arguments
   the SDK already rejected against the input schema.
3. Configure timeouts on the client: `read_timeout_seconds` on the `Client`
   and per call, the 300-second HTTP read timeout when you pass a URL, and
   the rule that progress notifications do not reset the clock.
4. Catch failures by **class, not code**: `RequestTimeoutError`,
   `ConnectionClosedError`, `SessionNotFoundError` (all subclasses of
   `MCPError`), and use `keep_open_on_network_error=True` when one call must
   not close the whole client.
5. Build a retry layer with exponential backoff + full jitter (the 01-06
   pattern) over SDK calls — and state exactly when NOT to retry: a timed-out
   or dropped call may have executed ("The tool may have run even if you got
   no response. Only retry a call that is safe to repeat"), and the SDK
   itself retries nothing.
6. Implement cooperative cancellation server-side: `finally` cleanup with
   `anyio.move_on_after(seconds, shield=True)` for awaiting cleanup in
   `async def` tools, and `anyio.from_thread.check_cancelled()` between
   units of work in plain `def` tools (which run on a worker thread and
   cannot be interrupted from outside).
7. Explain the two configurations that switch cancellation off —
   `json_response=True` on a `2026-07-28` connection and `stateless_http=True`
   on a legacy one — and restore it with `json_cancel_on_disconnect=True`.
8. Add a circuit breaker per upstream server and a failure-injection test
   suite (slow tools, dying subprocesses, dropped streams) that proves the
   policies rather than hoping.

## 3. Prerequisites

- **Season 01**: asyncio engineering (`01-06`) — backoff with jitter,
  cancellation scopes, shielded cleanup, circuit-breaker pattern; JSON-RPC
  error objects (`01-03`).
- **Season 02**: errors and interoperability (`02-12`), progress and
  cancellation (`02-10`), transports (`02-11` — disconnect-as-cancellation).
- **Season 03**: chapters 03-01..03-08; especially 03-08's client failure
  classes and timeout configuration.
- Python 3.12, `mcp` 2.4.0, pytest, anyio. No paid APIs; all failure
  injection is local (sleeps, killed subprocesses, closed streams).

## 4. Theory: Detailed Explanation

### 4.1 The three failure modes, server-side

The handling-errors page is structured around one tool that misses a lookup,
three ways. The taxonomy:

**Tool error — an error the model can fix.** Raise `ToolError` (from
`mcp.server.mcpserver.exceptions`):

```python
result.is_error            # True
result.content             # [TextContent(text="Error executing tool get_author: No book titled 'Nothing' in the catalog.")]
result.structured_content  # None
```

"The request **succeeded**. There is a result; nothing was raised at the
caller." `is_error` is `True`, your message (prefixed with the tool name) is
in `content`, "exactly where the model reads" — and the model "realises it
guessed the title wrong, and calls again with a better one. You wrote one
`raise` and got a self-correcting agent." On the server, a `ToolError` is one
`INFO` log line, no traceback. The page's tip is a rule: "Never `return` an
error message from a tool. A returned string has `is_error=False`, so to the
model (and to every client UI) it looks like the tool worked and that string
was the answer. `raise`. The flag is the signal."

**Protocol error — an error the model cannot fix.** Raise `MCPError`
(`from mcp import MCPError`; takes `code`, `message`, optional `data`). It is
"the one exception the tool wrapper does *not* catch: it propagates, and the
whole `tools/call` request fails with a JSON-RPC error instead of a result":

```json
{ "code": -32602, "message": "No book titled 'Nothing' in the catalog." }
```

"There is **no result**. No `content`, no `is_error`: nothing for the model
to read. The **host** application gets the error instead, the same way it
would if the tool didn't exist at all." `code`, `message`, and `data` arrive
intact — the SDK forwards a raised `MCPError` verbatim instead of sanitizing
it. On the client, the call *raises* `mcp.shared.exceptions.MCPError`.

**Crash — any other exception.** "You didn't plan for it, so the SDK treats
it as a crash": the client gets `is_error=True` with only
`Error executing tool <name>` — "a `KeyError` from your code, or a stack of
SQL from a driver three libraries down, may describe your server's internals,
so it never leaves the server. You get it instead. The server logs the crash
at `ERROR` with the full traceback." A production log at `WARNING` stays
quiet through every `ToolError` and speaks up the moment something is actually
broken — the observability split in one sentence.

**The deciding question.** "Raise `ToolError` for a failure of *execution*:
the thing your tool tried to do didn't work... Raise `MCPError` when the
*request itself* should be rejected... No retry from the model fixes any of
those, so there is nothing to gain from handing it the message. One question
decides it: **could a smarter model have avoided this?** Yes -> `ToolError`.
No -> `MCPError`."

**Resources draw the same line** with named exceptions: `ResourceNotFoundError`
becomes "the protocol error the spec assigns to a missing resource: `-32602`
with the requested URI in `data`"; `ResourceError` is "the same thing for a
failure that isn't 'not found' (`-32603`, your message)". "There is no
`is_error=True` half-result here. A resource read either returns contents or
fails: resources have only the protocol path."

**Errors you never raise.** "A bad argument never reaches your function."
Send a string where the schema says integer and "the SDK rejects it against
the input schema **before** calling you, as the same kind of `is_error=True`
tool error the model can read and correct... It means a whole class of
`raise` statements you don't write: don't re-validate your own type hints."

### 4.2 The same taxonomy, client-side

From 03-08, restated as the receiving end:

- A tool that raises does **not** raise in your client: "It comes back as an
  ordinary result with `is_error=True`" — including a call to a tool that
  does not exist (`Unknown tool: does_not_exist` in `content`).
- "A `Client` method raises `MCPError` when the server answers with a
  JSON-RPC **error** instead of a result" — that is the protocol-error path
  arriving.
- `call_tool` validates `structured_content` against the declared
  `output_schema` and "raises a `RuntimeError` if it doesn't match" — a
  third, local failure class (a lying server).
- Transport-level failures arrive as typed exceptions: `RequestTimeoutError`
  (`read_timeout_seconds` ran out; "You can keep using the client"),
  `ConnectionClosedError` ("a stdio server exited, or an open SSE stream
  ended, before the response arrived"), `SessionNotFoundError` (2025-era
  HTTP only; "Leave the `async with` block and connect with a new `Client`").
  "All three are subclasses of `MCPError`, so catch them first. Check the
  exception's **class**, not `error.code`. A server can use the same codes
  for its own errors, and those arrive as a plain `MCPError`."

**Network errors** get their own paragraph in the docs: "Over Streamable
HTTP, a dropped or refused connection closes the **whole client**, unless the
server had started streaming its response. `httpx2`'s own error comes out of
the `async with` block in an `ExceptionGroup`, so catch it around the block
with `except* httpx2.TransportError`." To make a network error fail only the
affected call: `keep_open_on_network_error=True` — "The call raises
`ConnectionClosedError`, with the `httpx2` error as its `__cause__`. The
client stays open... **Nothing is retried.**" Failing to *connect* still
raises from the `async with` block.

### 4.3 Timeouts

"By default a call has **no time limit**. If a tool hangs, `call_tool` keeps
waiting." Two levels of configuration ([docs/client/index.md, "Timeouts"]):

- **On the `Client`**: `read_timeout_seconds=` is how long *each request*
  waits for its response.
- **Per call**: `call_tool(..., read_timeout_seconds=120)` replaces the limit
  for one call — the long report tool gets a different budget than the fast
  lookup.

On expiry: "`RequestTimeoutError` with a message like `Request 'tools/call'
timed out`. The client is still usable." Two rules follow:

1. "Progress notifications don't reset the timeout, so set it long enough
   for the whole call." A tool that reports progress for ten minutes needs a
   ten-minute timeout, not a ten-second one refreshed by pings.
2. "On a timeout the client also cancels the request, but the tool may
   finish anyway, so be careful about retrying one that changes something."

One more layer under everything: "The HTTP client has a read timeout of its
own, 300 seconds when you pass a URL. It resets whenever the server sends
data, including keep-alives. If your server can go longer without sending
anything, also raise `timeout=` on your own `httpx2.AsyncClient`" — the
transport-level ceiling above the per-request budget.

### 4.4 Retries: the 01-06 pattern, and when not to

The SDK retries nothing — "Nothing is retried" is stated for the network-error
path, and no other path gains one. So the retry policy is yours, and the
Season 01 `01-06` discipline applies verbatim:

- **Exponential backoff with full jitter**: `delay = random.uniform(0, min(cap,
  base * 2**attempt))`. Full jitter (not decorrelated-equal) is the 01-06
  default for client-side retries against a shared server.
- **Retry budget**: cap attempts (3 is a sane default) and total wall time.
- **Classify before you retry.** This is where the SDK taxonomy becomes a
  policy table:

| Failure | Retry? | Why |
|---|---|---|
| Tool error (`is_error=True`) | **No** (automatic) | The tool *ran*. The model reads the message and decides — that is the protocol's own retry loop. |
| `MCPError` from the server | Almost never | Protocol errors are semantic (`-32602` bad params, `-32021` missing capability); the same arguments will fail again. Retrying is a loop with extra steps. |
| `RequestTimeoutError` | Only if idempotent | "The tool may have run even if you got no response. Only retry a call that is safe to repeat." |
| `ConnectionClosedError` (with `keep_open_on_network_error=True`) | Only if idempotent | Same reasoning: the request may have been processed before the drop. |
| `SessionNotFoundError` | Reconnect, then maybe | The fix is a new `Client`, not a re-send on the dead one. |
| `RuntimeError` (structured-content mismatch) | No | A server bug; retrying hits the same bug. |

The idempotency question is the load-bearing one, and it is answered by the
*tool*, not the transport: `get_status` is safe to repeat; `refund_order` is
not. A serious client layer marks tools idempotent or not at registration
time (03-08's `ServerPolicy` is the natural home) and refuses to auto-retry
the ones that are not.

### 4.5 Cancellation: what the server sees

"When a client gives up on a call: the user pressed stop, or a timeout ran
out. When it does, the SDK **cancels your handler**. The `await` it is waiting
on raises, the function unwinds, and nothing it returns is sent. Most
handlers need to do nothing about that" ([docs/handlers/cancellation.md]).

This is the SDK doing what Season 02 made explicit per transport: over
stdio, the client sends `notifications/cancelled` with the request ID; over
Streamable HTTP at `2026-07-28`, closing the request's SSE response stream
*is* the cancellation signal (02-11). The SDK translates both into task
cancellation inside the handler.

**Two kinds of handler do need to act:**

*A handler with something to clean up* (`async def`): put cleanup in a
`finally` — "The `finally` runs however the tool ends: it returned, it
raised, or it was cancelled." Cleanup that must `await` needs shielding:
"In a cancelled handler every further `await` raises too, so without the
shield `release_hold` would stop at its first line. Nothing can cancel a
shielded block, so give it a time limit":

```python
finally:
    with anyio.move_on_after(5, shield=True):
        await release_hold(...)   # runs even though we were cancelled
```

"Reach for `finally`, not `except`. The cancellation has to keep travelling up
once your cleanup is done, and a `finally` lets it."

*A plain `def` tool*: "A plain `def` tool runs in a thread, and nothing can
interrupt a thread from outside. The tool has to ask" —
`anyio.from_thread.check_cancelled()` "does nothing while the call is live,
and raises once it has been cancelled. Call it between units of work." A
`def` tool that never asks "runs to the end, and its result is thrown away."
Cleanup goes in a plain `finally` here too (nothing in a thread awaits, so
no shield is needed).

**Scope**: "Prompt and resource functions are cancelled exactly like tools.
It works the same over stdio and Streamable HTTP." Client-side, "giving up
means cancelling the task that awaits `call_tool`, or letting its
`read_timeout_seconds` run out."

**The two switches that silence cancellation** — an operational trap the docs
call out: "Two Streamable HTTP options keep the news from your handler:
`json_response=True` on a `2026-07-28` connection, and `stateless_http=True`
on a legacy one. There the handler runs to the end whatever the client did.
To keep JSON responses and still cancel, add `json_cancel_on_disconnect=True`":

```python
mcp.run(transport="streamable-http", json_response=True,
         json_cancel_on_disconnect=True)
```

### 4.6 Circuit breakers

Not an SDK feature — a policy you own, and the 01-06 pattern ports directly.
Per *upstream server* (not per tool), track consecutive failures and trip:

- **Closed** → calls flow; count failures.
- **Open** (threshold reached) → calls fail fast with a local error, no wire
  traffic; a timeout (e.g. 30 s) cools the breaker.
- **Half-open** → one probe call through; success closes, failure re-opens.

What counts as a failure for the breaker is exactly the classification table
in §4.4: `RequestTimeoutError` and `ConnectionClosedError` count (the server
is unhealthy or unreachable); tool errors do not (the tool ran — the server
is fine); `MCPError` counts only for infrastructure-ish codes (a proxy
`-32020`, say), not for `-32602` on your own bad arguments. The breaker
belongs in the client manager layer from 03-08, keyed by server name, so
that one dead upstream does not stall the whole agent loop.

### 4.7 Failure-injection testing discipline

Policies that are never tested under failure are decorations. The discipline,
using only local, deterministic injections:

1. **Slow tool** — a tool that sleeps past the client's
   `read_timeout_seconds`; assert `RequestTimeoutError` and that the client
   still serves the next call.
2. **Dying subprocess** — a stdio server that exits mid-call; assert
   `ConnectionClosedError` and the shutdown behavior of the `async with`.
3. **Dropped stream** — close the HTTP connection mid-response (a test
   transport or a killed uvicorn worker); assert the ExceptionGroup /
   `ConnectionClosedError` split and `keep_open_on_network_error` behavior.
4. **Lying server** — a tool whose `structured_content` violates its declared
   `output_schema`; assert the client's `RuntimeError`.
5. **Cancelled cleanup** — a tool whose cleanup must run on cancellation;
   assert the `finally` executed (a flag set in the shielded block).
6. **Retry storms** — a server that fails N times then succeeds; assert the
   backoff schedule (inject the jitter seed or the clock) and the attempt cap.
7. **Breaker trips** — the same server; assert fail-fast while open, the
   half-open probe, and recovery.

The in-process `Client(mcp)` connection makes most of these cheap — no
sockets, real protocol semantics — and `raise_exceptions=True` in tests
surfaces server-side crashes with their real messages ([docs/get-started/
testing.md]).

## 5. Fundamental Concepts

- **Tool error** — `raise ToolError` → `is_error=True` result, message in
  `content`, the model reads it and self-corrects; one `INFO` log line.
- **Protocol error** — `raise MCPError(code, message, data)` → JSON-RPC error
  object, no result, the host deals with it; the model sees nothing.
- **Crash** — any other exception → sanitized `Error executing tool <name>`
  for the client, full traceback at `ERROR` for you.
- **The deciding question** — "could a smarter model have avoided this?"
- **Typed transport failures** — `RequestTimeoutError`, `ConnectionClosedError`,
  `SessionNotFoundError` (subclasses of `MCPError`); catch by class.
- **Timeout layering** — per-call `read_timeout_seconds` ≤ client default ≤
  transport read timeout (300 s for a URL-passed client).
- **Idempotency gates retries** — a timed-out or dropped call may have run;
  only "a call that is safe to repeat" may be retried.
- **Cooperative cancellation** — the SDK cancels the handler task; `finally`
  + `shield=True` for async cleanup; `check_cancelled()` for threaded tools.
- **Circuit breaker** — per-upstream fail-fast state machine; failure
  classification is the breaker's input.

## 6. Technical Architecture

The failure path end to end, with every classification point marked:

```
 Model/host                Client (SDK)                 Server (SDK)
 ────────────              ──────────────               ────────────
 call_tool(name, args) ──▶ read_timeout_seconds budget
                            │
                            ├─ result, is_error=False ──▶ success path
                            ├─ result, is_error=True ──▶ TOOL ERROR: model reads content
                            ├─ MCPError raised ────────▶ PROTOCOL ERROR arrived
                            ├─ RuntimeError ───────────▶ output_schema violation (local)
                            ├─ RequestTimeoutError ────▶ budget expired; request cancelled
                            │                             (server handler may still finish!)
                            └─ ConnectionClosedError ───▶ transport died mid-call
                                        │
        server side of the same call:   ▼
        handler raises ToolError ──▶ is_error=True result, INFO log
        handler raises MCPError ────▶ JSON-RPC error object, verbatim
        handler raises anything ───▶ sanitized is_error result, ERROR log + traceback
        client gives up ───────────▶ handler task cancelled:
                                     async def: finally (+ shield for awaits)
                                     def: check_cancelled() between units
```

The retry/breaker layer sits around the client column only — it observes
typed exceptions and results, never the wire:

```
 call ──▶ [breaker: closed?] ──▶ [timeout budget] ──▶ client.call_tool(...)
              │ open: fail fast        │                 │
              ▼                        ▼                 ├─ success / tool error → return
          CircuitOpenError      RequestTimeoutError ────┤
                                 ConnectionClosedError ──┴─▶ [classifier: idempotent?]
                                                              ├─ yes → backoff+full jitter → retry (≤N)
                                                              └─ no → surface to caller/model
```

## 7. Internal Execution Details

- **The dispatcher cancels what it can.** The v2 rebuild's dispatcher engine
  is "what makes... a timed-out client request now actually cancels the
  server-side handler" possible ([docs/whats-new.md]) — on in-process and
  managed transports, timeout and task cancellation reach the handler.
- **Cancellation is cooperative at the edges.** `async def` handlers unwind
  at their next `await`; a CPU-bound `async` loop between awaits is not
  interrupted. Plain `def` tools run on a worker thread ("Sync functions run
  on a worker thread... the trade is that its body no longer runs *on the
  event-loop thread*") and only observe cancellation via
  `check_cancelled()`.
- **Shielded cleanup has a time limit by design.** "Nothing can cancel a
  shielded block, so give it a time limit" — an unshielded `await` in a
  cancelled handler raises immediately; a shield without a deadline can hang
  shutdown.
- **Timeout ≠ rollback.** "On a timeout the client also cancels the request,
  but the tool may finish anyway" — the server-side cancellation is
  best-effort, and under `json_response=True` (modern) or
  `stateless_http=True` (legacy) it is absent entirely.
- **`is_error` covers more than your `raise`.** An unknown tool name is also
  `is_error=True` with `Unknown tool: ...` — client code that treats
  `is_error` as "my tool raised" will misclassify a routing mistake.
- **Sanitization is deliberate.** A crash's message "never leaves the
  server"; the client sees only `Error executing tool <name>`. In tests,
  `raise_exceptions=True` shows the real exception — it "only has an effect
  on in-process connections."
- **`MCPError` passes verbatim.** "Whatever you put in them is what the
  client receives: the SDK forwards a raised `MCPError` verbatim instead of
  sanitising it" — so never put internals in an `MCPError` message either.

## 8. Diagrams

**Server-side decision tree (which failure do I produce?):**

```
 failure inside a tool
        │
        ▼
 could a smarter model have avoided this?  (the deciding question)
        │yes                                   │no
        ▼                                      ▼
 raise ToolError(msg)                    is the request even routable?
 → is_error=True, msg in content           │no → raise MCPError(code, msg, data)
 → model reads + retries                   │     → JSON-RPC error, host handles
 → INFO log line                           │yes-but-unexpected → let it raise:
                                            │     crash: sanitized result + ERROR traceback
 arguments invalid? ──▶ SDK already rejected them before your function ran:
                        don't re-validate, don't raise
```

**Cancellation timeline (async tool with cleanup):**

```
 client                          server handler
 ─────                           ──────────────
 call_tool ───────────────────▶ handler starts, acquires hold
 (timeout fires / task cancelled)
 cancel request ──────────────▶ handler's next await raises Cancelled
                                finally:
                                  move_on_after(5, shield=True):
                                      await release_hold()   ← runs, bounded
                                cancellation keeps travelling up
 (no response expected)        result discarded: "nothing it returns is sent"
```

**Retry with full jitter (01-06 pattern over SDK calls):**

```
 attempt 0 ─▶ RequestTimeoutError ─▶ idempotent? ─yes─▶ sleep U(0, base·2⁰)
 attempt 1 ─▶ RequestTimeoutError ─▶ idempotent? ─yes─▶ sleep U(0, base·2¹)
 attempt 2 ─▶ success ─▶ return
 attempt 3 ─▶ (cap reached on next failure: surface the last error)
 breaker input: consecutive timeout/connection failures per server
```

## 9. Code Examples

### 9.1 Server-side: one lookup, all three failure modes

A ticket-lookup tool that demonstrates the taxonomy — plus the resource
variant — with the deciding question applied.

```python
"""errors_server.py — the three failure modes, deliberately."""
from mcp import Context, MCPError
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceError, ResourceNotFoundError, ToolError
from mcp.types import INVALID_PARAMS  # error-code constants, never magic numbers

mcp = MCPServer("TicketDesk")

TICKETS: dict[str, dict[str, str]] = {
    "T-101": {"status": "open", "assignee": "dana"},
}


@mcp.tool()
def get_ticket(ticket_id: str) -> dict[str, str]:
    """Look up a ticket by id, e.g. 'T-101'."""
    if ticket_id not in TICKETS:
        # A smarter model could have passed a valid id → ToolError.
        # The model reads this and can retry with a better argument.
        raise ToolError(f"No ticket with id {ticket_id!r}; known ids: "
                        f"{', '.join(sorted(TICKETS))}")
    return TICKETS[ticket_id]


@mcp.tool()
def escalate_all(ctx: Context) -> str:
    """Escalate every open ticket. Requires the ops role."""
    if not _caller_has_role(ctx, "ops"):
        # No retry from the model fixes a missing role → protocol error.
        # The client sees a JSON-RPC error; the model sees nothing.
        raise MCPError(INVALID_PARAMS, "escalate_all requires the ops role")
    return f"escalated {sum(1 for t in TICKETS.values() if t['status'] == 'open')} tickets"


@mcp.tool()
def fragile(ticket_id: str) -> dict[str, str]:
    """Deliberately crashy: demonstrates the sanitized crash path."""
    return TICKETS[ticket_id]["nonexistent_field"]  # KeyError → crash


@mcp.resource("ticket://{ticket_id}")
def ticket_resource(ticket_id: str) -> str:
    """Read one ticket as a resource."""
    if ticket_id not in TICKETS:
        # Resources have only the protocol path: -32602 with the URI in data.
        raise ResourceNotFoundError(f"No ticket with id {ticket_id!r}")
    try:
        return _render(TICKETS[ticket_id])
    except Exception:
        raise ResourceError("ticket rendering failed") from None


def _caller_has_role(ctx: Context, role: str) -> bool:
    # Authorization belongs to your auth layer, never to a header the client
    # controls; see the dependencies docs' warning about ctx.headers.
    return role in getattr(ctx.request_context, "roles", ())
```

The test that pins the wire shapes (in-process, real protocol semantics):

```python
"""test_errors_server.py"""
import pytest
from mcp import Client, MCPError

from errors_server import mcp


@pytest.fixture
async def client():
    async with Client(mcp, raise_exceptions=True) as c:
        yield c


async def test_tool_error_is_a_result(client):
    result = await client.call_tool("get_ticket", {"ticket_id": "T-999"})
    assert result.is_error is True
    assert "No ticket with id 'T-999'" in result.content[0].text
    assert result.structured_content is None


async def test_protocol_error_raises(client):
    with pytest.raises(MCPError) as exc:
        await client.call_tool("escalate_all", {})
    assert "ops role" in str(exc.value)   # MCPError passes verbatim


async def test_crash_is_sanitized(client):
    result = await client.call_tool("fragile", {"ticket_id": "T-101"})
    assert result.is_error is True
    assert result.content[0].text == "Error executing tool fragile"
```

### 9.2 Client-side: retry with full jitter, idempotency gate, circuit breaker

The 01-06 pattern applied to SDK calls, with the §4.4 classification table
encoded as code.

```python
"""resilience.py — retry, classification, and breaker over mcp.Client."""
from __future__ import annotations

import random
import time
from dataclasses import dataclass, field

from mcp import Client, ConnectionClosedError, MCPError, RequestTimeoutError
# (The client docs: the three typed exceptions are "all imported from
# `mcp`" — catch them by class, before MCPError.)


@dataclass
class RetryPolicy:
    max_attempts: int = 3
    base_seconds: float = 0.5
    cap_seconds: float = 8.0


@dataclass
class CircuitBreaker:
    """Per-upstream fail-fast state machine (01-06 pattern)."""
    failure_threshold: int = 5
    cooldown_seconds: float = 30.0
    _failures: int = 0
    _opened_at: float | None = None

    def _state(self, now: float) -> str:
        if self._opened_at is None:
            return "closed"
        if now - self._opened_at >= self.cooldown_seconds:
            return "half-open"
        return "open"

    def allow(self, now: float | None = None) -> bool:
        return self._state(now if now is not None else time.monotonic()) != "open"

    def record(self, ok: bool, now: float | None = None) -> None:
        now = now if now is not None else time.monotonic()
        if ok:
            self._failures, self._opened_at = 0, None   # closes from half-open
        elif self._state(now) in ("closed", "half-open"):
            self._failures += 1
            if self._failures >= self.failure_threshold or self._state(now) == "half-open":
                self._opened_at = now


class CircuitOpenError(RuntimeError):
    pass


async def call_with_resilience(
    client: Client,
    tool: str,
    arguments: dict,
    *,
    idempotent: bool,
    breaker: CircuitBreaker,
    policy: RetryPolicy | None = None,
    sleep=random.uniform,   # injectable for tests: jitter seed / fake clock
) -> object:
    """call_tool with backoff+full jitter, gated on idempotency."""
    policy = policy or RetryPolicy()
    if not breaker.allow():
        raise CircuitOpenError(f"breaker open for {tool!r}")

    last: BaseException | None = None
    for attempt in range(policy.max_attempts):
        try:
            result = await client.call_tool(tool, arguments)
            breaker.record(ok=True)
            return result                      # tool errors included: tool RAN
        except RequestTimeoutError as e:
            last = e
        except ConnectionClosedError as e:
            last = e
        except MCPError as e:
            breaker.record(ok=False)           # conservative: counts toward trip
            raise                              # semantic error: same args, same failure
        # Only timeout/connection errors reach the retry decision:
        if not idempotent:
            # "The tool may have run even if you got no response."
            raise last
        breaker.record(ok=False)
        if attempt == policy.max_attempts - 1:
            break
        # Full jitter: U(0, min(cap, base * 2**attempt))
        await _sleep(sleep(0, min(policy.cap_seconds,
                                 policy.base_seconds * 2**attempt)))
    raise last  # type: ignore[misc]


async def _sleep(seconds: float) -> None:
    import anyio
    await anyio.sleep(seconds)
```

Three design decisions are the point: **tool errors are returned, not
retried** (the tool ran; the model's retry loop is the protocol's own);
**`MCPError` raises immediately** (same arguments, same failure); and
**timeout/connection errors consult `idempotent` before any retry** — the
docs' warning is the gate's comment. The `sleep` parameter is injectable so
the failure-injection suite (§4.7) can pin the schedule deterministically.

### 9.3 Server-side: cooperative cancellation, both handler kinds

```python
"""cancellation_server.py — cleanup that survives cancellation."""
from __future__ import annotations

import anyio
from anyio import from_thread
from mcp import Context
from mcp.server import MCPServer

mcp = MCPServer("BatchRunner")
HOLDS: set[str] = set()


@mcp.tool()
async def run_batch(batch_id: str, ctx: Context) -> str:
    """Run a long batch; releases its hold even if the caller gives up."""
    HOLDS.add(batch_id)
    try:
        for item in _items(batch_id):
            await _process(item)
            await ctx.report_progress(progress=item.index, total=item.total,
                                     message=f"processed {item.name}")
            # async def: the SDK cancels at the next await if the client
            # gave up — no polling needed here.
    finally:
        # Runs on return, raise, OR cancellation. The await inside needs
        # shielding: in a cancelled handler every further await raises.
        with anyio.move_on_after(5, shield=True):
            await _release(batch_id)          # bounded: shields need deadlines
        HOLDS.discard(batch_id)
    return f"batch {batch_id} complete"


@mcp.tool()
def crunch_numbers(dataset: str) -> int:
    """CPU-bound work in a plain def tool (runs on a worker thread)."""
    total = 0
    for chunk in _chunks(dataset):
        # Nothing can interrupt a thread from outside: the tool must ask.
        from_thread.check_cancelled()         # raises once cancelled
        total += _crunch(chunk)
    return total


def _items(batch_id): ...
def _process(item): ...
def _release(batch_id): ...
def _chunks(dataset): ...
def _crunch(chunk) -> int: return 0
```

The pair of tests that prove it (in-process; the docs note "Only the
in-process test connection runs the callback inline" for progress, and
cancellation works the same over stdio and Streamable HTTP):

```python
async def test_cleanup_runs_on_cancellation():
    async with Client(mcp) as client:
        with anyio.move_on_after(0.05):        # give up mid-batch
            await client.call_tool("run_batch", {"batch_id": "b-1"})
        # The finally ran even though the call was cancelled:
        assert "b-1" not in HOLDS


async def test_threaded_tool_stops_early():
    async with Client(mcp) as client:
        with anyio.move_on_after(0.05):
            await client.call_tool("crunch_numbers", {"dataset": "huge"})
        # check_cancelled() raised inside the thread; the result was
        # discarded ("its result is thrown away") — no crash, no hang.
```

## 10. Practical Engineering Scenarios

1. **The refund tool.** `refund_order` times out on a slow payment
   processor. The client saw `RequestTimeoutError` — but "the tool may
   finish anyway". The correct policy: never auto-retry; surface a tool
   error to the model suggesting `get_refund_status` first. Idempotency
   keys (a server-minted handle, 03-10) make retries safe where they must
   exist.
2. **The flaky upstream.** An internal API behind one tool fails
   intermittently with connection resets. `ConnectionClosedError` +
   `idempotent=True` + full-jitter backoff absorbs it; the breaker stops a
   hard-down upstream from stalling every agent turn.
3. **The long import.** A catalog import runs 10 minutes with progress
   reports. Set `read_timeout_seconds=660` on that call — "Progress
   notifications don't reset the timeout" — or the call dies at the default
   budget with the import still running server-side.
4. **The JSON-mode service.** A `2026-07-28` server deployed with
   `json_response=True` behind a proxy that buffers. Cancellation is off —
   "the handler runs to the end whatever the client did" — so add
   `json_cancel_on_disconnect=True` before users complain about unstoppable
   jobs.
5. **The observability split.** Alert on the server's `ERROR` log (crashes
   only); count `ToolError`s as metrics, not incidents. "A production log at
   `WARNING` therefore stays quiet through every `ToolError` and speaks up the
   moment something is actually broken."

## 11. Common Mistakes

- **Returning error text instead of raising.** `is_error=False` means the
  model believes the tool succeeded and the string *is* the answer.
- **Using `MCPError` for model-fixable failures.** The model gets nothing;
  "for `get_author` that is strictly worse."
- **Using `ToolError` for request-rejection.** Missing capability, wrong
  state, skipped prerequisite — "No retry from the model fixes any of those."
- **Re-validating your own schema.** "A bad argument never reaches your
  function"; the SDK already answered with the model-readable rejection.
- **Catching by `error.code`.** "A server can use the same codes for its own
  errors"; catch the class (`RequestTimeoutError` first, then `MCPError`).
- **Retrying non-idempotent calls on timeout.** "The tool may have run even
  if you got no response. Only retry a call that is safe to repeat."
- **Retrying tool errors mechanically.** The tool ran; the model's retry is
  the protocol's design. A client-side retry just burns tokens.
- **Assuming timeout means rollback.** Server-side cancellation is
  best-effort and configurable-off; design tools to be safe to re-enter.
- **Shielding cleanup without a deadline.** "Nothing can cancel a shielded
  block, so give it a time limit."
- **Forgetting `check_cancelled()` in `def` tools.** "A `def` tool that
  never asks runs to the end, and its result is thrown away."
- **Catching cancellation with `except`.** "Reach for `finally`" — the
  cancellation must keep travelling up.

## 12. Security Implications

- **Crash sanitization is a data-leak control.** The sanitized
  `Error executing tool <name>` exists because exception text "may describe
  your server's internals... so it never leaves the server." Do not defeat
  it by catching exceptions and embedding `str(e)` into a `ToolError`.
- **`MCPError` messages pass verbatim** — "the SDK forwards a raised
  `MCPError` verbatim instead of sanitising it." Treat its `message` and
  `data` as public output; no paths, no SQL, no principal names.
- **Authorization failures are protocol errors, not tool errors.** A
  permission denial as a `ToolError` hands an attacker a readable oracle
  ("you lack the ops role") *and* invites model-driven retry fuzzing. Reject
  the request; log the attempt server-side.
- **`ResourceNotFoundError` data carries the URI** — the requested URI, not
  the resolved filesystem path. Keep it that way.
- **Retries are an amplification surface.** A retry loop against a
  struggling server is a voluntary DDoS; the jitter exists to de-synchronize
  clients, and the breaker exists to stop them. Cap attempts and total time.
- **Timeouts bound resource holding.** A hung call holds a connection, a
  handler task, and possibly a DB transaction (03-10). No default limit
  means unbounded holding — set budgets explicitly.
- **Cancellation must reach cleanup.** A cancelled tool that skips its
  `finally` leaks holds, locks, or rows; the shielded-cleanup pattern is
  also a correctness requirement, not just hygiene.

## 13. Performance Considerations

- **Timeout budgets are throughput knobs.** Too low: healthy slow calls die
  and get retried (doubling server load). Too high: one hung call pins an
  agent turn. Per-call overrides (03-08's policy table) beat one global
  number.
- **Full jitter de-synchronizes retries.** Equal jitter synchronizes them;
  full jitter spreads the load — the 01-06 result applies unchanged to SDK
  calls.
- **Breakers protect the server from the client.** Fail-fast on an open
  breaker is the cheapest request: no wire, no handler, no DB session.
- **Tool errors are cheap; crashes are not.** A `ToolError` is one `INFO`
  line; a crash is an `ERROR` record with a traceback — and traceback
  formatting on a hot path is real overhead. Validate inputs early, fail as
  `ToolError`s.
- **`json_response=True` is a latency win with a cancellation cost.** One
  `application/json` body instead of an SSE stream — cheaper for proxies —
  but pair it with `json_cancel_on_disconnect=True` or abandoned handlers
  burn CPU for an audience of zero.
- **Progress does not reset the clock** — so a chatty-but-slow tool still
  needs a budget sized to its true worst case, and a too-small budget turns
  progress into noise before the inevitable timeout.

## 14. Engineering Trade-offs

- **Tool error vs protocol error is a UX decision.** Tool errors make agents
  self-correcting but leak operational detail into the conversation;
  protocol errors are quiet but dead-end the model. The deciding question
  ("could a smarter model have avoided this?") optimizes for the model's
  next turn, not for your log size.
- **`keep_open_on_network_error=True`:** isolation vs half-broken clients.
  One call fails, the rest continue — but "Nothing is retried" and a client
  that survived a transport death may be in a subtly degraded state. The
  docs pair it with timeouts for exactly this reason.
- **Retry vs surface.** Retrying hides transient failure and adds tail
  latency plus duplicate-execution risk; surfacing fails fast and pushes
  recovery to the model (which may retry semantically — with *different*
  arguments). For non-idempotent tools, the model's semantic retry is
  strictly safer than your mechanical one.
- **`async def` vs `def` for slow tools.** `async def` gets real
  cancellation at awaits; `def` gets threads (no event-loop blocking) but
  only cooperative, poll-based cancellation. Cancellation fidelity vs
  thread-affinity convenience.
- **Breaker sensitivity.** A low threshold trips on noise (one bad deploy
  window); a high one lets a dead upstream stall callers. Half-open probing
  with a single call is the standard compromise — and the probe should be
  your cheapest idempotent tool.
- **Sanitized crashes vs debuggability.** The client sees nothing useful;
  you see everything. In-process tests with `raise_exceptions=True` are how
  you keep both worlds.

## 15. Official References

All URLs accessed 2026-12-21. Local copies verified against the SDK doc
corpus downloaded the same day (Python SDK `mcp` 2.4.0 docs).

- Handling errors (tool vs protocol vs crash; `ResourceNotFoundError`):
  https://github.com/modelcontextprotocol/python-sdk — local:
  `.../mcp-sdks/py/docs_servers_handling-errors.md`.
- Cancellation (finally + shield; `check_cancelled`;
  `json_cancel_on_disconnect`): local:
  `.../mcp-sdks/py/docs_handlers_cancellation.md`.
- Progress (the timeout interplay; `report_progress`): local:
  `.../mcp-sdks/py/docs_handlers_progress.md`.
- Client timeouts and failure classes: local:
  `.../mcp-sdks/py/docs_client_index.md` (sections "Timeouts",
  "Timeout, connection and session errors", "Network errors").
- Client transports (httpx2 timeouts, `keep_open_on_network_error`): local:
  `.../mcp-sdks/py/docs_client_transports.md`.
- Testing (`raise_exceptions=True`): local:
  `.../mcp-sdks/py/docs_get-started_testing.md`.
- What's new in v2 (dispatcher engine; sanitized `-32603`): local:
  `.../mcp-sdks/py/docs_whats-new.md`.
- MCP specification, rev `2026-07-28` (error codes, cancellation patterns):
  https://modelcontextprotocol.io/specification/2026-07-28
- JSON-RPC 2.0 (error object semantics):
  https://www.jsonrpc.org/specification
- anyio (cancellation scopes, `shield`, `from_thread`):
  https://anyio.readthedocs.io/

## 16. Practical Exercises

Work the exercises in `seasons/season-03/exercises/exercise-03-09.md`:

1. Build the three-failure-modes server and pin the wire shapes with tests.
2. Build the resilience layer (backoff + jitter + breaker) and drive it with
   a flaky test server.
3. Prove cancellation semantics: shielded cleanup, threaded
   `check_cancelled`, and the `json_response` trap.
4. **Debug**: fix a client that retries the un-retryable and a server that
   leaks internals through error messages.
5. **Design**: the retry/idempotency policy for five real tools, with the
   failure-injection suite that proves it.

## 17. Knowledge Review

**Q1. A tool fails to find a row the model asked for. Which exception, and
what does the client see?**
A1. `ToolError` — a failure of execution the model can fix. The client sees
an ordinary result with `is_error=True`, your message (prefixed with the
tool name) in `content`, and `structured_content=None`; nothing raises. The
model reads the message and can retry with better arguments. On the server
it is one `INFO` log line with no traceback. The deciding question: could a
smarter model have avoided this? Yes → `ToolError`.

**Q2. What does the client see when the server raises `MCPError`, and why is
that different from a crash?**
A2. `MCPError` is not caught by the tool wrapper: the whole `tools/call`
fails with a JSON-RPC error object (`code`, `message`, `data` forwarded
verbatim) instead of a result — no `content`, no `is_error`, nothing for the
model; the client's method raises `MCPError`. A crash (any other exception)
*does* produce a result: `is_error=True` with only the sanitized
`Error executing tool <name>` for the client, while the server logs the
full traceback at `ERROR`. Protocol errors are for requests that should be
rejected outright; crashes are sanitized precisely so internals never leak.

**Q3. Name the three typed transport exceptions, their meanings, and the
rule for catching them.**
A3. `RequestTimeoutError` — `read_timeout_seconds` ran out; the client is
still usable. `ConnectionClosedError` — a stdio server exited or an open SSE
stream ended before the response arrived (also used for per-call network
errors when `keep_open_on_network_error=True`, with the httpx2 error as
`__cause__`). `SessionNotFoundError` — a 2025-era HTTP server no longer has
your session; leave the `async with` block and connect with a new `Client`.
All three subclass `MCPError`, so catch them first — and catch by **class**,
not `error.code`, because "a server can use the same codes for its own
errors."

**Q4. When may a timed-out call be retried, and why?**
A4. Only when the call is safe to repeat. "On a timeout the client also
cancels the request, but the tool may finish anyway" — the cancellation is
best-effort and under `json_response=True` (modern) or `stateless_http=True`
(legacy) it does not reach the handler at all. A blind retry of a mutation
can double-apply it. The docs' one-liner: "The tool may have run even if you
got no response. Only retry a call that is safe to repeat."

**Q5. How does a plain `def` tool observe cancellation, and how does an
`async def` tool clean up after it?**
A5. A plain `def` tool runs on a worker thread and "nothing can interrupt a
thread from outside": it must call `anyio.from_thread.check_cancelled()`
between units of work, which raises once the call has been cancelled; a
tool that never asks runs to the end and its result is thrown away. An
`async def` tool is cancelled at its next `await`; cleanup goes in a
`finally` (which runs on return, raise, or cancellation), and cleanup that
must `await` needs `anyio.move_on_after(seconds, shield=True)` — because
every further `await` in a cancelled handler raises — with a time limit,
because nothing can cancel a shielded block.

## 18. Chapter Examination

Take the chapter quiz: `assessments/season-03/quizzes/quiz-03-09.md` (10
questions: the three failure modes and their wire shapes, the deciding
question, timeout layering, exception classes, retry classification and
idempotency, cancellation mechanics per handler kind, the JSON-mode trap,
breaker design). Then continue to chapter 03-10: concurrency, state, and
database integration — where the failure grammar meets transactions.
