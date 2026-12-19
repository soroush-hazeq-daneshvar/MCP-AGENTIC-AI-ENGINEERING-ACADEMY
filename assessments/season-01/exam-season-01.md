# Season 01 — Final Examination

| | |
|---|---|
| **Season** | 01 — Software, AI and LLM Foundations (Chapters 01-01 … 01-14) |
| **Time** | 150 minutes, closed book (Sections A, B, C, E) |
| **Take-home** | Section D is completed with the lab environment (see below) |
| **Total points** | 100 |
| **Pass mark** | ≥ 80 — progression to Season 02 is gated on this exam |
| **Materials** | Sections A–C and E: no notes, no code execution, no browser. Section D: lab environment allowed. |

---

## Student instructions

- **Sections A, B, C, E** are completed in one 150-minute sitting, closed book.
- **Section D (30 pts)** is a take-home practical brief: implement it with the season's lab environment and submit it together with your written answers. It is graded on correctness, validation, and error paths, per the criteria in the brief.
- Point values are shown per section and per question. Budget your time roughly: A ≈ 25 min, B ≈ 30 min, C ≈ 30 min, E ≈ 15 min (D is take-home).
- This file contains **only questions**. The answer key lives in `assessments/season-01/answer-keys/exam-season-01-key.md` and is instructor material.

---

## Section A — Conceptual Knowledge (20 points)

*20 multiple-choice questions × 1 point. Exactly one option is correct. No penalty for wrong answers. Questions span all fourteen chapters of the season.*

**A1.** (1 pt) In the engineering sense, a **protocol** is best described as:

- A) A reference library you install from a package registry.
- B) An agreed set of message formats and interaction rules that independent implementations must both follow to interoperate.
- C) A data structure for storing requests.
- D) A programming language for network programming.

**A2.** (1 pt) Why do serious protocols carry explicit **versioning and negotiation**?

- A) For marketing and documentation purposes only.
- B) To compress messages on the wire.
- C) So each endpoint can announce and verify what it supports, and mismatches fail predictably instead of silently misbehaving as either side evolves.
- D) Because specifications must exceed a minimum page count.

**A3.** (1 pt) Which statement about **JSON** is correct?

- A) JSON has distinct integer and floating-point types.
- B) JSON supports exactly these value types — string, number, boolean, null, array, object — and no others.
- C) JSON cannot be parsed without a schema.
- D) JSON objects are required to keep their keys sorted.

**A4.** (1 pt) The primary purpose of a **JSON Schema** is:

- A) To compress JSON documents.
- B) To speed up JSON parsing.
- C) To declare the expected shape, types, and constraints of JSON data so that documents can be validated mechanically.
- D) To convert JSON into other formats.

**A5.** (1 pt) A JSON-RPC 2.0 request object with no `id` field is:

- A) A notification — the server must not send any response, even if processing fails.
- B) A malformed request that must be rejected with `-32600`.
- C) A request whose response may be sent later.
- D) A batch request.

**A6.** (1 pt) Which JSON-RPC 2.0 error code means **"method not found"**?

- A) `-32700`
- B) `-32600`
- C) `-32602`
- D) `-32601`

**A7.** (1 pt) Which HTTP method is appropriate for an RPC-style call that changes server state and is not idempotent?

- A) `GET`
- B) `POST`
- C) `HEAD`
- D) `OPTIONS`

**A8.** (1 pt) HTTP "safe" methods (such as `GET`):

- A) Are defined as not changing server state — read-only operations.
- B) Are automatically encrypted.
- C) Never return error responses.
- D) Always require authentication headers.

**A9.** (1 pt) The main advantage of **async I/O** over thread-per-request at high connection counts is:

- A) Async is always faster for CPU-bound work.
- B) Each async task gets its own OS thread.
- C) One thread can efficiently hold thousands of concurrent pending I/O operations, without per-connection thread stacks and context-switching overhead.
- D) Async removes the need for a protocol.

**A10.** (1 pt) A **data race** occurs when:

- A) Two threads read the same variable at the same time.
- B) Two concurrent accesses target the same memory location, at least one is a write, and there is no synchronization ordering between them.
- C) A program crashes under load.
- D) Two processes try to bind the same port.

**A11.** (1 pt) In Python's asyncio, `await` on a coroutine:

- A) Blocks the OS thread until the operation completes.
- B) Spawns a new thread for the operation.
- C) Suspends the coroutine and returns control to the event loop; the coroutine resumes when the awaited operation completes.
- D) Converts the coroutine into a synchronous function.

**A12.** (1 pt) To run two coroutines `a()` and `b()` **concurrently** in asyncio, you use:

- A) `await a(); await b()`
- B) `time.sleep(0)` between calls
- C) Calling `a()` and `b()` without awaiting them
- D) `asyncio.gather(a(), b())`

**A13.** (1 pt) Node.js handles concurrent I/O primarily via:

- A) One OS thread per request.
- B) A single-threaded event loop with non-blocking I/O, plus a small worker-thread pool for operations that cannot be made non-blocking.
- C) One child process per request.
- D) Hardware-level parallelism only.

**A14.** (1 pt) TypeScript's type system:

- A) Enforces types at runtime in the emitted JavaScript.
- B) Makes JavaScript execute faster.
- C) Checks types at compile time; the emitted JavaScript carries no runtime type enforcement.
- D) Replaces the need for tests.

**A15.** (1 pt) In Rust, passing a `String` to a function declared as `fn take(s: String)`:

- A) Copies the string so both caller and callee own one.
- B) Moves ownership to the callee; the caller's binding is invalidated, and using it afterward is a compile error.
- C) Borrows the string for the duration of the call.
- D) Leaks the string unless the caller frees it.

**A16.** (1 pt) Rust guarantees memory safety without a garbage collector by:

- A) Compile-time ownership, borrow, and lifetime checking.
- B) Runtime borrow locks on every access.
- C) A garbage collector that runs in the background.
- D) Interpreter checks inserted by the compiler.

**A17.** (1 pt) Which statement correctly pairs **training** with **inference**?

- A) Inference adjusts weights; training uses frozen weights.
- B) Training produces outputs from frozen weights; inference labels data.
- C) Training adjusts weights on data; inference runs the frozen weights to produce outputs.
- D) Training and inference are two names for the same operation.

**A18.** (1 pt) The output of a **softmax** over a model's vocabulary is:

- A) A ranking with arbitrary scale.
- B) A probability distribution: non-negative values that sum to 1.
- C) A one-hot argmax vector.
- D) The raw logits.

**A19.** (1 pt) In Ollama, the `num_ctx` option controls:

- A) Tokens generated per second.
- B) The number of tools that may be registered.
- C) The dimensionality of embeddings.
- D) The context window size, in tokens, allocated for the request.

**A20.** (1 pt) In Ollama's chat API, a tool's result is sent back to the model as a message with:

- A) `role: "tool"`, a `content` field, and a `tool_name` field.
- B) `role: "function"` and a `name` field.
- C) `role: "user"` with a `"tool:"` prefix.
- D) `role: "system"` with a `tool_output` field.

---

## Section B — Technical Knowledge (20 points)

*8 short-answer questions × 2.5 points. Answer in 2–5 sentences each. Precision beats volume.*

**B1.** (2.5 pts) JSON-RPC 2.0 notifications get **no response** — by design. Explain why the protocol forbids replying to a notification, and what property of the request object makes the rule unambiguous.

**B2.** (2.5 pts) Explain the interplay between Python's **GIL** and **asyncio**: what does the GIL prevent, what does asyncio do about it, and what happens when you run CPU-bound work inside a coroutine?

**B3.** (2.5 pts) Explain how the **KV cache** makes LLM decoding efficient, and why a larger context window costs more memory even before the model generates anything.

**B4.** (2.5 pts) Describe how **BPE** builds and applies its merge table, and why the merge table must be applied in a specific order.

**B5.** (2.5 pts) Contrast **prefill** and **decode** in inference latency terms: what each phase processes, how each scales, and which one dominates (i) time-to-first-token and (ii) generation throughput.

**B6.** (2.5 pts) State Rust's core **ownership rules** (the three rules) and explain how they rule out use-after-free at compile time.

**B7.** (2.5 pts) Describe the **SSE (Server-Sent Events) wire format**: the response content type, the shape of a frame, and how a client knows where one frame ends and the next begins.

**B8.** (2.5 pts) Explain **schema validation as a trust boundary**: why validating data (JSON-RPC params, tool arguments, external documents) at the point of entry — before processing — is a security decision, not just a convenience.

---

## Section C — Code Comprehension (20 points)

*2 questions × 10 points. Read carefully; judge only what the code shows.*

### C1. (10 pts) — Buggy asyncio

The intended behavior of this program: check three hosts **concurrently**, then print the collected results. It contains multiple defects.

```python
import asyncio
import time

async def fetch_status(host: str) -> dict:
    await asyncio.sleep(0.1)          # simulated network round trip
    return {"host": host, "ok": True}

async def check_hosts(hosts: list[str]) -> list[dict]:
    results = []
    for host in hosts:
        status = fetch_status(host)   # line A
        results.append(status)
    time.sleep(0.2)                   # line B
    return results

async def main():
    hosts = ["web-1", "web-2", "web-3"]
    print(await check_hosts(hosts))

asyncio.run(main())
```

- (a) (4 pts) Identify the defect on **line A** and state exactly what `results` contains when `check_hosts` returns — and what Python warns about.
- (b) (3 pts) Identify the defect on **line B** and explain its effect on the event loop.
- (c) (3 pts) Write the corrected `check_hosts` so the three checks run **concurrently** and the function returns a list of dicts.

### C2. (10 pts) — JSON-RPC dispatcher

This dispatcher implements a fragment of JSON-RPC 2.0 over raw strings:

```python
import json

METHODS = {"ping", "add"}

def dispatch(raw: str) -> str | None:
    try:
        req = json.loads(raw)
    except json.JSONDecodeError:
        return '{"jsonrpc":"2.0","error":{"code":-32700,"message":"Parse error"},"id":null}'

    if not isinstance(req, dict) or "method" not in req:
        return '{"jsonrpc":"2.0","error":{"code":-32600,"message":"Invalid Request"},"id":null}'

    method, params = req["method"], req.get("params", {})
    is_notification = "id" not in req

    if method not in METHODS:
        body = {"code": -32601, "message": "Method not found"}
    elif method == "add" and not (isinstance(params, dict) and "a" in params and "b" in params):
        body = {"code": -32602, "message": "Invalid params"}
    else:
        body = None

    if is_notification:
        return None
    if body is not None:
        return json.dumps({"jsonrpc": "2.0", "error": body, "id": req.get("id")})
    result = params["a"] + params["b"] if method == "add" else "pong"
    return json.dumps({"jsonrpc": "2.0", "result": result, "id": req["id"]})
```

State the exact return value of `dispatch` (the full response object or `None`) for each of these three inputs:

- (a) (4 pts) `'{"jsonrpc":"2.0","id":1,"method":"add","params":{"a":2,"b":3}}'`
- (b) (3 pts) `'{"jsonrpc":"2.0","method":"ping"}'`
- (c) (3 pts) `'{"jsonrpc":"2.0","id":2,"method":'` (truncated payload)

---

## Section D — Practical Implementation (30 points) — take-home brief

*Complete this section with the season's lab environment (Python 3.11+, pydantic v2, httpx, jsonschema, pytest — no other dependencies). Submit your code and the outputs of your tests. Grading criteria are listed; read them before starting.*

### D1. (18 pts) — Extend the JSON-RPC dispatcher

Start from a dispatcher equivalent to the one in **C2** (same behavior for `ping`, `add`, notifications, and all error paths). Extend it with two new methods, preserving JSON-RPC 2.0 semantics throughout:

1. **`echo`** — params: `{"message": <string>, "uppercase": <boolean, optional, default false>}`. Returns `{"result": <string>}` — the message, uppercased when `uppercase` is true.
2. **`average`** — params: `{"values": <array of numbers>}`. Returns `{"result": <number>}` — the arithmetic mean.

Requirements:

- Both methods must have a complete **invalid-params path**: missing or wrong-typed fields, and for `average` an empty or non-list `values`, must produce the exact JSON-RPC error `-32602` with `"message": "Invalid params"` — never an uncaught exception.
- Unknown methods must continue to produce `-32601`; malformed JSON `-32700`; non-object requests `-32600`; notifications must still produce **no response**.
- Validate params with **pydantic models** (e.g., `EchoParams`, `AverageParams`) — not hand-rolled `isinstance` chains — and convert pydantic failures into `-32602`.

**Grading (18 pts):** correct success responses and id echo for both methods (6); exact error codes on all invalid-params paths (6); existing paths unchanged — notifications silent, `-32601`/`-32700`/`-32600` intact (4); pydantic-based validation (2).

### D2. (12 pts) — Temperature-0 structured output from Ollama

Write a client function `classify_log_line(line: str) -> SeverityReport` that classifies one log line for severity using a local model:

- Request against **Ollama** (`POST /api/generate`, model `llama3.2`) with `options` set to `"temperature": 0`, and `format` set to a **JSON Schema** requiring `{"severity": "info" | "warn" | "error", "summary": <string>}`.
- The prompt must **instruct the model** to classify the line and answer with JSON matching that shape (the verified API note: the format constrains output; the prompt must supply intent).
- Validate the returned JSON with a **pydantic model** `SeverityReport` before returning it.
- If Ollama is unavailable (connection refused), fall back to the **offline fixture** provided in the lab (`FakeOllamaClient`): your code path must be identical except for the transport, and the function must still return a validated `SeverityReport` — never raise to the caller for "model unavailable".

**Grading (12 pts):** request shape — `temperature: 0` + JSON-Schema `format` + instructing prompt (4); pydantic validation of the model output before returning (3); offline fixture fallback with identical post-processing (3); tests demonstrating one `info`/`warn`/`error` classification and one fallback run (2).

---

## Section E — Architecture & Design (10 points)

**E1.** (10 pts) You maintain a **log-analysis service**. Today it is a local CLI: a Python program that reads log files from a directory and answers questions by calling Ollama locally with a small tool set (read-only: `count_lines_matching`, `get_top_errors`, `list_hosts`). Tomorrow, a second team wants to consume the same capabilities from their incident-response dashboard — a separate process, on a separate machine.

Sketch the **boundary and protocol design** for this evolution, and justify each choice:

- (a) Where does **JSON-RPC** fit, and why is a documented protocol the right boundary between "CLI tool" and "remote service"? (≈ 3 pts)
- (b) Compare **STDIO** vs **HTTP** as the transport for this service — one concrete advantage and one concrete limitation of each, and which you would pick for the dashboard scenario. (≈ 4 pts)
- (c) What must be **negotiated or versioned** between the two sides so the CLI today and the dashboard tomorrow can evolve independently without breaking each other? Name at least three items. (≈ 3 pts)

Answer in structured prose (an annotated list is fine); no diagrams required.

---

*End of examination. Submit Sections A–C and E from the sitting, and Section D with your take-home code. The answer key (`assessments/season-01/answer-keys/exam-season-01-key.md`) is instructor material — stay out of it until you have passed.*
