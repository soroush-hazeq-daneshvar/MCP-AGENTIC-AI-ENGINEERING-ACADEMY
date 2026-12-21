# Season 03 — Exercise 03-09: Errors, Timeouts, Retries, and Cancellation

**Lesson:** `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md`
**Est. total time:** 4.5–6 hours
**Stack:** Python 3.12, `mcp` 2.4.0, pytest, anyio. No paid APIs; all failure
injection is local (sleeps, killed subprocesses, closed streams).

Record the pinned version in your `pyproject.toml` / `requirements.txt` and in
a `README.md`, per the Season 03 lab rules.

---

## Exercise 1: The three failure modes, pinned by tests (45 min)

**Statement.** Build the `errors_server.py` from §9.1 of the lesson (a
ticket-lookup domain is fine, or adapt to your Season 03 project) and write
tests that pin each failure mode's *wire shape* using the in-process
`Client(mcp)`.

**Acceptance criteria:**

1. `get_ticket` with an unknown id returns `is_error=True`, the message in
   `result.content[0].text`, and `structured_content=None`. Nothing raises.
2. `escalate_all` without the required role raises `MCPError` on the client
   (use `pytest.raises`), and the raised error's message contains your text
   (it is forwarded verbatim).
3. `fragile` (the deliberately crashy tool) returns `is_error=True` with
   exactly `Error executing tool fragile` — the sanitized form — and
   `pytest caplog` shows the server logged the real traceback at `ERROR`.
4. `ticket_resource` with an unknown id produces the protocol's
   `-32602`-shaped error with the requested URI in `data` (assert on the
   raised `MCPError`'s fields).
5. A schema-rejection test: call `get_ticket` with `{"ticket_id": 123}` and
   show the SDK rejected it before your function ran — the result is
   `is_error=True` naming the argument and the rule, and a counter inside
   the tool proves the body never executed.

**Hints.** Imports: `from mcp import MCPError`;
`from mcp.server.mcpserver.exceptions import ToolError, ResourceError,
ResourceNotFoundError`; error-code constants from `mcp.types`. In-process
tests use `Client(mcp, raise_exceptions=True)` — but note that flag does
*not* hand a failing tool's exception back: "by the time that flag could
act, your exception is already the `is_error=True` result. Assert on the
result."

---

## Exercise 2: The resilience layer — backoff, jitter, breaker (60–75 min)

**Statement.** Implement `call_with_resilience` from §9.2 and drive it against
a *flaky test server* whose tool fails N times with a chosen failure class
before succeeding.

**Starter sketch:**

```python
@dataclass
class FlakyTool:
    fail_times: int
    failure: str = "timeout"   # "timeout" | "connection" | "mcperror"

@mcp.tool()
async def flaky_op(key: str, ctx: Context) -> str:
    state = FLAKY_STATE[key]
    if state.remaining_failures > 0:
        state.remaining_failures -= 1
        if state.failure == "timeout":
            await anyio.sleep(30)          # exceeds the client budget
        elif state.failure == "connection":
            os._exit(1)                    # stdio child dies mid-call
        else:
            raise MCPError(INVALID_PARAMS, "synthetic protocol error")
    return "ok"
```

**Acceptance criteria:**

1. With `failure="timeout"`, `idempotent=True`, and a `read_timeout_seconds`
   of 0.2 on the call: the wrapper retries, the second attempt succeeds, and
   the recorded sleep schedule matches full jitter — `U(0, min(cap,
   base * 2**attempt))` — with the RNG injected and seeded for determinism.
2. With `idempotent=False`, the first `RequestTimeoutError` surfaces
   immediately: no sleep, no second attempt (assert the server saw exactly
   one call).
3. With `failure="mcperror"`, the `MCPError` raises on the first attempt
   with no retry, and the breaker records a failure.
4. With `failure="connection"` (dying subprocess): the client's `async with`
   exits with the documented error; document in a comment which exception
   shape you observe (`ConnectionClosedError` or the `ExceptionGroup` path)
   and how `keep_open_on_network_error=True` would change it.
5. The circuit breaker: drive 5 consecutive timeout failures with
   `idempotent=True` and `max_attempts=1`; assert `CircuitOpenError` on the
   next call with *no* server traffic; advance a fake clock past
   `cooldown_seconds`; assert the half-open probe passes one call and
   closes the breaker on success.
6. A test proves tool errors are **not** retried: a tool returning
   `is_error=True` on first call goes through the wrapper once and comes
   back as the result.

**Hints.** Inject both `sleep` and a clock into the wrapper (the lesson's
signature has `sleep=random.uniform`). For the dying-subprocess case you
need a real stdio launch: `Client(StdioServerParameters(command=sys.executable,
args=["-m", "your_flaky_server"]))`. The docs: "a stdio server exited... before
the response arrived" is `ConnectionClosedError` territory, but connect-time
failure raises from the `async with` block.

---

## Exercise 3: Cancellation semantics, end to end (60 min)

**Statement.** Build the `cancellation_server.py` from §9.3 and prove the
three cancellation behaviors: shielded cleanup in `async def`, cooperative
polling in `def`, and the `json_response` trap.

**Acceptance criteria:**

1. `run_batch` (async, with a `finally` that awaits inside
   `anyio.move_on_after(5, shield=True)`): cancel the client task mid-batch
   (`anyio.move_on_after` around the `call_tool`); assert the hold was released
   (the `finally` ran) and that the cleanup *awaited* (use a flag set after
   the await, not before).
2. `crunch_numbers` (plain `def`, calling `from_thread.check_cancelled()`
   between chunks): cancel mid-run; assert the tool stopped early (a
   progress counter inside the tool shows fewer chunks processed than the
   total) and the client saw no result.
3. A control tool *without* `check_cancelled()`: show it runs to completion
   even when cancelled ("its result is thrown away") — and measure how long
   that took, to make the cost visible.
4. Serve the same server over Streamable HTTP with `json_response=True` and
   demonstrate that a client disconnect does NOT cancel the running handler
   (the handler's completion flag still flips). Then add
   `json_cancel_on_disconnect=True` and show it does.
5. Progress interplay: a tool that reports progress every second for 20
   seconds, called with `read_timeout_seconds=5`, times out despite the
   progress stream — proving "Progress notifications don't reset the
   timeout."

**Hints.** For step 4 you need a real HTTP round trip:
`mcp.run(transport="streamable-http")` in one process, a `Client(url)` in
the test; disconnect by cancelling the call task. The docs' exact words for
the trap: "`json_response=True` on a `2026-07-28` connection, and
`stateless_http=True` on a legacy one... There the handler runs to the end
whatever the client did."

---

## Exercise 4: DEBUG — the retry loop that doubles refunds (45 min)

**Debugging exercise.** The following production code has five bugs. Each
violates a documented rule from the lesson. Reproduce, explain, fix.

```python
async def safe_refund(client, order_id: str) -> str:
    """Refund an order, 'safely'."""
    for attempt in range(5):
        try:
            result = await client.call_tool("refund", {"order_id": order_id})
            return result.structured_content["message"]
        except MCPError as e:
            if e.code == -32603:                       # Bug 1
                continue                                # retry protocol error
            raise
        except RequestTimeoutError:
            continue                                    # Bug 2: non-idempotent retry
        except Exception:                               # Bug 3: catch-all
            continue
        finally:
            await client.call_tool("audit_log",         # Bug 4: extra call per attempt
                                   {"event": "refund_attempt"})
    return "refund failed"                              # Bug 5: silent success-shaped string


async def get_status(client, order_id: str) -> str:
    result = await client.call_tool("status", {"order_id": order_id})
    return result.content[0].text                        # Bug 3a: no isinstance, no is_error check
```

**Acceptance criteria (per bug):**

1. **Bug 1** — explain why retrying a protocol error is a loop with extra
   steps ("the same arguments will fail again"); classify which `MCPError`s
   (if any) your policy retries, and make the code match the policy.
2. **Bug 2** — quote "The tool may have run even if you got no response.
   Only retry a call that is safe to repeat"; make idempotency a parameter
   and refuse to retry when it is false. Show with the flaky server that a
   timed-out `refund` may have executed (the server's audit log has the
   refund even though the client retried).
3. **Bug 3 / 3a** — replace the catch-all with class-based handling
   (`RequestTimeoutError`, `ConnectionClosedError`, then `MCPError`); in
   `get_status`, check `is_error` first and narrow `content[0]` with
   `isinstance(block, TextContent)` before reading `.text`.
4. **Bug 4** — the `finally` runs on *every* loop iteration (including
   successes), tripling audit traffic; move the audit out of the retry loop
   or make it conditional on the outcome.
5. **Bug 5** — `"refund failed"` as a returned string is a success-shaped
   lie (callers can't distinguish it from a real result); raise or return a
   typed failure instead.

**Hints.** Every bug maps to one sentence in the lesson's §4.4 table or
§11 list. The flaky server from Exercise 2 is your reproduction rig.

---

## Exercise 5: DESIGN — the retry & breaker policy for five tools (45–60 min)

**Design exercise.** Write a policy document (markdown, in your repo) for
the following tools, then implement it as a configuration table consumed by
your `call_with_resilience` wrapper, and prove it with failure-injection
tests.

| Tool | Behavior | Notes |
|---|---|---|
| `list_deployments` | read-only list | fast, cacheable |
| `restart_service` | mutating, slow (10–90 s) | occasionally exceeds 30 s |
| `apply_migration` | mutating, *dangerous if duplicated* | runs 1–5 min |
| `fetch_logs` | read-only, hits a flaky log store | connection resets weekly |
| `provision_tenant` | mutating, creates external resources | calls a vendor API |

**Acceptance criteria:**

1. For each tool, the policy specifies: idempotent (yes/no), retry attempts,
   backoff base/cap, per-call `read_timeout_seconds`, and whether breaker
   failures count for it.
2. `apply_migration` must never be auto-retried; the policy must state the
   *correct* recovery path (a status-check tool the model can call — name
   it and add it to your server).
3. `restart_service` gets a per-call timeout above its worst case (90 s+)
   — and the doc explains why progress reports don't extend the budget.
4. `fetch_logs` gets retries with full jitter + breaker; the
   failure-injection test proves the schedule and the trip.
5. `provision_tenant` uses the tasks extension or an idempotency key
   (server-minted handle) so that a retry after a timeout cannot create two
   tenants; describe the mechanism (a `provision_status` tool keyed by the
   handle is acceptable).
6. The doc cites the lesson/docs at least four times, including "Only retry
   a call that is safe to repeat" and the breaker's failure-classification
   input.

**Hints.** The policy table is data, not code — your wrapper reads it.
For `provision_tenant`, the Season 02 tasks extension and 03-10's
server-minted handles are the two sanctioned mechanisms; a client-side
"just don't retry" is necessary but not sufficient, because the *model* may
retry semantically.

---

## Exercise 6: Bonus — failure-injection harness (advanced, 45 min)

**Statement.** Generalize Exercises 2–3 into a reusable pytest harness
(`failure_lab.py`) that can inject: slow tools, dying subprocesses, dropped
HTTP streams, lying `structured_content`, and cancelled calls — each as a
fixture other test files can request.

**Acceptance criteria:**

1. `@pytest.fixture def slow_tool(seconds)` — registers a tool that sleeps;
   parameterizable duration.
2. `@pytest.fixture def dying_server()` — a stdio child that exits on the
   Nth call; yields the `StdioServerParameters` for a client.
3. `@pytest.fixture def lying_server()` — a tool whose `structured_content`
   violates its declared `output_schema`; the client's `RuntimeError` is
   asserted.
4. `@pytest.fixture def cancellable_call()` — a context manager that starts
   a call and cancels it after a delay.
5. A `test_failure_lab.py` that uses all four fixtures in one file,
   demonstrating each typed exception class from the lesson.
6. The harness runs the whole suite in under 30 seconds (no real sleeps over
   0.5 s except where a test explicitly measures a timeout).

**Hints.** Fixtures that register tools on a shared `MCPServer` need unique
tool names per test — use a counter. For the dropped-stream case, a
`streamable_http_client(url, ...)` transport whose underlying connection you
close from the test is enough; you do not need to kill uvicorn.
