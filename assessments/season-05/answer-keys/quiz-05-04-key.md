# Answer Key — Quiz 05-04

**Chapter:** 05-04 Tool Selection and Task Decomposition · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-05/lessons/05-04-tool-selection-and-task-decomposition.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The model never sees your source code, docstrings, or intentions — the `tools` array in the request is the model's entire knowledge of the tool surface. `name` is an identifier, `parameters` are types and bounds, and the `description` strings are what the model reads to decide whether, when, and how to call — the selection decision procedure. **Trap:** A is the docstring illusion (introspection is *your* tooling, not the model's); C and D invent channels that do not exist. **Lesson:** `05-04-tool-selection-and-task-decomposition` §4.1 Descriptions as the Selection Signal; 01-14 §4.2 Tool Schema Design.

### Q2 — Correct: D

**Why:** "Get data" gives the model no purpose, no inputs, no outputs, and no exclusion rule, so selection becomes a guess in both directions: **over-selection** (calling it when another tool fits — wasted round-trips and context tokens) and **under-selection** (skipping it when it is the right one — the model then fabricates the facts instead). Descriptions are API documentation — what it does, when to use it, when *not* to, with the pointer to the alternative — because they are the model's decision procedure. **Trap:** B and C each describe half the failure or none of it; A assumes inference the schema cannot supply. **Lesson:** `05-04-tool-selection-and-task-decomposition` §4.1 Descriptions as the Selection Signal; 01-14 §Common Mistakes (vague descriptions).

### Q3 — Correct: C

**Why:** This is the repair loop, end to end: the model's arguments are **untrusted input**, so they are validated *before* execution — pydantic's `le=500` rejects `max_lines`, and the rejection is appended as a structured tool result (`invalid_arguments` plus the schema message naming the field and the bound). On the next round the model reads what was wrong and re-calls with a valid value. No crash, no silent clamp — the loop self-heals because the error is specific and actionable. **Trap:** A treats a model error as a crash (that is the protocol-error response, and it is wrong here); B's silent clamp hides the failure and teaches the model nothing; D abandons validation entirely — the bound exists to protect the context budget. **Lesson:** `05-04-tool-selection-and-task-decomposition` §4.3 Failure Modes and the Repair Loop; 01-14 §4.3 Argument Validation.

### Q4 — Correct: C

**Why:** Independent calls batch into **one round-trip** (the `tool_calls` array exists for exactly this), but the batch runs under a **governor** — bounded concurrency (`Semaphore(4)`) with a **per-call timeout**. The governor protects the targets from a 12-way hammer and the fleet from noisy-neighbor starvation (01-06, 04-08); the timeout keeps one hung handler from pinning a governor slot forever. **Trap:** A serializes at 12× the latency for no protective gain; B is the unbounded `gather` the lesson explicitly forbids — reads still consume connections, memory, and target capacity; D hands an operational bound to the model. **Lesson:** `05-04-tool-selection-and-task-decomposition` §4.2 Decomposition Patterns (parallel fan-out with governors); 01-06 §Bounded Concurrency; 04-08 §Per-Tenant Governors.

### Q5 — Correct: D

**Why:** `restart_nginx` is not in the registry, so the deterministic response is a structured `unknown_tool` error result — appended as an observation, listing the available tools (the model usually recovers by re-selecting). This is the capability envelope working as designed: hallucinated names, injected names, and steering attempts all fail the same way — nothing outside the envelope is invocable. **Trap:** A widens the envelope on demand, defeating it; B discards the feedback that drives recovery; C misclassifies a tool error as a protocol error — the model can recover from a wrong name; it cannot recover from a crashed loop. **Lesson:** `05-04-tool-selection-and-task-decomposition` §4.4 The Allowlist as the Capability Envelope; 01-14 §4.4 The Loop Contract.

### Q6 — Correct: D

**Why:** The envelope bounds everything the model can invoke: each registry entry is a deliberate, reviewed unit — schema, validation model, implementation, read/write classification — and nothing outside it is reachable, whatever the model or an injected instruction requests. That makes the allowlist the first deterministic defense against steering (Season 04): an instruction can only ever name tools that exist, and each of those carries its own scope and gate. **Trap:** A reduces the envelope to token accounting; B denies the mechanism; C splits the envelope by method when the classification is per-tool and deliberate. **Lesson:** `05-04-tool-selection-and-task-decomposition` §4.4 The Allowlist as the Capability Envelope; 01-14 §12 Security Implications.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The rules: **names** are identifiers — lowercase snake_case, verb-first, stable across releases (`parse_log_file`, not `parseLog` or prose). **Descriptions** are API documentation: what the tool does, its inputs and outputs, when to use it — and critically, when *not* to use it, naming the alternative ("Do NOT use for current metrics — use host_metrics instead"), because that exclusion clause is what prevents over-selection. **Per-property descriptions** on every parameter (a parameter without one is a parameter the model guesses at), with `enum` for closed sets (`metric: cpu|memory|disk`) and bounds (`max_lines: 1–500`) so invented values fail validation rather than executing. The budgeting consequence: the `tools` array is serialized into **every** request that carries it — roughly 600–1,000 tokens for three tools — so it is a per-request context cost, and stage 2 of the two-stage pattern omits tools partly for this reason. The cost of vagueness: both selection failure modes at once — wasted calls when the tool doesn't fit, hallucinated facts when it did.

**Grading guide:** 15 pts — name rules (2), description-as-documentation incl. the when-not clause (5), per-property descriptions + enum/bounds (4), the per-request token cost (2), the vague-description consequence (2). **Common traps:** treating descriptions as UI text; omitting the when-not clause (the most commonly graded deduction). **Lesson:** `05-04-tool-selection-and-task-decomposition` §4.1 Descriptions as the Selection Signal; 01-14 §4.2, §7.

### Q8 — Reference answer

**Sequential:** each step's observation selects the next — `service_status("nginx")` shows the service down → its observation motivates `parse_log_file("/var/log/nginx/error.log", pattern="error")` → that observation motivates correlating `host_metrics`. **Parallel fan-out with governors:** the twelve per-host metric reads are independent, so they are requested as one batched `tool_calls` round and executed concurrently under a governor (`Semaphore(4)`) with per-call timeouts — one round-trip instead of twelve, bounded pressure on the fleet. **Conditional:** the branch is decided from observations — "if the service is down, read the journal; else read the metrics" — and in an agentic flow the *model* decides the branch from what it has observed, not a hardcoded `if`. That is the decomposition test: the moment the branching rule is enumerable in advance, the flow is a pipeline and the determinism check applies; the moment it depends on what the tools return, it is agentic and must live in the loop, under the runtime's bounds.

**Grading guide:** 15 pts — three patterns defined (6, 2 each) with a plausible fleet example each (3), the who-decides-the-branching point with the determinism-check tie-in (6). **Common traps:** fan-out without the governor; "conditional" implemented as developer-hardcoded branching (that is a pipeline wearing an agent's name). **Lesson:** `05-04-tool-selection-and-task-decomposition` §4.2 Decomposition Patterns; cross-reference `05-01` §4.4 The Determinism Check.

### Q9 — Reference answer

**Over-selection** — symptom: unnecessary calls, spent round-trips and schema tokens, context clutter; deterministic layer: the description's when-not clause plus the grounding rule; self-heal: the results still come back and the loop proceeds, but the *fix* is at design time (better descriptions, fewer tools — add tools only when the model demonstrably fails without them). **Under-selection** — symptom: the model answers from imagination instead of calling the right tool (fabricated log lines, invented statuses); deterministic layer: the grounding rule ("never invent data; if you did not read it in a tool result, say so") — and the audit/question "which tool result supports this claim?"; self-heal: the system prompt plus descriptions that state *when to use* the tool. **Hallucinated arguments** — symptom: plausible-but-wrong values (`max_lines: 99999`, a path outside the allowed prefix); deterministic layer: pydantic validation **before execution** (typed fields, bounds, path-prefix validators); self-heal: the structured `invalid_arguments` error re-enters context and the model retries corrected. The class split: all three are **tool errors** — failures the model can act on, fed back as observations. **Protocol errors** (your integration bugs: malformed `tool_calls`, registry inconsistency) are *not* repair-loop material — they crash loudly, never masquerading as tool output.

**Grading guide:** 15 pts — three modes × (symptom, deterministic layer, self-heal) (12, 4 each), the tool-vs-protocol class split (3). **Common traps:** fixing over-/under-selection with prompt-hardening rather than descriptions and the grounding rule; routing protocol errors through the repair loop. **Lesson:** `05-04-tool-selection-and-task-decomposition` §4.3 Failure Modes and the Repair Loop; 01-14 §4.4 The Three Failure Classes.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** Three failure modes are caught deterministically, each returning a **structured record instead of an exception**: `unknown_tool` (the name is not in the registry — the capability envelope working, with the available list in the message), `invalid_arguments` (pydantic rejects the model's values), and `tool_failed` (the handler timed out after `timeout_s`). The ordering property that makes the repair loop work: **validation happens before the handler runs** — `tool.model.model_validate(...)` precedes `tool.handler(args)` — so invalid arguments never execute, and every rejection is shaped feedback the model can act on next round.

**(b)** The governor bounds concurrency at 4 so the twelve-call batch cannot hammer the fleet: it protects the **targets** (twelve simultaneous connections to monitoring endpoints) and prevents **noisy-neighbor starvation** — one agent's sweep occupying every worker slot while other tenants wait (01-06's bounded concurrency, 04-08's per-tenant governor). `asyncio.wait_for(..., timeout=10.0)` adds what the semaphore cannot: a **per-call wall-clock ceiling** — without it, one hung handler pins a governor slot indefinitely and the bounded sweep stalls behind it; a governor without timeouts is the same failure moved, not solved.

**(c)** Each entry must be appended to the transcript as a `{"role": "tool", "content": ..., "tool_name": name}` observation before the next `/api/chat` — including the failure entries. The failure codes are not exceptions to swallow: `unknown_tool`, `invalid_arguments`, and `tool_failed` are shaped observations with their code and message in the content, provenance-marked like any result. That satisfies the observation contract (every outcome — success or failure — becomes a bounded, attributed observation) and feeds the repair loop (the model reads the code, corrects the arguments or re-selects, and continues within the loop's bounds).

**Grading guide:** (a) 9 pts — the three codes with their returns (6, 2 each), validate-before-execute ordering (3). (b) 8 pts — the two governor protections, named (4, 2 each), the timeout's distinct role vs the semaphore (4). (c) 8 pts — append as `role: "tool"` observations before the next request (4), failures as shaped observations feeding repair + observation contract (4). **Common traps:** calling the failure records protocol errors; answering (b) with "reads are harmless" (unbounded reads are exactly the noisy-neighbor case); dropping failure entries from the transcript. **Lesson:** `05-04-tool-selection-and-task-decomposition` §4.2 Decomposition Patterns; §4.3 Failure Modes and the Repair Loop; 04-08 §Per-Tenant Governors and Output Caps.

---
*End of answer key.*
