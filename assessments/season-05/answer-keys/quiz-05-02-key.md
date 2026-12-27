# Answer Key — Quiz 05-02

**Chapter:** 05-02 Anatomy of an Agent · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-05/lessons/05-02-anatomy-of-an-agent.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** Termination is a runtime responsibility by construction: the iteration cap, the failure threshold, and the human stop are checks the runtime performs *around* the model, precisely because the model cannot be trusted to bound itself. The reasoner proposes the next action; it does not own the loop. **Trap:** A is the misconception the anatomy exists to dismantle — "the model decides when it's done" is only the *goal-met* exit, and even that is detected by the runtime's absence-of-`tool_calls` check; C and D confuse visibility with authority. **Lesson:** `05-02-anatomy-of-an-agent` §4.1 Four Components as Typed Interfaces.

### Q2 — Correct: C

**Why:** The reasoner is an interface because the loop's correctness must not depend on which chat backend answers. Season 01's `OllamaClientProtocol` already made `OllamaClient` and `FakeOllamaClient` interchangeable; Season 05 promotes that to the anatomy: the same runtime runs against the real Ollama in production and against a scripted reasoner in tests, giving deterministic, offline labs where the assertions are on controls, not model behavior. **Trap:** A overstates API instability (the shapes are verified); B is a portability benefit but not the design reason; D is nonsense — typing is a compile-time property. **Lesson:** `05-02-anatomy-of-an-agent` §4.1 Four Components as Typed Interfaces; §4.3 The Scripted Reasoner.

### Q3 — Correct: D

**Why:** The scripted reasoner turns the test's subject into the agent's machinery: every request is recorded for assertion, the script's exhaustion proves the loop made exactly the anticipated number of requests, and the assertions land on the controls — what executed, what was blocked, what was audited. The model's actual behavior is irrelevant to the outcome, which is what makes the test deterministic and offline. **Trap:** A inverts the design (model behavior is deliberately excluded); B invents a sampling claim; C is the one thing the scripted substrate deliberately does *not* require. **Lesson:** `05-02-anatomy-of-an-agent` §4.3 The Scripted Reasoner.

### Q4 — Correct: D

**Why:** The shaper's contract is bound-attribute-mark: cap the content at the byte budget *with an explicit truncation marker* (so the model knows it is partial), attribute it to the calling tool (`tool_name` matching the `tool_calls` entry), and mark provenance so the origin channel is readable by model, harness, and audit alike. That is what lets a 200 KB log dump enter the transcript without evicting the conversation or laundering its origin. **Trap:** A ignores the context budget and the injection surface; B confuses storage compression with context bounding (the model reads tokens, not gzip); C inverts authority — shaping is deterministic policy, not a model referendum. **Lesson:** `05-02-anatomy-of-an-agent` §4.4 The Observation Shaper; cross-reference 04-05 §Provenance Marking, 04-08 §Output Caps.

### Q5 — Correct: B

**Why:** The mark is metadata your harness adds on entry to context: it nudges the model to treat bracketed content by origin, and — the load-bearing half — it lets the harness and the audit trail enforce policy on marked spans and trace which channel carried what. But per Season 04's separation of threats from controls, the mark is not the boundary: an injected instruction that survives inside a marked span is still stopped by the action layer (allowlists, gates), not by the bracket. **Trap:** A claims a guarantee Season 04 explicitly refuses to claim (prompt-hardening is not a control); C invents a specification mandate; D removes bounding, which is independent and still required. **Lesson:** `05-02-anatomy-of-an-agent` §4.4 The Observation Shaper; 04-05 §How Provenance Marking Works Mechanically.

### Q6 — Correct: C

**Why:** `_execute_tool_call` is the anatomy's seam made visible: the first half — resolve the tool in the registry, pydantic-validate the untrusted arguments, execute under a timeout — is the executor; the second half — serialize the result (success or `ToolError`) into a shaped `role: "tool"` observation and append it — is the observer. Season 05's split into two typed components exists because these are different contracts with different substitutes (a scripted executor; a shaping observer), not because the Season 01 code was wrong. **Trap:** A and B each grab half the method; D misattributes the whole thing to the reasoner, which by definition only sees shaped context. **Lesson:** `05-02-anatomy-of-an-agent` §4.2 The Season 01 Loop Mapped onto the Anatomy.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

`run()` is the **runtime**: it owns the message history, the iteration cap, the per-iteration sequencing, the two-stage finish (tool loop → `format=<schema>` final report), and the `trace`. `self._client` behind the payload construction is the **reasoner** boundary: the runtime builds the `/api/chat` payload (model, messages, `tools`, options) and calls `chat(payload)` — everything the loop knows about the model is that one typed call. `_execute_tool_call` is **executor + observer** compressed into one method: resolve/validate/execute-under-timeout (executor), then shape-and-append the result or a `ToolError` as a `role: "tool"` message (observer). The `trace` list is the transcript's ancestor: the first-class artifact before it was promoted. The Season 05 refactor splits `_execute_tool_call` at its natural seam and promotes the trace to a durable artifact; what stays exactly as it was: the loop contract itself — message shapes, the allowlist, validation-before-execution, the cap, and the two-stage pattern.

**Grading guide:** 15 pts — the four mappings with named code (10), the split-and-promoted refactor statement (3), what is retained unchanged (2). **Common traps:** mapping the trace to the observer (it is the runtime's transcript); claiming Season 05 rewrites the loop contract. **Lesson:** `05-02-anatomy-of-an-agent` §4.2 The Season 01 Loop Mapped onto the Anatomy.

### Q8 — Reference answer

- `Runtime`: `run(task: str) -> Result` — *own the loop: state, bounds, termination; return the artifact or raise with the transcript.*
- `Reasoner`: `chat(payload: dict) -> dict` — *one constrained chat request; the only component that touches a model.*
- `Executor`: `execute(call: dict) -> Outcome` — *resolve, validate, execute under timeout; never raise — return an outcome that may be a failure.*
- `Observer`: `observe(call: dict, outcome: Outcome) -> dict` — *shape the outcome into a bounded, attributed, provenance-marked message for the transcript.*

The substitutability argument: the **reasoner** must be swappable (real `OllamaClient` ↔ scripted `ScriptedReasoner`) so tests are deterministic and offline; the **executor** must be swappable (real fleet tools ↔ recording stubs) so tests can assert what *would* execute; the **runtime** and **observer** are the harness under test and stay real. Swapping any component is safe only because each is a typed interface with a stated contract — which is the difference between an anatomy and a folder layout.

**Grading guide:** 15 pts — four signatures with one-line contracts (8, 2 each), the substitution argument naming at least the reasoner swap and what it buys (7; 4 if only the reasoner swap is named). **Common traps:** interfaces without contracts (signatures only); substituting the runtime "for testing" (the runtime is the subject under test). **Lesson:** `05-02-anatomy-of-an-agent` §4.1 Four Components as Typed Interfaces; §4.3 The Scripted Reasoner.

### Q9 — Reference answer

In order: **(1) Bound** — truncate the content to the byte budget (e.g., 8,192 bytes) and append an explicit truncation marker so no consumer mistakes a partial result for the whole; unbounded results flood the context (01-14's 8,000-token failure mode) and every later round-trip re-prefills the flood. **(2) Attribute** — set `tool_name` byte-identical to the `name` in the originating `tool_calls` entry, or the chat template misattributes the result and the model may loop. **(3) Mark** — wrap with the provenance prefix (`[tool:parse_log_file id=17]: …`) so the origin channel is readable by the model, enforceable by the harness, and auditable. "Just append the raw result" is wrong from three directions: **context budget** — the 200 KB dump evicts earlier history and re-prefills forever after; **injection surface** — raw tool output is the prime indirect-injection channel (04-05), and bounding is what keeps a payload from flooding while marking is what makes it traceable; **audit** — an unattributed, unmarked result cannot be traced to a call, so the transcript stops being evidence.

**Grading guide:** 15 pts — the three ordered steps with their reasons (9, 3 each), the three-direction failure argument (6, 2 each). **Common traps:** bounding without the truncation marker (the model cannot know it is reasoning over a partial record); treating the mark as the security control (it is the traceability half). **Lesson:** `05-02-anatomy-of-an-agent` §4.4 The Observation Shaper; 01-14 §Common Mistakes (output flooding); 04-05 §The Defense Stack.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The `AssertionError` catches a **loop that made an unscripted request** — the run deviated from the anticipated transcript (an extra iteration, a retry the test didn't model, or a runaway loop). Failing loudly is right because the test substrate's job is to make the run's shape *assertable*: a default response would silently mask the deviation, and the test would pass while the loop's control flow drifted. Exhaustion is a detection mechanism for the loop's bounds, exactly like the iteration cap in production — the same discipline on both sides of the test/production line.

**(b)** The assertions prove the observer applied its contract: `tool_msgs[0]["tool_name"] == "service_status"` checks **attribution** (the result is bound to the calling tool, byte-identical to the `tool_calls` name), and `content.startswith("[tool:service_status")` checks **provenance marking** (the harness wrapped the content before it entered the context). A bare `{"role": "tool", "content": "nginx: active"}` would fail both: no `tool_name` attribution (or a mismatched one) and no mark — an unbounded, origin-less observation entering context, precisely the shape 04-05 and 04-08 forbid.

**(c)** Because the script is deterministic, the assertions are on the **controls**: that exactly two reasoner requests were made (one call round, one answer round), that the tool executed once, that the observation was shaped correctly. Nothing is asserted about what the model "decided" — the decisions were scripted. With a real Ollama client, the number of iterations, the tool chosen, and the arguments would all vary run to run: the count assertion would be flaky, the selection assertion would be untestable, and the test would measure the model rather than the machinery the season is building.

**Grading guide:** (a) 8 pts — unscripted-deviation detection (4), fail-loud rationale tied to assertability of the run's shape (4). (b) 9 pts — attribution property (3), provenance property (3), the bare-result failure named concretely (3). (c) 8 pts — assertions-on-controls/decisions-scripted (4), the flakiness/untestability under a real client (4). **Common traps:** reading script exhaustion as "the model failed" (the model is irrelevant here); calling the mark a security boundary (Q5's trap again); asserting model behavior in the (c) answer. **Lesson:** `05-02-anatomy-of-an-agent` §4.3 The Scripted Reasoner; §4.4 The Observation Shaper.

---
*End of answer key.*
