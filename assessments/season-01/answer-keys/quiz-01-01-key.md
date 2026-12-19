# Answer Key — Quiz 01-01

**Chapter:** 01-01 Protocols, APIs, System Boundaries · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-01/lessons/01-01-protocols-apis-system-boundaries.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** A protocol is an *agreement* — message formats, semantics, and rules — that two independently written programs can rely on without sharing code. A library is *code you execute inside your own process*, sharing your memory, runtime, and failure domain. The distinction is about agreements vs. code, and it determines everything else: versioning, trust boundaries, and who must parse whose output. **Trap:** D reverses the roles — protocol-level thinking is exactly what protocols *avoid* tying to function signatures, and a library defines behavior, not a shared wire contract. A and C describe usage patterns, not the essential difference.
**Lesson:** `seasons/season-01/lessons/01-01-protocols-apis-system-boundaries.md` §2 Fundamental Concepts (protocol vs library vs framework).

### Q2 — Correct: C

**Why:** With N clients and M servers, pairwise integration costs N×M = 8×5 = 40 bespoke integrations. With one shared protocol, each participant implements the protocol once — 8+5 = 13 implementations — and every pair interoperates. The whole point of a protocol is converting N×M bilateral work into N+M unilateral work. **Trap:** A/D miscount by adding 8+5 and calling it a day; B counts the protocol implementations but never removes the 40 pairwise projects. Note that 13 implementations are not free — a protocol has a fixed, front-loaded specification cost — which is why you only pay it when N+M is large enough.
**Lesson:** `seasons/season-01/lessons/01-01-protocols-apis-system-boundaries.md` §3 The N×M Interoperability Problem.

### Q3 — Correct: A

**Why:** A function call into another Python module stays inside one address space — no kernel boundary is crossed, so it is not inter-process communication. Pipes, local sockets, and shared memory segments all cross the process boundary (the latter directly, via mapped pages, which is precisely why it needs explicit synchronization and is rarely safe for trust isolation). **Trap:** candidates often dismiss shared memory as "memory, not communication," but it is a legitimate (if dangerous) IPC mechanism.
**Lesson:** `seasons/season-01/lessons/01-01-protocols-apis-system-boundaries.md` §4 Process Boundaries and IPC Mechanisms.

### Q4 — Correct: D

**Why:** The OS enforces per-process memory protection and per-credential permission checks. Data, file descriptors, and authority do **not** silently leak across a process boundary — they cross only through channels you open, and every such channel is a place you can inspect, filter, and drop privileged material. That is what makes "run untrusted code in a child process" a containment strategy. **Trap:** A is false (processes run as their own credentials), B is false (OS pipes are plaintext), C is false (descriptor inheritance is opt-in via `pass_fds`/`close_fds` controls).
**Lesson:** `seasons/season-01/lessons/01-01-protocols-apis-system-boundaries.md` §5 Process Boundary as Security Boundary.

### Q5 — Correct: B

**Why:** In a framed STDIO transport, stdout carries a byte stream whose meaning is fixed: newline-delimited protocol messages. The string `worker starting` is not JSON, so the parent's parser fails on it. Stderr carries no protocol meaning, so it is the side channel for logs and diagnostics — the parent can log it, display it, or ignore it without ever confusing it with frames. **Trap:** D fails in practice because you cannot reliably distinguish content on a stream that already has a defined grammar.
**Lesson:** `seasons/season-01/lessons/01-01-protocols-apis-system-boundaries.md` §6 STDIO as a Transport.

### Q6 — Correct: C

**Why:** L1 cache is ~1 ns, RAM ~100 ns, an SSD random read ~100 µs, a same-datacenter round trip ~0.5 ms, a cross-continent round trip ~100–150 ms. Each rung is roughly 100–1000× the previous one, which is why "just add a network hop" and "just read from disk" are never free statements. **Trap:** the two plausible wrong orderings swap cache-vs-RAM (A, D) or SSD-vs-network (B, D); both orderings matter because they drive architecture decisions (caching, batching, co-locating compute with data).
**Lesson:** `seasons/season-01/lessons/01-01-protocols-apis-system-boundaries.md` §7 The Latency Ladder.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

A request/response exchange is a paired message flow: the caller sends a request that carries a correlation id, blocks (or awaits) until the response arrives, and the response carries the result or an error. A notification is a one-way message with no response expected at all — the sender does not wait and the receiver must not reply. A streaming interaction is a long-lived channel over which multiple messages flow in one or both directions — progressive results, updates, or events — instead of one final reply. Streaming is the right choice when results arrive incrementally or over a long duration, e.g., tailing log lines to a client as they are produced, or a tool that returns progress updates during a slow analysis, so the caller sees output as it exists instead of waiting minutes for a single monolithic response.

**Grading guide:** 6 pts for request/response (id correlation + paired reply), 4 pts for notification (one-way, no reply ever), 5 pts for streaming + concrete example. Accept any realistic example (log tailing, token streaming, progress events).
**Common traps:** describing notifications as "requests the server may ignore" (implies a reply is possible); describing streaming as "a faster request/response."
**Lesson:** §6 STDIO as a Transport and §8 Interaction Styles (request/response vs notification vs streaming).

### Q8 — Reference answer

REST's advantage: it is built on a small, uniform, already-deployed contract — HTTP verbs, URLs, status codes — with excellent universal tooling, caching, and human-debuggability; resources are independently evolvable and GETs are safe/idempotent. RPC's advantage: the operation itself is first-class, so the interface states intent directly (e.g., `restartPod`, `validateSchema`) with typed parameters and results, without contorting intent into URL/verb/representation choices. An RPC style is the better choice when you control both endpoints of a closed interface between programs (not humans) and the operations are commands/actions rather than CRUD over representations — for example, a host agent exposing `collectLogs(from, to)` and `restartService(name)` to a control plane, or MCP itself, which is a JSON-RPC protocol precisely because tools and prompts are operations, not addressable resources.

**Grading guide:** 5 pts per style advantage, 5 pts for the RPC-fits-better situation with a reason. Any defensible example counts.
**Common traps:** claiming REST is "simpler" without saying at what (uniformity/tooling, not expressive power); picking an example where REST is obviously the better fit.
**Lesson:** §8 REST vs RPC Styles.

### Q9 — Reference answer

Adding an optional field is backward compatible because both old and new readers can process every message: the sender of v2 includes a field the v1 receiver never reads, and a v1 receiver can still send a message a v2 receiver accepts, because the field is optional and its absence has a defined, harmless meaning. No existing field's name, type, or required-ness changed, so old parsing logic keeps working. Compatibility breaks when a change makes some previously valid messages invalid or changes the meaning of existing data — examples: renaming or removing an existing field that v1 receivers require; making a previously optional field mandatory (old senders now produce invalid messages); changing a field's type from number to object; or changing the semantics of an existing value (v2 interprets `0` as an error code where v1 read it as a count).

**Grading guide:** 8 pts for why optional-add is compatible (both directions survive: new sender → old receiver; old sender → new receiver), 7 pts for a genuine break with the mechanism named. Any correct break example counts.
**Common traps:** "backward compatible" means old code keeps working against new messages — many learners only check the new-code-reads-old-message direction ("that's forward compatibility"); vague answers like "any change to a response breaks compatibility."
**Lesson:** §9 Versioning and Backward Compatibility.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The crashing line is the **first line of `worker.py`**: `print("worker starting", flush=True)`.

**(b)** The parent's `readline()` does not return the first protocol response — it returns the *first line on stdout*, and the worker writes its startup log line to stdout before reading any request. So `proc.stdout.readline()` yields `"worker starting\n"`. The parent then passes that string to `json.loads(...)`, which fails immediately because it is not JSON — `JSONDecodeError` is raised on the *first* iteration, before the parent's own `print` ever runs. The mechanism is exactly the framing violation from Q5: stdout is a single byte stream with one meaning (newline-delimited JSON frames), and any non-JSON line on it corrupts the framing contract.

**(c)** The minimal fix is to send the log line to stderr:

```python
print("worker starting", file=sys.stderr, flush=True)
```

With that fix, stdout contains only protocol frames. The parent writes the `ping` request, flushes, and `readline()` returns `{"result": "pong"}`; the loop repeats with the `echo` request and `readline()` returns `{"result": "hello"}`. The output is:

```
reply: pong
reply: hello
```

**Grading guide:** 8 pts for (a) — the exact line, not just "the print statement"; 10 pts for (b) — must name *which* line arrives first and that `json.loads` rejects non-JSON text (partial credit if they only say "the log breaks the protocol"); 7 pts for (c) — stderr fix plus the correct expected output.
**Common traps:** blaming `text=True` or missing `flush`; proposing `communicate()` (deadlocks here); proposing to filter log lines in the parent by content (fragile); moving the log *after* the loop instead of to stderr (fixes the crash for one message but leaves the framing contract broken).
**Lesson:** §6 STDIO as a Transport (newline-delimited framing; stdout is protocol frames; stderr is logs).
