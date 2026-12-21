# Answer Key — Quiz 03-09

**Chapter:** 03-09 Errors, Timeouts, Retries, and Cancellation · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md`
**SDK pin:** Python `mcp` 2.4.0 (PyPI, verified 2026-12-21) · **Docs:** `py/docs_client_index.md`, `docs_servers_handling-errors.md`, `docs_handlers_cancellation.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** A tool that raises does **not** raise in your client: "it comes back as an ordinary result with `is_error=True`," the `ToolError`'s message (prefixed with the tool name) in `content`, and `structured_content` as `None`. "A tool error is part of the conversation, not a crash." **Traps:** A confuses tool errors with protocol errors — `MCPError` raises only when the server answers with a JSON-RPC error; C and D invent consequences the docs rule out (the client stays usable after a timeout, and nothing reconstructs it here).
**Lesson:** `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md` §4.2 The same taxonomy, client-side.

### Q2 — Correct: D

**Why:** "A `Client` method raises `MCPError` when the server answers with a JSON-RPC **error** instead of a result." Examples from the docs: a resource read rejected with `-32602`, and an elicitation request refused with `-32600` because the client never declared the capability. **Traps:** A is the classic misconception — even `call_tool("does_not_exist", {})` returns an `is_error=True` result ("Unknown tool: does_not_exist"), it does not raise; B describes `ConnectionClosedError`, a separate class; C inverts the default (no limit).
**Lesson:** `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md` §4.2 The same taxonomy, client-side.

### Q3 — Correct: A

**Why:** "By default a call has **no time limit**." `read_timeout_seconds` on the `Client` sets how long each request waits for its response; the same keyword on one `call_tool` replaces that limit for a single call. When time runs out the call raises `RequestTimeoutError` and the client remains usable. **Traps:** B invents a fixed default — the 300-second figure is the *HTTP client's* own read timeout, which resets whenever the server sends data; C is explicitly false — "progress notifications don't reset the timeout, so set it long enough for the whole call"; D contradicts the per-call override.
**Lesson:** `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md` §4.3 Timeouts.

### Q4 — Correct: C

**Why:** "On a timeout the client also cancels the request, but the tool may finish anyway, so be careful about retrying one that changes something" — and the error-surface page repeats: "The tool may have run even if you got no response. Only retry a call that is safe to repeat." A provisioning call is not safe to repeat: the retry can create a second resource. **Traps:** A and D both deny the documented behavior (no discard, no dedup by id); B is meaningless — descriptions have no effect on retry safety.
**Lesson:** `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md` §4.4 Retries: the 01-06 pattern, and when not to.

### Q5 — Correct: B

**Why:** Annotations are "behavioural **hints** for the client" — `read_only_hint`, `open_world_hint`, and for writing tools `destructive_hint` and `idempotent_hint`. "A well-behaved client uses them to decide things like 'do I need to ask the user before running this?' ... They are hints, not security. Never rely on a client honouring them." **Traps:** A promotes hints to enforcement, which the docs explicitly reject; C confuses them with `ttlMs` caching hints; D — they are optional, not required.
**Lesson:** `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md` §4.4 Retries: the 01-06 pattern, and when not to (annotations as retry-policy input).

### Q6 — Correct: D

**Why:** "A plain `def` tool runs in a thread, and nothing can interrupt a thread from outside. The tool has to ask" — `anyio.from_thread.check_cancelled()` does nothing while the call is live and raises once it has been cancelled; call it between units of work. "A `def` tool that never asks runs to the end, and its result is thrown away." **Traps:** A and B invent thread interruption that does not exist; C reverses the result-discard rule.
**Lesson:** `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md` §4.5 Cancellation: what the server sees.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

(1) **Tool error**: the tool body raised `ToolError` (or any exception) but the JSON-RPC request succeeded. Your code observes a normal `CallToolResult` with `is_error=True`, the message in `content` (fully for `ToolError`, only "Error executing tool <name>" for other exceptions), and `structured_content` as `None`. Handling: treat it as a conversation turn — read `content`, decide whether the caller (model or user) can self-correct; nothing raises. (2) **Protocol error**: the server answered with a JSON-RPC error object instead of a result — bad params (`-32602`), a refused server request (elicitation not supported, `-32600`), an unknown method. Your code observes a raised `MCPError` carrying `code`, `message`, `data`. Handling: host-level logic — no result exists, so nothing downstream can proceed; log and surface it. (3) **Transport errors**: `RequestTimeoutError` (`read_timeout_seconds` ran out; the client stays usable), `ConnectionClosedError` (stdio server exited or stream ended; optionally raised per call with `keep_open_on_network_error=True`), `SessionNotFoundError` (a 2025-era session vanished — leave the `async with` block and construct a new `Client`). All three are subclasses of `MCPError`, so catch them *before* `MCPError`. Check the exception's class, not `error.code`, because "a server can use the same codes for its own errors, and those arrive as a plain `MCPError`."

**Grading guide:** 3 pts per surface (wire event + observation + handling); 3 pts the subclass order and the class-not-code rule; 3 pts for naming all three transport classes with their meanings.
**Common traps:** retrying or raising on `is_error` results; catching `MCPError` first; branching on `-32602` to detect timeouts.
**Lesson:** `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md` §4.1 The three failure modes, server-side; §4.2 The same taxonomy, client-side.

### Q8 — Reference answer

Backoff: after each retryable failure, wait `base × 2^attempt` (exponential) **plus random jitter** — jitter desynchronizes concurrent callers so a recovering server is not hit by a synchronized thundering herd on every retry tick. Retryable: transport-level failures (`ConnectionClosedError`, network errors) and timeouts on calls that are safe to repeat. The dangerous case is the non-idempotent tool: on a timeout "the tool may finish anyway" — the server may have completed the work while your response was lost, so a blind retry re-executes a provisioning or a write. Two sound strategies: make the operation idempotent server-side (a client-supplied idempotency key the server recognizes, or a create-or-get-by-name tool), or verify state first — call a read-only companion (`describe_vm`) and only re-run the write if nothing was created. Annotations feed the policy: `read_only_hint=True` and `idempotent_hint=True` mark calls that are cheap to retry; `destructive_hint=True` calls should be retried only with human-visible escalation. Annotations are hints, so a hardened policy also needs its own allow-list. A circuit breaker wraps all of it: after N consecutive failures on one server the breaker opens and calls fail fast without touching the network; after a cool-down a half-open probe lets one trial call through; success closes the breaker again. It stops a client from hammering a server that is already down, keeps your own latency bounded, and composes with backoff — the breaker trips while individual calls still back off.

**Grading guide:** 3 pts backoff formula + why jitter; 3 pts retryable vs non-retryable with the "tool may have run" reason; 3 pts the two idempotency strategies; 2 pts annotations as input (and hints-not-security); 4 pts circuit breaker states and purpose.
**Common traps:** jitter-free backoff; "retry everything with backoff"; treating annotations as security.
**Lesson:** `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md` §4.4 Retries: the 01-06 pattern, and when not to; §4.6 Circuit breakers.

### Q9 — Reference answer

When the client gives up, the SDK **cancels the handler**: the `await` it is waiting on raises, the function unwinds, and nothing it returns is sent. For an `async def` tool, cleanup goes in a `finally` — it runs whether the tool returned, raised, or was cancelled, and a `finally` lets the cancellation keep travelling once cleanup is done (an `except` would swallow it). Cleanup that must `await` (releasing a hold, closing a connection) needs shielding: in a cancelled handler every further `await` raises too, so `release_hold` would die at its first line — wrap it in `anyio.move_on_after(seconds, shield=True)`, and give the shield a time limit since nothing can cancel a shielded block. A plain `def` tool runs in a thread and cannot be interrupted from outside: it must call `anyio.from_thread.check_cancelled()` between units of work (raises once cancelled; no-op while live), with a plain `finally` for cleanup — nothing in a thread awaits, so no shield is needed; a tool that never asks runs to the end and its result is thrown away. Two server options keep the news from your handler: `json_response=True` on a `2026-07-28` connection, and `stateless_http=True` on a legacy one — there the handler runs to the end whatever the client did. On modern connections, `json_cancel_on_disconnect=True` restores cancellation while keeping JSON responses.

**Grading guide:** 3 pts the cancellation mechanism (await raises, unwinds, nothing sent); 3 pts `finally` + shielded awaiting cleanup with the time limit; 3 pts the thread story (`check_cancelled` between units, no shield, result discarded); 3 pts the two switches and the restoring flag; 3 pts correctness of the era mapping (json_response→modern, stateless_http→legacy).
**Common traps:** `except` instead of `finally`; unshielded awaiting cleanup; mixing up which flag applies to which era.
**Lesson:** `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md` §4.5 Cancellation: what the server sees.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** When the timeout fired, the client cancelled the request — but `provision_vm` "may finish anyway": the server-side handler can run to completion, creating the VM, while the client saw only `RequestTimeoutError`. The retry loop then calls `provision_vm` again with the same name, which can create a second VM (double provisioning, double billing). The wrapper should instead: (1) fail fast — surface the timeout to the operator and stop, because the outcome is unknown; or (2) verify before re-running — call the read-only `describe_vm(name)` and re-run `provision_vm` only if no VM exists (an even better fix is server-side idempotency: make `provision_vm` create-or-get by name, so retries are safe by construction). Also note that progress notifications do not reset the timeout, so a longer `read_timeout_seconds` on this one call is the complementary fix for genuinely slow provisioning.

**(b)** `RequestTimeoutError` is a subclass of `MCPError`. Python matches `except` clauses in order, so the `RequestTimeoutError` clause must come first, as it does. If the clauses were swapped, the `except MCPError` clause would catch the timeout first — the retry branch would never run, and every timeout would propagate as a fatal `MCPError` (the `except MCPError: raise` clause would be unreachable for timeouts).

**(c)** `is_error=True` means the **tool ran** and reported a failure as a result: the JSON-RPC request succeeded, the tool body raised `ToolError` (or another exception), and the SDK converted it into a `CallToolResult` — that is why nothing raised inside `call_tool`; the message sits in `content`, where the model (or caller) can read and react to it. Not retrying is right: the tool already executed once, its message may say exactly what to fix, and a retry re-executes a call whose outcome is known-failed rather than unknown — the wrapper's job is to carry that message to the caller, not to re-run the tool.

**Grading guide:** (a) 10 pts — the tool-may-finish-anyway mechanism (3), the double-provision consequence (2), and two sound strategies (2 each; accept fail-fast, verify-first, or server-side idempotency); (b) 8 pts — the subclass relationship (4) and the order-of-matching consequence (4); (c) 7 pts — tool-ran semantics (3), why nothing raises (2), why no retry (2).
**Common traps:** "timeouts are always safe to retry"; "is_error means the transport failed"; putting `except MCPError` first "because it's more general."
**Lesson:** `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md` §4.2 The same taxonomy, client-side; §4.4 Retries: the 01-06 pattern, and when not to; §4.3 Timeouts.
