# Chapter 03-11: Testing, Debugging, Inspector, and Conformance

```
Chapter:      03-11
Title:        Testing, Debugging, the MCP Inspector, and Conformance
Est. time:    5–7 hours
Prerequisites: Season 01 (the fake-model pattern — ops-assistant's FakeOllamaClient; stdio framing 01-01), Season 02 (the Raw MCP test suite — _ScriptedServer, in-memory transport pairs; conformance 02-12), Season 03 chapters 03-01..03-10
Lesson file:  seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md
Exercises:    seasons/season-03/exercises/exercise-03-11.md
Quiz:         assessments/season-03/quizzes/quiz-03-11.md
SDK pin:      Python mcp 2.4.0 (PyPI) — `uv add "mcp[cli]"` (the cli extra brings `mcp dev`/`mcp run`/`mcp install`); Python 3.12, pytest, anyio; MCP Inspector via npx
Spec revision: 2026-07-28 (primary; 2025-11-25 interop)
```

## 1. Chapter Introduction

You have been testing MCP systems since Season 01, with two patterns that
this chapter now retires and upgrades. Season 01's ops-assistant drove its
agent loop with a scripted `FakeOllamaClient` — a fake *model* replaying
canned tool calls. Season 02's Raw MCP suite built `_ScriptedServer`, a
hand-rolled scripted peer over an in-memory transport pair, to exercise the
client's pending-request machinery without a wire. Both were necessary
because you *were* the protocol: nothing else could stand in.

The SDK changes the economics. The Python `Client` (pinned **mcp 2.4.0**)
"also connects **in memory**: pass it your server object and it talks to it
directly. No subprocess. No port. Nothing on a wire. It's the same idea as
FastAPI's `TestClient`" ([docs/get-started/testing.md]) — and the transport
docs add the crucial sentence: "the call still goes through the real
protocol layer: `search_books` is listed, validated and invoked exactly as
it would be over HTTP." The fake *transport* is now a library feature; your
fakes move up a level, to the model and the misbehaving peer. And the SDK's
own docs are tested this way — "every example file is exercised by the SDK's
own test suite, almost all of them through exactly this client. You're using
the same tool the SDK uses on itself."

Around in-process tests sit the operational disciplines: the **MCP
Inspector** (`uv run mcp dev server.py`, or `npx
@modelcontextprotocol/inspector` against any server — a stdio command or an
HTTP URL), the **stdio logging rule** from 01-01 now enforced by SDK
transports, **OpenTelemetry** spans that are on by default, transcript
capture for debugging transports, and a **conformance** mindset — what the
protocol validates, what the SDK validates, and what only your tests can
catch.

> **Doc sources for this chapter** (local corpus, downloaded 2026-12-21):
> `py/docs_get-started_testing.md`, `py/docs_client_transports.md`,
> `py/docs_client_callbacks.md` (message_handler), `py/docs_run_deploy.md`,
> `py/docs_run_asgi.md`, `py/docs_run_opentelemetry.md`,
> `py/docs_servers_handling-errors.md`, `py/docs_handlers_logging.md`
> references via `py/docs_deprecated.md`, `py/docs_whats-new.md`,
> `rust/README.md` (Inspector CLI), `ts/docs_get-started_first-server.md`
> (Inspector + the stdout rule), `ts/docs_clients_middleware.md`
> (`withLogging`). Every SDK claim below is quoted or paraphrased from
> those files.

## 2. Learning Objectives

After completing this chapter you can:

1. Run the MCP Inspector two ways — `uv run mcp dev server.py` for a Python
   `MCPServer`, and `npx @modelcontextprotocol/inspector` against any server
   via a stdio command or an HTTP URL, including the `--cli ... --method
   tools/list` scripted mode — and know that `mcp dev` pins the spawned
   environment to your installed SDK version.
2. Build an SDK-native test suite with in-process `Client(mcp)`: pytest
   fixtures (`anyio_backend`, a yielding `client` fixture), assertions on
   full result objects, and `raise_exceptions=True` for outside-tool
   failures — plus its two documented limits (it does not surface a failing
   tool's exception; on `mode="legacy"` connections, drop it).
3. Evolve Season 01's fake-model pattern: a scripted `FakeModel` driving
   tool *selection* against a real `Client`, so the agent loop is tested
   end-to-end with only the model faked.
4. Evolve Season 02's scripted-peer pattern: a custom **Transport** (any
   async context manager yielding `(read, write)`) that scripts the wire —
   the SDK equivalent of `_ScriptedServer` — for client-side failure tests.
5. Apply the stdio debugging discipline: stdout is the protocol channel,
   stderr is for logs (the 01-01 rule, now enforced by the SDK's transports
   and the TS docs' "one `console.log` corrupts the JSON-RPC stream"),
   `stdio_client(server, errlog=...)` to redirect the child's stderr, and
   Python's `logging` module for server logs (protocol logging is
   deprecated).
6. Use the SDK's validation surfaces as a conformance harness: results are
   validated before they leave (a `Tool` with a non-object `input_schema`
   fails `tools/list`), the client validates inbound traffic against the
   negotiated protocol version, `structured_content` is checked against
   `output_schema`, and `pytest`'s `filterwarnings` turns
   `MCPDeprecationWarning` into a regression gate.
7. Debug transports with transcripts: `message_handler` as the catch-all
   (with the `raise message` pattern for transport exceptions), the
   Inspector's traffic view, and the TS `withLogging` middleware for
   HTTP-level lines.
8. Diagnose the common failure modes by their exact messages: `421
   Misdirected Request` (Host allowlist), `Redirect to … not followed`,
   `Task group is not initialized. Make sure to use run()`, `Elicitation
   not supported`, `Client must be used within an async context manager`.

## 3. Prerequisites

- **Season 01**: the fake-model pattern (`seasons/season-01/season-project/
  ops-assistant/` — `FakeOllamaClient` in `tests/test_agent_loop.py`);
  stdio framing and the stderr rule (`01-01`); pytest discipline.
- **Season 02**: the Raw MCP test suite (`seasons/season-02/season-project/
  raw-mcp/tests/` — `_ScriptedServer`, the in-memory transport pair,
  conformance thinking from `02-12`).
- **Season 03**: chapters 03-01..03-10 — the client (03-08), failure
  grammar (03-09), and state (03-10) are what your tests must now cover.
- Python 3.12, `mcp` 2.4.0 with the `cli` extra, pytest, anyio; Node/npx for
  the Inspector. No paid APIs; everything is local.

## 4. Theory: Detailed Explanation

### 4.1 The Inspector: two entry points

The Python SDK ships a CLI whose dev command is the documented Inspector
integration: `uv run mcp dev server.py` — it "launches the command you give
it and connects over stdio" and gives you a local web app for calling tools
directly ([docs/get-started/testing.md] shows the same command in the
dependencies page's "Try it" sections). Two facts matter operationally:

- **`mcp dev` and `mcp install` pin the environment they spawn** to your
  installed SDK version: "Both commands run your server in a fresh `uv run
  --with ...` environment, which used to resolve `mcp` to the newest stable
  release rather than the version you are developing against"
  ([docs/whats-new.md]). The Inspector tests *your* pinned 2.4.0, not
  whatever PyPI served today.
- The Inspector is not Python-only: `npx @modelcontextprotocol/inspector
  <command>` exercises **any** stdio server (the TS docs use exactly this
  for a TypeScript server), and it accepts an HTTP URL for a Streamable
  HTTP server. It also has a scripted CLI mode — the rmcp README's example:

```sh
npx @modelcontextprotocol/inspector --cli ./target/debug/examples/servers_counter_stdio --method tools/list
```

That `--cli --method` form is the cheapest conformance smoke test you can
put in a Makefile: it answers "does this server come up, negotiate, and
list tools" without a browser.

### 4.2 In-process testing: `Client(mcp)`

The pattern, verbatim from the testing docs:

```python
@pytest.fixture
def anyio_backend():
    return "asyncio"

@pytest.fixture
async def client():
    async with Client(mcp, raise_exceptions=True) as c:
        yield c
```

"The fixture yields a connected client. Every test that takes `client` gets
a fresh in-memory connection to the same server." What the connection
really is, from the transports page: "No subprocess, no port, no bytes on a
wire. The client and the server are two objects in the same process, and the
call still goes through the real protocol layer: `search_books` is listed,
validated and invoked exactly as it would be over HTTP." The same form
"doubles as an embedding API."

**`raise_exceptions=True` — what it does and does not do.** "Two different
things can go wrong, and this flag only touches one of them." An exception
inside one of your tools "is not a protocol failure. It becomes a normal
result with `is_error=True`... `raise_exceptions` doesn't change that: with
or without it, `call_tool` returns the same `is_error=True` result." A
failure *outside* a tool body is different: on the in-process connection
"the server sanitises it into a generic `"Internal server error"` before
the client sees it" — and the flag changes exactly that: "your test sees
the real message instead of the sanitised one." So: "Leave it on in tests.
It has no meaning in production code."

**Era behavior.** "`Client(mcp)` connects in-process and is **era-neutral**
by default: it probes the server and picks the appropriate protocol path.
Pin `mode="legacy"` if your test exercises legacy-specific semantics
(sampling or elicitation push, `message_handler`), and drop
`raise_exceptions=True` there: on a legacy connection the flag re-raises
the failure inside the server task instead of in your test. The real
exception is in the server's log, which pytest prints when a test fails."

**Where the traceback goes.** From the handling-errors page: "If you need
the traceback of a crash, it is in the server's log, and pytest's `caplog`
captures it." A crash's client-visible text is only
`Error executing tool <name>` — the assertion for the *cause* belongs to
`caplog`, not to the result.

**One timing caveat** for progress tests: "Only the in-process test
connection runs the callback inline and guarantees every report lands
first" ([docs/handlers/progress.md]) — over a real transport, notifications
are delivered beside the response and can overlap; do not write wire-path
tests that assume strict interleaving.

### 4.3 The fake-model pattern, evolved

Season 01's `FakeOllamaClient` scripted the *model*: the test pre-records
which tool calls the model makes, and the agent loop replays them. That
pattern survives intact — the model is still the thing you cannot run in
CI. What changes is everything *below* the model:

- Season 01: fake model → real agent loop → **real local tool registry**
  (no protocol at all).
- Season 03: fake model → real agent loop → **real `Client`** → real
  protocol layer → real `MCPServer` handlers.

The scripted conversation test is therefore: build a `FakeModel` whose
script is a list of tool calls (and, optionally, a final text answer);
connect a real `Client(mcp)`; run the agent loop; assert on the *conversation
ledger* — which tools the model called, with what arguments, and what each
returned. The ledger is the Season 01 `fake.requests` idea, now recording
`CallToolResult`s from a real server. Because the server is real, your
assertions cover the whole stack the model will actually face: schema
derivation, validation rejections, tool-error shapes (03-09), handle
round-trips (03-10).

### 4.4 The scripted-peer pattern, evolved: your own Transport

Season 02's `_ScriptedServer` existed because testing the *client* against
a misbehaving server required a peer you could control at the wire. The SDK
formalizes that seam: "A **transport** is any async context manager that
yields a `(read, write)` pair of message streams: formally, the `Transport`
protocol in `mcp.client`. `Client` resolves its argument by type... and
anything else is entered as a transport directly. That last rule is why
`stdio_client(...)`, `streamable_http_client(...)` and `sse_client(...)`
all drop into the same slot, **and why you can write your own**"
([docs/client/transports.md]).

So the SDK-native `_ScriptedServer` is a transport: an `@asynccontextmanager`
yielding two anyio memory streams. The test writes JSON-RPC frames into
the server side; the `Client` under test reads them; the test asserts on
what the client sends and on the typed exceptions it raises when the script
misbehaves (out-of-order responses, dropped streams, malformed results).
This is where 03-09's failure-injection lives: the scripted transport is
how you make the *wire* lie without touching the server.

Two limits to respect, both from the docs: the client "validates what it
receives... against the negotiated protocol version, so a not-quite-valid
server... now raises `pydantic.ValidationError`" ([docs/whats-new.md]) —
your script must emit *valid* frames or the test fails for the wrong
reason; and a scripted transport has no era negotiation unless your script
answers the probe — pin `mode=` on the `Client` to skip negotiation
entirely (03-08's four modes).

### 4.5 stdio debugging discipline

The 01-01 rule — stdout is the protocol, stderr is for logs — is now
enforced by the stack you use:

- **Python stdio servers**: the SDK's stdio transport owns stdout; your
  logs go to Python's `logging` module, which you point at stderr. Protocol
  logging (`ctx.info()` and friends) is deprecated (SEP-2577): "A server
  logs with Python's `logging` module, like any other Python program"
  ([docs/handlers/context.md]).
- **Python stdio clients**: "The child's stderr goes to yours. To send it
  somewhere else, build the transport yourself with `stdio_client` (from
  `mcp`) and pass that instead: `Client(stdio_client(server,
  errlog=log_file))`" ([docs/client/transports.md]) — the transcript-capture
  hook for subprocess servers.
- **TypeScript stdio servers**: "stdout is the protocol channel. Log with
  `console.error` — one `console.log` corrupts the JSON-RPC stream"
  ([ts docs/get-started/first-server.md]). The same rule, stated as a
  warning because Node makes it easy to break.
- **Deprecation noise is a signal**: `MCPDeprecationWarning` "subclasses
  `UserWarning`, **not** `DeprecationWarning**... This one shows up
  everywhere, with no `-W` flag" ([docs/deprecated.md]). And it is a free
  regression gate: "Add `"error::mcp.MCPDeprecationWarning"` to the
  `filterwarnings` setting in your pytest configuration and the deprecated
  call **raises** instead of warning... One line of pytest configuration,
  and a deprecated call can never sneak back into your codebase without
  failing a test."

### 4.6 Observability: OpenTelemetry, on by default

"Your server is already traced. You don't have to add anything. Every
server you create emits an OpenTelemetry span for every message it
handles" ([docs/run/opentelemetry.md]). The shape: "Every inbound message
becomes a `SERVER` span named after the method and its target" — a
`tools/call` for `search_books` is the span `tools/call search_books`.
Attributes: `mcp.method.name` and `mcp.protocol.version` on every span;
`jsonrpc.request.id` on requests; "A handler that raises sets the span
status to error. So does a tool result with `is_error=True`." Tool calls
also carry the GenAI semantic conventions (`gen_ai.operation.name` =
`"execute_tool"`, `gen_ai.tool.name`), so tracing UIs group MCP tool calls
like any other agent's.

The cost model is why this is a debugging tool, not just production
telemetry: "The SDK depends only on `opentelemetry-api`, the lightweight
half... With no SDK and no exporter installed, creating a span is a no-op...
The day you want to *see* them, you install the other half and point it
somewhere" — `uv add opentelemetry-sdk opentelemetry-exporter-otlp` — "and
every span the SDK has been quietly creating lights up. Your server code
does not change. Not one line." For tests, an in-memory exporter turns
spans into assertions (§9.3). And traces cross the wire when both ends run
the SDK: "The client injects the W3C trace context into the request, and
the server reads it back out... you get that without asking" (SEP-414).

### 4.7 Transcript capture and transport debugging

Three capture points, one per layer:

- **Protocol layer (Python client)**: `message_handler` is "the catch-all:
  every server notification the session surfaces reaches it (as well as its
  specific callback), and on a stream-backed transport so does every
  transport-level `Exception`... Annotate the parameter with
  `IncomingMessage` (`ServerNotification | Exception`, exported from
  `mcp.client`). The one pattern worth knowing is `if isinstance(message,
  Exception): raise message`, so a broken connection fails loudly instead of
  vanishing" ([docs/client/callbacks.md]). A recording variant of that
  handler is your transcript.
- **HTTP layer (TS client)**: `withLogging()` "ships in
  `@modelcontextprotocol/client`; called with no options it logs every
  request the wrapped `fetch` makes" — including the SDK's own requests
  (`initialize`, the notification POST). "Pass `statusLevel: 400` to log
  only failures" ([ts docs/clients/middleware.md]). Its warning is the
  stdio rule again: "The default logger writes to `console.log`... In a
  process whose stdout carries an MCP stdio transport, pass your own
  `logger` so these lines stay off that stream."
- **Interactive layer**: the Inspector's traffic view shows every frame
  both ways — the fastest way to answer "did the server send
  `resultType: 'input_required'` or did my client mis-handle it?"

### 4.8 Conformance thinking: who validates what

Conformance is layered, and knowing the layer tells you where a bug is:

1. **The protocol** (Season 02): framing, header/body agreement, era
   rules, error codes. The Inspector exercises this by construction — it
   is a real client.
2. **The SDK server validates outbound results**: "Results are validated
   before they leave. A hand-built `Tool` whose `input_schema` is `{}` now
   fails `tools/list` (the spec requires `"type": "object"`)"
   ([docs/whats-new.md]). Your server cannot ship a malformed schema
   silently.
3. **The SDK client validates inbound traffic**: "`list_tools()` and
   `call_tool()` check the server's answer against the negotiated protocol
   version, so a not-quite-valid server that v1's lenient parse tolerated
   now raises `pydantic.ValidationError`. If you connect to servers you do
   not control, expect to be the one who finds them."
4. **The client checks structured output**: "`call_tool` checks
   `structured_content` against the `output_schema` and raises a
   `RuntimeError` if it doesn't match" — a lying server is a test failure,
   not a silent wrong answer.
5. **Your tests validate semantics**: the model-visible error shapes
   (03-09), the state contracts (03-10), the conversation ledger (§4.3).
   No SDK checks that your tool *means* what it says.

The conformance checklist for a Season 03 server, runnable without a
browser: `mcp dev` for interactive checks; `npx
@modelcontextprotocol/inspector --cli <cmd> --method tools/list` in CI; the
in-process suite for semantics; a one-shot stdio smoke test that spawns the
server as a child and drives a real handshake (the Raw MCP suite's pattern,
kept).

### 4.9 The common failure modes, by message

From the troubleshooting surfaces of the docs, the messages you will
actually meet:

| Message | Meaning | Fix |
|---|---|---|
| `421 Misdirected Request` / `Invalid Host header` | DNS-rebinding protection: the Host is not in the allowlist; "a freshly deployed server that refuses every connection is a Host allowlist until proven otherwise" | `transport_security=TransportSecuritySettings(allowed_hosts=[...])` |
| `Redirect to … not followed` | Cross-origin redirect (or an `http://` downgrade behind a TLS-terminating proxy) | Configure the final URL; server-side, `--proxy-headers --forwarded-allow-ips` |
| `RuntimeError: Task group is not initialized. Make sure to use run()` | The mounted app's lifespan never ran | The host app's lifespan must enter `mcp.session_manager.run()` |
| `MCPError: Elicitation not supported` | The client never declared the capability (no callback) | Register the callback — registering *is* declaring |
| `RuntimeError: Client must be used within an async context manager` | Construction ≠ connection | Enter the `async with` block |
| `pydantic.ValidationError` from `list_tools`/`call_tool` | The server's answer is not valid for the negotiated version | Fix the server; you found a non-conformant peer |
| `RuntimeError: Invalid structured content returned by tool …` | `structured_content` violates the declared `output_schema` | Fix the tool or the schema |
| `MCPDeprecationWarning: …` | A deprecated capability (roots/sampling/logging) or SDK helper | Migrate; or gate with pytest `filterwarnings` as an error |

## 5. Fundamental Concepts

- **In-process `Client(mcp)`** — the TestClient idea: real protocol layer,
  no wire; the foundation of SDK-native tests and the SDK's own doc suite.
- **`raise_exceptions=True`** — surfaces outside-tool failures' real
  messages in tests; does not change tool failures; drop it on
  `mode="legacy"` connections.
- **The fake model, not the fake server** — what you script is the model's
  tool calls; everything below is real.
- **Transport-as-script** — any `async with ... as (read, write)` is a
  transport; a scripted one is the SDK-native misbehaving peer.
- **stdout is protocol, stderr is logs** — the 01-01 rule, enforced by SDK
  transports; `errlog=` captures a child's stderr; `logging` to stderr for
  servers (protocol logging is deprecated).
- **Spans for free** — one `SERVER` span per inbound message, GenAI
  attributes on tool calls, W3C context propagation when both ends run the
  SDK; no cost until an exporter is installed.
- **Layered validation** — protocol → SDK outbound → SDK inbound →
  structured-output check → your semantic tests; each layer catches a
  different class of bug.
- **The Inspector** — `mcp dev` (pinned env) for Python servers; `npx`
  for any server (stdio command or URL); `--cli --method` for scripted
  smoke tests.

## 6. Technical Architecture

The testing stack, layered by what each layer proves:

```
┌────────────────────────────────────────────────────────────────────┐
│ CI pipeline                                                        │
│  1. unit tests (no MCP): pure handler logic                        │
│  2. in-process suite: Client(mcp) ── real protocol layer ── server │
│  3. scripted-transport suite: Client(transport) vs a lying peer    │
│  4. stdio smoke test: spawn the real binary, real handshake        │
│  5. Inspector --cli --method tools/list (conformance smoke)       │
└────────────────────────────────────────────────────────────────────┘
         │                      │                       │
         ▼                      ▼                       ▼
   proves semantics        proves failure            proves the wire:
   (schemas, errors,        handling (timeouts,       framing, negotiation,
   state, conversation)    drops, lies)              transport-level conformance
```

Where the fakes live, before and after:

```
 Season 01                     Season 02                    Season 03 (this chapter)
 ─────────                     ─────────                    ───────────────────────
 FakeOllamaClient              _ScriptedServer              FakeModel (scripted tool calls)
   (scripted model)             (scripted wire peer)          + real Client + real server
 real agent loop               real RawMCPClient             scripted Transport (read, write)
 real local registry           in-memory transport pair       for client failure tests
 no protocol                   hand-built protocol           SDK protocol layer (real)
```

## 7. Internal Execution Details

- **The in-process connection is not a shortcut.** "The call still goes
  through the real protocol layer: listed, validated and invoked exactly as
  it would be over HTTP" — schema derivation, argument validation, result
  wrapping, era selection all run. What does *not* run: framing, headers,
  redirects, SSE parsing — which is why layer 4 (the stdio smoke test)
  stays in the pipeline.
- **`mcp dev`'s environment pinning is per-invocation.** The spawned
  environment resolves `mcp` to *your installed version*, not the newest
  release — your Inspector session tests your pin.
- **The dispatcher cancels handlers in-process.** The v2 engine is "what
  makes... a timed-out client request now actually cancels the server-side
  handler" — so 03-09's cancellation tests work in-process without a wire.
- **Progress callbacks are inline only in-process.** "Only the in-process
  test connection runs the callback inline and guarantees every report
  lands first" — wire-path progress tests must tolerate overlap.
- **Notifications are not delivered on the modern in-process path.**
  From the caching docs: "the modern in-process path (`Client(server)` with
  the default `mode="auto"`) does not deliver standalone notifications
  today" — test notification-driven behavior (cache eviction, watchers)
  over a real transport or with `mode="legacy"`.
- **Crash tracebacks live in the server log**, sanitized on the wire;
  `caplog` is the assertion point. `raise_exceptions=True` changes only
  the outside-tool path, and on legacy connections it moves the raise
  into the server task.
- **Spans are middleware #1.** "Tracing is a middleware, the first one on
  your server's list" — removing it (rarely needed; the no-exporter default
  is free) must happen "once, right after you create the server," or you
  silently remove the next middleware instead.
- **The client's inbound validation is strict in v2.** Non-conformant
  servers surface as `pydantic.ValidationError` in *your* client tests —
  "expect to be the one who finds them."

## 8. Diagrams

**The in-process test connection:**

```
 test process (pytest)
 ┌───────────────────────────────────────────────────────────────┐
 │  FakeModel(script=[tool_call("search", {...}), text("done")])  │
 │        │ scripted next-response                               │
 │        ▼                                                      │
 │  agent loop (yours)                                           │
 │        │ list_tools / call_tool                               │
 │        ▼                                                      │
 │  mcp.Client ── dispatcher engine ── era probe ── validation   │
 │        │            (the real protocol layer; no wire)       │
 │        ▼                                                      │
 │  MCPServer("...") ── @mcp.tool() handlers ── lifespan pool     │
 │        │                                                      │
 │        ▼                                                      │
 │  conversation ledger (assertions: calls, args, results,        │
 │                      is_error shapes, spans)                  │
 └───────────────────────────────────────────────────────────────┘
```

**The scripted transport (client failure tests):**

```
        test                            Client under test
 ─────────────                          ──────────────────
 script = [frame1, frame2, ...]
    │ write frames ─────────────▶ read stream ──▶ dispatcher
    │                                                  │ requests
    │ ◀── read stream ◀────────── typed calls (call_tool)
    │
 assertions: sent frames (ids, _meta),
             raised exceptions (RequestTimeoutError,
                               ConnectionClosedError, ValidationError)
```

**The conformance checklist as a pipeline:**

```
 make test      →  pytest: in-process suite + scripted-transport suite
 make smoke     →  spawn server as stdio child; real handshake; tools/list
 make inspect   →  npx @modelcontextprotocol/inspector --cli \
                       <server command> --method tools/list
 make dev       →  uv run mcp dev server.py   (interactive, pinned env)
```

## 9. Code Examples

### 9.1 The SDK-native suite: fixtures, shapes, caplog, era pinning

A complete test module for a small ops server, covering the documented
patterns: the `anyio_backend` + yielding `client` fixtures, full-result
assertions, the crash-vs-tool-error split, `caplog` for tracebacks, and a
legacy-pinned test.

```python
"""test_ops_server.py — the SDK-native suite (mcp 2.4.0)."""
from __future__ import annotations

import logging

import pytest
from mcp import Client
from mcp.types import CallToolResult, TextContent

from ops_server import mcp  # your MCPServer


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    # raise_exceptions=True: outside-tool failures surface their real
    # message instead of the sanitized "Internal server error".
    async with Client(mcp, raise_exceptions=True) as c:
        yield c


async def test_tool_result_shape(client):
    result = await client.call_tool("get_service_status", {"service": "api"})
    # Drop the server identity stamp in `_meta`; it is not what this test
    # is about (the SDK's own doc test does exactly this).
    result.meta = None
    assert result == CallToolResult(
        content=[TextContent(type="text", text="api: live")],
        structured_content={"service": "api", "status": "live"},
    )


async def test_tool_error_is_a_result(client):
    result = await client.call_tool("get_service_status", {"service": "nope"})
    assert result.is_error is True
    assert "unknown service" in result.content[0].text


async def test_crash_is_sanitized_and_logged(client, caplog):
    with caplog.at_level(logging.ERROR):
        result = await client.call_tool("fragile", {})
    # Client sees only the sanitized form (03-09):
    assert result.content[0].text == "Error executing tool fragile"
    # The traceback is in the server log, which caplog captures:
    assert any("unexpected exception" in r.message.lower()
               for r in caplog.records)


async def test_schema_rejection_names_the_argument(client):
    result = await client.call_tool("get_service_status", {"service": 123})
    assert result.is_error is True
    # The SDK rejected it before the handler ran (03-09): the message
    # names the argument and the rule, and the body never executed.
    assert "service" in result.content[0].text


async def test_legacy_push_elicitation():
    # Era-pinned: push-style elicitation only exists on a handshake-era
    # session. Drop raise_exceptions=True here (it re-raises inside the
    # server task on legacy connections).
    async def elicit(context, params):
        from mcp.types import ElicitResult
        return ElicitResult(action="accept", content={"name": "Ada"})

    async with Client(mcp, mode="legacy", elicitation_callback=elicit) as c:
        result = await c.call_tool("issue_card", {"tier": "gold"})
        assert "Ada" in result.content[0].text
```

### 9.2 The scripted conversation: fake model + real client

Season 01's `FakeOllamaClient` evolved: the model is scripted; the client,
protocol layer, and server are real; the ledger records everything.

```python
"""test_conversation.py — scripted model, real stack."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from mcp import Client

from ops_server import mcp


@dataclass
class FakeModel:
    """The Season 01 fake-model pattern, unchanged in spirit: the test
    scripts what the model would do; everything below is real."""
    script: list[dict[str, Any]]          # [{"tool": ..., "args": ...}, ...]
    ledger: list[dict[str, Any]] = field(default_factory=list)
    _i: int = 0

    async def next_action(self, tools, last_result):
        if self._i >= len(self.script):
            return None                     # model is done: final answer
        step = self.script[self._i]
        self._i += 1
        return step["tool"], step["args"]


async def run_conversation(model: FakeModel, client: Client) -> FakeModel:
    tools = {t.name: t for t in (await client.list_tools()).tools}
    last: Any = None
    while True:
        action = await model.next_action(tools, last)
        if action is None:
            return model
        name, args = action
        result = await client.call_tool(name, args)
        model.ledger.append({
            "tool": name,
            "args": args,
            "is_error": result.is_error,
            "text": result.content[0].text if result.content else None,
        })
        last = result


async def test_model_recovers_from_tool_error():
    """The conversation that proves 03-09's design: a miss, then a retry."""
    fake = FakeModel(script=[
        {"tool": "get_service_status", "args": {"service": "nope"}},
        {"tool": "get_service_status", "args": {"service": "api"}},
    ])
    async with Client(mcp, raise_exceptions=True) as client:
        await run_conversation(fake, client)

    assert fake.ledger[0]["is_error"] is True      # the miss the model reads
    assert "unknown service" in fake.ledger[0]["text"]
    assert fake.ledger[1]["is_error"] is False    # the corrected retry
    assert fake.ledger[1]["text"] == "api: live"
```

The assertion set *is* the spec of your server's model-facing behavior: the
first call fails as a readable tool error, and the scripted model — like a
real one — recovers on the second. This is the test that would have caught
the classic bug of returning error text with `is_error=False` (03-09).

### 9.3 The scripted transport + the span-recording harness

The SDK-native `_ScriptedServer`: a transport (any `async with ... as
(read, write)`) that scripts the wire — plus an in-memory OTel exporter
turning the SDK's default spans into assertions.

```python
"""test_scripted_transport.py — a lying peer, SDK-style."""
from __future__ import annotations

import json
from contextlib import asynccontextmanager

import anyio
import pytest
from mcp import Client
from mcp.client import Transport  # "the Transport protocol in mcp.client"


class ScriptedServerTransport:
    """Yields (read, write) memory streams; the test scripts the wire.
    The Season 02 _ScriptedServer, now an SDK Transport."""

    def __init__(self, script: list[dict]) -> None:
        self.script = script
        self.sent: list[dict] = []
        self._req_writes, self._req_reads = None, None

    @asynccontextmanager
    async def connect(self):
        client_to_server_w, client_to_server_r = anyio.create_memory_object_stream(16)
        server_to_client_w, server_to_client_r = anyio.create_memory_object_stream(16)
        self._req_writes = server_to_client_w   # test writes server frames here

        async def serve():
            async for frame in client_to_server_r:
                self.sent.append(frame)          # record what the client sends
                # ...dispatch on script: reply, delay, or drop the stream

        async with anyio.create_task_group() as tg:
            tg.start_soon(serve)
            yield client_to_server_r, server_to_client_w  # the (read, write) pair


async def test_client_survives_out_of_order_responses():
    """Two requests in flight; the scripted server answers the second
    first — the Raw MCP suite's classic case, SDK edition."""
    transport = ScriptedServerTransport(script=[...])
    async with Client(transport, mode="2026-07-28") as client:  # pin: no probe
        ...
    # Assert on transport.sent (ids, _meta envelope) and on the typed
    # results/exceptions the client produced.


# --- span assertions: the free observability, harvested ---
def test_tool_call_emits_genai_span(exporter):     # fixture: in-memory OTel
    """Every inbound message is one SERVER span; tool calls carry the
    GenAI attributes (docs/run/opentelemetry.md)."""
    async with Client(mcp) as client:
        await client.call_tool("get_service_status", {"service": "api"})

    spans = exporter.finished_spans()
    tool_spans = [s for s in spans if s.name == "tools/call get_service_status"]
    assert tool_spans, "expected a 'tools/call <tool>' span"
    attrs = tool_spans[0].attributes
    assert attrs["gen_ai.operation.name"] == "execute_tool"
    assert attrs["gen_ai.tool.name"] == "get_service_status"
    assert attrs["mcp.protocol.version"] == "2026-07-28"
```

The span test needs only `uv add --dev opentelemetry-sdk` and an in-memory
exporter fixture — the server code changes not one line, exactly as the
docs promise. The scripted transport needs the most care of anything here:
frames must be valid for the negotiated version or the client's inbound
validation fails the test for the wrong reason (§4.4).

## 10. Practical Engineering Scenarios

1. **The CI gate for a Season 03 server.** The §8 pipeline as a Makefile:
   `make test` (in-process + scripted suites), `make smoke` (spawn the real
   stdio binary, real handshake), `make inspect` (Inspector `--cli
   --method tools/list`). Fast on a laptop, no network, no paid services.
2. **"It works in tests, breaks in Claude."** The in-process suite can't
   see framing, headers, or redirects — run the stdio smoke test and the
   Inspector against the *packaged* command (the exact command the host
   config runs), not `python server.py`.
3. **The 421 wall.** A freshly deployed Streamable HTTP server refuses
   every request with `421 Misdirected Request` and the client sees only a
   generic transport error — "the hostname it didn't like appears only in
   the **server's** log". Diagnosis order: server log → Host allowlist.
4. **The silent vanishing connection.** A watcher stops updating: no
   error, no events. The `message_handler` pattern (`raise message`) turns
   the swallowed transport exception into a loud failure — and the
   transcript shows the last frame before the drop.
5. **Finding a non-conformant third-party server.** Your client tests
   raise `pydantic.ValidationError` on `list_tools` — "expect to be the one
   who finds them." File the issue with the transcript; your client is the
   conformance harness the ecosystem actually has.

## 11. Common Mistakes

- **Asserting on a crash's client-visible text for the cause.** The wire
  text is sanitized by design; the traceback is in `caplog`.
- **Expecting `raise_exceptions=True` to surface tool failures.** "By the
  time that flag could act, your exception is already the `is_error=True`
  result. Assert on the result."
- **Leaving `raise_exceptions=True` on a `mode="legacy"` test.** It
  re-raises inside the server task; the real exception ends up in the
  server log.
- **Writing wire-path progress tests that assume ordering.** Only the
  in-process connection runs callbacks inline; over a wire they overlap.
- **Scripting invalid frames.** The v2 client validates inbound traffic;
  a malformed script fails with `pydantic.ValidationError`, not the
  behavior under test.
- **Forgetting `mode=` on a scripted transport.** The script must answer
  the era probe — or pin the client and skip negotiation.
- **Testing notification-driven behavior in-process on the modern path.**
  The default in-process path "does not deliver standalone notifications
  today"; use a real transport or `mode="legacy"`.
- **One `print()` in a stdio server.** The 01-01 rule; the TS docs state
  the consequence bluntly: "one `console.log` corrupts the JSON-RPC
  stream."
- **Removing the tracing middleware twice.** "That line removes whichever
  middleware is first" — run it once, right after construction, or you
  remove the `requestState` protection instead.
- **Testing the dev command instead of the packaged command.** Hosts run
  the config's command; the smoke test must spawn exactly that.

## 12. Security Implications

- **Sanitization is a security feature; tests must not weaken it.**
  `raise_exceptions=True` exists *only* in tests ("It has no meaning in
  production code"); a production server that leaks traceback text to
  callers defeats the crash-sanitization control (03-09).
- **Transcripts carry secrets.** A recorded `message_handler` transcript
  includes headers-adjacent metadata and result bodies; scrub before
  attaching to bug reports — the same discipline as the caching docs'
  "Don't log the pre-hash form yourself."
- **The Inspector is an unauthenticated local client.** It connects to
  whatever you point it at and calls tools; do not point it at production
  servers with real credentials, and do not leave `mcp dev` servers bound
  beyond localhost.
- **`errlog=` redirection is also containment.** A subprocess server's
  stderr may contain paths, SQL, and principal names; route it to a file
  with the same access discipline as any server log.
- **Deprecation warnings as a security gate.** Deprecated capabilities
  (roots, sampling, protocol logging) are deprecated partly because they
  widen the attack surface (server-initiated requests, log channels);
  `filterwarnings = error` keeps them out of new code.
- **Span attributes are metadata, not secrets** — `mcp.method.name`,
  `jsonrpc.request.id`, tool names. Keep it that way: never add arguments
  or results to spans.

## 13. Performance Considerations

- **In-process tests are the fast lane.** No subprocess, no port, no
  sockets: a full suite runs in seconds; keep it that way by reserving
  the stdio smoke test for one or two cases.
- **Spans are free until an exporter exists.** "With no SDK and no
  exporter installed, creating a span is a no-op" — do not disable tracing
  for performance; install nothing and it costs almost nothing.
- **The Inspector is not a load tool.** It validates and exercises; it
  does not benchmark. Performance testing is 03-09's failure-injection
  plus your own harness.
- **`--cli --method` mode is CI-cheap**: one process spawn, one
  negotiation, one `tools/list` — seconds, not minutes.
- **Snapshot the whole result, not fields.** Full-result assertions (the
  SDK's own doc tests do this) catch *added* fields too — a cheap
  conformance tripwire when the SDK upgrades.

## 14. Engineering Trade-offs

- **In-process vs wire tests.** In-process: fast, real protocol semantics,
  no transport coverage. Wire (stdio smoke, Inspector): slow, real framing
  and negotiation. The split is not either/or — it is layers 2 and 4 of
  the pipeline, each doing what the other cannot.
- **`raise_exceptions=True` vs asserting sanitized shapes.** The flag
  finds outside-tool bugs fast; the sanitized text is what production
  callers see. Assert both: the flag for the cause, the plain result for
  the contract.
- **Scripted transport vs real misbehaving server.** A scripted transport
  gives deterministic wire-level failure at the cost of hand-writing
  valid frames; a real server with injected failures (03-09's harness)
  gives realism at the cost of timing. Use the script for protocol-shape
  bugs, the harness for timing bugs.
- **Snapshot tests vs field assertions.** Snapshots (`inline-snapshot`)
  pin whole results — brittle across SDK upgrades, excellent for
  conformance tripwires; field assertions survive upgrades but miss
  additions. The SDK's own tests use snapshots; your semantic tests
  usually shouldn't.
- **OTel in tests vs a logging convention.** Spans are structured,
  queryable, and free; logs are universal and greppable. The docs'
  position is clear — protocol logging is deprecated, `logging` for
  humans, spans for machines.

## 15. Official References

All URLs accessed 2026-12-21. Local copies verified against the SDK doc
corpus downloaded the same day.

- Testing (in-process `Client`, `raise_exceptions=True`, era pinning):
  local `.../mcp-sdks/py/docs_get-started_testing.md`.
- Client transports (the `Transport` protocol, `errlog=`, in-memory
  connections): local `.../mcp-sdks/py/docs_client_transports.md`.
- Client callbacks (`message_handler`, the `raise message` pattern):
  local `.../mcp-sdks/py/docs_client_callbacks.md`.
- OpenTelemetry (default spans, GenAI attributes, exporters):
  local `.../mcp-sdks/py/docs_run_opentelemetry.md`.
- Deploy & scale (the `421` Host-allowlist failure mode, redirects):
  local `.../mcp-sdks/py/docs_run_deploy.md`.
- Add to an existing app (`Task group is not initialized`):
  local `.../mcp-sdks/py/docs_run_asgi.md`.
- What's new in v2 (outbound/inbound validation, `mcp dev` pinning,
  dispatcher cancellation): local `.../mcp-sdks/py/docs_whats-new.md`.
- Deprecated features (`MCPDeprecationWarning`, the pytest gate):
  local `.../mcp-sdks/py/docs_deprecated.md`.
- MCP Inspector: https://github.com/modelcontextprotocol/inspector — CLI
  mode documented in the rmcp README (local
  `.../mcp-sdks/rust/README.md`) and browser mode in the TS first-server
  guide (local `.../mcp-sdks/ts/docs_get-started_first-server.md`).
- TS client middleware (`withLogging`): local
  `.../mcp-sdks/ts/docs_clients_middleware.md`.
- OpenTelemetry GenAI semantic conventions:
  https://opentelemetry.io/docs/specs/semconv/gen-ai/
- pytest (`filterwarnings`, fixtures): https://docs.pytest.org/

## 16. Practical Exercises

Work the exercises in `seasons/season-03/exercises/exercise-03-11.md`:

1. Build the SDK-native suite (fixtures, shapes, caplog, era pinning) for
   your Season 03 server.
2. Port Season 01's fake-model conversation test onto a real `Client`.
3. Build the scripted transport and reproduce two client-side wire
   failures deterministically.
4. Wire the CI pipeline: in-process suite, stdio smoke test, Inspector
   `--cli` conformance step, span assertions.
5. **Debug**: diagnose four broken deployments from their exact error
   messages alone.
6. **Design**: the test strategy for a server you must ship to three
   different hosts (Claude Desktop, an IDE, a gateway).

## 17. Knowledge Review

**Q1. What are the two Inspector entry points, and what does `mcp dev`
pin?**
A1. For a Python `MCPServer`: `uv run mcp dev server.py` — the SDK's CLI
launches the server and opens the Inspector against it. For any server
(any language, stdio command or HTTP URL): `npx
@modelcontextprotocol/inspector <command>` (browser mode), plus a scripted
CI mode: `npx @modelcontextprotocol/inspector --cli <command> --method
tools/list`. `mcp dev` (and `mcp install`) pin the spawned environment to
your installed SDK version — they run your server in a fresh `uv run
--with` environment resolving `mcp` to your version, not the newest
release.

**Q2. What exactly does `raise_exceptions=True` change, and where must it
be dropped?**
A2. Only outside-tool failures: on the in-process connection a failure
outside a tool body is sanitized to "Internal server error" before the
client sees it; the flag makes your test see the real message instead. It
does not change tool failures — by the time the flag could act, the
exception is already the `is_error=True` result, so you assert on the
result. On a `mode="legacy"` connection, drop it: there the flag re-raises
the failure inside the server task instead of in your test, and the real
exception is in the server's log (which pytest prints when the test
fails).

**Q3. How does the SDK formalize Season 02's scripted-peer pattern?**
A3. As a custom transport: "a transport is any async context manager that
yields a `(read, write)` pair of message streams — formally, the
`Transport` protocol in `mcp.client`." Anything that is not a URL,
`StdioServerParameters`, or a server object is entered as a transport
directly, which is why `stdio_client(...)`, `streamable_http_client(...)`
and your own scripted transport all drop into the same slot. The test
writes server frames into one stream and records what the client sends on
the other — with two limits: frames must be valid for the negotiated
version (the v2 client validates inbound traffic and raises
`pydantic.ValidationError` otherwise), and the script must answer the era
probe or the client must pin `mode=`.

**Q4. What does the SDK's default OpenTelemetry emit, and what does it
cost?**
A4. Every inbound message becomes one `SERVER` span named after the method
and its target (`tools/call search_books`), carrying `mcp.method.name` and
`mcp.protocol.version` (and `jsonrpc.request.id` on requests); a handler
that raises or a result with `is_error=True` sets the span status to
error; `tools/call` and `prompts/get` spans also carry the GenAI
attributes (`gen_ai.operation.name`, `gen_ai.tool.name`). It costs almost
nothing: the SDK depends only on `opentelemetry-api`, and with no
exporter installed span creation is a no-op — install
`opentelemetry-sdk` plus an exporter and the spans light up with no server
code changes. When both ends run the SDK, the client also propagates W3C
trace context so the traces join.

**Q5. Name the four validation layers a Season 03 server sits under, and
what each catches.**
A5. (1) The protocol itself — framing, header/body agreement, era rules;
exercised by any real client including the Inspector. (2) The SDK server's
outbound validation — results are validated before they leave (a `Tool`
whose `input_schema` is not an object fails `tools/list`). (3) The SDK
client's inbound validation — `list_tools()`/`call_tool()` check answers
against the negotiated protocol version and raise `pydantic.ValidationError`
on non-conformant servers. (4) The structured-output check — `call_tool`
validates `structured_content` against the declared `output_schema` and
raises `RuntimeError` on mismatch. Above all four sit your semantic tests:
error shapes, state contracts, conversation behavior — the things no
validator can know.

## 18. Chapter Examination

Take the chapter quiz: `assessments/season-03/quizzes/quiz-03-11.md` (10
questions: Inspector modes and pinning, in-process semantics,
`raise_exceptions=True` scope, the scripted transport, stdio logging
rules, span shape and cost, validation layers, the failure-mode table).
Then continue to chapter 03-12: the SDK comparison and multi-server
patterns — the season's synthesis.
