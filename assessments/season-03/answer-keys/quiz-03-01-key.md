# Answer Key — Quiz 03-01

**Chapter:** 03-01 Python SDK v2 Architecture · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-03/lessons/03-01-python-sdk-v2-architecture.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** `uv add "mcp[cli]"` installs the Python SDK (pinned 2.4.0, requires Python ≥ 3.11) together with the `[cli]` extra, which provides the `mcp` command-line tool: `mcp dev` (Inspector), `mcp run`, and `mcp install`. The labs record this pinned version at install time. **Trap:** A installs the library without the CLI extra (no `mcp` command); B is the TypeScript server package; D is a nonexistent extra — the Inspector comes via `mcp dev`, not an extra. **Lesson:** `seasons/season-03/lessons/03-01-python-sdk-v2-architecture.md` §Install and Toolchain; SDK docs (mcp 2.4.0) `docs_run_index.md` §The `mcp` command.

### Q2 — Correct: A

**Why:** The v2 canonical import is `from mcp.server import MCPServer`. The docs state it outright: the two halves of the SDK have two import paths — `from mcp import Client` and `from mcp.server import MCPServer` — and "there is no `from mcp import MCPServer`." The v1 path `from mcp.server.fastmcp import FastMCP` is gone rather than deprecated; importing it raises `ModuleNotFoundError`. **Trap:** B is the explicitly nonexistent path; C is the v1 path, removed in v2; D never existed in either version. **Lesson:** §The Import Rule; SDK docs `docs_get-started_first-steps.md` §One server, all three (tip box).

### Q3 — Correct: D

**Why:** `MCPServer(...)` describes what your server *is* — name, instructions, lifespan, auth. How it is *served* — `host`, `port`, `stateless_http`, `json_response`, the endpoint paths, `transport_security` — belongs to `run()`. Get it backwards and Python answers before MCP is even involved: `MCPServer("x", port=9000)` is a `TypeError`. The overloads are typed per transport, so the editor tells you which options `stdio` takes and which `streamable-http` takes. **Trap:** A and C invent constraints that don't exist; B is unrelated to the error. **Lesson:** §Transports and `run()`; SDK docs `docs_run_index.md` §`mcp.run()` (warning box) and `docs_whats-new.md` §Transport configuration moved to `run()`.

### Q4 — Correct: B

**Why:** With no argument, `run()` serves the `stdio` transport — the default for local servers, where the host launches your file as a subprocess and speaks over stdin/stdout. `run()` is synchronous and blocks for the life of the server; run it in a terminal and nothing prints and it doesn't return, because it is waiting on stdin for a host to speak first. **Trap:** A requires `transport="streamable-http"`; C — there is no auto-detection; D — `sse` exists but only as an explicit choice for legacy clients, never as a default. **Lesson:** §Transports and `run()`; SDK docs `docs_run_index.md` §stdio.

### Q5 — Correct: A

**Why:** `MCPServer` serves all three primitives, so all three are always declared — the docs' example client sees `{'prompts': {'list_changed': True}, 'resources': {'subscribe': True, 'list_changed': True}, 'tools': {'list_changed': True}}` — handlers or not. `completions` is different: it needs a handler you write, so without one the capability is absent and a well-behaved client won't ask. That is the rule for everything optional: register the thing and the capability appears. **Trap:** B and D apply the optional-capability rule to the three primitives, which are not optional; C invents an always-on completions capability. **Lesson:** §Capability Declaration; SDK docs `docs_get-started_first-steps.md` §Capabilities and `docs_servers_completions.md` §A capability you never declared.

### Q6 — Correct: D

**Why:** v2 implements the `2026-07-28` revision and serves **both** revisions at once: the same `streamable_http_app()` (and the same stdio server) answers a 2025-era client's `initialize` and a 2026-era client's requests with nothing to configure, no flag to flip, and no separate deployment. On the client side, `Client` probes `server/discover` once and falls back to the `initialize` handshake if the server is older. **Trap:** A and B assume era configuration that does not exist; C confuses the legacy `sse` transport (an old *transport*) with the legacy *protocol revision* — they are independent axes. **Lesson:** §Serving Both Protocol Eras; SDK docs `docs_whats-new.md` §The protocol: 2025-11-25 to 2026-07-28.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The five artifacts, and where each lives on the wire:

1. **`tools/list` + `inputSchema`:** the SDK generates a JSON Schema from the function's type hints and publishes it in the tool's `tools/list` entry (`inputSchema` field). It is published at discovery time — it is *not* sent on every call.
2. **`tools/call` dispatch:** the SDK registers and routes the request to your function, validates the arguments against that schema before your code runs, and wraps the return value into a `CallToolResult` (`content` + `structured_content`).
3. **Capability declaration:** `MCPServer` declares `tools`/`resources`/`prompts` (plus optional ones when handlers exist) — in the `initialize` result for a 2025-era client and via `server/discover` for a 2026-era one. You never write it.
4. **Per-request `_meta`:** the SDK reads and writes the per-request `protocolVersion` + `clientCapabilities` metadata and does era detection/negotiation on both ends — the work you did by hand with the pending-request table and `_meta` injection in Season 02.
5. **`resultType`:** the SDK stamps `resultType` on results (e.g. `"complete"` on a rendered prompt or tool result; `InputRequiredResult` for multi-round-trip flows), so you never hand-build the field.

**Grading guide:** 3 pts per artifact (15 total). Each needs the "what the SDK does" plus the wire location; accept `initialize` *or* `server/discover` for capability declaration and either era's answer for where the schema is published (`tools/list`). **Common traps:** claiming the schema travels with each `tools/call` (it doesn't — `tools/call` carries only `name` + `arguments`); claiming capabilities are negotiated per call by the *server* (per-request `_meta` is client→server; the server declares once per discovery). **Lesson:** §The Mapping: What the SDK Writes for You; SDK docs `docs_get-started_first-steps.md` §What you did not write.

### Q8 — Reference answer

- `mcp dev server.py` runs the server under the **MCP Inspector**, which does exactly what a real host does: launches the file as a subprocess and connects over stdio. `--with pkg` / `--with-editable .` add packages to the environment it builds. It needs `npx` on `PATH` because the Inspector is a Node.js app.
- `mcp run server.py` **imports** the file, finds the module-level server object (one named `mcp`, `server`, or `app`; `server.py:bookshop` names any other object), and calls `run()` on it. The only option it forwards is `--transport`; your `if __name__ == "__main__":` block **never executes** here because `mcp run` calls `run()` itself.
- `mcp install server.py` registers the server with **Claude Desktop** — the only host it knows — optionally recording env vars (`-v KEY=VALUE`, `-f .env`); Claude then launches it in its own process.
- The guard exists because everything that loads the server (`mcp dev`, `mcp run`, `mcp install`, your tests) **imports** the file; the guard keeps an import from turning into a running server.

**Grading guide:** 4 pts `dev` (Inspector + subprocess/stdio + npx), 4 pts `run` (import + object-finding + `:` syntax + `__main__` never runs), 4 pts `install` (Claude Desktop + env vars), 3 pts the guard's reason. **Common traps:** "the `__main__` block runs under `mcp run`"; "the Inspector speaks HTTP to your server" (it launches it over stdio); "the guard is for Windows." **Lesson:** §The `mcp` CLI; SDK docs `docs_run_index.md` §The `mcp` command.

### Q9 — Reference answer

- **`stdio`** — the host launches your file as a subprocess and speaks over stdin/stdout; local servers; the default. **`streamable-http`** — a real HTTP server on a port; anything you deploy; defaults are `host` 127.0.0.1, `port` 8000, and endpoint path `/mcp` (`streamable_http_path=`). **`sse`** — the older HTTP transport, superseded by Streamable HTTP in the `2025-03-26` revision; `mcp.run(transport="sse")` still works (own `sse_path=`/`message_path=`) but exists only for clients that haven't moved — don't build anything new on it.
- **stdout is the wire:** while serving, the SDK moves the wire to a private descriptor and diverts output that is *flushed* to stdout (a flushed `print()`, a subprocess writing to inherited stdout) to stderr, where it can't corrupt the stream. Output flushed to stdout *before* serving begins still lands on the wire, and a `print()` that stays buffered until interpreter exit drains onto the protocol stream. The `logging` module is the right tool because its handler flushes each record to stderr as it happens, with level and logger name.

**Grading guide:** 4 pts the three transports with use cases incl. `sse`'s superseded status, 2 pts the three streamable-http defaults, 6 pts the stdout rule (private descriptor + diversion + the two leak paths), 3 pts why `logging` (flushes per record to stderr, labeled). **Common traps:** swapping the default (stdio is the default, not HTTP); quoting port 3001 (that was a doc example with explicit `port=`; the default is 8000); claiming the SDK diverts *all* stdout always (only while serving, only what is flushed). **Lesson:** §Transports and `run()`; SDK docs `docs_run_index.md` §Pick a transport, §stdio, §Streamable HTTP.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** Nothing prints and the process does not return. `mcp.run()` with no argument serves the **stdio** transport (the default); `run()` is synchronous and blocks for the life of the server, and a stdio server waits on stdin for a host to speak first. There is no port — the host writes requests to this process's stdin and reads responses from its stdout.

**(b)** The client sent `{}`, and `env` has a default (`"prod"`), so the SDK applies the default exactly as Python would — `env == "prod"`; a parameter with a default is optional, so the call is valid. The tool returns `42`, so the calling model reads the text `"42"` (`result.content` is `[TextContent(text="42")]`; and because the return annotation is `int`, `structured_content` is `{"result": 42}` for the application). The `print` line lands on **stderr**: while serving, stdout is the wire — the SDK moves the wire to a private descriptor and diverts output that is flushed to stdout to stderr, so it can't corrupt the stream. The `logging` module is still the right tool (each record flushed, labeled, filterable), but this particular line does not reach the wire.

**(c)** `run()` sits under the guard because everything that loads the server **imports** this file rather than executing it — at minimum: (1) `mcp dev`, (2) `mcp run`, (3) `mcp install`, and (4) tests using `Client(mcp)` in-process. Without the guard, an import would call `mcp.run()` — a plain `import server` would hang waiting on stdin (or grab a port under HTTP), breaking the Inspector, `mcp run`'s own `run()` call, and every test.

**Grading guide:** (a) 8 pts — transport named as stdio/default, blocking/waiting-on-stdin, no port. (b) 9 pts — `env="prod"` via the default rule (3), model reads `"42"` with the content/structured split (3), print goes to stderr via the divert rule (3). (c) 8 pts — the import-not-execute reason (4) and three concrete importers (4). **Common traps:** "the print corrupts the JSON-RPC stream" (it is diverted while serving; the real dangers are pre-serving output and buffered-at-exit output); "the model receives the number 42" (the model reads text — the *application* gets the typed `{"result": 42}`); "the guard is style, not function" (it is load-bearing for `mcp dev`/`mcp run`/`mcp install`/tests). **Lesson:** `seasons/season-03/lessons/03-01-python-sdk-v2-architecture.md` §Transports and `run()`, §The `mcp` CLI; SDK docs `docs_run_index.md` §stdio, §The `mcp` command.

---
*End of answer key.*
