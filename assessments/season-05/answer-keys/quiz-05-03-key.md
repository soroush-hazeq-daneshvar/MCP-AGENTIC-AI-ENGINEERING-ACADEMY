# Answer Key — Quiz 05-03

**Chapter:** 05-03 The Agent Loop: Observe, Reason, Act · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-05/lessons/05-03-the-agent-loop.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** Terminal states end the run and emit their artifact. `HUMAN_STOP` is one of the four terminals (goal met, cap hit, failure threshold, human stop): the operator's interrupt exits the loop, and the runtime checkpoints the transcript so the run's evidence survives. OBSERVING, AWAITING_MODEL, and EXECUTING are per-iteration states — the loop always returns from them to the decision point. **Trap:** A, B, and D are all mid-loop states; the trap is mistaking "the loop is waiting" for "the loop is over." **Lesson:** `05-03-the-agent-loop` §4.1 The Loop as a State Machine; §4.3 Termination Conditions.

### Q2 — Correct: D

**Why:** The loop's state is the runtime's: the message history (system, user, every assistant turn, every tool observation) plus the counters — iteration index, consecutive-failure count, token spend. The model has no memory between requests, so the *entire* state must be re-sent as the message history on every `/api/chat` call; nothing lives "in the model" between iterations. **Trap:** A is the stateful-model illusion; B and C deny the state that makes replay and debugging possible. **Lesson:** `05-03-the-agent-loop` §4.2 Per-Iteration State.

### Q3 — Correct: D

**Why:** "No `tool_calls` in the response" is the goal-met exit only. A loop with no other exits trusts the model to stop — and the model may not. The runtime must additionally enforce the iteration cap (bounded rounds), the failure threshold (progress-free iterations), and the human stop (operator interrupt with checkpoint). Bounded autonomy means *bounded*: all four terminals are runtime-enforced conditions, not model goodwill. **Trap:** A restates the Season 01 minimal loop and calls it complete; B and C each patch one hole and leave the others. **Lesson:** `05-03-the-agent-loop` §4.3 Termination Conditions.

### Q4 — Correct: B

**Why:** The observation contract has three clauses, and option B satisfies all of them: **bounded** (8,192 bytes with an explicit truncation marker, so no consumer mistakes partial for whole), **attributed** (`tool_name` matching the originating `tool_calls` entry), and **provenance-marked** (`[tool:parse_log_file id=17]`). **Trap:** A violates bounding outright; C changes the role (the result is a tool observation, not user content — the template would misrender it); D drops error observations, breaking both the repair loop and the transcript's completeness. **Lesson:** `05-03-the-agent-loop` §4.4 The Observation Contract.

### Q5 — Correct: B

**Why:** First-class means the transcript is architecture, not logging: complete (every request and response, every call and result *including failures*, every gate decision, the token stats), append-only (no revision — history is evidence), and durable (replayable for debugging, assertable in the scripted-reasoner tests, and the input to Season 04-grade audit trails). A debug print that summarizes or drops entries is exactly the artifact that cannot answer "what did the agent actually do." **Trap:** A reduces it to stderr; C invents a model dependency; D is a storage irrelevance. **Lesson:** `05-03-the-agent-loop` §4.5 The Transcript as a First-Class Artifact.

### Q6 — Correct: C

**Why:** `eval_count` is generated tokens and `eval_duration` is generation wall-time in nanoseconds, so the quotient scaled by 1e9 is tokens per second. Recording it per iteration is what makes the loop an instrumented system: "the agent is slow" becomes "iteration 5 re-prefilled 4,000 tokens of accumulated history and decoded slowly" — a line in the transcript you can act on (batch calls, bound results, cut context). **Trap:** A confuses throughput with quality; B invents a reset semantics; D confuses stats with transcript counters. **Lesson:** `05-03-the-agent-loop` §4.6 Instrumentation; the anchor sheet's stats row.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

Per-iteration states: **AWAITING_MODEL** (the runtime has built the payload and issued the `/api/chat` call — prefill over the whole history, then decode of the next message), **ACTING/EXECUTING** (validated `tool_calls` run under their per-call timeouts), and **OBSERVING** (results are shaped and appended; the counters update). Terminal states: **GOAL_MET** (no `tool_calls` — the success exit), **CAP_HIT**, **FAILURE_THRESHOLD**, **HUMAN_STOP**. The `/api/chat` call sits on the AWAITING_MODEL transition: one full inference request per iteration, whose prefill includes the entire accumulated history. The success exit must emit the *validated structured answer* — per the two-stage pattern, a final request with `format=<schema>` and no tools, parsed into the typed result. The failure terminals hand back the **transcript** (with the exception naming which terminal fired): the transcript is the debugging artifact; an exception without it is an unreconstructible failure.

**Grading guide:** 15 pts — three per-iteration states with the chat call placed (5), four terminals with the success exit identified and the two-stage emit named (6), failure terminals hand back the transcript (4). **Common traps:** placing `/api/chat` "around" the loop instead of on the awaiting transition; treating terminals as exceptions with no artifact. **Lesson:** `05-03-the-agent-loop` §4.1 The Loop as a State Machine; §4.3 Termination Conditions; 01-14 §4.5 The Two-Stage Pattern.

### Q8 — Reference answer

**Goal met** — trigger: the response carries no `tool_calls`; behavior: the two-stage finish (one `format=<schema>` request, no tools) and return the validated answer. **Iteration cap** — trigger: `iteration > max_iterations`; behavior: raise a loop-level error with the transcript; the model is not converging. **Failure threshold** — trigger: `consecutive_failures >= max_consecutive_failures` (reset on any success); behavior: abort with the transcript and the failure pattern identified. **Human stop** — trigger: the operator's signal; behavior: checkpoint the transcript and state, preserving the run for resume. Why the threshold in addition to the cap: the classic pathology is the model *repeating the same failing call* — e.g., the same `invalid_arguments` every round. It is making no progress, but it is also not exceeding the round budget quickly, so cap-only lets it burn iteration after iteration — and **every wasted iteration re-prefills the entire accumulated history** (all prior calls and results), so a stuck pattern is expensive in both time and context. The threshold detects zero progress directly and stops it early.

**Grading guide:** 15 pts — four conditions, trigger + post-termination behavior each (8, 2 each), the threshold-vs-cap argument with the named pathology (4) and the prefill cost (3). **Common traps:** resetting `consecutive_failures` on any tool call rather than on success; arguing the threshold is "redundant with the cap." **Lesson:** `05-03-the-agent-loop` §4.3 Termination Conditions; 01-14 §7 Round-Trip Cost Anatomy.

### Q9 — Reference answer

Contents: every request payload and response, every tool call with its arguments, every observation (success *and* failure, shaped per the contract), every gate decision (allowed/refused, and why), timestamps, and the per-iteration stats (`prompt_eval_count`, `eval_count`, `eval_duration`). Properties: **append-only** — entries are added, never edited or removed, because a revised transcript is falsified evidence; **complete** — the failures and refusals are the most valuable entries in a postmortem; **durable** — persisted, not printed. Gated-action mapping (04-08): the audit record is written **before the effect commits** (write-before-commit — no unauditable actions), and the record carries the **approval decision** — the durable answer to "who authorized this." The agent transcript is the run-level superset of that chain: the same append-only discipline, applied to the loop.

**Grading guide:** 15 pts — the content enumeration including failures and gate decisions (6), append-only with the evidence rationale (4), the 04-08 mapping (write-before-commit + approval decision recorded) (5). **Common traps:** "successes only" transcripts; treating the transcript and the audit trail as unrelated systems. **Lesson:** `05-03-the-agent-loop` §4.5 The Transcript as a First-Class Artifact; 04-08 §Write-Before-Commit, §Audit Record.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** ① is the **human stop** (`stop_flag` set — operator interrupt), ② is the **iteration cap** (`max_iterations` exceeded), ③ is the **goal met** (no `tool_calls` in the response — the model stopped), ④ is the **failure threshold** (`max_consecutive_failures` reached). ③ is the success exit: `_finish` must run the two-stage completion — one final `/api/chat` with `format=<schema>` and no tools — and hand back the *validated structured result* (a pydantic-validated object, not raw prose) for the run to be complete.

**(b)** The reset-on-success-only rule makes the counter track **progress-free iterations**. The pathology it catches: the model repeating the same failing call — the same tool, the same arguments, the same `invalid_arguments` result — every round. That pattern may never exceed the iteration cap before it has consumed most of the budget, and cap-only handles it at the end. The threshold detects it after three consecutive failures and stops now. Each wasted iteration before then is expensive because the request **re-prefills the entire accumulated history** — all prior assistant turns and tool results — so a stuck pattern pays a growing prefill bill per round while learning nothing.

**(c)** The observation contract holds for failures because the model must be able to *react*: a failed call still yields a shaped observation — structured and specific (which tool, which code: `invalid_arguments`/`unknown_tool`/`tool_failed`, what was wrong) — which is the input to the repair loop. Dropping error outcomes breaks two things: **(1) self-correction** — without the structured error in context, the model cannot fix its arguments or pick another tool, so the loop loses the property that makes errors cheap; **(2) evidence** — the transcript stops being complete, so debugging, tests, and any downstream audit cannot reconstruct what was attempted and refused.

**Grading guide:** (a) 9 pts — the four matches (4, 1 each), success exit + the two-stage validated emit (5, split: two-stage request 3, validated-object-not-prose 2). (b) 8 pts — progress-free iteration semantics with the repeated-failure pathology (5), the re-prefill cost (3). (c) 8 pts — the shaped error observation as repair-loop input (4), two breakages named: self-correction and transcript completeness (4, 2 each). **Common traps:** claiming the threshold and cap are redundant; treating errors as exceptions to raise inside the loop (the executor "never raises" is the design); answering (a) with `_finish` returning the raw message content. **Lesson:** `05-03-the-agent-loop` §4.3 Termination Conditions; §4.4 The Observation Contract; 01-14 §4.4 The Loop Contract.

---
*End of answer key.*
