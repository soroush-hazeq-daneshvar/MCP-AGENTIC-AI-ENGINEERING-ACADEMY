# Season 01 Remediation Bank

**Purpose:** If you scored below 80 on a chapter quiz, this file helps you identify what went wrong, re-study the specific lesson section, complete a targeted re-practice exercise, and retake the quiz after at least 24 hours. This is not a punishment — it is the standard engineering loop: identify the gap, close it, verify it is closed.

**How to use this file:**

1. Find the chapter you failed below.
2. Read the misconception patterns. Each has a one-line diagnostic question — try to answer it from memory.
3. If you cannot answer a diagnostic question confidently, you have found your gap.
4. Re-read the exact lesson section listed for that gap.
5. Complete the re-practice exercise. Do not skip it — reading alone does not close conceptual gaps.
6. Wait **at least 24 hours** from completing the exercise, then retake the quiz.
7. If you fail again, repeat the cycle for the same gap at greater depth, and consider writing a short explanation of the concept in your own words before retaking.

---

## Chapter 01-01 — Protocols, APIs, System Boundaries

**If you scored below 80 on quiz 01-01, you likely have one of these gaps:**

**Gap 1.1 — "A protocol is just a library you install."**
- *Diagnostic:* Can two programs written in different languages, with no shared code, interoperate? What makes that possible?
- If you answered "no" or "only via a shared library," you have this gap.
- **Re-read:** `seasons/season-01/lessons/01-01-protocols-apis-system-boundaries.md` §2 Fundamental Concepts (protocol vs library vs framework).
- **Re-practice:** Write a one-paragraph description of a simple protocol (your choice: a chat protocol, a file-sync protocol) without using any programming language. Name its message types, its transport, and its versioning rule. Then write a second paragraph explaining what would change if you implemented it as a library instead.

**Gap 1.2 — "The N×M problem is about performance."**
- *Diagnostic:* With 5 client applications and 4 server implementations, how many bespoke integrations exist without a protocol? How many implementations with one?
- If you answered 20 and 9 without hesitation, you are fine. If you hesitated or got it wrong, you have this gap.
- **Re-read:** §3 The N×M Interoperability Problem.
- **Re-practice:* For a system with 12 clients and 7 servers, compute both numbers. Then write one sentence explaining why the protocol solution scales linearly while the pairwise solution scales multiplicatively.

**Gap 1.3 — "Crossing a process boundary is just calling a function."**
- *Diagnostic:* Name three things that change when a call crosses a process boundary that do not change for a function call within one process.
- If you could not name three (serialization, latency, partial failure, trust/privilege context), you have this gap.
- **Re-read:** §4 Process Boundaries and IPC Mechanisms; §5 Process Boundary as Security Boundary.
- **Re-practice:** Write a table with two columns: "in-process function call" and "cross-process RPC." Fill in at least four rows: what happens to arguments, what happens on error, what happens to latency, who can see the data.

**Gap 1.4 — "Logs and protocol data can share a stream."**
- *Diagnostic:* In a STDIO transport using newline-delimited JSON on stdout, what happens if the child process prints a diagnostic log line to stdout?
- If you did not immediately say "the parent's parser fails on the log line," you have this gap.
- **Re-read:** §6 STDIO as a Transport (framing; stdout is protocol, stderr is logs).
- **Re-practice:** Re-do quiz 01-01 Q10 from scratch. Write the corrected `worker.py` (logs to stderr) and trace the parent's output line by line. If you have the parent/worker pair from the quiz, run it and confirm.

**Gap 1.5 — "Versioning means clients never see anything new."**
- *Diagnostic:* Adding a required field to a request message: backward compatible or breaking? Adding an optional field to a response: compatible or breaking?
- If you got either wrong (required-add to request = breaking; optional-add to response = compatible), you have this gap.
- **Re-read:** §9 Versioning and Backward Compatibility.
- **Re-practice:* Classify these five changes as compatible or breaking, with one sentence each: (1) adding an optional response field; (2) adding a required request field; (3) changing a field's type from string to integer; (4) renaming an existing field; (5) adding a new method name to the protocol.

---

## Chapter 01-02 — JSON and JSON Schema

**If you scored below 80 on quiz 01-02, you likely have one of these gaps:**

**Gap 2.1 — "JSON is JSON — every language handles it identically."**
- *Diagnostic:* What does an IEEE 754 double-precision runtime do with the JSON number 9007199254740993 (2⁵³ + 1)?
- If you did not say "rounds it to 9007199254740992," you have this gap.
- **Re-read:** `seasons/season-01/lessons/01-02-json-and-json-schema.md` §3 Number Precision (2⁵³ and IEEE 754).
- **Re-practice:* In Python, write `json.dumps({"id": 9007199254740993})` and inspect the output. Then write a two-sentence explanation of why the JSON text is correct but a JavaScript runtime would parse it to a different value. State the protocol-design rule this implies (large IDs → strings).

**Gap 2.2 — "additionalProperties defaults to false."**
- *Diagnostic:* Does `{"name": "x", "extra": 1}` validate against `{"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}`?
- If you said "no," you have this gap — it validates, because `additionalProperties` defaults to `true`.
- **Re-read:** §4 JSON Schema Draft 2020-12 Keywords (`additionalProperties` default behavior).
- **Re-practice:* Write a schema that accepts only the fields `name` and `region` and rejects everything else. Test it against three documents: one with both fields, one with an extra field, one missing a required field. If `jsonschema` is installed, run the tests; otherwise, trace them by hand.

**Gap 2.3 — "oneOf means 'any of these is fine.'"**
- *Diagnostic:* For `oneOf: [{"type": "string"}, {"type": "integer"}]`, does the value `"42"` validate? Does `3.5`?
- If you said `"42"` fails (it validates — it is a string) or `3.5` passes (it fails — it is neither a string nor an integer), you have this gap.
- **Re-read:** §4 JSON Schema Draft 2020-12 Keywords (`oneOf`).
- **Re-practice:* Build a `oneOf` schema with two overlapping subschemas (e.g., `{"type": "string"}` and `{"maxLength": 5}`). Test the value `"hello"` (6 chars — matches neither... wait, it is a string but exceeds maxLength — it matches the first only, so it validates). Test `"hi"` (matches both — fails oneOf). Write two sentences explaining why "matches both" is a failure for `oneOf`.

**Gap 2.4 — "Validation is about data quality, not security."**
- *Diagnostic:* Name two attacks that input validation at a protocol boundary blocks that would succeed without it.
- If you could not name two (type confusion leading to injection; resource exhaustion via unbounded input), you have this gap.
- **Re-read:** §5 Validation as a Security Boundary (DoS via nesting and size).
- **Re-practice:* Take the `RestartRequest` model from quiz 01-02 Q10. Add a `Literal` constraint on `service` and a `Field(ge=0, le=3600)` constraint on `delay_seconds`. Write one sentence per constraint naming the attack it prevents.

**Gap 2.5 — "Python's json module and RFC 8259 agree everywhere."**
- *Diagnostic:* What does Python's `json.dumps` emit for `float("nan")`, and is that valid RFC 8259 JSON?
- If you did not say "it emits `NaN`, which is NOT valid RFC 8259 JSON," you have this gap.
- **Re-read:** §2 RFC 8259 Basics (the number type; NaN/Infinity as extensions).
- **Re-practice:* Run `json.dumps(float("nan"))` in Python. Then run `json.dumps(float("nan"), allow_nan=False)` and observe the error. Write one sentence explaining why a protocol server must use `allow_nan=False` when emitting JSON to non-Python clients.

---

## Chapter 01-03 — JSON-RPC 2.0

**If you scored below 80 on quiz 01-03, you likely have one of these gaps:**

**Gap 3.1 — "Notifications must be acknowledged."**
- *Diagnostic:* What does a JSON-RPC 2.0 server send in reply to a notification?
- If you said anything other than "nothing at all," you have this gap. This is the single most common misconception in this chapter.
- **Re-read:** `seasons/season-01/lessons/01-03-json-rpc-2-0.md` §5 Fundamental Concepts (notifications: responding is forbidden).
- **Re-practice:* Write a dispatcher (10–15 lines of Python) that receives a list of messages including at least one request and one notification. Handle the request with a result; handle the notification with a side effect (e.g., a print). Verify — by running the code — that the output contains exactly one response, not two.

**Gap 3.2 — "The id is for the server's benefit."**
- *Diagnostic:* How does a client match a response to its request when multiple requests are in flight on one connection?
- If you could not describe the pending-table mechanism (client stores id → context; response echoes id; client looks up and removes), you have this gap.
- **Re-read:** §5 Fundamental Concepts (`id` semantics and correlation).
- **Re-practice:* Implement a 10-line pending-requests table in Python: a dict that maps id → callback. Write a mock server that returns responses in reverse order. Verify your table delivers each response to the correct callback.

**Gap 3.3 — "All errors are -32603."**
- *Diagnostic:* Malformed JSON bytes vs. unknown method name vs. wrong parameter types: which reserved code applies to each?
- If you could not map all three (-32700, -32601, -32602), you have this gap.
- **Re-read:** §5 Fundamental Concepts (the five reserved error codes).
- **Re-practice:* Write a table with five rows (one per reserved code) and two columns: code, and a one-line scenario that triggers it. Then write a sixth row for the -32000..-32099 range and explain what it is for.

**Gap 3.4 — "Batching is in the JSON-RPC spec, so MCP supports it."**
- *Diagnostic:* Which MCP revision removed batching, and what does that teach about implementing protocols?
- If you did not know (2025-06-18; always check the specific protocol revision, not just the base spec), you have this gap.
- **Re-read:** §6 Protocol Evolution and Version-Checking (batching and its removal in MCP 2025-06-18).
- **Re-practice:* Write a two-paragraph explanation of the version-checking habit for someone who has never heard of MCP. Use the batching example: what the base spec says, what MCP did, and what the professional rule is.

**Gap 3.5 — "Any JSON on a line is a JSON-RPC message."**
- *Diagnostic:* What are the three required members of a Request object?
- If you could not name all three (`jsonrpc`, `method`, `id`), you have this gap.
- **Re-read:** §5 Fundamental Concepts (Request object structure).
- **Re-practice:* Write a validator function (Python, 10 lines) that takes a decoded JSON value and returns "request", "notification", "response", or "invalid" based on the presence/absence of the required members. Test it against five documents, one per category.

---

## Chapter 01-04 — HTTP and Transport

**If you scored below 80 on quiz 01-04, you likely have one of these gaps:**

**Gap 4.1 — "4xx means the server is broken."**
- *Diagnostic:* 404 vs. 502: whose fault is each, and what should the client do differently?
- If you could not say (404 = client's request/URL is wrong; 502 = server/upstream failed), you have this gap.
- **Re-read:** `seasons/season-01/lessons/01-04-http-and-transport.md` §2 Status Code Classes.
- **Re-practice:* Classify these ten codes by class (1xx/2xx/3xx/4xx/5xx) and write one sentence of meaning for each: 200, 301, 400, 401, 403, 404, 405, 429, 500, 502.

**Gap 4.2 — "SSE is just chunked JSON."**
- *Diagnostic:* What marks the end of an SSE event on the wire, and what is the default event name if none is specified?
- If you did not say "a blank line (two consecutive newlines)" and "`message`," you have this gap.
- **Re-read:** §4 Server-Sent Events Mechanics (frame format; event names; blank-line dispatch).
- **Re-practice:* Hand-write three SSE frames on paper: one with an event name and data, one with only data, one with a multi-line data payload (multiple `data:` lines). Then write what a compliant parser dispatches for each.

**Gap 4.3 — "WebSockets always beat SSE."**
- *Diagnostic:* Server-to-client only, plain HTTP, automatic reconnection: which transport?
- If you said WebSocket, you have this gap — SSE is the correct answer for one-way push over plain HTTP with built-in reconnect.
- **Re-read:** §5 WebSocket vs SSE vs Long-Polling.
- **Re-practice:* Fill in a comparison table with four columns (WebSocket, SSE, long-polling, client polling) and four rows (direction, transport, reconnect behavior, typical use case). Then write one sentence naming a situation where each is the best choice.

**Gap 4.4 — "Timeouts are optional; the OS handles hangs."**
- *Diagnostic:* What happens to a service with no timeouts when a dependency black-holes requests (accepts the connection but never responds)?
- If you did not describe thread/connection exhaustion leading to a full outage, you have this gap.
- **Re-read:** §9 Timeouts (connect vs read vs total).
- **Re-practice:* Write a Python snippet using `requests` with `timeout=(connect_timeout, read_timeout)` and explain in two sentences why the tuple form is superior to a single float for a streaming response.

**Gap 4.5 — "A URL is just data — fetching it is harmless."**
- *Diagnostic:* A user-supplied URL points at `http://169.254.169.254/latest/meta-data/` — what happens if the server fetches it?
- If you did not identify this as SSRF with the cloud-metadata consequence, you have this gap.
- **Re-read:** §8 SSRF First Principles.
- **Re-practice:* Write a URL-validation function (Python, 15 lines) that: checks the scheme is https, resolves the hostname, and rejects the result if it falls in private/link-local/loopback ranges. Test it against `http://10.0.0.5/`, `https://example.com/`, and `http://169.254.169.254/`.

---

## Chapter 01-05 — Concurrency Models

**If you scored below 80 on quiz 01-05, you likely have one of these gaps:**

**Gap 5.1 — "Concurrency = parallelism."**
- *Diagnostic:* Can a single-core machine run a concurrent web server handling 100 connections? Can it execute two tasks in parallel at the same instant?
- If you answered "no" to the first or "yes" to the second, you have this gap.
- **Re-read:** `seasons/season-01/lessons/01-05-concurrency-models.md` §2 Concurrency vs Parallelism.
- **Re-practice:* Draw a timeline (on paper) of two tasks on a single-core event loop over 100 ms. Task A does 10 ms of CPU then waits 40 ms for I/O; Task B does 5 ms of CPU then waits 30 ms. Show how interleaving lets both complete in 50 ms wall-clock without any parallel execution.

**Gap 5.2 — "The GIL blocks everything, including I/O."**
- *Diagnostic:* What does the GIL serialize, and when is it released?
- If you said "all execution, always" or did not know it is released around I/O syscalls, you have this gap.
- **Re-read:** §3 The GIL Facts.
- **Re-practice:* Run the quiz 01-05 Q10 code (Implementation A and B). Observe the ~20× speedup. Write two sentences explaining why the GIL did not prevent it (answer: the GIL is released during the blocking `recv` syscall, so threads overlap their I/O waits).

**Gap 5.3 — "Threads are useless in Python."**
- *Diagnostic:* When do threads beat asyncio in Python?
- If you could not name a situation (blocking libraries you cannot rewrite, moderate task counts), you have this gap.
- **Re-read:** §6 When Threads Beat Asyncio in Python.
- **Re-practice:* Write a 5-line snippet using `ThreadPoolExecutor(max_workers=10)` to call a blocking function 10 times in parallel. Measure the wall-clock time vs. calling it sequentially. Write one sentence explaining why threads worked here despite the GIL.

**Gap 5.4 — "Unbounded queues are fine; memory is cheap."**
- *Diagnostic:* A producer feeds 10,000 messages/second into an unbounded queue; a consumer drains 1,000/second. What is the queue depth after one hour?
- If you did not compute 36,000,000 messages (and note the memory problem), you have this gap.
- **Re-read:** §7 Backpressure and Bounded Queues.
- **Re-practice:* Write a Python snippet using `queue.Queue(maxsize=100)` where the producer blocks on `put()` when the queue is full. Run it with a slow consumer. Describe in two sentences what backpressure means here and why it prevents the memory exhaustion.

**Gap 5.5 — "Check-then-use is safe because the check passed."**
- *Diagnostic:* What can change between `os.path.exists(path)` and `open(path)`?
- If you said "nothing" or did not identify the TOCTOU race, you have this gap.
- **Re-read:** §8 TOCTOU.
- **Re-practice:* Rewrite this snippet using the EAFP (easier to ask forgiveness than permission) pattern — open directly and catch `FileNotFoundError` instead of checking first. Write one sentence explaining why the rewrite eliminates the race window.

---

## Chapter 01-06 — Python asyncio

**If you scored below 80 on quiz 01-06, you likely have one of these gaps:**

**Gap 6.1 — "create_task starts the coroutine immediately."**
- *Diagnostic:* When does the body of `asyncio.create_task(coro())` begin executing?
- If you said "immediately at the create_task call," you have this gap — it starts the next time the event loop gets control.
- **Re-read:** `seasons/season-01/lessons/01-06-python-asyncio.md` §2 Coroutine / Task / Event Loop Mechanics.
- **Re-practice:* Write a 10-line snippet that creates a task, then does a `print` before awaiting it. Predict the output order, then run it. If your prediction was wrong, explain why in one sentence.

**Gap 6.2 — "time.sleep in an async function is fine — it's just sleeping."**
- *Diagnostic:* What happens to the other tasks when an async function calls `time.sleep(5)`?
- If you did not say "the entire event loop is blocked for 5 seconds; nothing else runs," you have this gap. This is the most consequential misconception in the chapter.
- **Re-read:** §6.2 The Blocking-Call Trap (`time.sleep` / `requests` in async code).
- **Re-practice:* Run the quiz 01-06 Q10 snippet. Observe that the timeout never fires. Replace `time.sleep(0.6)` with `await asyncio.sleep(0.6)` and observe the corrected behavior. Write two sentences explaining the difference.

**Gap 6.3 — "gather cancels siblings on failure" (or "TaskGroup doesn't").**
- *Diagnostic:* One of three tasks fails. What happens to the other two under `gather` vs. `TaskGroup`?
- If you got the semantics backwards or did not know, you have this gap.
- **Re-read:** §3 `create_task` vs `gather` vs `TaskGroup`; §4 `ExceptionGroup`.
- **Re-practice:* Write both versions (gather and TaskGroup) of a three-task snippet where one task raises. Print which tasks completed. Run both and observe the difference in sibling cancellation.

**Gap 6.4 — "Cancellations are exceptions I can ignore."**
- *Diagnostic:* What is `CancelledError`'s base class, and what happens if a bare `except:` swallows it?
- If you did not know it inherits from `BaseException` (not `Exception`) and that swallowing it breaks the cancellation contract, you have this gap.
- **Re-read:** §6 Cancellation, `CancelledError`, and `shield`.
- **Re-practice:* Write a task with a `try/finally` cleanup block. Cancel it from outside. Verify (by printing) that the cleanup ran and the task ended in a cancelled state. Then explain in one sentence why `except Exception` does not interfere with cancellation but bare `except:` does.

**Gap 6.5 — "Fire-and-forget is fine — the task runs itself."**
- *Diagnostic:* What two things can go wrong with an unreferenced task?
- If you could not name both (garbage collection mid-flight; exception never retrieved), you have this gap.
- **Re-read:** §8 Fire-and-Forget Task Pitfalls.
- **Re-practice:* Write the safe spawn pattern: a set to hold task references, a done-callback to discard them, and a done-callback to log exceptions. Test it with a task that raises after 0.1 s. Verify the exception is logged, not silently lost.

---

## Chapter 01-07 — TypeScript/Node Asynchronous Programming

**If you scored below 80 on quiz 01-07, you likely have one of these gaps:**

**Gap 7.1 — "Node does all I/O on a thread pool."**
- *Diagnostic:* Which uses the libuv thread pool: an HTTPS request or `fs.readFile`?
- If you said "both" or "HTTPS requests," you have this gap — file system operations typically use the pool; network I/O uses OS async mechanisms (epoll/kqueue).
- **Re-read:** `seasons/season-01/lessons/01-07-typescript-node-async.md` §2 Event Loop and libuv Thread Pool.
- **Re-practice:* List five Node.js operations and classify each as "libuv thread pool" or "OS async on the main loop." Include at least one fs operation, one network operation, and one DNS operation.

**Gap 7.2 — "setTimeout(fn, 0) runs before promise callbacks."**
- *Diagnostic:* What is the output order of: `setTimeout(log, 0)`, `Promise.resolve().then(log)`, `console.log("sync")`?
- If you did not say `sync → microtask → timeout`, you have this gap.
- **Re-read:** §3 Microtasks vs Macrotasks.
- **Re-practice:* Trace the quiz 01-07 Q10 snippet by hand, writing the output order and the queue each line comes from (call stack, microtask queue, timer phase). Then run it and verify.

**Gap 7.3 — "Promise.all is always the right combinator."**
- *Diagnostic:* You need all outcomes even when some fail: `all` or `allSettled`?
- If you said `all`, you have this gap — `all` short-circuits on the first rejection and discards the rest.
- **Re-read:** §4 Promise Combinators (`all` / `allSettled` / `race` / `any`).
- **Re-practice:* Write a snippet with three promises: two that resolve and one that rejects after a delay. Run it with `Promise.all` and observe the rejection. Run it with `Promise.allSettled` and observe the full result array. Write one sentence naming a real use case for each.

**Gap 7.4 — "An unhandled rejection just logs a warning."**
- *Diagnostic:* What does a modern Node.js process do on an unhandled rejection?
- If you said "prints a warning and continues," you have this gap — since Node 15, the default is to **crash the process** with a non-zero exit code.
- **Re-read:** §6 Unhandled Rejection Behavior.
- **Re-practice:* Write a 5-line program that creates a rejected promise with no handler. Run it and observe the crash and exit code. Then fix it with `.catch()` and verify the process exits normally. Write one sentence explaining why the crash-by-default behavior is a deliberate design decision.

**Gap 7.5 — "exec with string concatenation is fine as long as I quote the argument."**
- *Diagnostic:* User input `; rm -rf ~` inside an `exec` template string: what happens?
- If you did not identify this as command injection via shell metacharacter interpretation, you have this gap.
- **Re-read:** §8 `execFile` vs `exec` (Child Processes and Injection).
- **Re-practice:* Rewrite an `exec(`ping -c 1 ${host}`)` call using `execFile("ping", ["-c", "1", host])`. Test with a benign hostname, then with a hostile one (`8.8.8.8; echo pwned`). Observe that `execFile` treats the hostile string as a literal argument (ping fails with a DNS/argument error, not a shell execution).

---

## Retest Rule (applies to all chapters)

After completing the re-read and re-practice for your identified gap(s):

1. **Wait at least 24 hours** from the time you finished the exercise.
2. Retake the full quiz (all sections, not just the ones you failed).
3. A retake score of ≥ 80 closes the gap. Below 80: repeat the remediation cycle for the same chapter at greater depth — re-read the full lesson, not just the gap section, and write a one-page summary of the chapter in your own words before the next retake.
3. After **three failed attempts** on the same quiz, pause and seek structured review (a mentor, a peer, or a fresh walkthrough of the lesson) before attempting again. Three failures on the same material is a signal that the study method, not the effort, needs adjustment.

---

*End of Season 01 Remediation Bank. Version 1.0 — 2026-12-19.*
