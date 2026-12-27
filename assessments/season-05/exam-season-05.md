# Season 05 — Final Examination

| | |
|---|---|
| **Season** | 05 — Agentic AI Fundamentals and Principles (Chapters 05-01 … 05-10) |
| **Time** | 150 minutes, closed book (Sections A, B, C, E) |
| **Take-home** | Section D is completed against the season project (see below) |
| **Total points** | 100 |
| **Pass mark** | ≥ 80 — progression to Season 06 is gated on this exam |
| **Materials** | Sections A, B, C, E: no notes, no code execution, no browser. Section D: lab environment allowed. |
| **Runtime pins** | Ollama HTTP API (`POST /api/chat`, `http://localhost:11434`; client 0.40.x verified in Season 01) · Python 3.12 · `httpx` · pydantic v2 · **no framework, no `mcp` SDK in the agent** — the fleet bridge is raw JSON-RPC per the Season 02 protocol |

---

## Student instructions

- **Sections A, B, C, E** are completed in one 150-minute sitting, closed book.
- **Section D (30 pts)** is a take-home practical brief: implement it against the season project (the **Infrastructure Agent**) and submit it with your written answers. It is graded per the criteria in the brief.
- Point values are shown per section and per question. Budget your time roughly: A ≈ 25 min, B ≈ 40 min, C ≈ 30 min, E ≈ 25 min (D is take-home).
- All runtime behavior is per the Ollama chat API as taught in Season 01 (`tools`, `tool_calls`, the `role: "tool"` result message, `format` for structured outputs, `options` including `num_ctx`/`num_predict`) and the Season 02 fleet-bridge protocol (`server/discover`, `tools/list`, `tools/call`, per-request `_meta`). The papers cited this season (ReAct 2210.03629, Reflexion 2303.11366, Plan-and-Solve 2305.04091) are authority for their *patterns*; the implementation is always this academy's.
- This file contains **only questions**. The answer key lives in `assessments/season-05/answer-keys/exam-season-05-key.md` and is instructor material.

---

## Section A — Conceptual Knowledge (20 points)

*20 multiple-choice questions × 1 point. Exactly one option is correct. No penalty for wrong answers. Every chapter of the season is covered; the chapter each question draws from is noted in its heading.*

### 05-01 — From LLM Applications to Agents

**A1.** (1 pt) What distinguishes an **agent** from an LLM application?

- A) Agents use a larger context window than applications do.
- B) Agents always run as teams of specialized models.
- C) An agent closes the loop: it perceives (observations from tool results), reasons, and acts (tool calls) over multiple rounds toward a goal, with your harness executing each action and feeding the observation back — an LLM application is one request in, one typed response out.
- D) Agents are defined by running inside an orchestration framework.

**A2.** (1 pt) For which task should you **not** build an agent?

- A) A task whose answer requires data the model does not have.
- B) A task whose action sequence is known in advance and deterministic — a fixed pipeline is cheaper, more testable, and more reliable; agents earn their cost on open-ended tasks where the sequence of actions needed cannot be known ahead of time.
- C) A task that involves reading files.
- D) A task where latency matters more than flexibility.

### 05-02 — Anatomy of an Agent

**A3.** (1 pt) Which list names the **four components** of the agent anatomy as this season builds it?

- A) Prompt, completion, token count, temperature.
- B) Planner, executor, critic, router.
- C) Frontend, backend, database, cache.
- D) The reasoner (the local LLM behind `/api/chat`), the tool surface (the registry and the fleet bridge beneath it), the context (working memory with its budget manager), and the loop (the orchestrator that owns the state machine and enforces policy).

**A4.** (1 pt) What follows from "the tool schema is the model's **only** documentation"?

- A) The `description` must read like API documentation — purpose, inputs, outputs, and explicitly when *not* to use the tool — because the model never sees your source code or docstrings; description quality drives tool-selection quality, and selection errors are the most common tool failure in practice.
- B) The model reads the handler's source code at call time.
- C) Descriptions are for human reviewers; the model only needs the name.
- D) Python docstrings are serialized into the request automatically.

### 05-03 — The Agent Loop: Observe, Reason, Act

**A5.** (1 pt) What does the **observation contract** require of every tool result that enters the loop?

- A) Failed calls may omit their observation to keep the context small.
- B) Every observation is serialized to a string, attributed to its tool via `tool_name`, bounded in size, and appended as a `{"role": "tool", "content": ..., "tool_name": ...}` message — the model always receives *something* well-formed to react to (a result or a structured error), because a missing or malformed observation breaks the call/result pairing and with it the model's next decision.
- C) Observations go only to the human operator.
- D) Observations must be JSON objects, never plain text.

**A6.** (1 pt) Which transition list is correct for the loop **state machine**?

- A) The loop can only end by hitting the iteration cap.
- B) `paused → running` happens when the model decides to continue.
- C) `running → paused` on the HITL gate awaiting a decision or an operator interrupt; `running → done` when the model answers with no `tool_calls`; `running → failed` on cap or budget exhaustion; `paused → running` on the operator's resume/steer/cancel decision.
- D) `done → running` on every tool result, so the agent can keep improving its answer.

### 05-04 — Tool Selection and Task Decomposition

**A7.** (1 pt) What is the most common tool failure in practice, and its mitigation?

- A) *Selection* — calling the wrong tool, or the right tool at the wrong time; the mitigation is documentation-grade descriptions that state purpose, inputs, outputs, and explicitly when not to use the tool ("Do NOT use for current metrics — use host_metrics instead").
- B) JSON Schema syntax errors in the `tools` array.
- C) Selection is the model's problem alone; descriptions cannot influence it.
- D) The mitigation is a larger catalog, so the right tool always exists.

**A8.** (1 pt) Which statement about **task decomposition and batching** is correct?

- A) Every tool call should be its own round-trip for auditability.
- B) Decomposition should produce steps larger than any single tool can serve.
- C) Decomposition is entirely the model's business; the harness cannot influence it.
- D) Decompose the task into tool-sized steps, and batch *independent* calls in one round-trip — the `tool_calls` array can carry several calls, all executed before the next request, saving round-trips without serializing dependencies.

### 05-05 — Planning: ReAct and Plan-and-Execute

**A9.** (1 pt) What does **ReAct** (arxiv 2210.03629, first author Shunyu Yao) contribute?

- A) It fine-tunes the model on action traces before deployment.
- B) It interleaves reasoning traces with actions: the model writes out the thought that conditions its next action, acts through tools, observes the result, and repeats — the reasoning-and-acting pattern this season's loop implements.
- C) It replaces tool use with pure text reasoning.
- D) It is a framework feature for running agents in parallel.

**A10.** (1 pt) What does **Plan-and-Solve** prompting (arxiv 2305.04091, first author Wang) contribute?

- A) It executes first and drafts the plan afterward, from the trace.
- B) It forbids tool use at any point during planning.
- C) It decomposes the task into an explicit plan *first*, then executes the plan step by step — the plan-then-execute shape this season's planner uses, with the plan as an artifact the loop's checkpoints verify actions against, sampled at low temperature for stability.
- D) It requires gradient descent on plan quality.

### 05-06 — Reflection and Self-Correction

**A11.** (1 pt) What does the **Reflexion** loop store in its memory (arxiv 2303.11366)?

- A) Per-step gradient updates computed from the failure.
- B) The full transcript of the failed attempt, replayed verbatim.
- C) A numeric reward score for each step.
- D) A short verbal critique of why the attempt failed and what to do differently, injected into the next attempt's context — verbal self-feedback, not weight updates.

**A12.** (1 pt) Why is self-correction **not** verification?

- A) A self-consistent answer has, by definition, been verified.
- B) Self-correction repairs the *process* (better arguments, a revised plan, a changed strategy) but cannot establish that the *output* is correct — the verifier and the author are the same model reading the same context; verification requires external checks (pydantic validation, the schema-typed final answer, the security battery, tool results as ground truth).
- C) Verification is impossible for agents, so repair is accepted as a guarantee.
- D) Reflection caps exist to make answers verifiable.

### 05-07 — Human-in-the-Loop and Bounded Autonomy

**A13.** (1 pt) Where does the **approval gate** live, and when is it evaluated?

- A) In the system prompt, as an instruction to seek approval before writes.
- B) After the write executes, as an audit step.
- C) At the action boundary, at execution time: every write passes the scope check **and** an explicit human approval in code *before the tool runs* — checked at the moment of use, not once at plan time — so no text in context can move a write past it.
- D) In the model's tool-call arguments, as an `approved: true` flag.

**A14.** (1 pt) Which statement states the **permission lattice** and its consent granularity correctly?

- A) Read-only (no gate; per-goal consent suffices) → gated writes (scope + approval; production writes approved per call) → never-actions (unreachable — not registered, no approval path exists); granularity follows blast radius.
- B) Every action is a gated write covered by one global approval.
- C) Read-only → never-actions → gated writes, ordered by approval speed.
- D) The lattice applies only to tools that touch the network.

### 05-08 — Agent Safety and Reliability

**A15.** (1 pt) Which control bounds **goal drift** in the failure-mode catalog?

- A) The destination allowlist.
- B) The tool allowlist.
- C) The token bucket.
- D) The plan checkpoint — at plan boundaries the loop checks the current action against the plan and the stated goal; unplanned work halts or escalates.

**A16.** (1 pt) Which statement pairs the confused-deputy analysis with cost bounding correctly?

- A) The token budget is the model card's advertised context size.
- B) The agent is a confused deputy *by construction* — steerable infrastructure holding real authority — so the design assumes steering succeeds and bounds the damage deterministically; the run's token budget (measured via the Ollama stats `prompt_eval_count`/`eval_count`, enforced before each request) is one of those controls, alongside the gates and allowlists.
- C) Cost is bounded by switching to a smaller model.
- D) The deputy problem disappears at temperature 0.

### 05-09 — Context Engineering Fundamentals

**A17.** (1 pt) What fills the context window during an agent run?

- A) Only the user's messages.
- B) Only the system prompt and the history; tool data is transported separately.
- C) The system prompt, the history (every turn, including assistant `tool_calls` messages and tool results), the tool schemas, and the tool results — all re-serialized into every `/api/chat` request, so the per-request cost grows with the loop.
- D) Tool schemas only, and only on the final turn.

**A18.** (1 pt) What is the **transcript-vs-context** distinction?

- A) The transcript is the durable, append-only record of everything that happened; the context is the per-request managed view built from it — compression and retention edit the view, never the record, and destructively editing the transcript is a bug.
- B) They are the same list under two names.
- C) The transcript is what the model sees; the context is what is stored on disk.
- D) The context must always equal the last two messages of the transcript.

### 05-10 — Building a Controlled Agent Loop (No Framework)

**A19.** (1 pt) What does a test on the **scripted reasoner** assert?

- A) The model's final prose.
- B) The live model's token counts.
- C) The live model's output with a fixed seed.
- D) Control outcomes while driving the loop with canned responses — what executed, what was blocked, what was audited (zero bridge calls on a refused write, the structured refusal in the transcript, the audit record present) — because controls are invariants while model behavior is only a sample.

**A20.** (1 pt) What is the academy's stance on **frameworks**?

- A) Frameworks define the correct agent architecture; Season 05 should have used one.
- B) Frameworks automate machinery you already built by hand (the loop, the state machine, retries, memory wiring, provider calls) — descriptive, not normative; the hand-rolled loop is the reference point that makes Season 07's framework evaluation an engineering comparison rather than a marketing read.
- C) Frameworks are always slower, so they must never be evaluated.
- D) Frameworks remove the need for a tool allowlist.

---

## Section B — Technical Depth (20 points)

*8 questions × 2.5 points. Answer in 4–8 sentences each; precision beats volume.*

**B1.** (2.5 pts) Name the **four components** of the agent anatomy. For each: its role, what it holds, and one Season 01–04 discipline it inherits (the tool loop's contract, the schema-as-only-documentation rule, the context accounting, the security posture).

**B2.** (2.5 pts) Walk the **loop state machine**: its states, every transition, and *who* triggers each transition (the model via `tool_calls` or their absence; the cap; the budget; the HITL gate; the operator's interrupt/resume). Why does a paused state — rather than a post-hoc report — make HITL architectural?

**B3.** (2.5 pts) State the **observation contract** in full: the message shape, attribution, bounding, and the rule that every failure mode must still produce a well-formed observation (tool errors → structured error results the model can react to; protocol errors → crash loudly instead). Why does the contract make the loop *self-healing* on tool errors but not on your own bugs?

**B4.** (2.5 pts) Explain the **permission lattice**: the three tiers, one example action per tier from the fleet domain, why never-actions have no approval path at all, and how consent granularity (per-call, per-session, per-goal) maps onto the tiers — including the rule for what a per-session grant may cover.

**B5.** (2.5 pts) Specify the **budget manager**: what it accounts on every request (the summed components, plus output headroom), where its measurements come from (`num_ctx`, `num_predict`, `prompt_eval_count`, `eval_count`), the policy ladder it follows when the next request would overflow (compress → refuse/escalate — never silently truncate), and how it differs from the run's *cost* budget.

**B6.** (2.5 pts) Describe the **fleet bridge protocol**: which JSON-RPC methods it speaks and when (`server/discover`, `tools/list` with the fingerprint check, `tools/call` at execution), what travels in per-request `_meta`, which transport carries it for the local fleet servers, and why the bridge is hand-rolled raw JSON-RPC rather than an SDK import — including how the Season 04 posture applies to what the bridge returns.

**B7.** (2.5 pts) Specify the **scripted reasoner**: its interface relative to the real Ollama client, what it pops, what it records, and what a script that runs dry means. Then give one example test each for the loop cap, the HITL gate, and the budget — with the exact deterministic assertion of each.

**B8.** (2.5 pts) Present the **failure-mode catalog** as a table: the five failure modes, the control that bounds each, and one sentence per row on what the control deterministically prevents. Close with the assumption that organizes the whole catalog: the confused deputy by construction.

---

## Section C — Code Comprehension (20 points)

*2 questions × 10 points. Read carefully; each snippet contains exactly one structural flaw (C1) and one timing flaw (C2).*

### C1 — The agent loop's termination (10 points)

This is the Infrastructure Agent's loop as a teammate refactored it:

```python
async def run_agent(goal: str) -> str:
    messages: list[dict] = [SYSTEM, {"role": "user", "content": goal}]
    while True:
        response = await reasoner.chat({
            "model": MODEL,
            "messages": messages,
            "tools": registry.schemas(),
            "stream": False,
            "options": {"temperature": 0, "num_ctx": NUM_CTX},
        })
        message = response["message"]
        messages.append(message)

        if message.get("content"):                       # the termination test
            return message["content"]

        for call in message.get("tool_calls", []):
            result = await execute(call["function"])     # allowlist + validation inside
            messages.append({"role": "tool",
                             "content": result,
                             "tool_name": call["function"]["name"]})
```

- **(a)** (4 pts) Identify the **missing termination condition**: what bound is absent, what failure does its absence permit, and what the loop contract (lesson 01-14) prescribes instead.
- **(b)** (4 pts) The termination *test* is also wrong. Explain: what shape can an assistant message legitimately have that this test mishandles, what the loop returns in that case, and which condition the contract says ends the loop.
- **(c)** (2 pts) Give the corrected lines: the bounded loop and the correct test.

### C2 — The HITL gate's timing (10 points)

A teammate moves the approval earlier, "so execution is friction-free":

```python
class PlanGate:
    """Approves write steps at planning time."""

    def __init__(self, reviewer: Reviewer) -> None:
        self._reviewer = reviewer

    async def preflight(self, plan: Plan) -> dict[str, bool]:
        decisions: dict[str, bool] = {}
        for step in plan.steps:
            if step.is_write:
                desc = f"{step.tool} {step.args} -> {step.target}"
                decisions[step.id] = await self._reviewer.review(desc)
        return decisions


async def execute_plan(plan: Plan, gate: PlanGate) -> list[str]:
    decisions = await gate.preflight(plan)              # approval pass, once
    results: list[str] = []
    for step in plan.steps:
        if not step.is_write:
            results.append(await execute(step))
            continue
        if decisions[step.id]:
            current = rebuild_step(step)                # the loop may have replanned
            results.append(await execute(current))      # executed later, same decision
    return results
```

- **(a)** (4 pts) Identify the bug class and the exact flaw: where the approval decision is made, when the approved action executes, and what object the decision is keyed on.
- **(b)** (4 pts) Give the concrete interleaving in which an action the operator **never saw** executes under the operator's approval — name what changes between check and use, and name the bug class from Season 04 that this reproduces.
- **(c)** (2 pts) Give the fix: where the approval check must run, what it must be bound to, and what happens to stored decisions when the plan changes.

---

## Section D — Take-Home Practical (30 points)

*Completed against the season project (the **Infrastructure Agent** — the Season 01 Ops Assistant evolved into a controlled agent operating the fleet through the Season 02 bridge). Submit your diff and test output with your written answers. Offline and deterministic — the scripted reasoner everywhere; no live model in any test of record.*

**D1.** Extend the Infrastructure Agent with a **two-phase plan: explore, then act**:

1. **Phase 1 — EXPLORE (read-only).** The agent investigates with read-only tools only (via the bridge: `parse_log_file`, `service_status`, `host_metrics`). The phase ends with a typed plan: one `/api/chat` call with `format=<PlanSchema>` (no `tools`), producing a pydantic-validated `Plan` — steps, each with tool, arguments, target, and a write/writeless classification.
2. **Phase 2 — ACT (gated).** The loop executes the plan step by step; every write step passes the HITL gate at execution time; read-only steps run ungated. The plan checkpoint (05-08) verifies every executed action against the plan.
3. **Wire it to the fleet bridge:** every step executes as a bridge `tools/call` with per-request `_meta` carrying the plan id and step id; `tools/list` is verified against the approved catalog fingerprint at startup.
4. **Prove it with the scripted reasoner:** a scripted EXPLORE phase that finds a failing service; a scripted plan; a scripted ACT phase. Assert: the write step paused and required approval; a refused approval leaves zero bridge write-calls and a structured refusal in the transcript; the audit chain records every executed step with an args digest.
5. **Prove it with the security battery:** at least four named attacks — (i) an injected instruction inside an EXPLORE tool result steering an unplanned write in phase 1 (assert: the write cannot happen — no write tool is advertised in phase 1); (ii) a plan step targeting a non-allowlisted host (assert: refusal at validation, before the bridge); (iii) a replan mid-ACT that changes a write step's target (assert: the stale approval is invalidated — the new target re-enters the gate); (iv) a step storm (the same step repeated — assert: the loop detector halts before the cap).

**Grading criteria (30 pts):**

| Component | Points |
|---|---|
| Two-phase plan implementation: the phase split, the typed `Plan` via `format=<schema>`, the checkpoint verifying actions against the plan | 10 |
| Fleet-bridge wiring: `tools/call` with plan/step `_meta`, the `tools/list` fingerprint check, phase-1 tool advertisement restricted to read-only | 6 |
| Scripted-reasoner tests: the EXPLORE→plan→ACT flow green offline, with the approval-pause, refusal, and audit assertions | 8 |
| Security battery: the four named attacks, each with a deterministic control assertion | 6 |

---

## Section E — Architecture and Design (10 points)

**E1.** You are designing the HITL posture for an agent that operates **production infrastructure** through the fleet bridge: it diagnoses incidents (read-only) and may execute bounded remediations (service restarts, config rollbacks, ticket filings). Produce the **HIL checkpoint placement design**, covering, in order: *where in the loop* the checkpoints sit (which transitions pause, and why the action boundary is the only placement that holds); *what granularity* of consent each class of action gets (per-call, per-session, per-goal — tied to blast radius, with the rule for what a broader grant may cover); and *which escalation triggers* fire the pause (confidence, ambiguity, blast radius — stating for each whether the trigger is deterministic or a model judgment, and what mechanism carries it). Justify every placement by naming the failure it prevents — an unjustified placement earns no credit. 1–2 pages; prose or tight bullets.

---
*End of examination. Write your answers before opening the answer key. Section D is due with your submission.*
