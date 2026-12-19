# Answer Key — Season 01 Final Examination

> Instructor material. Cross-referenced to `assessments/season-01/exam-season-01.md` by section and question number.
> Lesson pointers use `seasons/season-01/lessons/lesson-01-0N.md` (chapter number N); section numbers refer to that chapter's sections (topic in parentheses).
> Ollama API facts are the verified-2026-12-19 behaviors used throughout the season.

---

## Section A — Conceptual Knowledge (20 × 1 pt)

| # | Correct | Area | Pointer |
|---|---|---|---|
| A1 | B | Protocols | 01-01-protocols-apis-and-system-boundaries §1 |
| A2 | C | Protocols | 01-01-protocols-apis-and-system-boundaries §2 |
| A3 | B | JSON/Schema | 01-02-json-and-json-schema §1 |
| A4 | C | JSON/Schema | 01-02-json-and-json-schema §3 |
| A5 | A | JSON-RPC | 01-03-json-rpc-2-0 §2 |
| A6 | D | JSON-RPC | 01-03-json-rpc-2-0 §4 |
| A7 | B | HTTP | 01-04-http-and-transport-fundamentals §2 |
| A8 | A | HTTP | 01-04-http-and-transport-fundamentals §2 |
| A9 | C | Concurrency | 01-05-concurrency-and-async-models §1 |
| A10 | B | Concurrency | 01-05-concurrency-and-async-models §2 |
| A11 | C | asyncio | 01-06-python-asyncio-engineering §2 |
| A12 | D | asyncio | 01-06-python-asyncio-engineering §4 |
| A13 | B | TS/Node | 01-07-typescript-nodejs-async §2 |
| A14 | C | TS/Node | 01-07-typescript-nodejs-async §1 |
| A15 | B | Rust | 01-08-rust-foundations-and-async-tokio §2 |
| A16 | A | Rust | 01-08-rust-foundations-and-async-tokio §1 |
| A17 | C | ML/DL | 01-09-ai-ml-deep-learning-foundations §3 |
| A18 | B | ML/DL | 01-10-neural-networks-and-transformers §3 |
| A19 | D | Tokens/Inf/Tools | 01-11-tokens-tokenization-context-windows §5 |
| A20 | A | Tokens/Inf/Tools | 01-14-function-calling-structured-outputs-tool-use §4 |

Notes, traps, and reasoning per question:

- **A1 — B.** A protocol is the *contract* — formats plus interaction rules — that lets two independently written implementations interoperate; the library is an *implementation* of the protocol, not the protocol itself. Trap: choosing A (implementation-as-protocol confusion — the exact confusion MCP exists to remove).
- **A2 — C.** Versioning/negotiation turns silent incompatibility into a visible, predictable failure: each side states what it speaks, mismatches are detected up front. Trap: B (negotiation has nothing to do with compression).
- **A3 — B.** JSON's value types are exactly string, number, boolean, null, array, object; `number` is undifferentiated (no int/float split) — which is why schema validation (and discipline around large integers) exists. Trap: A — importing Python's numeric model into JSON.
- **A4 — C.** A JSON Schema is a machine-checkable description of expected shape (fields, types, constraints); consumers validate documents against it at boundaries. Trap: B — schemas describe data; they do not accelerate parsing.
- **A5 — A.** No `id` ⇒ notification ⇒ fire-and-forget: the server must not reply, even if handling fails, because the client has no way to correlate a response (and may not be listening). Trap: B — notifications are *valid* JSON-RPC, not malformed.
- **A6 — D.** `-32601` = method not found; the neighbors: `-32700` parse error, `-32600` invalid request, `-32602` invalid params, `-32603` internal error. All five must be memorized.
- **A7 — B.** Non-idempotent, state-changing calls are exactly what POST is for; GET is safe/idempotent and must never mutate. Trap: A — encoding an RPC mutation in GET breaks caches, retries, and HTTP semantics.
- **A8 — A.** "Safe" has a precise RFC meaning: read-only, no server state change on the client's behalf. It says nothing about encryption (B) or authentication (D).
- **A9 — C.** Async multiplexes thousands of pending I/O operations onto few threads: no per-connection stacks, far fewer context switches. Trap: A — async does nothing for CPU-bound work (that needs processes/threads).
- **A10 — B.** The definition requires a write and missing synchronization — two concurrent reads are benign. Trap: A — the classic "any simultaneous access races" misconception.
- **A11 — C.** `await` suspends the *coroutine* and yields to the event loop; the thread keeps running other tasks and resumes this coroutine on completion. Trap: A — the whole point is the thread is NOT blocked.
- **A12 — D.** `gather` schedules both coroutines on the loop and awaits them concurrently. Trap: A — sequential `await`s serialize (the C1 bug); C does nothing (coroutines never run).
- **A13 — B.** Node: single-threaded event loop + non-blocking I/O, with a small libuv thread pool for unavoidable blocking work (file I/O, DNS, crypto). Trap: A — PHP-style thread-per-request is not Node's model.
- **A14 — C.** TypeScript checks types statically; the emitted JS is untyped at runtime — which is why runtime validation (e.g., pydantic / zod equivalents) is still needed at trust boundaries. Trap: A — runtime enforcement is exactly what it does NOT provide.
- **A15 — B.** `String` is a move-only (non-Copy) type: ownership transfers; the caller's binding is dead and later use is a compile error. Trap: A — assuming Python-like reference aliasing.
- **A16 — A.** Ownership + borrows + lifetimes are checked at compile time — no GC, no runtime borrow locks. Trap: B — the borrow *checker* is compile-time; there are no runtime locks in safe Rust.
- **A17 — C.** Training = weight adjustment on data; inference = frozen weights producing outputs. Trap: A/B — inverted pairings.
- **A18 — B.** Softmax exponentiates (shifted) logits and normalizes: a probability distribution over the vocabulary, non-negative summing to 1. Trap: C — argmax one-hot is sampling/decoding, not softmax output.
- **A19 — D.** `num_ctx` = context window size in tokens for the request (drives KV-cache allocation). Trap: confusing it with `num_predict` (max generated tokens).
- **A20 — A.** Verified Ollama shape: `{"role": "tool", "content": ..., "tool_name": ...}`. Trap: B — the OpenAI-legacy `"function"`/`name` shape, which Ollama does not use.

---

## Section B — Technical Knowledge (8 × 2.5 pts)

**B1 — Why notifications get no response.** Model answer: a notification is a request without an `id`, and `id` is the *correlation key* — without it, the client cannot match any response to anything (and may not even have a listener). The spec therefore forbids any reply, including error replies, so servers never emit orphan responses. The absence of `id` makes the rule mechanically unambiguous: presence of `id` ⇒ request (must reply, echoing that `id`); absence ⇒ notification (must stay silent). (2.5 pts for correlation-key reasoning + the id-based rule; 1 pt if only "the spec says so".)
**Pointer:** 01-03-json-rpc-2-0 §2 (Requests, notifications, and the id field).

**B2 — GIL and asyncio.** Model answer: the GIL allows only one thread to execute Python bytecode at a time, so Python threads cannot parallelize CPU-bound work (they only help when threads release the GIL, e.g., during blocking I/O or in C extensions). asyncio sidesteps thread overhead entirely: one thread, an event loop, and suspended coroutines — concurrency of *I/O waits*, not of CPU work. CPU-bound work inside a coroutine monopolizes the loop's single thread, starving all other coroutines (no awaits can run) — the async equivalent of a blocking call; it belongs in a process pool or thread. (2.5 pts: GIL meaning + asyncio relationship + CPU-bound-starvation consequence.)
**Pointer:** 01-06-python-asyncio-engineering §3 (The GIL, the event loop, and what async actually buys).

**B3 — KV cache and context cost.** Model answer: decoding is autoregressive — each new token attends to every previous token's key/value projections. The cache stores those K and V vectors (per layer, per head) after the first computation, so each decode step computes only the new token's Q/K/V instead of re-running the whole prompt. Memory grows linearly with the number of cached tokens: a bigger context window (`num_ctx`) means more K/V storage *allocated up front* (and more prefill work), even before generation begins — that is why context length costs memory on top of weights. (2.5 pts: what is cached + why it avoids recomputation + linear growth.)
**Pointer:** 01-10-neural-networks-and-transformers §7 (The KV cache and why context length costs memory).

**B4 — BPE merges.** Model answer: training starts from bytes/characters and repeatedly merges the most frequent adjacent pair into a new token, re-counting frequencies after each merge — thousands of rounds produce an ordered table. Encoding applies the merges *in table order* (earliest-learned first): order matters because applying a later merge before an earlier one can consume the very bytes the earlier merge needs, producing a different (wrong) tokenization; the fixed order is what makes tokenization deterministic and the round-trip (`decode(encode(s)) == s`) exact. (2.5 pts: greedy-frequency construction + ordered application + why order matters.)
**Pointer:** 01-11-tokens-tokenization-context-windows §2 (BPE merge-table mechanics).

**B5 — Prefill vs decode.** Model answer: prefill (`prompt_eval_duration`) processes the *whole prompt* — a parallel forward pass over all input tokens, scaling with prompt length; decode (`eval_duration`) generates output tokens one at a time, scaling with output length (≈ one pass per token). Time-to-first-token is dominated by prefill (plus model load if cold); generation throughput is dominated by decode — hence the tokens/sec metric `eval_count / eval_duration × 10⁹`. (2.5 pts: what each processes + scaling + which dominates TTFT vs throughput.)
**Pointer:** 01-13-llm-inference-engineering §4 (Latency anatomy: load vs prefill vs decode).

**B6 — Ownership rules.** Model answer: (1) every value has exactly one owner; (2) when the owner goes out of scope, the value is dropped; (3) at any time you may have *either* one mutable borrow *or* many shared borrows — not both. Use-after-free requires reading memory after it was freed; that would require a reference outliving its owner (a lifetime the borrow checker disproves) or accessing a moved value (compile error). Dangling references are unrepresentable in safe Rust — the bug class cannot compile. (2.5 pts: three rules + the UAF argument.)
**Pointer:** 01-08-rust-foundations-and-async-tokio §2–§3 (Ownership; borrowing).

**B7 — SSE frame format.** Model answer: the server responds with content type `text/event-stream`; the body is a stream of *frames*, each a sequence of `field: value` lines (e.g., `event:`, `data:`), terminated by a blank line — the blank line is the frame boundary. `data:` carries the payload; a client dispatches each complete frame as it arrives, which is what enables streaming (e.g., token-by-token) over plain HTTP. (2.5 pts: content type + frame shape + blank-line boundary.)
**Pointer:** 01-04-http-and-transport-fundamentals §4 (Streaming over HTTP: Server-Sent Events).

**B8 — Schema validation as trust boundary.** Model answer: every input crossing a boundary — JSON-RPC `params`, tool arguments from an LLM, external documents — is attacker- or error-controllable data. Validating against a schema at the point of entry (before any dispatch, execution, or storage) guarantees the handler receives only data of the declared shape and type, turning malformed input into a controlled, rejected path (JSON-RPC `-32602`, tool-error feedback) instead of undefined behavior downstream (exceptions, injections, corrupted state). "Validate at the boundary, trust inside" is the security decision; skipping it moves the blast radius of bad input from the perimeter into every consumer. (2.5 pts: inputs are untrusted + entry-point validation + controlled rejection path.)
**Pointer:** 01-02-json-and-json-schema §3 (JSON Schema as a validation contract) and 01-14-function-calling-structured-outputs-tool-use §3 (validate before executing).

---

## Section C — Code Comprehension (2 × 10 pts)

### C1 — Buggy asyncio (10 pts)

- **(a) 4 pts** — Line A calls `fetch_status(host)` **without `await`**. That merely *creates* a coroutine object; the network check never runs. `results` is therefore a list of three **un-awaited coroutine objects** (`[<coroutine object fetch_status at 0x…>, …]`) — dicts never appear — and when they are garbage-collected Python emits a `RuntimeWarning: coroutine 'fetch_status' was never awaited`.
- **(b) 3 pts** — Line B uses **blocking** `time.sleep(0.2)` inside a coroutine: it parks the *entire event loop thread* for 200 ms. No other coroutine, timer, or I/O callback can run during that window — the async equivalent of a lock-out; the correct tool is `await asyncio.sleep(0.2)`.
- **(c) 3 pts** — Corrected version (concurrency + no blocking):
  ```python
  async def check_hosts(hosts: list[str]) -> list[dict]:
      return list(await asyncio.gather(*(fetch_status(h) for h in hosts)))
  ```
  `gather` schedules the three coroutines concurrently (total elapsed ≈ 0.1 s, not 0.3 s) and awaits their dict results; the blocking `time.sleep` is removed (if the delay is genuinely required, use `await asyncio.sleep(0.2)`). Acceptable equivalents: `asyncio.create_task` per host then await, or TaskGroup.

### C2 — JSON-RPC dispatcher (10 pts)

- **(a) 4 pts** — Input is valid JSON, a dict, with `method: "add"` and params `{"a":2,"b":3}`, `id: 1`. Not a notification; `add` is registered; the params pass the guard; so the success path runs: `result = params["a"] + params["b"] = 5`. Return value (exact object; `json.dumps` spacing may vary):
  ```json
  {"jsonrpc": "2.0", "result": 5, "id": 1}
  ```
- **(b) 3 pts** — Valid request, `method: "ping"` (registered), and **no `id`** ⇒ notification ⇒ the dispatcher returns **`None`** — no response, not even for a successful call. (Note the code checks `is_notification` *before* looking at `body`, which is spec-correct: errors in notifications are also silent.)
- **(c) 3 pts** — The payload is truncated (`json.loads` raises `JSONDecodeError`) ⇒ **Parse error, `-32700`, `id: null`**:
  ```json
  {"jsonrpc": "2.0", "error": {"code": -32700, "message": "Parse error"}, "id": null}
  ```

*Grading note for both questions: award partial credit per sub-part as split above; in C2, any of the five codes (`-32700`, `-32600`, `-32601`, `-32602`, `-32603`) must be exact to earn the code portion of the points.*

---

## Section D — Practical Implementation (30 pts) — reference solution

### D1 — Dispatcher extension (18 pts)

Reference outline (code-level):

- Param models:
  ```python
  class EchoParams(BaseModel):
      message: str
      uppercase: bool = False

  class AverageParams(BaseModel):
      values: list[float]          # min_length=1 to reject empty arrays
  ```
- Dispatcher flow (order matters):
  1. `json.loads(raw)` → `JSONDecodeError` ⇒ literal `-32700` / `id: null`.
  2. Must be a dict containing `method` (string) ⇒ else `-32600` / `id` if present else null.
  3. **Notification check first**: no `id` ⇒ return `None` immediately (no response for any outcome — success or error).
  4. Method registry: `{"ping", "add", "echo", "average"}`; unknown ⇒ `-32601` echoing `id`.
  5. Per-method: `Params.model_validate(req.get("params", {}))` inside `try/except ValidationError` ⇒ `-32602 "Invalid params"` echoing `id`. Non-dict params (list/string) also lands here via pydantic.
  6. Success:
     - `echo` → `{"result": p.message.upper() if p.uppercase else p.message, "id": id}`
     - `average` → `{"result": sum(p.values) / len(p.values), "id": id}`
     - (`add`/`ping` unchanged from C2.)
  7. Wrap the whole handler body in a final `except Exception` ⇒ `-32603 "Internal error"` (recommended, not required by the brief).
- Test checklist: `echo` basic + uppercase; `average` normal; `echo` missing message; `echo` non-string message; `average` empty list; `average` non-list; unknown method (still `-32601`); malformed JSON (still `-32700`); non-object (still `-32600`); notification silence on both success and failure.

**Grading checklist (18 pts):**

| Criterion | Points |
|---|---|
| Success responses for `echo` (both cases) and `average`, `id` echoed | 6 |
| All invalid-params paths return exactly `-32602` / `"Invalid params"` (incl. empty `values`, wrong types, non-dict params) | 6 |
| Legacy paths intact: notifications silent, `-32601`, `-32700`, `-32600` unchanged | 4 |
| Validation implemented with pydantic models (not isinstance chains) | 2 |

### D2 — Temperature-0 structured classification (12 pts)

Reference outline:

- Output model: `class SeverityReport(BaseModel): severity: Literal["info","warn","error"]; summary: str`.
- JSON Schema for `format`:
  ```python
  schema = {"type": "object",
            "properties": {"severity": {"type": "string", "enum": ["info", "warn", "error"]},
                           "summary": {"type": "string"}},
            "required": ["severity", "summary"]}
  ```
- Request payload: `{"model": "llama3.2", "prompt": <instructions>, "format": schema, "stream": False, "options": {"temperature": 0}}`. The prompt must **instruct** the model (classify the log line into info/warn/error; answer with JSON having exactly `severity` and `summary`) — per the verified API note, `format` constrains the output but the intent must come from the prompt.
- Transport: `httpx.post("http://localhost:11434/api/generate", json=payload, timeout=…)`; on `httpx.ConnectError` (or any connection-level failure) fall back to the lab's `FakeOllamaClient` — same payload construction, only the transport differs.
- Post-processing (shared path): `resp.json()["response"]` → `json.loads` → `SeverityReport.model_validate(...)` → return. A `ValidationError` here is a real bug — let it raise (or convert to a typed exception); it must not be silently swallowed.
- Tests: FakeOllamaClient scripted per severity (assert `report.severity == "warn"` etc.); a test that forces the offline path (server down) and still gets a validated `SeverityReport`; (optionally, when Ollama is present) one live smoke test.

**Grading checklist (12 pts):**

| Criterion | Points |
|---|---|
| Request shape: `temperature: 0`, `format` = JSON Schema, prompt instructs the task | 4 |
| Response validated with `SeverityReport` before returning | 3 |
| Offline fallback via fixture, identical post-processing, no raise to caller on "unavailable" | 3 |
| Tests: three severity classifications + one fallback run | 2 |

---

## Section E — Architecture & Design (10 pts)

**E1 — Model answer.** Grading guide ≈ 3/4/3 as printed; award partial credit within each part.

**(a) Where JSON-RPC fits (≈3 pts).** The right boundary is between the *capabilities* (read logs, count, rank errors, list hosts) and their *consumers*. Formalize the existing Python functions as a protocol surface: methods (`count_lines_matching`, `get_top_errors`, `list_hosts`) with JSON-typed params and results, request/notification semantics, and a fixed error table. JSON-RPC 2.0 is a good fit because the interaction is already "call an operation with structured arguments, get a structured result or a typed error," and a *documented, versioned contract* is what lets the second team build against the service without reading (or importing) its source. Both CLI and dashboard become mere clients of one contract — the core logic exists exactly once. (This is also, deliberately, the MCP shape: JSON-RPC 2.0 over a negotiated transport — Season 02 formalizes it.)

**(b) STDIO vs HTTP (≈4 pts).** *STDIO*: advantage — near-zero operational surface (no sockets, ports, TLS, or auth; the client spawns the service and speaks framed messages over stdin/stdout), ideal for local co-location like today's CLI and for agent subprocesses; limitation — it is inherently local and point-to-point: one client at a time, same machine, no remote access, awkward for a browser-based dashboard. *HTTP*: advantage — first-class remote access: any networked client (the dashboard) can connect, with standard infra for TLS, auth (headers/OAuth), load balancing, and health checks; limitation — real operational surface: a listening server, port management, authentication/authorization to design, and more attack surface to secure. *Pick:* HTTP for the dashboard scenario (cross-machine, many consumers), while keeping STDIO available for local/dev use — the protocol layer is identical, only the transport differs. That transport independence is the point of separating protocol from transport.

**(c) What must be negotiated/versioned (≈3 pts, any three).** (1) **Protocol version** — an initialize/handshake exchange ("I speak 1.1", "I support up to 1.2") so mismatches fail loudly, plus a rule that new fields are additive and removals are major-version events. (2) **Method contracts** — names, param/result **JSON Schemas**, and error semantics (`-32602` on validation failure, `-32601` unknown method) pinned in a shared document both sides validate against. (3) **Capability discovery** — a way for the dashboard to learn which tools/methods this server actually offers (e.g., a `tools/list`-style method) rather than assuming. (4) **Transport details** — content type and framing (content-type `application/json` per request; NDJSON/SSE for streams), plus auth requirements for HTTP. (5) **Behavioral parameters that affect results** — e.g., classification runs at `temperature: 0` and uses model X; a change in either is a contract change because outputs change.

**Common traps:** (a) "Just expose the Python module via a REST wrapper with ad-hoc error strings" — an undocumented boundary is the failure mode the question is testing. (b) Choosing STDIO for the remote dashboard (conflating "works for my CLI" with "works across machines"), or claiming HTTP needs no auth because it is internal. (c) Listing "JSON should be valid" as the negotiation item — the contract needs *versioned* schemas and capability discovery, not just "valid JSON".

**Pointers:** 01-01-protocols-apis-and-system-boundaries §2 (protocols, versioning, negotiation), 01-03-json-rpc-2-0 §1–§4 (JSON-RPC semantics and error codes), 01-04-http-and-transport-fundamentals §1–§4 (STDIO vs HTTP transports; SSE), 01-14-function-calling-structured-outputs-tool-use §1 (tool schemas as contract).

---

## Score summary

| Section | Points | Notes |
|---|---|---|
| A | 20 | 1 pt per correct option, no partial credit |
| B | 20 | 2.5 pts per question; partial credit per rubric |
| C | 20 | Sub-part splits as printed; error codes exact-match |
| D | 30 | Per grading checklists (D1: 18, D2: 12) |
| E | 10 | ≈3/4/3 split; partial credit |
| **Total** | **100** | Pass ≥ 80 |
