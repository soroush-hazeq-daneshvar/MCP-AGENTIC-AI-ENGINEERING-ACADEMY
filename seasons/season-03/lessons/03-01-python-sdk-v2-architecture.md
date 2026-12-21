# Chapter 03-01 — The Python SDK v2: Architecture and the Wire Beneath It

```yaml
chapter_code: "03-01"
title: "The Python SDK v2: Architecture and the Wire Beneath It"
season: "Season 03 — Professional MCP Server Engineering"
estimated_time: "5–6 hours"
prerequisites:
  - "Seasons 01–02 complete, especially: 02-03-mcp-messages.md, 02-04-connection-lifecycle-and-negotiation.md, 02-11-transports-stdio-and-streamable-http.md"
  - "Season 02 project: seasons/season-02/season-project/raw-mcp/ (raw JSON-RPC dispatcher, both protocol eras)"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; requires Python >= 3.11 — this season uses 3.12)"
  install: 'uv add "mcp[cli]"'
spec_revision: "2026-07-28 served natively; 2025-11-25 and earlier served automatically (dual-era)"
exercise_file: "exercises/exercise-03-01.md"
quiz_file: "assessments/season-03/quizzes/quiz-03-01.md"
doc_verification_date: "2026-12-21 (official SDK doc trees, downloaded from modelcontextprotocol/python-sdk@main)"
```

## 1. Chapter Introduction

In Season 02 you built an MCP server with **zero** SDK imports. `seasons/season-02/season-project/raw-mcp/src/raw_mcp/server.py` contains a dispatcher you wrote by hand: a pending-request table, per-request `_meta` negotiation, a `server/discover` handler next to a legacy `initialize` handler, `tools/list`, `tools/call`, `resources/read`, `prompts/get`, `subscriptions/listen`, tasks — every wire shape verified against the specification, not against a library.

This season we hand you the abstraction layer you deliberately went without, and the discipline is unchanged: **never trust an abstraction you cannot map to the wire**. The official Python SDK (`mcp` 2.4.0, the v2 line) writes, on your behalf, the exact bytes you wrote by hand in Season 02. Every decorator in this chapter is a compile-time macro over a wire message you have already implemented. When `@mcp.tool()` runs, the SDK builds the `Tool` object with its `inputSchema` that your raw server assembled in `_h_tools_list`; when `mcp.run()` starts, it frames JSON-RPC over stdio or Streamable HTTP the way `raw_mcp/transport.py` and `raw_mcp/http_transport.py` did.

The payoff is the ratio the SDK's own landing page brags about: a complete server in 15 lines — "no JSON Schema (`a: int, b: int` *is* the schema), no request parsing, no validation code, no protocol handling" (Python SDK README, v2). The risk is the same as any framework: when negotiation fails, when a legacy client gets a `404 Session not found`, when a schema doesn't validate — you must know which layer is misbehaving. You already own that knowledge. This chapter makes it load-bearing.

**Sources used in this chapter** (local corpus, verified 2026-12-21): `py/README.md`, `py/docs_get-started_first-steps.md`, `py/docs_get-started_installation.md`, `py/docs_run_index.md`, `py/docs_whats-new.md`, `py/docs_protocol-versions.md`, `py/docs_run_legacy-clients.md`, `py/docs_servers_tools.md`, `py/docs_handlers_context.md`, `py/docs_get-started_testing.md`.

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **Install and pin** the toolchain: `uv add "mcp[cli]"` with `mcp` 2.4.0 on Python 3.12, and drive the `mcp` CLI (`dev`, `run`, `install`, `version`).
2. **Construct an `MCPServer`** (`from mcp.server import MCPServer`) with a name and `instructions=`, and register tools, resources, and prompts with decorators.
3. **Serve it** on stdio (default), Streamable HTTP (`streamable-http`, `streamable_http_path=`, `host=`, `port=`), and explain why `sse` exists only for legacy interop.
4. **Produce the mapping table** from memory: every SDK abstraction → the Season 02 wire messages it generates (decorator → `tools/list` + `tools/call`; capability auto-declaration; `_meta` envelope injection; `resultType`; dual-era routing by `MCP-Protocol-Version` header).
5. **Read a wire transcript** of the same tool served raw (Season 02) vs SDK, and enumerate what the SDK wrote for you — and what you did *not* write.
6. **Test in-process** with `Client(mcp)` and explain era-neutral negotiation (`mode="auto"`, `mode="legacy"`, version pins, `prior_discover`).
7. **Operate a dual-era deployment**: reason about sticky routing, `stateless_http`, `session_idle_timeout`, and `max_sessions` as consequences of the sessionless-2026 rule you learned in Season 02.

## 3. Prerequisites

- **Season 02 artifacts** (you built these): the dispatcher and era handling in `seasons/season-02/season-project/raw-mcp/src/raw_mcp/server.py` (`_h_discover`, `_h_initialize`, `_h_tools_list`, `_h_tools_call`), the transports in `transport.py` / `http_transport.py`, and the lessons 02-04 (lifecycle), 02-11 (transports), 02-12 (versioning/interop).
- **Software**: Python 3.12 (the SDK requires ≥ 3.11), [`uv`](https://docs.astral.sh/uv/), the `mcp` SDK **2.4.0** with the `cli` extra, `pytest`. `mcp dev` additionally needs `npx` on your `PATH` (the Inspector is a Node.js app).
- **Hardware**: any 8–16 GB machine; everything here runs in-process or on localhost. No paid APIs.
- **Mindset**: keep `seasons/season-02/lessons/02-03-mcp-messages.md` and `02-04-connection-lifecycle-and-negotiation.md` open in a second window. This chapter cites wire shapes constantly, and the Season 02 lessons are their authoritative in-repo description.

## 4. Theory: Detailed Explanation

### 4.1 What the v2 SDK is

The Python SDK is the official implementation of the Model Context Protocol for Python: "Build MCP servers that expose tools, resources, and prompts to any MCP host. Build MCP clients that connect to any MCP server. Speak every standard transport: stdio, Streamable HTTP, and SSE" (README). Its headline feature is **schemas from type hints**: "Write tools, resources and prompts as Python functions. The SDK generates the schemas and validates the arguments" (README).

v2 is a rebuild, not a rename. The high-level server class `FastMCP` became **`MCPServer`**, imported as `from mcp.server import MCPServer` — "There is no `from mcp import MCPServer`" (first-steps). Under the hood, the v1 `BaseSession` receive loop "was replaced by a dispatcher engine that the client and the server now share" — the same architectural pattern as your Season 02 dispatcher, and "it is what makes several things on this page true at once: one `Server` object serves both protocol eras, `Client(server)` dispatches in process with no JSON-RPC framing, and a timed-out client request now actually cancels the server-side handler" (whats-new). The wire types moved to a standalone `mcp-types` distribution (re-exported permanently as `mcp.types`), and every Python attribute is now snake_case (`result.is_error`, `tool.input_schema`) while the JSON on the wire stays camelCase.

### 4.2 Construction and registration

```python
from mcp.server import MCPServer

mcp = MCPServer("Demo")               # name; optional instructions=, log_level=, debug=
```

Three decorators are the entire registration surface: `@mcp.tool()`, `@mcp.resource("scheme://{param}")`, `@mcp.prompt()`. "Everything else (the name, the description, the argument schema) the SDK reads from the function itself: its name, its docstring, its type hints. You never declared any of it separately" (first-steps). The constructor describes what your server *is* (name, version, instructions); `run()` describes how it is *served*. Mixing them up fails before MCP is involved: `MCPServer("x", port=9000)` raises `TypeError` (whats-new). Two constructor arguments are about running rather than identity: `log_level=` is "handed to `logging.basicConfig()` the moment `MCPServer(...)` is constructed" (default `"INFO"`; `None` to configure logging yourself) and `debug=` is forwarded to the Starlette app the HTTP transports build — both land on `mcp.settings` (run/index).

### 4.3 Running: transports

`mcp.run()` is synchronous and blocks. With no argument the transport is **stdio** — "the host launches your file as a subprocess and speaks over its stdin and stdout" (run/index). `streamable-http` builds a Starlette app served by uvicorn; `streamable_http_path` defaults to `/mcp`, `host`/`port` default to `127.0.0.1`/`8000`. The `sse` transport "still works, with its own `sse_path=` and `message_path=` options, but it exists for clients that haven't moved. Don't build anything new on it" (run/index) — SSE was superseded by Streamable HTTP in the 2025-03-26 revision, a fact you implemented in lesson 02-11.

Two stdio details matter operationally. First, **stdout is the wire**: while serving, the SDK moves the wire to a private descriptor and diverts *flushed* stdout to stderr, but output flushed before serving begins — or a `print()` that stays buffered until interpreter exit — still lands on the wire. Use the `logging` module, whose handler flushes each record to stderr (run/index). Second, `run()` sits under `if __name__ == "__main__":` because everything that loads your server (`mcp dev`, `mcp run`, `mcp install`, your tests) **imports** the file; the guard keeps an import from becoming a running server.

### 4.4 The `mcp` CLI

The `[cli]` extra installs: `mcp dev` (runs the server under the **MCP Inspector**; `--with`/`--with-editable` add packages to its environment), `mcp run` (imports the file, finds a module-level `mcp`, `server`, or `app` object — `server.py:bookshop` names another — and calls `run()` on it, forwarding only `--transport`), `mcp install` (registers with Claude Desktop, `-v KEY=VALUE` / `-f .env` recorded in the entry), and `mcp version` (run/index). Note the v2 behavior change: "`mcp dev` and `mcp install` pin the environment they spawn to your installed SDK version" (whats-new).

### 4.5 Capabilities: declared for you

When a client connects, the server declares its capabilities — "which families of requests it will answer" (first-steps). Connect a client to a three-primitive server and read them:

```text
{'prompts': {'list_changed': True}, 'resources': {'subscribe': True, 'list_changed': True}, 'tools': {'list_changed': True}}
```

`MCPServer` serves all three primitives, so all three are always declared. Optional capabilities follow a different rule: "register the thing and the capability appears" — `completions` is absent until you register a `@mcp.completion()` handler (first-steps; proven in lesson 03-04). This is the SDK encoding of the capability-declaration discipline you implemented by hand in `_h_discover`.

### 4.6 Both eras, one server

v2 implements the 2026-07-28 revision and serves **both** revisions at once: "the same `streamable_http_app()` (and the same stdio server) answers a 2025-era client's `initialize` and a 2026-era client's requests with nothing to configure" (whats-new). The mechanism is exactly the one you built in Season 02: "The SDK routes every request by its `MCP-Protocol-Version` header. A request naming `2026-07-28` goes to the modern handler. A request naming a handshake-era version, or carrying no header at all (which is how a pre-2026 client's `initialize` arrives), goes to the transport those clients expect" (run/legacy-clients). There is no `legacy=` option — "Both eras are always on."

The session economics follow from the spec, as you saw in lesson 02-04: a 2026-07-28 connection is sessionless ("nothing ties a modern request to a worker"), while a legacy client's `initialize` mints an `Mcp-Session-Id` held in a **plain in-process dict** — so more than one worker means sticky routing for legacy clients, or `404 Session not found`. The one knob, `stateless_http=True`, is legacy-leg-only and costs both server-to-client channels on that leg (run/legacy-clients). `session_idle_timeout` (default 1800 s) and `max_sessions` (default 10 000) bound legacy sessions per process.

### 4.7 The client, briefly

`from mcp import Client`; `async with Client("http://localhost:8000/mcp") as client:` — a URL means Streamable HTTP; a `StdioServerParameters` launches a subprocess; the server object itself gives the in-memory test connection. `client.call_tool("add", {"a": 1, "b": 2})` returns a result with `.structured_content` (README). `mode=` controls era negotiation: `"auto"` (default) probes `server/discover` once and falls back to `initialize`; `"legacy"` forces the handshake (needed for push-style elicitation/sampling); a version pin (`mode="2026-07-28"`) sends no negotiation traffic at all, and `prior_discover=` (a saved `DiscoverResult`) restores identity without a round trip (protocol-versions).

### 4.8 Wire-transcript comparison: the same tool, raw vs SDK

Here is the connect-then-call transcript for the same `add` tool, first as your Season 02 server produced it and then as the SDK produces it. The frames are identical — which is the point.

**Modern era (2026-07-28), SDK server:**

```json
→ {"jsonrpc":"2.0","id":1,"method":"server/discover",
   "params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28",
                      "io.modelcontextprotocol/clientInfo":{"name":"Client","version":"..."},
                      "io.modelcontextprotocol/clientCapabilities":{}}}}
← {"jsonrpc":"2.0","id":1,"result":{"supportedVersions":["2026-07-28","2025-11-25"],
   "capabilities":{"tools":{"listChanged":true},"resources":{...},"prompts":{"listChanged":true}},
   "instructions":"Call search_books before get_author. ...",
   "_meta":{"io.modelcontextprotocol/serverInfo":{"name":"Bookshop","version":"..."}}}}
→ {"jsonrpc":"2.0","id":2,"method":"tools/call",
   "params":{"name":"add","arguments":{"a":1,"b":2},
             "_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28", ...}}}
← {"jsonrpc":"2.0","id":2,"result":{"content":[{"type":"text","text":"3"}],
   "structuredContent":{"result":3},"resultType":"complete",
   "_meta":{"io.modelcontextprotocol/serverInfo":{...}}}}
```

You wrote every one of those fields by hand in Season 02: the envelope keys in `_h_discover`, the capability object, the `structuredContent` wrapper, the `resultType` stamp in `_modern_result_payload`. The SDK wrote them this time. What the SDK wrote *for you*, concretely: the `_meta` envelope injection on every request, the capability object derived from what you registered, the `inputSchema` derived from `a: int, b: int`, the validation of `{"a": 1, "b": 2}` against it, the dual-channel result (text for the model, structured data for the application), the `resultType` discrimination, and the era routing that made the same server answer a legacy `initialize` with a session instead. What you did **not** write, per the SDK's own accounting: "A JSON Schema … A request handler … A capability declaration … A line of protocol" (first-steps, §What you did not write).

## 5. Fundamental Concepts

- **Host / client / server**: the host is the LLM application; the client lives inside it and speaks MCP; the server is what you build. "It never talks to the model directly" (first-steps).
- **The three primitives and who controls them**: tools are model-controlled, resources application-controlled, prompts user-controlled — "a **resource** is a `GET` … a **tool** is a `POST` … a **prompt** … is closer to a saved query the user runs by name" (first-steps).
- **Type hints are the contract**: "If a client sends `"limit": "ten"`, the SDK rejects it before your function ever runs" (servers/tools).
- **Capability gating**: "a client only asks for what a server declares" (first-steps) — the same MUST-level rule you implemented in `_h_discover`.
- **Two eras**: handshake era (≤ 2025-11-25, `initialize`) and modern era (2026-07-28, `server/discover`, per-request `_meta`, no session).
- **What you did not write**: "A JSON Schema … A request handler … A capability declaration … A line of protocol. The version negotiation, the JSON-RPC framing, the capability exchange: all of it happened inside `mcp dev` and `client.py`, and you never saw it. That ratio is the whole point of the SDK" (first-steps).

## 6. Technical Architecture

The SDK is layered exactly like your Season 02 stack, with the layers you wrote by hand now provided:

```text
Season 02 (raw-mcp)                     Season 03 (mcp SDK 2.4.0)
────────────────────                    ─────────────────────────
raw_mcp/protocol.py        (types)   →  mcp.types (from the standalone mcp-types dist)
raw_mcp/server.py                     →  mcp.server.MCPServer
  _handlers() registry                →    decorator registry (@mcp.tool() etc.)
  _h_discover / _h_initialize         →    built-in dual-era negotiation
  _modern_result_payload             →    resultType stamping (consumed/stripped)
  _h_tools_list / _h_tools_call       →    generated from function metadata
raw_mcp/transport.py        (stdio)   →  stdio transport under run()
raw_mcp/http_transport.py  (HTTP)    →  Starlette app under run(transport=...)
raw_mcp/client.py                     →  mcp.Client (dispatcher engine, era probe)
```

The v2 "dispatcher engine" is shared by client and server and is what makes `Client(mcp)` an in-process dispatch with no JSON-RPC framing (whats-new) — the same short-circuit you exploited in Season 02 tests when you called handlers directly instead of framing messages.

### 6.1 The mapping table — every abstraction to its wire message

This table is the chapter's core deliverable. Left column: what you write with the SDK. Right column: the wire traffic it produces — all of which you implemented by hand in Season 02 (lesson references in parentheses).

| SDK abstraction (v2, 2.4.0) | Wire messages it generates / consumes | Season 02 proof |
|---|---|---|
| `MCPServer("Name")` | Server identity: `serverInfo` in the `initialize` result (legacy era); stamped into every 2026-era result's `_meta` as `io.modelcontextprotocol/serverInfo` | 02-04: identity in discover/initialize results |
| `MCPServer(..., instructions=...)` | `instructions` field of the `server/discover` / `initialize` result; surfaces as `client.instructions` | 02-04: `DiscoverResult.instructions` |
| `@mcp.tool()` | Serves `tools/list` (a `Tool` with generated `inputSchema`) and `tools/call` (validate → invoke → wrap) | 02-05: `_h_tools_list` / `_h_tools_call` |
| `@mcp.resource("scheme://{param}")` | `resources/templates/list` (a `ResourceTemplate` with `uriTemplate`) and `resources/read` per concrete URI; plain URIs serve `resources/list` | 02-06: templates + read dispatch |
| `@mcp.prompt()` | `prompts/list` (a `Prompt` with flat `arguments`) and `prompts/get` (render → `messages`) | 02-07: prompt registry |
| `@mcp.completion()` | Serves `completion/complete`; **declares the `completions` capability** by existing | 02-08: server utilities |
| Capability auto-declaration | The `capabilities` object in the discover/initialize result: `tools.listChanged`, `resources.subscribe`/`listChanged`, `prompts.listChanged` | 02-04: capability gating |
| `_meta` envelope injection | On 2026-era traffic, per-request `params._meta` carries `io.modelcontextprotocol/{protocolVersion, clientInfo, clientCapabilities}`; the SDK lifts reserved keys before handlers run | 02-04: per-request `_meta` negotiation |
| `resultType` handling | SDK stamps `resultType: "complete"` on results; the client consumes/strips it before application code | 02-03/02-05: result discrimination |
| Era/dual-mode handling | Request routed by `Mcp-Protocol-Version` header: modern (sessionless, `server/discover`) vs legacy (`initialize`, `Mcp-Session-Id`) | 02-04/02-12: dual-era interop |
| `mcp.run(transport="stdio")` | Newline-delimited JSON-RPC over the process's stdin/stdout | 02-11: stdio framing |
| `mcp.run(transport="streamable-http")` | HTTP POST (+ standalone GET stream for legacy sessions); both eras on one endpoint | 02-11: Streamable HTTP |
| `Context` parameter (any handler) | Injected per request; `ctx.request_id` = the in-flight JSON-RPC id; invisible to the model (never in the schema) | 02-05: RequestContext |
| `ctx.report_progress(...)` | `notifications/progress` carrying the call's `progressToken` from request `_meta` | 02-10: progress |
| `ctx.notify_*` / `ctx.session.send_*` | `subscriptions/listen` streams (2026) vs the legacy session's standalone stream | 02-10/02-06: subscriptions |
| `Client(url)` with `mode="auto"` | One `server/discover` probe; `initialize` handshake fallback; pending-request table and envelope injection thereafter | 02-04: client negotiation |
| `Client(mcp)` in tests | In-process dispatch, no framing, era-neutral probe | 02-02: dispatcher |

Keep this table. Every subsequent chapter of this season adds rows to it.

## 7. Internal Execution Details

What happens, in order, when `uv run mcp dev server.py` runs your file:

1. **Import.** The module executes; each decorator registers the function in the server's registry and — at decoration time — derives metadata: tool name from `__name__`, description from the docstring, `inputSchema` from the type hints via Pydantic (v2 generates JSON Schema 2020-12; the SDK strips Pydantic's redundant `title` keys — servers/tools). URI-template placeholders are parsed and cross-checked against function parameters at import time, so a mismatch "refuses at import time, before any client gets near it" (servers/resources).
2. **Serve.** The CLI finds the module-level `mcp` object and serves it. Over stdio, the SDK takes over stdout as the wire and diverts flushed stray writes to stderr. Over HTTP, one Starlette app answers both eras, routing on the `Mcp-Protocol-Version` header before your code runs.
3. **Connect (modern).** A 2026-era client sends one `server/discover` probe carrying the per-request `_meta` envelope (`io.modelcontextprotocol/protocolVersion`, `clientInfo`, `clientCapabilities`). The server answers with `supported_versions`, `capabilities`, `instructions`; identity is stamped into the result's `_meta` (whats-new). No session is minted.
4. **Connect (legacy).** A pre-2026 client's `initialize` (no header) opens the handshake path: the SDK negotiates a version, mints an `Mcp-Session-Id`, returns it in a response header, and keeps a live record in an in-process dict (run/legacy-clients).
5. **Call.** `tools/call` arrives; the SDK validates `arguments` against the generated `inputSchema` **before** your function runs (a bad argument never reaches you — servers/handling-errors), builds a per-request `Context` if you declared one, invokes the function (an `async def` awaited; a plain `def` run on a worker thread — whats-new), validates the return value against the return annotation, and wraps the result with `resultType` on the wire.
6. **Result.** The client's dispatcher consumes `resultType` before the result reaches application code — the same "raw-first result discrimination" you implemented in `_modern_result_payload`.

## 8. Diagrams

```text
            ┌─────────────────────────────────────────────────────────────┐
            │                       server.py (yours)                     │
            │   @mcp.tool() add(a: int, b: int) -> int                    │
            └──────────────────────────────┬──────────────────────────────┘
                                           │ decoration time
                                           ▼
            ┌─────────────────────────────────────────────────────────────┐
            │  MCPServer registry:  Tool(name="add",                       │
            │      description="Add two numbers.",                        │
            │      input_schema={"type":"object",                         │
            │        "properties":{"a":{"type":"integer"},                │
            │                        "b":{"type":"integer"}},              │
            │        "required":["a","b"]})                              │
            └──────────────────────────────┬──────────────────────────────┘
                                           │ tools/list
                                           ▼
   ┌──────────────┐  JSON-RPC over stdio / Streamable HTTP   ┌──────────────┐
   │  mcp.Client  │ ◄──────────────────────────────────────► │ mcp.run(...) │
   └──────────────┘                                          └──────────────┘

   Dual-era routing (run/legacy-clients):
        inbound POST ──► read Mcp-Protocol-Version header
             │
             ├── "2026-07-28" ──► modern handler (sessionless, _meta envelope)
             └── older / absent ─► initialize handshake, Mcp-Session-Id, sessions
```

## 9. Code Examples

### 9.1 The 15-line server, annotated with its wire obligations

```python
# server.py — mcp SDK 2.4.0, Python 3.12
from mcp.server import MCPServer

mcp = MCPServer(
    "Bookshop",
    instructions=(
        "Call search_books before get_author. Titles are case-sensitive."
    ),  # → instructions field of server/discover / initialize result
)


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    # Wire: tools/list entry {name, description, inputSchema}
    #       tools/call → validate {"a","b"} against inputSchema, then run.
    return a + b


@mcp.resource("greeting://{name}")
def greeting(name: str) -> str:
    """Greet someone by name."""
    # Wire: resources/templates/list entry (uriTemplate),
    #       resources/read for each concrete URI.
    return f"Hello, {name}!"


if __name__ == "__main__":  # everything imports this file; the guard matters
    mcp.run()  # stdio, the default; blocks for the life of the server
```

Run it under the Inspector (`uv run mcp dev server.py`), then on a port:

```console
uv run mcp run server.py --transport streamable-http   # http://127.0.0.1:8000/mcp
```

### 9.2 The same tool, raw (Season 02) vs SDK — the wire each one writes

```python
# Season 02 — seasons/season-02/season-project/raw-mcp/src/raw_mcp/server.py (excerpt,
# paraphrased): you wrote the Tool object, the schema, and both handlers by hand.
TOOL = {
    "name": "add",
    "description": "Add two numbers.",
    "inputSchema": {
        "type": "object",
        "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
        "required": ["a", "b"],
    },
}

async def _h_tools_list(self, ctx):        # serves tools/list
    return {"tools": [TOOL]}

async def _h_tools_call(self, ctx):        # serves tools/call
    a, b = ctx.params["arguments"]["a"], ctx.params["arguments"]["b"]
    return {"content": [{"type": "text", "text": str(a + b)}],
            "structuredContent": {"result": a + b},
            "resultType": "complete"}
```

```python
# Season 03 — the SDK writes all of it from the signature:
@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b
```

Same wire. The SDK derived the schema from hints, wrapped the scalar return as `{"result": ...}` in `structuredContent` (structured-output rules, lesson 03-05), mirrored it as a `TextContent` block, and stamped `resultType`. Your raw server's `_modern_result_payload` did the stamping; the SDK's dispatcher does it before your code sees the result.

### 9.3 A client that proves the negotiation, era by era

```python
# client.py
import asyncio

from mcp import Client


async def main() -> None:
    # mode="auto" (default): one server/discover probe; initialize fallback.
    async with Client("http://localhost:8000/mcp") as client:
        print(client.protocol_version)      # 2026-07-28 against an SDK v2 server
        print(client.server_capabilities)   # tools/resources/prompts declared
        result = await client.call_tool("add", {"a": 1, "b": 2})
        print(result.structured_content)    # {'result': 3}

    # mode="legacy": the initialize handshake, the pre-2026 connection.
    async with Client("http://localhost:8000/mcp", mode="legacy") as client:
        print(client.protocol_version)       # 2025-11-25 — same running server


asyncio.run(main())
```

And the in-process test connection — the SDK's own testing pattern (get-started/testing):

```python
# test_server.py
import pytest
from mcp import Client

from server import mcp


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_add() -> None:
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool("add", {"a": 1, "b": 2})
        assert result.structured_content == {"result": 3}
```

`Client(mcp)` is era-neutral by default: it probes the server and picks the appropriate path; pin `mode="legacy"` only for legacy-specific semantics (get-started/testing).

### 9.4 Deployment configuration, era by era

A realistic `run()` call for a server that must serve both eras behind a load balancer, with every decision annotated:

```python
# serve.py
from mcp.server import MCPServer

from server import mcp  # your decorated server


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",           # default; 0.0.0.0 only behind a proxy you control
        port=8000,                  # default
        streamable_http_path="/mcp",  # default endpoint path
        session_idle_timeout=1800,  # legacy sessions: 30 min idle ceiling (default)
        max_sessions=10_000,        # legacy sessions per process (default)
        # stateless_http=True,      # legacy-leg-only knob: free load balancing,
        #                             # but ctx.elicit()/Resolve on that leg raise
        #                             # NoBackChannelError and notifications drop.
    )
```

The comments are the operational checklist from `run/legacy-clients`: modern (`2026-07-28`) connections are sessionless and never read `stateless_http`; legacy connections either keep sessions and need sticky routing, or take the knob and lose both server-to-client channels on that leg.

## 10. Practical Engineering Scenarios

- **Infra inventory server, day one.** A platform team exposes `list_deployments`/`restart_service` to an on-call agent. stdio for the IDE-embedded case (`mcp install server.py --name "Infra"`), Streamable HTTP for the shared deployment (`mcp run server.py --transport streamable-http`). The transport "never changes what your server *is*" (run/index).
- **Fleet with mixed-era clients.** Your Season 02 finding — most real clients are still 2025-era — is handled by construction: one app, both eras, routing on the header. Capacity planning: legacy sessions cost memory in the in-process dict (`max_sessions`, `session_idle_timeout`); modern connections cost nothing sticky.
- **CI without ports.** `Client(mcp)` in pytest: "No subprocess. No port. Nothing on a wire" (get-started/testing). This replaces Season 02's direct-handler test shims with a real protocol-level client that still negotiates.
- **Debugging a third-party host.** When a host misbehaves, you fall back to Season 02 skills: the SDK did not remove the wire, it hid it. `mcp dev` gives you the Inspector; your knowledge of `_meta` envelopes and `resultType` tells you what to look for.
- **Library dependency hygiene.** A package you publish that depends on `mcp` should declare only `mcp` — the `mcp-types` wire shapes are re-exported permanently through `mcp.types`, so `from mcp.types import Tool` keeps working while your dependency list stays one line (whats-new). A gateway or code generator that wants the wire shapes *without* the HTTP stack installs `mcp-types` directly — the split exists precisely for the infra tooling you build.
- **Version pinning for reproducible reviews.** Record `mcp version` output in your lab notes; `mcp dev` and `mcp install` pin their spawned environments to your installed SDK version (whats-new), so an Inspector session reproduces the exact negotiation behavior of your pinned 2.4.0 rather than whatever PyPI resolved that morning.

## 11. Common Mistakes

1. **`from mcp import MCPServer`** — does not exist. It is `from mcp.server import MCPServer`; the client is `from mcp import Client` (first-steps).
2. **Transport options on the constructor.** `MCPServer("x", port=9000)` is a `TypeError`; `host`/`port`/`streamable_http_path` belong to `run()` (run/index, whats-new).
3. **`print()` in a stdio server.** Stdout is the wire; an unflushed `print` can drain onto the protocol stream at exit. Use `logging`, which flushes each record to stderr (run/index).
4. **Omitting the `__main__` guard.** `mcp dev`/`mcp run`/`mcp install`/pytest all *import* the file; without the guard the import starts a server (run/index).
5. **Assuming a session exists.** On 2026-07-28 there is no `Mcp-Session-Id`; code keyed on sessions must move to per-request state. Conversely, assuming statelessness for legacy clients breaks behind a multi-worker load balancer (run/legacy-clients).
6. **Trusting v1 muscle memory.** `FastMCP`, `ctx.fastmcp`, `get_context()`, `McpError` (now `MCPError`) are gone or renamed; attributes are snake_case (whats-new). A v1 codebase meets renames "on its first import."
7. **Expecting `mcp dev` to use the newest SDK.** v2 pins the spawned environment to your installed version (whats-new) — pin `mcp==2.4.0` in your project and the Inspector environment matches.

## 12. Security Implications

- **stdout discipline is a protocol-integrity control.** Anything that corrupts the stdio wire can inject protocol frames; the SDK's diversion of flushed stdout is defense, not a license to `print`.
- **Validation before your code runs** is a security boundary: the SDK rejects arguments against `inputSchema` before invoking your function, so unvalidated input never reaches your handler (servers/tools). Do not re-validate by hand — and do not bypass the schema by typing everything `Any`.
- **Identity is not authorization.** `clientInfo`/`serverInfo` are self-reported and "intended for display, logging, and debugging — do not use them for behavior or security decisions" (TS migration doc states the spec rule; the Python SDK stamps identity into result `_meta`). Authorization belongs on the transport (the SDK ships an authorization story — README — outside this chapter's scope).
- **Legacy sessions are an availability surface**: `max_sessions` (default 10 000) bounds per-process session count; a flood of `initialize` calls can exhaust it (`503 Too many open sessions`) — size it deliberately (run/legacy-clients).
- **`max_request_body_size`** (default 4 MiB) rejects oversized bodies with HTTP 413 before parsing or session creation (run/index) — keep it unless legitimate messages exceed it.
- **Error sanitization protects your internals.** An unexpected exception in a handler becomes a sanitized protocol error (`-32603 "Internal server error"`): "the model never sees the message" (whats-new). Your tracebacks stay in your server log — the same information-discipline rule you applied in Season 02's error handling. A deliberate `ToolError` is the one exception whose message is *meant* for the model; treat it accordingly (lesson 03-02).

## 13. Performance Considerations

- **v2 is measurably faster over HTTP**: one local client calling an integer-add tool — 670 calls/s (v1.30.0) vs 960 calls/s (v2.4.0) at defaults (1.4×); with `stateless_http=True, json_response=True`, 550 vs 1 230 calls/s (2.2×). "The more time your tool itself takes, the smaller the speedup" (whats-new).
- **Sync tools run on a worker thread** in v2, so a plain `def` no longer blocks the event loop — but thread-affine code must be accounted for (whats-new).
- **Listing is cheap; reading is not.** Resource functions run on `resources/read`, never on `resources/list` (servers/resources) — the lazy-evaluation rule you designed for in Season 02.
- **`json_response=True`** trades one JSON body per POST for the SSE stream: faster, but mid-request callbacks (`ctx.elicit()`, request-scoped progress) raise `NoBackChannelError` and per-call notifications are dropped (run/index).
- **The streamable HTTP lifespan runs once** at startup and its state is shared (whats-new): pools and caches built in a lifespan get dramatically cheaper than v1's per-session runs.
- **Probe economics on the client.** The `server/discover` probe is one round trip per connection under `mode="auto"`; a high-churn gateway making thousands of short-lived connections should pin `mode="2026-07-28"` and cache the `DiscoverResult` (`prior_discover=`), which the docs note "goes into a file or a cache" as JSON (protocol-versions). Your Season 02 client paid the same cost; the SDK just makes the optimization a constructor argument.

## 14. Engineering Trade-offs

- **SDK vs raw (Season 02 revisited).** The SDK buys schema generation, validation, negotiation, and both eras for free; it costs you direct control of the wire. When you need a wire-level intervention — a custom method, a gateway that rewrites frames — the SDK still exposes the low-level `Server` with `add_request_handler(method, params_type, handler)` (whats-new). Default to `MCPServer`; drop down deliberately.
- **stdio vs streamable-http.** stdio: zero config, host-managed lifetime, no port — but one client per process and no remote access. HTTP: deployable, multi-client, load-balanced — but you own a server. The choice is `run()`'s one argument, and it changes nothing else (run/index).
- **Sessionful vs `stateless_http` for the legacy leg.** Sticky routing with full server-to-client channels, or free load balancing with both channels gone (`NoBackChannelError`, dropped notifications). "If your tools never call back into the client, `stateless_http=True` is free and you should take it" (run/legacy-clients).
- **Era pinning vs auto.** `mode="auto"` costs one probe round trip per connection; a pin costs zero but leaves `server_info` as `None`; `prior_discover=` buys back the identity (protocol-versions). For a gateway making many short-lived connections, the pin + cached discover is the operator's move.

## 15. Official References

Verified 2026-12-21. Convention: the documentation site (`py.sdk.modelcontextprotocol.io`) is built from the `modelcontextprotocol/python-sdk` repository's `docs/` tree; each page below was checked against the local copy of that tree (file names in parentheses), downloaded from the repo's `main` branch on the verification date. Where the site and repo could disagree, the repo is the source of truth.

- Python SDK docs: https://py.sdk.modelcontextprotocol.io/ (`py/docs_index.md`, `py/README.md`)
- First steps: https://py.sdk.modelcontextprotocol.io/get-started/first-steps/ (`py/docs_get-started_first-steps.md`)
- Installation: https://py.sdk.modelcontextprotocol.io/get-started/installation/ (`py/docs_get-started_installation.md`)
- Running your server: https://py.sdk.modelcontextprotocol.io/run/ (`py/docs_run_index.md`)
- What's new in v2: https://py.sdk.modelcontextprotocol.io/whats-new/ (`py/docs_whats-new.md`)
- Protocol versions: https://py.sdk.modelcontextprotocol.io/protocol-versions/ (`py/docs_protocol-versions.md`)
- Serving legacy clients: https://py.sdk.modelcontextprotocol.io/run/legacy-clients/ (`py/docs_run_legacy-clients.md`)
- Testing: https://py.sdk.modelcontextprotocol.io/get-started/testing/ (`py/docs_get-started_testing.md`)
- Repository: https://github.com/modelcontextprotocol/python-sdk
- PyPI: https://pypi.org/project/mcp/ (2.4.0)

## 16. Practical Exercises

Work `exercises/exercise-03-01.md` — porting a slice of your Season 02 raw server to the SDK, a wire-transcript diff, a dual-era deployment drill, and a debugging exercise on a broken transport configuration. The exercises follow this season's rule: every answer must name the wire message behind the SDK call, and the final exercise deliberately breaks a deployment so you have to reason about which layer — constructor, `run()`, transport, or era routing — is at fault.

## 17. Knowledge Review

1. **Q: What import gives you the high-level server, and what is the one import that looks right but doesn't exist?**
   **A:** `from mcp.server import MCPServer`. There is no `from mcp import MCPServer` (the client, by contrast, is `from mcp import Client`).
2. **Q: A client connects and reads `client.server_capabilities`. Which capability is missing from a server with tools, resources, and prompts but no completion handler, and why?**
   **A:** `completions`. Optional capabilities are declared by registration: the handler is the declaration. The three primitives are always declared by `MCPServer`; `completions` appears only when a `@mcp.completion()` handler exists.
3. **Q: Where do `host=`, `port=`, and `streamable_http_path=` go, and what happens if you put them on the constructor?**
   **A:** On `run(transport="streamable-http", ...)`. On the constructor they raise `TypeError` before MCP is involved — the constructor describes what the server is, `run()` how it is served.
4. **Q: How does one deployed app serve both a 2026-era and a 2025-era client?**
   **A:** The SDK routes every request by its `Mcp-Protocol-Version` header: `2026-07-28` goes to the modern sessionless handler; an older version or no header (a pre-2026 `initialize`) goes to the handshake path with sessions. Both eras are always on; there is no knob.
5. **Q: Name four things the first-steps page says you did *not* write.**
   **A:** A JSON Schema (type hints are the schema), a request handler (`tools/list`, `resources/read`, `prompts/get` are served for you), a capability declaration, and any protocol handling (version negotiation, JSON-RPC framing, capability exchange).

## 18. Chapter Examination

The graded assessment for this chapter is `assessments/season-03/quizzes/quiz-03-01.md`. It tests the mapping table (SDK abstraction → wire message), dual-era routing, transport selection, and the constructor-vs-`run()` division — under the rule that governs this whole season: if you cannot name the wire message an abstraction generates, you do not yet understand the abstraction.

Chapter 03-02 takes the first row of the mapping table — `@mcp.tool()` → `tools/list` + `tools/call` — and goes deep: Pydantic-driven schema generation, tool annotations, the `ToolError`/`MCPError` split, and the `Context` object.
