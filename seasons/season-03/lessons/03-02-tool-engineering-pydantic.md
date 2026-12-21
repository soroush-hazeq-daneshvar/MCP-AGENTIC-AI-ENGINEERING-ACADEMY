# Chapter 03-02 — Tool Engineering with Pydantic: Schemas, Errors, and the Context

```yaml
chapter_code: "03-02"
title: "Tool Engineering with Pydantic: Schemas, Errors, and the Context"
season: "Season 03 — Professional MCP Server Engineering"
estimated_time: "5–6 hours"
prerequisites:
  - "Chapter 03-01 (SDK architecture, mapping table)"
  - "Season 02: 02-05-tools.md (tool definitions, isError vs protocol errors, SEP-2106), 02-10-progress-cancellation-pagination-tasks.md"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; requires Python >= 3.11 — this season uses 3.12)"
  pydantic: "v2 (SDK dependency; schema generation and validation)"
spec_revision: "2026-07-28 served natively; dual-era per docs_run_legacy-clients.md"
exercise_file: "exercises/exercise-03-02.md"
quiz_file: "assessments/season-03/quizzes/quiz-03-02.md"
doc_verification_date: "2026-12-21 (official SDK doc trees, downloaded from modelcontextprotocol/python-sdk@main)"
```

## 1. Chapter Introduction

In Season 02 lesson 02-05 you authored `inputSchema` by hand — JSON objects written character by character, validated with the `jsonschema` library, every `required` list maintained by eye. That was the point: you were to know exactly what the model receives. The Python SDK keeps the wire contract identical and moves the authoring into the type system: "Type hints aren't documentation here. They are **the contract**. If a client sends `"limit": "ten"`, the SDK rejects it before your function ever runs" (`py/docs_servers_tools.md`).

This chapter is the deep dive on the first row of the mapping table from 03-01: `@mcp.tool()` → `tools/list` + `tools/call`. Three things happen inside that row, and each gets a full treatment here. **Schema generation**: name from the function, description from the docstring, `inputSchema` from the type hints, enriched by `Annotated[..., Field(...)]` and `Literal` — Pydantic v2 all the way down. **Error channels**: the SDK encodes the Season 02 isError-vs-protocol-error split as two exception types plus a crash path, and choosing between them is a design decision about *who can fix the failure*. **The `Context`**: a per-request object the SDK injects by annotation, invisible to the model, carrying the request id, progress reporting, cancellation awareness, and the session handle — the same `RequestContext` you threaded through your raw dispatcher, now a typed parameter.

One honest correction up front, because the wire says so: **per-request log level is a 2026-07-28 wire concept, but the Python SDK deliberately does not put protocol logging on the `Context`**. The spec revision deprecates the MCP-level logging capability (SEP-2577) and does not replace it; the SDK's position is "these docs don't teach it" (`py/docs_handlers_logging.md`). We cover what exists on the wire (§4.7) and what the SDK gives you instead (stdlib logging to stderr, `log_level=` on the constructor).

**Sources used in this chapter** (local corpus, verified 2026-12-21): `py/docs_servers_tools.md`, `py/docs_servers_handling-errors.md`, `py/docs_handlers_context.md`, `py/docs_handlers_progress.md`, `py/docs_handlers_cancellation.md`, `py/docs_handlers_logging.md`, `py/docs_get-started_testing.md`.

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **Generate `inputSchema` from type hints** and predict the exact JSON the model will see: required vs optional from defaults, `Field(description=, ge=, le=)` constraints, `Literal` enums, `alias`/`validation_alias` renames, nested Pydantic models as `$defs`.
2. **Explain the two error channels as SDK exceptions**: `ToolError` (model-readable, `is_error=True` result) vs `MCPError` (protocol error, JSON-RPC error, model sees nothing) vs any other exception (sanitized crash), with the deciding question: *could a smarter model have avoided this?*
3. **Use tool annotations** (`read_only_hint`, `open_world_hint`, `destructive_hint`, `idempotent_hint`) as client-facing hints — and refuse to treat them as security.
4. **Declare and use the `Context`**: injection by annotation, invisibility to the schema, `request_id`, `report_progress`, cancellation awareness (`finally` + `shield` in async handlers, `check_cancelled()` in sync ones), `read_resource`, and dynamic tool registration with list-changed notifications.
5. **Write server `instructions`** that coordinate multiple tools without repeating docstrings, and state their enforcement limits.
6. **Test error paths in-process** with `Client(mcp)` and assert on results, not exceptions.

## 3. Prerequisites

- **Chapter 03-01** — the mapping table, `MCPServer` construction, transports, in-process testing.
- **Season 02 lesson 02-05** — the raw wire contract this chapter compiles down to: `Tool`, `inputSchema`, `CallToolResult`, `isError`, SEP-2106. Lesson 02-10 for progress/cancellation wire shapes.
- **Software**: Python 3.12, `mcp` 2.4.0 (`uv add "mcp[cli]"`), `pytest`. Pydantic v2 arrives with the SDK.
- **Hardware**: 8–16 GB; all examples run in-process or on localhost. No paid APIs.

## 4. Theory: Detailed Explanation

### 4.1 The three things the SDK reads from a function

"You declare one by putting `@mcp.tool()` on a plain Python function. That's the whole API" (servers/tools). At decoration time the SDK reads:

- **Name** — the function's `__name__` (overridable with `name=`).
- **Description** — the docstring (overridable with `description=`). This is the text the model reads to decide *whether and how* to call the tool; it is prompt engineering with a wire address.
- **Arguments** — the type hints, compiled by Pydantic v2 into a JSON Schema 2020-12 document, sent to clients during `tools/list`.

For `def search_books(query: str, limit: int) -> str:` the schema is exactly:

```json
{
  "type": "object",
  "properties": {
    "query": {"type": "string"},
    "limit": {"type": "integer"}
  },
  "required": ["query", "limit"]
}
```

Two details you would have written by hand in Season 02 and now get for free: "There are no `title` keys: the SDK removes the titles Pydantic generates, because they only repeat the class and field names. A title you set yourself with `Field(title=...)` is kept" and "There is no `$schema` key either: MCP treats a schema without one as **JSON Schema 2020-12**, which is what Pydantic generates" (servers/tools). This is the same dialect decision you implemented in lesson 02-05's validation layer.

### 4.2 Defaults make arguments optional

"Give a parameter a default value and it stops being required. That's it. It's just Python" (servers/tools). `limit: int = 10` leaves `required` and gains `"default": 10` in the schema; a client that omits it gets `10`. The `required` list is generated mechanically from the signature — the same list you maintained by eye in Season 02.

### 4.3 Constraints and descriptions with `Field`

Wrap a type in `Annotated` and add a Pydantic `Field`:

- `Field(description=...)` — a per-argument description the model reads alongside the docstring.
- `Field(ge=1, le=50)` — numeric bounds landing in the schema as `"minimum": 1, "maximum": 50`.
- `Literal["fiction", "non-fiction", "poetry"]` — an enum; "The model can only pick one of those" (servers/tools).

Constraints are enforced, not decorative: "Call the tool with `limit=999` and the SDK answers with a tool error **before your function runs** … That error goes back to the model as the tool result, and the model reads it and retries with a valid value. You wrote `le=50` once and got self-correcting agents for free" (servers/tools). The docs add the FastAPI equivalence explicitly: "the same `Field`, the same `Annotated`, the same validation. There is nothing MCP-specific to learn here."

**Renaming an argument.** For a name Python reserves (`from`), give the parameter an `alias`: "The schema says `from`, the model sends `from`, and your function receives it as `from_`" — and if a decorator in the middle forwards `**kwargs`, use `Field(validation_alias="from")` instead (servers/tools).

### 4.4 A model as a parameter

"When a tool takes more than a couple of arguments, group them into a Pydantic model" (servers/tools). The model's schema is nested inside the tool's `inputSchema` as a `$defs` reference, and your function receives "a **real `Book` instance**, already validated, with `.title`, `.author` and `.year` attributes." Plain parameters, model parameters, nested models, and lists of models mix freely — "It's Pydantic all the way down."

### 4.5 `async def` and the sync thread

"If a tool does I/O … declare it `async def` and `await` inside it. The SDK awaits it. A plain `def` tool works too: the SDK runs it in a thread so it never blocks the server" (servers/tools). The v2 behavior change to internalize: sync handlers run on a **worker thread** (whats-new), which unblocks the event loop but means thread-affine code (some DB drivers, some GUI toolkits) must be handled deliberately. A long sync tool can check whether the client is still waiting — §4.7.

### 4.6 Tool errors vs protocol errors: the SDK's encoding

Season 02 lesson 02-05 established the spec's two error channels. The SDK maps them onto exceptions (`py/docs_servers_handling-errors.md`):

- **`ToolError`** (from `mcp.server.mcpserver.exceptions`) — "how a tool tells the model that something went wrong." The request **succeeds**; the result has `is_error=True`, your message (prefixed with the tool name) in `content`, and `structured_content` is `None`. "The model is the one calling your tool. It picked the arguments. So a tool error is a turn in the conversation." One `INFO` log line server-side, no traceback.
- **`MCPError`** (from `mcp import MCPError`) — the protocol error. "It is the one exception the tool wrapper does *not* catch: it propagates, and the whole `tools/call` request fails with a JSON-RPC error instead of a result." No result, no `content`, nothing for the model; the **host** gets the error. `code`, `message`, `data` arrive intact — `INVALID_PARAMS` is `-32602`, and `mcp.types` exports the JSON-RPC error codes as constants.
- **Any other exception** — a crash: `is_error=True` with only `Error executing tool <name>` for the model, because "a `KeyError` from your code, or a stack of SQL from a driver three libraries down, may describe your server's internals, so it never leaves the server." The traceback goes to your log at `ERROR` as `Tool 'get_author' raised an unexpected exception`.

The deciding question, verbatim from the docs: "**could a smarter model have avoided this?** Yes -> `ToolError`. No -> `MCPError`" (handling-errors). A misspelled title, an upstream timeout, a missing row: tool errors. A missing client capability, a server not ready to serve, a skipped required step: protocol errors.

And the failure mode the docs flag hardest: "Never `return` an error message from a tool. A returned string has `is_error=False`, so to the model (and to every client UI) it looks like the tool worked and that string was the answer. `raise`. The flag is the signal."

**Validation errors you never raise.** A bad argument is rejected against the input schema before your function runs, as the same kind of `is_error=True` result the model can read and correct: "It means a whole class of `raise` statements you don't write: don't re-validate your own type hints" (handling-errors). The validation error names the argument and the rule it broke, and leaves out the value sent — "This isn't full redaction: dictionary keys can still appear, and so can a value that a validator … quotes in its own message."

### 4.7 The `Context`: request identity, progress, cancellation

"Add a parameter annotated with `Context` to any tool … The SDK builds a fresh `Context` for every request and passes it in. The parameter **name doesn't matter** … the SDK finds it by its annotation" (`py/docs_handlers_context.md`). Resources and prompts can declare one too.

**Invisible to the model.** The `ctx` parameter never appears in the input schema: "it never appears in the schema, the model is never told about it, and no client can fill it in. It's a contract between you and the SDK, invisible on the wire" (context). This is your Season 02 `RequestContext` — the request id, the session handle — arriving as a typed parameter instead of a dispatcher argument.

What it carries (context, progress, cancellation docs):

- `ctx.request_id` — "the id of the request your function is serving right now" (the JSON-RPC id; it changes per call).
- `await ctx.report_progress(progress, total=None, message=None)` — streams `notifications/progress` to a caller who asked with `progress_callback=`. The spec requires `progress` to **increase** with every report. `total` only when you know it; "Don't invent a total to get a prettier bar." No callback on the call means `report_progress` is a no-op — "you report unconditionally and never have to wonder whether anyone is listening" (progress).
- `await ctx.read_resource(uri)` — read the server's own resources through the same registry that serves `resources/read`.
- `await ctx.elicit(message, schema)` and `await ctx.elicit_url(...)` — pause the tool and ask the user a question (legacy connections only; on 2026-07-28 there is no back-channel — the SDK's `Resolve` dependency mechanism is the era-portable form, per `py/docs_handlers_dependencies.md`).
- `ctx.session` — the channel back to the client: `send_tool_list_changed()` and siblings for legacy sessions; `ctx.notify_*` for `subscriptions/listen` streams (context).
- `ctx.headers` — "the request headers the transport carried, or `None` on stdio. Read a custom header with `(ctx.headers or {}).get("x-...")`. Headers are client-supplied input — fine for a locale or a feature flag, never an identity" (context).
- `ctx.request_context.lifespan_context` — what your startup yielded.

**Cancellation.** "When [the client gives up], the SDK **cancels your handler**. The `await` it is waiting on raises, the function unwinds, and nothing it returns is sent" (`py/docs_handlers_cancellation.md`). Two handler kinds need to act: `async def` tools put cleanup in a `finally`, with awaiting cleanup inside `anyio.move_on_after(seconds, shield=True)`; plain `def` tools call `anyio.from_thread.check_cancelled()` between units of work, because "nothing can interrupt a thread from outside. The tool has to ask." Two transport options switch the news off: `json_response=True` on modern connections and `stateless_http=True` on legacy ones; `json_cancel_on_disconnect=True` restores it for the JSON mode.

**Per-request log level — the honest state of things.** On the wire, 2026-07-28 replaces session-scoped `logging/setLevel` with a per-request `_meta` envelope key: `io.modelcontextprotocol/logLevel` — "When the key is **absent** the server emits no `notifications/message` for that request — absence is opt-out, not 'no filter'" (TS SDK, `ts/docs_migration_support-2026-07-28.md`, the same spec rule you met in Season 02 lesson 02-08). The **Python SDK v2 does not surface this on the `Context`**: "Logging is deliberately not on that list. A server logs with Python's `logging` module, like any other Python program" (context), because "The 2026-07-28 revision of the spec **deprecates that capability and does not replace it** — SEP-2577 — so these docs don't teach it" (logging). The supported pattern: `logger = logging.getLogger(__name__)` at module level, `logger.info(...)` in the tool. `MCPServer("Name", log_level="DEBUG")` is the **constructor** argument that configures it — the default is `"INFO"`, the default formatter truncates individual log messages at 4,096 characters, and `log_level=None` skips the SDK's logging setup entirely (over HTTP, `run()` then also skips uvicorn's). A `logging.basicConfig()` you ran before constructing the server wins and is left alone. "Log output never reaches the model. Only the value you `return` does." And the stdio discipline: "Don't `print()` in a stdio server" — stdout belongs to the protocol; the SDK diverts *flushed* stdout to stderr, "but a `print()` in a block-buffered process usually sits unflushed in `sys.stdout`'s buffer until the interpreter drains it at exit, straight onto the protocol stream" (logging).

### 4.8 Annotations and instructions

Decorator-level metadata (servers/tools):

- `title=` — a human-readable name for UIs ("Clients show *'Search the catalog'* instead of `search_books`").
- `annotations` — behavioural **hints**: `read_only_hint=True` (changes nothing), `open_world_hint=False` (closed set of things), and for write tools `destructive_hint` / `idempotent_hint` ("The spec defines both only for non-read-only tools"). "A well-behaved client uses them to decide things like *'do I need to ask the user before running this?'*. They are hints, not security. Never rely on a client honouring them." — the same caveat the spec itself makes (Season 02 lesson 02-05) and one this chapter repeats in §12.
- **Server `instructions`** — "To tell the model how your tools work **together**, give the server `instructions`" (servers/tools). The client receives the string at connect time (`client.instructions`); the host usually puts it in the system prompt. "Use `instructions` for guidance that involves several tools: which to call first, when to pick one over another, a limit they all share. Keep it short, and don't repeat your docstrings." And the enforcement caveat: "Instructions are advice. A host can leave them out, a model can ignore them … To enforce a rule, check it in the tool."

## 5. Fundamental Concepts

- **The signature is the schema.** Name, description, and `inputSchema` all derive from the function; overrides exist but are the exception ("Most of the time you do want to derive them," servers/tools).
- **Two audiences for every result.** `content` is for the model (text); `structured_content` is for the application. This chapter's tools return scalars/strings; lesson 03-05 owns the full structured-output surface.
- **Errors are routed by who can fix them.** Model-fixable → `ToolError` (a turn in the conversation). Not model-fixable → `MCPError` (the host's problem). Unknown → crash (sanitized to the model, traced for you).
- **`Context` is injected, never constructed** — and never visible to the model.
- **Progress is opt-in on the client, unconditional on the server.** Report always; the SDK no-ops when nobody listens.
- **Cancellation is cooperative.** The SDK cancels the task (async) or expects you to poll (sync); cleanup belongs in `finally`.

## 6. Technical Architecture

The tool pipeline, from signature to wire:

```text
   def search_books(query: str, limit: int = 10) -> str: "docstring"
        │ decoration time (mcp.tool())
        ▼
   pydantic v2 TypeAdapter ──► JSON Schema 2020-12
        (titles stripped; $defs for nested models; no $schema key)
        │                                   │
        ▼                                   ▼
   registry entry                     FuncMetadata (validators)
        │                                   │
        │ tools/list                        │ tools/call
        ▼                                   ▼
   Tool(name, description,      validate arguments ──fail──► is_error=True
        input_schema, ...)            │ pass
                                     ▼
                          invoke (await async def | thread for def)
                                     │
                          validate return vs return annotation
                                     │
                                     ▼
                CallToolResult(content=[...], structured_content={...})
                                     │ dispatcher
                                     ▼
                     wire: result + resultType (2026) / plain (legacy)
```

The error routing table the wrapper implements:

| Raised inside the tool | Client sees | Model sees | Server log |
|---|---|---|---|
| `ToolError("...")` | result, `is_error=True`, message in `content` | the message (can retry) | one `INFO` line |
| `MCPError(code, msg)` | JSON-RPC error `{code, message}` | nothing | — (propagates) |
| any other exception | result, `is_error=True`, `Error executing tool <name>` | only that sentence | `ERROR` + traceback |

## 7. Internal Execution Details

1. **Decoration time.** `@mcp.tool()` inspects the function with Pydantic: it builds the input model from the signature (defaults → optional, `Annotated` metadata → constraints/descriptions, `Literal` → enum, model params → `$defs`), strips generated titles, and stores the schema. Nothing is sent anywhere yet — `tools/list` materializes it per request.
2. **Call time, before your code.** The dispatcher matches `params.name` to the registry, validates `params.arguments` against the stored schema, and on failure builds the `is_error=True` result with Pydantic's message — your function is never entered. This is the SDK version of the pre-handler validation you wrote in Season 02's `_h_tools_call`.
3. **Call time, your code.** The SDK builds the per-request `Context` (request id, session, headers, lifespan context), injects it if the annotation is present, and invokes: `async def` awaited on the event loop; plain `def` dispatched to a worker thread (whats-new).
4. **Return path.** The return value is validated against the return annotation (lesson 03-05), serialized to both channels, and wrapped into a `CallToolResult`. On the wire, the modern era stamps `resultType`; the client consumes it before your application code sees the result.
5. **Exception path.** The wrapper catches `ToolError` (→ readable result) and lets `MCPError` propagate (→ protocol error); everything else is caught, logged at `ERROR` with traceback, and sanitized into `Error executing tool <name>`.
6. **Cancellation path.** A client giving up cancels the handler task; `await`s inside raise; a `finally` runs; a shielded block completes within its time limit. A sync tool's thread cannot be interrupted — `check_cancelled()` is the poll.

## 8. Diagrams

```text
tools/call lifecycle (SDK, both eras):

 client                    server
 ───────► tools/call ────► validate vs inputSchema
                             │
              ┌── invalid ───┤
              ▼              └── valid ──► build Context ──► invoke fn
   is_error=True result                        │
   (model retries)                ┌────────────┼────────────────┐
                                   ▼            ▼                ▼
                              ToolError      MCPError      other exception
                                   │            │                │
                                   ▼            ▼                ▼
                          result, is_error  JSON-RPC error   result, is_error
                          (message)        (no result)      ("Error executing
                                                             tool <name>")
                                   │                             │
                                   ▼                             ▼
                             model reads                       model sees
                             and retries                      failure only;
                                                              log gets trace

progress (opt-in per call):
 tool: await ctx.report_progress(1, 2, "step") ──► notifications/progress ──► client callback
 (no progress_callback on the call ⇒ no-op on the server)
```

## 9. Code Examples

### 9.1 An infra tool with the full schema surface

```python
# server.py — mcp 2.4.0, Python 3.12
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from mcp.server import MCPServer

mcp = MCPServer(
    "Fleet Ops",
    instructions=(
        "Call fleet_status before any restart. Restart one node at a time; "
        "wait for health before the next. All tools assume the staging project."
    ),
)


class NodeFilter(BaseModel):
    """Which nodes a query applies to."""
    region: str = Field(description="e.g. eu-west-1")
    role: Literal["api", "worker", "db"] = Field(description="Service role.")


@mcp.tool()
def restart_node(
    filter: NodeFilter,
    grace_seconds: Annotated[int, Field(ge=0, le=300, description="Drain time.")] = 30,
) -> str:
    """Restart matching nodes with a graceful drain period."""
    # Wire: tools/list carries inputSchema with $defs.NodeFilter,
    # grace_seconds optional (default 30, min 0, max 300).
    return f"Restarted {filter.role} nodes in {filter.region} ({grace_seconds}s grace)."


@mcp.tool()
def fleet_status(region: str | None = None) -> str:
    """Summarize fleet health, optionally scoped to one region."""
    scope = region or "all regions"
    return f"12/12 nodes healthy ({scope})."
```

The `filter` parameter arrives as a validated `NodeFilter` instance; the model fills it in as a JSON object. `fleet_status`'s `region` is optional — `None` default, absent from `required`.

### 9.2 The three failure modes, deliberately

```python
# errors_demo.py
from mcp import MCPError
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import INVALID_PARAMS

mcp = MCPServer("Errors")

CATALOG = {"dune": "Frank Herbert"}


@mcp.tool()
def get_author(title: str) -> str:
    """Look up a book's author. A miss is the model's fault: ToolError."""
    if title not in CATALOG:
        raise ToolError(f"No book titled {title!r} in the catalog.")
    return CATALOG[title]


@mcp.tool()
def get_author_protocol(title: str) -> str:
    """Same lookup, wrong channel: the model never sees the message."""
    if title not in CATALOG:
        raise MCPError(INVALID_PARAMS, f"No book titled {title!r} in the catalog.")
    return CATALOG[title]


@mcp.tool()
def get_author_crash(title: str) -> str:
    """No check at all: the KeyError is a crash, sanitized for the model."""
    return CATALOG[title]
```

Drive all three with the in-process client and assert on the results:

```python
# test_errors.py
import pytest
from mcp import Client, MCPError as ClientMCPError

from errors_demo import mcp


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_three_failure_modes() -> None:
    async with Client(mcp, raise_exceptions=True) as client:
        # ToolError: a result the model reads and can retry.
        r = await client.call_tool("get_author", {"title": "nothing"})
        assert r.is_error
        assert "No book titled 'nothing'" in r.content[0].text
        assert r.structured_content is None

        # MCPError: no result at all — the call raises on the client.
        with pytest.raises(ClientMCPError):
            await client.call_tool("get_author_protocol", {"title": "nothing"})

        # Crash: is_error=True, message sanitized to the tool name.
        r = await client.call_tool("get_author_crash", {"title": "nothing"})
        assert r.is_error
        assert r.content[0].text == "Error executing tool get_author_crash"
```

Note what `raise_exceptions=True` does **not** do: it does not hand a failing tool's exception back to the caller — "by the time that flag could act, your exception is already the `is_error=True` result. Assert on the result" (handling-errors).

### 9.3 `Context`: request id, progress, cancellation-aware cleanup

```python
# context_demo.py
import logging
from typing import Annotated

import anyio
from pydantic import Field

from mcp.server import MCPServer
from mcp.server.mcpserver import Context

logger = logging.getLogger(__name__)

mcp = MCPServer("Rolling Ops")


@mcp.tool()
async def drain_and_restart(
    node: Annotated[str, Field(description="Node id, e.g. i-0abc.")],
    ctx: Context,
) -> str:
    """Drain a node's connections, then restart it. Reports progress."""
    logger.info("serving request %s", ctx.request_id)  # stderr, never the wire
    hold = None
    try:
        hold = await acquire_drain_lock(node)          # pseudo-helper
        await ctx.report_progress(1.0, 3.0, "drained")
        await stop_service(node)
        await ctx.report_progress(2.0, 3.0, "stopped")
        await start_service(node)
        await ctx.report_progress(3.0, 3.0, "restarted")
        return f"{node} restarted."
    finally:
        if hold is not None:
            # Cancellation unwinds every further await; shield the release,
            # with a time limit so a stuck release can't hang the handler.
            with anyio.move_on_after(5, shield=True):
                await release_drain_lock(node)


@mcp.tool()
def vacuum_index(ctx: Context) -> str:
    """Long sync job: polls for cancellation between units of work."""
    for batch in batches():
        anyio.from_thread.check_cancelled()  # raises once the client gave up
        process(batch)
    return "vacuum complete"


async def acquire_drain_lock(node: str) -> object: ...
async def release_drain_lock(node: str) -> None: ...
async def stop_service(node: str) -> None: ...
async def start_service(node: str) -> None: ...
def batches(): ...
def process(batch: object) -> None: ...
```

The client opts into progress per call — `progress_callback=` on `call_tool`, an `async (progress, total, message) -> None` function; delete it and the same server code is a no-op on reports (progress). `drain_and_restart`'s schema exposes exactly one property (`node`): `ctx` is invisible.

## 10. Practical Engineering Scenarios

- **Self-correcting agents.** A deployment tool whose region names come from a config file: `Literal`-style enums (or a `Field` with a validator) turn "model guesses `eu-west`" into a readable rejection the model retries with `eu-west-1`. You wrote the retry loop by hand in Season 01; here the *error message* is the loop.
- **Dangerous tools and the confirmation UX.** `read_only_hint=False` + `destructive_hint=True` on `restart_node` lets a well-behaved host ask the user before running. You still enforce authorization server-side — the hints are for UX only (§12).
- **Long migrations.** `report_progress` with an honest `total` (or none, when unknown) plus cancellation-safe cleanup in `finally` — the pattern in 9.3 — is the template for any batch tool that runs minutes.
- **Multi-tool workflows.** `instructions=` is where "check status first, one node at a time" lives; each docstring stays single-tool. The rule the docs give: enforce in the tool what must happen, advise in `instructions` what should.

## 11. Common Mistakes

1. **Returning error strings.** `return "No such node"` has `is_error=False` — the model believes the tool worked. `raise ToolError(...)`. "The flag is the signal" (handling-errors).
2. **`MCPError` for model-fixable failures.** The model gets nothing and the host gets a protocol error for what a better argument would have fixed. The test: *could a smarter model have avoided this?*
3. **Re-validating your own type hints.** The schema rejection happens before your function runs; a hand-rolled `isinstance` check duplicates it and moves the error message off the SDK's model-readable path (handling-errors).
4. **Forgetting the `Context` is invisible — or assuming it isn't.** Both directions bite: adding `ctx` to the signature does not change the schema (good), but a helper function called by your tool does *not* get its own `Context` — "pass `ctx` down as an ordinary argument. There is no ambient 'current context'" (context).
5. **Blocking the loop with `def`.** v2 runs sync handlers on a worker thread, so most blocking calls are fine — but thread-affine libraries misbehave, and a sync tool that never calls `check_cancelled()` runs to the end after the client gave up (cancellation).
6. **Progress that goes backwards.** The spec requires `progress` to increase with every report; repeating a value is a protocol violation your Season 02 client would have flagged.
7. **`print()` instead of `logging`.** On stdio, stdout is the wire; and even where the SDK diverts flushed output, "the line lands raw among the log output, with no level, no logger name, and no way to filter it" (logging).

## 12. Security Implications

- **Annotations are hints, not security** — the docs' own words (servers/tools), matching the spec's `ToolAnnotations` note from Season 02. A malicious client ignores `read_only_hint` entirely. Authorization, rate limits, and destructive-action guards belong in the handler and the transport, never in metadata.
- **Crash sanitization is information-disclosure control.** Only `ToolError` messages reach the model; unexpected exceptions are reduced to `Error executing tool <name>` because internals ("a stack of SQL from a driver three libraries down") must not leave the server (handling-errors). Do not defeat this by catching broadly and re-raising as `ToolError` with the raw exception text.
- **Validation messages leak less than you think, but not nothing.** They name the argument and the broken rule, omit the sent value — yet "dictionary keys can still appear, and so can a value that a validator … quotes in its own message" (handling-errors). Treat validation text as model-facing, not as a safe channel for secrets.
- **`instructions` and docstrings are model-facing surface.** They are prompt injection *targets* as much as prompts: do not put secrets, internal hostnames, or credentials in either.
- **Cancellation must clean up locks.** A cancelled drain that never releases its lock is a self-DoS; the `finally` + shield pattern in 9.3 is the control.

## 13. Performance Considerations

- **Validation cost is paid once per call, in Pydantic's core** (Rust-backed), not in your handler — and it replaces hand-rolled checks you would have written anyway. The SDK's own HTTP benchmark context (whats-new) shows the framework overhead is small relative to real tool work.
- **Sync tools occupy a worker thread** for their whole runtime; a fleet of long `def` tools is a thread-pool sizing problem. Prefer `async def` for I/O-bound work.
- **Progress reporting is nearly free when nobody listens** — a no-op — and one notification per report when someone does; don't report in a tight loop, report per meaningful unit.
- **Schema generation happens at decoration time**, not per `tools/list` request; listing stays cheap even with many tools (and clients cache it — the deterministic-ordering rationale from Season 02 still applies to how you register).

## 14. Engineering Trade-offs

- **`ToolError` vs `MCPError` is a UX decision, not a taxonomy.** Tool errors make agents self-correct but put your message in the model's context (token cost, prompt-injection surface). Protocol errors are silent to the model but surface in the host — right for conditions only operators fix.
- **`Literal` vs free `str` + runtime check.** `Literal` gives the model an enum in the schema (better first-shot accuracy, validation for free) but bakes the values into the import-time schema; a runtime check against a live config keeps the schema static while the data changes. For values that change per deployment, prefer validation inside the tool with a `ToolError`.
- **Pydantic model params vs flat params.** Models scale to structured "bodies" and nest; flat params read better for one to three simple arguments. The schema the model sees is the arbiter: if `inputSchema` looks confusing in the Inspector, refactor the signature.
- **`async def` vs `def`.** Async keeps cancellation natural (`finally` on task unwind) and avoids thread affinity; sync is simpler for blocking libraries. If you choose sync for a long tool, `check_cancelled()` is the price of responsiveness.

## 15. Official References

Verified 2026-12-21. Convention: the documentation site (`py.sdk.modelcontextprotocol.io`) is built from the `modelcontextprotocol/python-sdk` repository's `docs/` tree; each page below was checked against the local copy of that tree (file names in parentheses), downloaded from the repo's `main` branch on the verification date. Where the site and repo could disagree, the repo is the source of truth.

- Tools: https://py.sdk.modelcontextprotocol.io/servers/tools/ (`py/docs_servers_tools.md`)
- Handling errors: https://py.sdk.modelcontextprotocol.io/servers/handling-errors/ (`py/docs_servers_handling-errors.md`)
- The Context: https://py.sdk.modelcontextprotocol.io/handlers/context/ (`py/docs_handlers_context.md`)
- Progress: https://py.sdk.modelcontextprotocol.io/handlers/progress/ (`py/docs_handlers_progress.md`)
- Cancellation: https://py.sdk.modelcontextprotocol.io/handlers/cancellation/ (`py/docs_handlers_cancellation.md`)
- Logging: https://py.sdk.modelcontextprotocol.io/handlers/logging/ (`py/docs_handlers_logging.md`)
- Testing: https://py.sdk.modelcontextprotocol.io/get-started/testing/ (`py/docs_get-started_testing.md`)
- Repository: https://github.com/modelcontextprotocol/python-sdk
- Pydantic v2 (schema generation): https://docs.pydantic.dev/usage/json_schema/

## 16. Practical Exercises

Work `exercises/exercise-03-02.md` — schema-generation drills, an error-channel audit with a deliberately miscoded server, a cancellation-stress test, and a design exercise on annotations vs enforcement.

## 17. Knowledge Review

1. **Q: Where do a tool's name, description, and input schema come from, and when are each overridable?**
   **A:** Name from the function name, description from the docstring, schema from the type hints (compiled by Pydantic). All three accept decorator overrides (`name=`, `description=`, and schema-shaping via the signature); the docs' guidance is that you usually want the derived versions.
2. **Q: A client sends `{"limit": "ten"}`. What does the model see, and did your function run?**
   **A:** An `is_error=True` result whose text names the argument and the rule it broke (a Pydantic validation message). The function never ran — validation happens before invocation.
3. **Q: State the deciding question between `ToolError` and `MCPError`, and give one example of each.**
   **A:** "Could a smarter model have avoided this?" Yes → `ToolError` (a misspelled title, an upstream timeout). No → `MCPError` (the client lacks a capability the tool requires; the server is not in a state to serve).
4. **Q: What does `ctx.report_progress(...)` do when the caller passed no `progress_callback`?**
   **A:** Nothing — it is a no-op. You report unconditionally; the SDK drops reports nobody asked for. The client opts in per call with `progress_callback=`, never on the `Client` constructor.
5. **Q: Why is there no `ctx.log()` in the Python SDK, and what replaces it?**
   **A:** The 2026-07-28 revision deprecates the protocol logging capability (SEP-2577) and does not replace it, so the SDK deliberately omits it from `Context`. You log with the standard library (`logging.getLogger(__name__)`), configured by the `MCPServer(..., log_level=...)` **constructor** argument (default `"INFO"`, messages truncated at 4,096 characters, `None` to skip SDK setup) or your own `basicConfig`; output goes to stderr and never reaches the model. (The wire-level per-request `logLevel` `_meta` key exists in the spec — lesson 02-08 — but the Python SDK does not build on the deprecated capability.)

## 18. Chapter Examination

The graded assessment is `assessments/season-03/quizzes/quiz-03-02.md`: schema prediction from signatures, error-channel classification, `Context` semantics, and the annotations-as-hints rule.

Chapter 03-03 moves to the second primitive: resources, URI templates, MIME types, binary content, and subscriptions — the `application`-controlled half of the mapping table.
