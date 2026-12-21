# Season 03 — Exercise 03-11: Testing, Debugging, Inspector, and Conformance

**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md`
**Est. total time:** 4.5–6 hours
**Stack:** Python 3.12, `mcp` 2.4.0 with the `cli` extra, pytest, anyio, `inline-snapshot` (optional), `opentelemetry-sdk` (one exercise); Node/npx for the MCP Inspector. No paid APIs.

Record the pinned version in your `pyproject.toml` / `requirements.txt` and in
a `README.md`, per the Season 03 lab rules.

---

## Exercise 1: The SDK-native suite (45–60 min)

**Statement.** Build the test module from §9.1 of the lesson against your own
Season 03 server (or the lesson's ops server): fixtures, full-result
assertions, the crash/tool-error split, `caplog`, and one era-pinned test.

**Acceptance criteria:**

1. `anyio_backend` and a yielding `client` fixture using
   `Client(mcp, raise_exceptions=True)`; every test gets a fresh in-process
   connection.
2. One full-result snapshot test: null out `result.meta` first (the SDK's
   own doc tests do this — the `_meta` server identity stamp is not what
   the test is about), then assert the whole `CallToolResult`.
3. One tool-error test (`is_error=True`, message in `content[0].text`,
   `structured_content is None`) and one protocol-error test
   (`pytest.raises(MCPError)`).
4. One crash test: client sees exactly `Error executing tool <name>`;
   `caplog` at `ERROR` contains the traceback.
5. One schema-rejection test: a wrong-typed argument is rejected before
   the handler runs — assert the message names the argument and that a
   counter inside the tool did not increment.
6. One `mode="legacy"` test exercising push-style elicitation (or sampling),
   with the callback registered and `raise_exceptions=True` **dropped**.

**Hints.** Imports: `from mcp import Client, MCPError`; `from mcp.types
import CallToolResult, TextContent, ElicitResult`. For the era-pinned test,
remember the docs' warning: on a legacy connection the flag "re-raises the
failure inside the server task instead of in your test."

---

## Exercise 2: The scripted conversation — fake model, real stack (45 min)

**Statement.** Port Season 01's `FakeOllamaClient` pattern (see
`seasons/season-01/season-project/ops-assistant/tests/test_agent_loop.py`)
onto a real `Client`: a `FakeModel` whose script is a list of tool calls,
driving a real in-process connection, recording a conversation ledger.

**Acceptance criteria:**

1. `FakeModel.next_action(tools, last_result)` returns the next
   `(tool_name, args)` from the script, or `None` when the model is done.
2. `run_conversation(model, client)` lists tools once, loops until the
   model is done, and appends to the ledger: tool, args, `is_error`, first
   content block's text.
3. A recovery test: script `[bad_call, good_call]`; assert the first ledger
   entry is a readable tool error and the second is the corrected success —
   the conversation that proves 03-09's error taxonomy works for a model.
4. A regression test for the classic bug: write a deliberately broken tool
   that *returns* an error message as a normal string (`is_error=False`);
   assert your ledger-based test catches it (the entry claims success —
   which your test should flag as the bug it is, e.g. by asserting
   `is_error is True` and failing).
5. The whole test file runs in under 2 seconds (in-process, no sleeps).

**Hints.** The ledger is Season 01's `fake.requests`, upgraded: it now
records real `CallToolResult`s from a real server, so your assertions
cover schema derivation, validation, and error shapes too. The model is
the only fake left.

---

## Exercise 3: The scripted transport — a lying peer, SDK-style (60–75 min)

**Statement.** Build the `ScriptedServerTransport` from §9.3 (the SDK
equivalent of Season 02's `_ScriptedServer` in
`seasons/season-02/season-project/raw-mcp/tests/test_client.py`) and use it
to reproduce two client-side wire failures deterministically.

**Requirements:**

- An async context manager yielding a `(read, write)` pair of message
  streams (anyio memory object streams) — the documented `Transport`
  shape: "any async context manager that yields a `(read, write)` pair of
  message streams."
- The test side writes scripted server frames; the transport records every
  frame the client sends (`sent`).
- The client under test pins `mode="2026-07-28"` so no era probe is
  expected (or your script answers the probe).

**Acceptance criteria:**

1. **Out-of-order responses** (the Raw MCP suite's classic): two
   `list_tools` requests in flight; the script answers id 2 first, then
   id 1. Assert each `await` resolved with its own result (the
   pending-request machinery works), and that `transport.sent` recorded
   both requests with distinct ids.
2. **Dropped stream mid-call**: the script sends nothing after the
   request; cancel or close the stream; assert the client raises the
   documented failure class (`ConnectionClosedError` on a stream-backed
   transport) rather than hanging.
3. **A lying result**: the script answers `tools/list` with a result
   missing a required field for the negotiated version; assert the
   client's inbound validation raises (`pydantic.ValidationError`) —
   "expect to be the one who finds them."
4. **A valid-frame control test**: the same transport answering correctly
   proves the harness itself is sound.
5. Every scripted frame is valid JSON-RPC for `2026-07-28` — a comment in
   the file cites the inbound-validation rule as the reason.

**Hints.** Write frames as dicts and let the client's stream layer handle
serialization exactly as the real transports do; do not pre-serialize
strings unless your harness requires it. For the drop test, closing the
write stream from the test side is the simplest deterministic drop.

---

## Exercise 4: The CI pipeline + spans (60 min)

**Statement.** Wire the full §8 pipeline for your server and add span
assertions using an in-memory OpenTelemetry exporter.

**Deliverables (a `Makefile` plus test files):**

```make
test:      ; pytest -q                          # in-process + scripted suites
smoke:     ; python scripts/stdio_smoke.py      # spawn the real binary
inspect:   ; npx @modelcontextprotocol/inspector --cli \
             uv run server.py --method tools/list
dev:       ; uv run mcp dev server.py
```

**Acceptance criteria:**

1. `make test` runs both suites from Exercises 1–3, green, under 30 s.
2. `make smoke` spawns your server as a stdio child (the *packaged*
   command a host would run), performs a real handshake, calls one tool,
   and exits 0 — the Raw MCP suite's stdio smoke pattern, kept.
3. `make inspect` runs the Inspector's `--cli` mode against the same
   command and prints the tool list; it fails loudly if the server cannot
   start or negotiate.
4. A span test with an in-memory exporter: one `tools/call <name>` span
   per call, with `gen_ai.operation.name == "execute_tool"`,
   `gen_ai.tool.name` set, and `mcp.protocol.version` present; an
   `is_error=True` result sets the span status to error. No server code
   changes (the spans are on by default).
5. `pytest.ini`/`pyproject.toml` sets
   `filterwarnings = ["error::mcp.MCPDeprecationWarning"]`, and a test
   proves the gate: a tool that calls `ctx.info()` fails the suite.

**Hints.** For the exporter fixture: `opentelemetry-sdk`'s
`InMemorySpanExporter` plus a `SimpleSpanProcessor` on a
`TracerProvider` — the docs' promise is "your server code does not change.
Not one line." The deprecation gate is one line of pytest configuration;
the docs call it "a free regression test."

---

## Exercise 5: DEBUG — four broken deployments (45–60 min)

**Debugging exercise.** Each scenario below is a real deployment failure
with its exact client-visible message. Diagnose the root cause, cite the
doc sentence that explains it, and give the fix. Reproduce at least two of
them locally.

**Scenario A.** A Streamable HTTP server deployed behind
`mcp.example.com` refuses every request. `curl` returns:

```text
HTTP/1.1 421 Misdirected Request
Invalid Host header
```

The MCP client sees only a generic transport error.

**Scenario B.** A client connecting to `https://mcp.example.com/mcp`
fails with:

```text
MCPError: Redirect to http://mcp.example.com/mcp/ not followed: it would
downgrade this HTTPS endpoint to plain HTTP.
```

**Scenario C.** A server mounted into an existing FastAPI app starts
fine, routes resolve, and the first request to `/mcp` fails with:

```text
RuntimeError: Task group is not initialized. Make sure to use run().
```

**Scenario D.** A client calls a tool that needs user input and the whole
call dies with:

```text
MCPError: Elicitation not supported
```

even though the developer "registered the handler" — in the server.

**Acceptance criteria:**

1. **A**: identify the DNS-rebinding protection default ("localhost only
   until you say otherwise"), the reason the client can't see the cause
   ("a `421` is a plain-text HTTP response... the hostname it didn't like
   appears only in the **server's** log"), and the fix
   (`transport_security=TransportSecuritySettings(allowed_hosts=[...])`).
   Reproduce locally by serving behind a non-localhost `Host` header.
2. **B**: identify the TLS-terminating-proxy misconfiguration and the
   two-sided fix (server: `--proxy-headers --forwarded-allow-ips=...`;
   client: configure the exact final URL).
3. **C**: identify the mounted-lifespan rule ("a mounted sub-application's
   lifespan never runs... Whichever app sits at the top of your ASGI
   stack must enter `mcp.session_manager.run()` in its own lifespan") and
   write the corrected FastAPI lifespan.
4. **D**: identify the capability rule — registering a *client* callback
   is the declaration; a server-side handler is not — and the fix
   (`elicitation_callback=` on the `Client`, or `mode="legacy"` for
   push-style flow). Explain why the error is a protocol error the model
   cannot read.

**Hints.** All four messages appear in the lesson's §4.9 table with their
doc sources. The exercise's value is the *diagnosis path* (which log,
which side, which layer), not memorizing fixes.

---

## Exercise 6: DESIGN — the test strategy for three hosts (30–45 min)

**Design exercise.** You must ship one MCP server to three different
hosts: (1) Claude Desktop (stdio, local), (2) an IDE extension (stdio,
local, packaged binary), (3) a team gateway (Streamable HTTP, behind a
reverse proxy with TLS termination). Write the test strategy (markdown,
in your repo).

**Required content:**

1. **The test matrix**: for each host, which layers of the §8 pipeline
   apply, and what each host adds that the others don't (subprocess
   lifecycle for 1–2; Host allowlist, redirects, CORS, proxy headers for
   3).
2. **What in-process tests cannot catch** for each host — cite the
   transport docs' "the call still goes through the real protocol layer"
   sentence and enumerate what it deliberately excludes (framing,
   headers, redirects, SSE parsing).
3. **The smoke-test commands**: the exact packaged command each host
   config runs, and why the smoke test must spawn *that* command (the
   lesson's "testing the dev command instead of the packaged command"
   mistake).
4. **Conformance gates**: where the Inspector `--cli` step runs in CI,
   and what it proves that the in-process suite doesn't.
5. **A risk register**: three failure modes specific to host 3 (the
   `421` wall, the redirect downgrade, the mounted-lifespan trap), each
   with its detection (which test or which log line) and prevention.

**Acceptance criteria:**

1. The matrix names concrete tests, not aspirations ("a stdio smoke test
   spawning `uv run server.py` with a 2-second startup timeout").
2. At least four doc citations, including the in-process sentence, the
   `421` diagnosis, and the mounted-lifespan warning.
3. The strategy states what you will *not* test, and why (e.g., "no
   load testing in this pipeline — 03-09's failure-injection harness
   owns that").
4. A one-paragraph "definition of shipped": the exact green pipeline that
   gates a release.

**Hints.** The lesson's §10 scenarios 2–3 and §4.9 table are your risk
register's raw material. The best strategies are honest about the layers
they skip and why that's acceptable.
