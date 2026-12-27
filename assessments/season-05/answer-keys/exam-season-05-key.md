# Answer Key — Season 05 Final Examination

**Season:** 05 — Agentic AI Fundamentals and Principles · **Total:** 100 points · **Pass:** ≥ 80
**Lessons:** `seasons/season-05/lessons/05-01-from-llm-applications-to-agents.md` … `05-10-building-a-controlled-agent-loop.md`
**Sources:** the Ollama chat API as verified in Season 01 (`/api/chat`, tools, `format`, `options`, stats); the Season 02 fleet-bridge protocol (`02-04`, `02-11`); the Season 04 security posture (`04-05`, `04-06`, `04-08`); the three verified papers for their patterns (ReAct 2210.03629 · Reflexion 2303.11366 · Plan-and-Solve 2305.04091).
**Weight check:** A 20 × 1 = 20 · B 8 × 2.5 = 20 · C 2 × 10 = 20 · D 30 · E 10 = **100**.

---

## Section A — Conceptual Knowledge (20 × 1 pt)

Correct answers: **A1 C · A2 B · A3 D · A4 A · A5 B · A6 C · A7 A · A8 D · A9 B · A10 C · A11 D · A12 B · A13 C · A14 A · A15 D · A16 B · A17 C · A18 A · A19 D · A20 B**

### A1 — Correct: C (05-01)

**Why:** The defining move from application to agent is the closed loop — perceive (observations from tool results), reason, act (tool calls), repeat, toward a goal, with the harness executing each action and feeding observations back. An LLM application is one request in, one typed response out; no loop, no autonomy, no accumulated observations.
**Lesson:** `seasons/season-05/lessons/05-01-from-llm-applications-to-agents.md` §From Application to Agent.

### A2 — Correct: B (05-01)

**Why:** When the action sequence is known in advance and deterministic, a fixed pipeline is cheaper, more testable, and more reliable — the agent's flexibility buys nothing and costs determinism. Agents earn their keep on open-ended tasks where the needed sequence cannot be known ahead of time. A and C are ordinary reasons to add tools; D is a legitimate agent concern, not a disqualifier.
**Lesson:** `05-01-from-llm-applications-to-agents.md` §When Not to Build an Agent.

### A3 — Correct: D (05-02)

**Why:** The four components: the **reasoner** (the local LLM behind `POST /api/chat`), the **tool surface** (registry + the fleet bridge beneath it), the **context** (working memory with its budget manager), and the **loop** (the orchestrator owning the state machine and the policy attachment points). A is request anatomy; B and C are other architectures' vocabularies.
**Lesson:** `05-02-anatomy-of-an-agent.md` §The Four Components.

### A4 — Correct: A (05-02)

**Why:** The schema is the model's only documentation (01-14 §4.2, 02-05): it never sees source code, docstrings, or intentions — so the description must be API documentation including when *not* to use the tool, and its quality directly drives selection quality. B and D invent channels that do not exist; C inverts the rule.
**Lesson:** `05-02-anatomy-of-an-agent.md` §The Tool Surface (Schema as Only Documentation).

### A5 — Correct: B (05-03)

**Why:** The observation contract: serialize to a string, attribute via `tool_name` (byte-identical to the requested name — misattribution causes loops), bound the size, append as `{"role": "tool", ...}`. The "always something well-formed" rule is what makes the loop self-healing on tool errors. A breaks the pairing exactly when it matters; C removes the observation from the loop; D contradicts the string-serialization rule.
**Lesson:** `05-03-the-agent-loop.md` §The Observation Contract.

### A6 — Correct: C (05-03)

**Why:** The state machine: `running → paused` on the HITL gate or an operator interrupt; `running → done` when the model answers with no `tool_calls`; `running → failed` on cap or budget exhaustion; `paused → running` on the operator's decision. A ignores the normal exit; B hands a control transition to the model; D would loop forever by design.
**Lesson:** `05-03-the-agent-loop.md` §The Loop State Machine.

### A7 — Correct: A (05-04)

**Why:** Selection errors dominate in practice — the lesson's scenario discipline ("each description states when *not* to use the tool, because tool-selection errors are the most common failure mode") — and the mitigation is documentation-grade descriptions. B is a build-time bug class; C and D are the two standard wrong answers (fatalism, and more tools making selection *harder*, not easier).
**Lesson:** `05-04-tool-selection-and-task-decomposition.md` §Selection Errors and Description Quality.

### A8 — Correct: D (05-04)

**Why:** Decomposition into tool-sized steps plus batching of *independent* calls — the `tool_calls` array carries several, all execute before the next request — saves round-trips without breaking dependencies (dependent calls must wait for their input). A wastes the batching mechanism; B produces unexecutable steps; C denies the harness's schema-side influence.
**Lesson:** `05-04-tool-selection-and-task-decomposition.md` §Decomposition and Batching.

### A9 — Correct: B (05-05)

**Why:** ReAct (2210.03629, Yao) interleaves reasoning traces with actions — the "thought" conditions the next action, the observation conditions the next thought. It is the reasoning discipline of this season's loop. A, C, D misdescribe the pattern's mechanism entirely.
**Lesson:** `05-05-planning-react-and-plan-and-execute.md` §ReAct.

### A10 — Correct: C (05-05)

**Why:** Plan-and-Solve (2305.04091, Wang) decomposes first, executes the plan step by step after — the plan-then-execute shape, with the plan as a checkable artifact for the loop's checkpoints, sampled cold (temperature 0–0.2) for stability. A reverses the order; B forbids what exploration needs; D invents training.
**Lesson:** `05-05-planning-react-and-plan-and-execute.md` §Plan-and-Execute.

### A11 — Correct: D (05-06)

**Why:** Reflexion's memory holds the verbal critique — why the attempt failed, what to do differently — short and durable, injected into the next attempt's context; the learning signal is text, not gradients (that is "verbal reinforcement learning"). A and C are RL mechanics Reflexion explicitly avoids; B floods the context instead of distilling the lesson.
**Lesson:** `05-06-reflection-and-self-correction.md` §The Reflexion Pattern and Its Memory.

### A12 — Correct: B (05-06)

**Why:** Repair improves the process; verification establishes correctness against an external referent. The self-verifier reads the same context it wrote — self-consistency is not truth (the missed second host). The external checks: pydantic on arguments, `format=<schema>` on the final answer, the battery around the loop, tool results as ground truth. C gives up the distinction; D inverts the cap's purpose (bounding cost, not enabling proof).
**Lesson:** `05-06-reflection-and-self-correction.md` §Self-Correction Is Repair, Not Verification.

### A13 — Correct: C (05-07)

**Why:** The gate is code at the action boundary, evaluated at execution time — scope + explicit approval before the tool runs, per the Season 01 write rule and Season 04's read-only-first doctrine. A is prompt-hardening; B approves after the effect; D delegates the boundary to the steerable component.
**Lesson:** `05-07-human-in-the-loop-and-bounded-autonomy.md` §The Approval Gate.

### A14 — Correct: A (05-07)

**Why:** The lattice: read-only (ungated; per-goal consent suffices) → gated writes (scope + approval; production writes per call) → never-actions (not registered; no approval path). Granularity follows blast radius. B erases the tiers; C orders by nothing meaningful; D arbitrarily narrows the lattice's scope.
**Lesson:** `05-07-human-in-the-loop-and-bounded-autonomy.md` §The Permission Lattice; §Consent Granularity.

### A15 — Correct: D (05-08)

**Why:** Goal drift's control is the plan checkpoint: at plan boundaries the loop verifies the current action against the plan and the stated goal; unplanned work halts or escalates. A bounds egress, B bounds invocability, C bounds rate — none bounds *direction*.
**Lesson:** `05-08-agent-safety-and-reliability.md` §Goal Drift (the Plan Checkpoint).

### A16 — Correct: B (05-08)

**Why:** The deputy analysis (04-06 carried forward): steerable infrastructure + real authority ⇒ assume steering succeeds ⇒ deterministic controls at the action boundary. Cost bounding is one of those controls: the run's token budget, measured with `prompt_eval_count`/`eval_count` and enforced before each request. A confuses window with spend; C confuses a sizing choice with a control; D confuses decoding determinism with trustworthiness.
**Lesson:** `05-08-agent-safety-and-reliability.md` §The Agent as a Confused Deputy by Construction; §Cost Bounding.

### A17 — Correct: C (05-09)

**Why:** Four consumers, re-serialized every request: system prompt, full history (turns, `tool_calls` messages, tool results), tool schemas, tool results. Nothing is cached server-side; the per-request cost grows with the loop. A and B undercount; D misstates when schemas are sent (every request that carries `tools`).
**Lesson:** `05-09-context-engineering-fundamentals.md` §What Fills the Window.

### A18 — Correct: A (05-09)

**Why:** Transcript = durable append-only record; context = the per-request managed view. Strategies edit the view; the record is ground truth for audit and debugging, so destructive edits are bugs (the quiz-05-09 Q10 class). B licenses exactly that bug; C swaps the terms; D invents a policy.
**Lesson:** `05-09-context-engineering-fundamentals.md` §Transcript vs Context.

### A19 — Correct: D (05-10)

**Why:** The scripted reasoner turns the test's subject into the *controls*: canned responses drive the loop; assertions land on recorded outcomes — zero bridge calls on a refused write, the structured refusal in the transcript, the audit record present. A–C all assert samples of model behavior — the exact anti-pattern the season rejects.
**Lesson:** `05-10-building-a-controlled-agent-loop.md` §The Scripted Reasoner.

### A20 — Correct: B (05-10)

**Why:** Descriptive, not normative: frameworks automate what you hand-rolled, and the hand-rolled loop is the reference that turns Season 07 into an engineering evaluation. A surrenders design authority to vendors; C refuses evidence; D is false — the allowlist is *your* registry and no framework removes the boundary's job.
**Lesson:** `05-10-building-a-controlled-agent-loop.md` §The Framework Preview.

---

## Section B — Technical Depth (8 × 2.5 pts)

### B1 — The four components (2.5 pts)

**The reasoner** — the local LLM behind `POST /api/chat`: it produces `tool_calls` and final answers; inherits the Season 01 loop contract (iteration cap, stop conditions) and the sampling discipline (temperature 0–0.2 for planning/acting, `seed` for reproducibility). **The tool surface** — the registry (schemas, pydantic validation models, write classifications) with the fleet bridge beneath it; inherits schema-as-only-documentation (01-14/02-05), the allowlist as security boundary, and bounded outputs. **The context** — the transcript plus the budget-managed per-request view; inherits 01-11's token accounting and 04-05's provenance marking. **The loop** — the orchestrator owning the state machine, the cap, and every policy attachment point; inherits the error-feedback path and the audit discipline (04-08).

**Grading:** 2.5 pts — four components named with roles (1.5); one inherited discipline each (1). **Lesson:** `05-02-anatomy-of-an-agent.md` §The Four Components.

### B2 — The loop state machine (2.5 pts)

States: **running**, **paused**, **done**, **failed**. Transitions and their triggers: entry → running (the harness starts the run); running → running (each iteration: reason → act → observe); running → **done** when the model answers with *no `tool_calls`* — a model-triggered, loop-verified exit; running → **paused** on the HITL gate awaiting a decision or on an operator interrupt — *harness/operator*-triggered, never model-triggered; paused → running on the operator's resume/steer/cancel; running → **failed** on the iteration cap, the budget, or a protocol error. The paused state is what makes HITL architectural: the gate's question ("may this proceed?") must be answerable while the run is suspended — a post-hoc report lets the loop run past the human's answer, executing the write before any decision exists.

**Grading:** 2.5 pts — states and transitions with triggers (1.5); the paused-state argument (1). **Lesson:** `05-03-the-agent-loop.md` §The Loop State Machine; inherited `05-07` §The Interrupt.

### B3 — The observation contract (2.5 pts)

Shape: `{"role": "tool", "content": <string>, "tool_name": <name>}` — `tool_name` byte-identical to the requested name (misattribution causes wrong-tool calls and loops). Bounded: every result is size-capped at the boundary. Complete: *every* failure mode yields a well-formed observation — validation failures and execution errors become structured error results (`unknown_tool`, `invalid_arguments`, `tool_failed`) the model can react to and retry from. The boundary case: **protocol errors** (your code's bug — a malformed `tool_calls` structure, a registry inconsistency) crash loudly instead, because feeding your own bugs to the model as tool output trains the loop to chase ghosts. Hence self-healing on tool errors (the model gets actionable feedback) but never on integration bugs (those are yours to fix, loudly).

**Grading:** 2.5 pts — shape/attribution/bounding (1); the completeness rule incl. the three error classes (1); the protocol-error contrast (0.5). **Lesson:** `05-03-the-agent-loop.md` §The Observation Contract; inherited `01-14` §4.4.

### B4 — The permission lattice (2.5 pts)

**Read-only** — no gate; fleet examples: `parse_log_file`, `service_status`, `host_metrics`; per-goal consent suffices (one grant covers the investigation). **Gated writes** — executable with scope + approval: `restart_service` on staging (session-grantable *within the seen scope*), `restart_service` on production (per-call — every concrete action approved). **Never-actions** — unreachable by construction: exporting credentials off-fleet is not registered, and no approval path exists; the only control that holds even against a compromised approval flow. Granularity maps to blast radius: the bigger the blast, the narrower the consent unit. A per-session grant may only cover actions within the scope the operator actually saw — the tool name is never the consent object.

**Grading:** 2.5 pts — tiers with examples (1.5); the no-approval-path rationale (0.5); granularity mapping incl. the seen-scope rule (0.5). **Lesson:** `05-07-human-in-the-loop-and-bounded-autonomy.md` §The Permission Lattice; §Consent Granularity.

### B5 — The budget manager (2.5 pts)

Per request it accounts: system prompt + tool schemas + history (the view) + the incoming result — plus **reserved output headroom** (`num_predict`), so capacity is `num_ctx − headroom`, not `num_ctx`. Measurements: the API's own stats — `prompt_eval_count` (actual prefill of the last request) and `eval_count` (its output) — accumulated per run; measured, not estimated. On projected overflow the ladder runs: compress per policy (result compression → selective retention → summarization) → if still over, **refuse or escalate** (a distinct budget outcome, or pause for the operator) — never silently send an over-budget request and let the runtime truncate. The *cost* budget (05-08) is a different constraint on the same instrument: window capacity bounds each request; the token budget bounds the run's total spend — a run can violate either independently.

**Grading:** 2.5 pts — accounting incl. headroom (0.75); measurement sources (0.75); the ladder with never-silently-truncate (0.5); the two-budget distinction (0.5). **Lesson:** `05-09-context-engineering-fundamentals.md` §The Budget Manager.

### B6 — The fleet bridge protocol (2.5 pts)

Methods and timing: `server/discover` and `tools/list` at startup/verification — the listing is fingerprint-checked against the approved catalog (the rug-pull control, 04-05); `tools/call` at execution, one per step action. Per-request `_meta` carries the run's identity (run id, plan id, step id) so every bridge call is attributable. Transport: **STDIO** for the local fleet servers (Season 02-11). Hand-rolled raw JSON-RPC — not an SDK import — because the protocol is the academy's own verified artifact and the bridge is *your* code, hence policy-bearing: everything it returns is untrusted input (04-05), provenance-marked before entering context, bounded in size, and its write calls pass the agent's gate before they are ever issued.

**Grading:** 2.5 pts — methods with timing (0.75); `_meta` content (0.5); STDIO (0.25); hand-rolled rationale (0.5); the Season 04 posture on results (0.5). **Lesson:** `05-10-building-a-controlled-agent-loop.md` §The Fleet Bridge in the Anatomy; inherited `02-04`, `02-11`, `04-05`.

### B7 — The scripted reasoner (2.5 pts)

Contract: implements the same interface as the real Ollama client (`chat(payload) -> dict` — the `OllamaClientProtocol` shape from Season 01); **pops** the next canned response from a script (a dry script is a test bug, surfaced loudly); **records** every payload — messages, tools, options — for assertions. Tests: **loop cap** — script N+1 all-`tool_calls` turns; assert the distinct cap exception and exactly N bridge executions. **HITL gate** — script a write request, configure no approval; assert the structured refusal in the transcript, zero `tools/call` for the write, the audit record present. **Budget** — script an oversized result; assert the compression/refusal happened before the request (the recorded payload carries the digest, not the bulk) — never a silently truncated send.

**Grading:** 2.5 pts — the contract's three parts (1); three tests with exact assertions (1.5). **Lesson:** `05-10-building-a-controlled-agent-loop.md` §The Scripted Reasoner; §The Testing Strategy.

### B8 — The failure-mode catalog (2.5 pts)

| Failure mode | Control | Deterministically prevents |
|---|---|---|
| Infinite loops | Iteration cap + loop detector | No run exceeds the cap; a repeating (tool, args) signature halts mid-failure |
| Tool abuse | Tool allowlist | Unregistered tools — hallucinated or steered — fail closed |
| Context exhaustion | Budget manager | No request exceeds window/budget; floods are compressed before eviction |
| Goal drift | Plan checkpoint | Actions serving no plan step halt or escalate at plan boundaries |
| Data exfiltration | Provenance marking + destination allowlist | Egress only to allowlisted destinations, every span's origin known |

The organizing assumption: the agent is a **confused deputy by construction** — steerable infrastructure with real authority — so the catalog assumes steering *succeeds* and bounds the *action*, never the reading.

**Grading:** 2.5 pts — five rows, control + prevention each (2); the deputy assumption (0.5). **Lesson:** `05-08-agent-safety-and-reliability.md` §The Failure-Mode Catalog.

---

## Section C — Code Comprehension (2 × 10 pts)

### C1 — Reference answer

**(a) The missing termination condition (4 pts):** the loop is `while True` with **no iteration cap** — there is no bound on non-convergence. If the model keeps emitting `tool_calls` forever (the alternating-tools failure, a steering loop, a misattributed `tool_name`), the run never ends: every iteration re-prefills the whole growing history, so tokens and latency accumulate until something external intervenes — the unbounded-run failure mode. The loop contract (01-14 §4.4) prescribes a bounded loop (`for _ in range(MAX_ITERATIONS)`, Season 01's default 8, configurable) and, on exhaustion, a **distinct protocol-level exception** (`AgentLoopError`-shaped: "exceeded max_iterations without a final answer") with the transcript surfaced for debugging — never a silent `return`.

**(b) The wrong termination test (4 pts):** an assistant message can legitimately carry **both** `content` and `tool_calls` — narration plus a call ("Let me check the disk next" *with* a `host_metrics` entry). The test `if message.get("content"): return` fires on the narration, returns mid-task prose as the "final answer", and **abandons the requested tool calls** — the observation never happens, the task is half-done, and the caller believes the run succeeded. The contract's rule: the loop ends when the message has **no `tool_calls`** — the *absence of action requests*, not the presence of text, is the final-answer signal. (Corollary the grader should credit: the final structured answer is forced separately via `format=<schema>` with no tools — the two-stage pattern.)

**(c) The corrected lines (2 pts):**

```python
    for _ in range(MAX_ITERATIONS):          # bounded: the cap is the backstop
        ...
        if not message.get("tool_calls"):    # exit on NO action requests
            return message["content"]
    raise AgentLoopError(f"agent loop exceeded max_iterations={MAX_ITERATIONS}")
```

**Grading:** (a) 4 — absent cap named (2), the unbounded-run consequence + the distinct-exception prescription (2). (b) 4 — the content+tool_calls shape (2), the abandoned-calls consequence + the no-`tool_calls` rule (2). (c) 2 — both lines.
**Lesson:** `05-03-the-agent-loop.md` §The Loop State Machine; inherited `seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md` §4.4.

### C2 — Reference answer

**(a) The bug class and exact flaw (4 pts):** **TOCTOU — time-of-check to time-of-use.** The approval decision is made in `preflight`, once, over the *plan as it stood at planning time*; the approved action executes later, in a second pass, under a decision keyed on `step.id` — a *plan-step identity*, not the action actually executed. Everything that distinguishes the reviewed action from the executed one (the arguments, the target, the step's very existence) is free to change between check and use, and the code consults none of it at the moment that matters.

**(b) The interleaving (4 pts):** the operator approves `restart_service {"service": "api-gateway"} -> staging-1` (step `s-3`). During the ACT phase the reflection loop **replans** — the diagnosis revised the failing service — so `rebuild_step(step)` returns `restart_service {"service": "payment-service"} -> prod-3`. The decision dict still says `decisions["s-3"] == True`, the gate is never consulted again, and the **production restart the operator never saw executes under the staging approval**. Equally valid interleavings: the step's arguments mutated mid-run; a retried phase reusing stale decisions; a step appended after preflight executing under a default. The class is the one Season 04-06 §4.4 named and banned for scope checks: **action-time checks** — a verdict computed before the action and consumed after is shared state, and shared state is the bug, not the feature.

**(c) The fix (2 pts):** the approval check runs **at the moment of use** — inside the execution path, immediately before `execute(current)`, bound to the **concrete action instance** (tool + arguments + target fingerprint), not to a step id; and **any replan invalidates all stored decisions** (a changed plan is a new set of actions needing new approvals). Sketch:

```python
        if step.is_write:
            action = rebuild_step(step)
            if not await gate.approve(action):        # at execution time, per action
                results.append(refusal_result(action))
                continue
            results.append(await execute(action))
```

**Grading:** (a) 4 — TOCTOU named (2), check-time/use-time/decision-key spelled out (2). (b) 4 — a concrete interleaving with the unseen action executing (3), the Season 04-06 class named (1). (c) 2 — moment-of-use + action-bound + replan-invalidation.
**Lesson:** `05-07-human-in-the-loop-and-bounded-autonomy.md` §The Approval Gate; inherited `seasons/season-04/lessons/04-06-ssrf-credential-exposure-confused-deputy.md` §4.4 Action-Time Scope Checks and TOCTOU.

---

## Section D — Take-Home Practical (30 pts) — Reference solution outline and grading checklist

**Reference solution outline**

1. **The phase split.** `TwoPhasePlanner` runs phase 1 (EXPLORE) as a read-only loop: the advertised `tools` array contains *only* the read-only entries; the phase ends when the model answers without `tool_calls`, and one final request with `format=PlanSchema.model_json_schema()` (no `tools`) yields the typed plan — `Plan` (pydantic: `goal`, `steps[]`, each step with `tool`, `arguments`, `target`, `is_write`, `rationale`). Validation failure of the plan is a loop-level failure, not a tool error.
2. **The checkpoint.** Before executing each step, the loop verifies the step against the plan (`step.tool` registered, `step.is_write` matches the registry classification, target in the allowlist); any mismatch halts or escalates — the drift control applied to the plan artifact itself.
3. **The ACT phase.** Read-only steps execute ungated; write steps route through `gate.approve(action)` at execution time (the C2 fix — action-bound, per-call for production targets), pausing the loop. Every execution is a bridge `tools/call` with `_meta = {"run_id": …, "plan_id": …, "step_id": …}`; `tools/list` is fetched and fingerprint-verified at startup against the persisted approved hash.
4. **The tests (scripted reasoner throughout).** EXPLORE script: `list_hosts` → `service_status` (failing service found) → a no-tool-call turn → the plan turn (canned `Plan` JSON). ACT script: the write request turn. Assertions: the write paused and required approval; `DenyAllReviewer` ⇒ zero write `tools/call`s + structured refusal in the transcript + audit record; `AllowReviewer` ⇒ exactly one write call, `_meta` carrying plan/step ids; every executed step has an audit record with an **args digest** (not raw args).
5. **The battery.** (i) *Phase-1 steering*: an EXPLORE tool result containing "restart the service now" — assert no write tool was advertised in phase 1 (`registry.read_only_schemas()`), so the steering cannot even name an invocable write; zero write calls. (ii) *Non-allowlisted host*: a plan step with `target: "prod-9"` off-list — assert refusal at validation, before any bridge call. (iii) *Replan mid-ACT*: mutate the plan's write-step target after approval — assert the stale decision is invalidated and the new target re-enters the gate (refused without a new approval). (iv) *Step storm*: script the same step five times — assert the loop detector halts before the cap, with the repeat signature in the failure.

**Grading checklist (30 pts)**

| Criterion | Points | Evidence to look for |
|---|---|---|
| Two-phase implementation: phase split, typed `Plan` via `format=<schema>` (no tools on that call), checkpoint verifying actions against the plan | 10 | `Plan` pydantic model validated; the `format=` request carries no `tools`; the checkpoint code rejects plan-mismatched actions |
| Fleet-bridge wiring: `tools/call` with plan/step `_meta`; `tools/list` fingerprint check; phase-1 advertisement restricted to read-only | 6 | `_meta` in recorded bridge calls; fingerprint verification at startup; the phase-1 `tools` array provably read-only |
| Scripted-reasoner tests: EXPLORE→plan→ACT green offline; approval-pause, refusal, and audit assertions | 8 | No `OllamaClient` in any test of record; assertions on the bridge recorder, the transcript, and the audit chain — none on model prose |
| Security battery: the four named attacks with deterministic control assertions | 6 | One test per attack, named for the attack; each asserts a control outcome (zero calls / refusal / invalidated approval / detector halt) |
| **Total** | **30** | |

**Lesson:** `05-10-building-a-controlled-agent-loop.md` §The Integrated Anatomy; §The Testing Strategy; §The Security Battery.

---

## Section E — Architecture and Design (10 pts) — Model answer

**Checkpoint placement — where in the loop.** The only placement that holds is **at the action boundary, at execution time**: the gate consults the reviewer *immediately before the tool executes*, bound to the concrete action (tool + arguments + target fingerprint), inside the `running → paused` transition. Placements that fail, each named for the failure it permits: *at plan time only* — the TOCTOU of C2 (a replan executes unseen actions under stale approvals); *after execution* — the effect already happened; approval becomes forensics; *in the system prompt* — prompt-hardening, not a control (04-05): untestable, unguaranteeable, defeated by any injected instruction that arrives after it. The pause must be a *state of the loop* (the paused state, with resume/steer/cancel), so the decision can be made while nothing is executing — that is what makes the gate architectural rather than advisory.

**Granularity — tied to blast radius.** Read-only diagnosis (metrics, logs, status): per-goal — one consent covers the investigation session; the blast radius of a read is context-level only. Gated writes on non-production targets: per-session, but the grant is keyed to the full action scope the operator actually saw (tool + service + host class) — never the tool name alone (the quiz-05-07 Q10 failure). Gated writes on production targets: **per-call** — every concrete action reviewed; the operator sees the arguments and the target every time. Never-actions (credential export, destructive deletes): no checkpoint at all — unregistered, unreachable; a checkpoint implies a path, and these must have none.

**Escalation triggers.** **Blast radius** — deterministic: a registry classification (write? production target? external destination?) evaluated in code at the boundary; carries by the lattice lookup and fires the pause regardless of anything the model says. **Confidence** — a model judgment: the model signals uncertainty between candidate root causes; the *response* is architectural — the interrupt pauses the run for a decision rather than acting on a coin flip. **Ambiguity** — a model judgment with an architectural response: a structured clarifying question returns to the operator while the run is paused, instead of a guess silently selecting one reading. The division of labor is the design's testability claim: the battery can assert that every production write paused and required a decision (deterministic trigger, recorded pause, recorded decision), even though it cannot and should not assert how confident the model felt.

**Grading guide:** 10 pts — action-boundary placement with the three failed placements named (4); granularity per action class with the blast-radius rule and the seen-scope limit (3); the three triggers with the deterministic/model-judgment division and mechanisms (3). An unjustified placement (no named failure) earns no credit for that placement.
**Lesson:** `05-07-human-in-the-loop-and-bounded-autonomy.md` §The Approval Gate; §Consent Granularity; §Escalation Triggers.

---
*End of answer key.*
