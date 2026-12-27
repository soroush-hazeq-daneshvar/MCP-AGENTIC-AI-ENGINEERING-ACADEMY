# Answer Key — Quiz 05-06

**Chapter:** 05-06 Reflection and Self-Correction · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-05/lessons/05-06-reflection-and-self-correction.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The three levels are defined by *what the repair changes*: (1) tool-argument repair fixes one call's arguments after a validation or execution error — the Season 01 error-feedback path; (2) plan-step repair revises the plan's remaining steps when a step proves impossible or unnecessary (no such tool, dead end); (3) strategy repair replaces the whole approach after a failed attempt — the level Reflexion addresses. They escalate in scope and in cost, and the trigger, not the wording, classifies them. **Trap:** A flattens the hierarchy because "the model produced both" — but the *unit* repaired differs (one call vs the plan vs the approach); C inverts the escalation order (agents try the cheapest repair first, not reflection first); D confuses self-correction with human correction. **Lesson:** `seasons/season-05/lessons/05-06-reflection-and-self-correction.md` §The Three Levels of Repair.

### Q2 — Correct: C

**Why:** Reflexion's contribution is that the "reinforcement signal" is verbal: the agent critiques its own failed attempt in text, that critique is kept in memory, and the next attempt is conditioned on it — learning without touching a single weight. The paper's framing (verbal RL) is a deliberate contrast with gradient-based reinforcement learning. **Trap:** A describes actual RL fine-tuning — exactly what Reflexion avoids; B is best-of-n sampling, which needs no reflection at all and keeps no lesson; D inverts the pattern — the reflection is *self*-generated (self-correction), though a human can override it. **Lesson:** `seasons/season-05/lessons/05-06-reflection-and-self-correction.md` §The Reflexion Pattern and Its Memory.

### Q3 — Correct: B

**Why:** A reflection cycle is not free: the reflect call is a full inference over the accumulated history, and the retry attempt re-prefills everything again — the same round-trip economics that make the tool loop expensive (01-14 §Performance). Unbounded, reflect-and-retry is the infinite-loop failure mode (05-08's catalog, row 1) with extra steps; the cap is the worst-case bound and the convergence signal is the in-flight stop. **Trap:** A is a context-window argument — the budget manager's job, not the cap's rationale; C invents an API rule; D is false — the cap is a `for` loop bound, exactly the kind of control this season hand-rolls. **Lesson:** `seasons/season-05/lessons/05-06-reflection-and-self-correction.md` §Convergence Criteria (the Max-Reflection Cap).

### Q4 — Correct: B

**Why:** The convergence signal must be *deterministic and evaluated by the loop*, not parsed out of the model's prose: success detected → return; the same failure signature recurring after a reflection → stop, because a second identical failure means reflection is not helping this failure class — escalate instead of burning attempts. The cap remains the hard outer bound for the case where no signal fires. **Trap:** A is the classic trap: model-reported confidence is statistical output, not a signal your control can rely on (the same reason model-decided "safety" is not a control in 04-05); C and D are telemetry, not convergence. **Lesson:** `seasons/season-05/lessons/05-06-reflection-and-self-correction.md` §Convergence Criteria (the Convergence Signal).

### Q5 — Correct: C

**Why:** The scenario is the honest limit stated in the lesson: the *reflector* and the *author* are the same model reading the same context — self-consistency is not correctness. Self-correction repairs the process (better arguments, a revised plan, a changed strategy); verification establishes that the result is right, and that requires an external referent: pydantic validation, the schema-typed final answer (`format=<schema>`), deterministic tests, and the tool results as ground truth. That is why the harness verifies *after* the loop, independently. **Trap:** A believes the cap was the problem — more reflection cycles of the same self-reading add cost, not correctness; B is the misconception itself; D is prompt-hardening (04-05's non-control) in a new costume. **Lesson:** `seasons/season-05/lessons/05-06-reflection-and-self-correction.md` §Self-Correction Is Repair, Not Verification.

### Q6 — Correct: B

**Why:** The reflection memory holds the *lesson*, not the *evidence*: a short verbal critique of why the attempt failed and what to change, durable across attempts, injected into the next attempt's context — that injection is the entire mechanism by which the strategy changes. The full transcript belongs to the transcript store (05-09's transcript-vs-context distinction); folding it into the memory would flood the context the critique was meant to economize. **Trap:** A replays raw results (bulk without a lesson, and possibly stale); C describes fine-tuning artifacts — Reflexion explicitly does not update weights; D contradicts the pattern — cross-attempt memory is the point. **Lesson:** `seasons/season-05/lessons/05-06-reflection-and-self-correction.md` §The Reflexion Pattern and Its Memory.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Tool-argument repair** — triggered by a validation or execution error on one call (bad arguments, unknown tool, failed execution); it changes the arguments (or the tool choice) of the next call; cheapest — usually one extra round-trip. **Plan-step repair** — triggered when a *step* of the plan fails as a step (no tool exists for it, the step's precondition is false, the step is moot after new evidence); it changes the plan's remaining steps; medium cost — re-planning, not re-running. **Strategy repair** — triggered after a complete attempt fails at its goal; it replaces the whole approach (different decomposition, different tool path); most expensive — a full new attempt, which is why Reflexion attaches here and why it is capped. The Season 01 error-feedback path (lesson 01-14: append the validation error as a `{"role": "tool", ...}` result; the model corrects and retries) is **tool-argument repair** — and it works without any explicit reflection machinery because the loop's structure already carries the error back to the model as an observation; the model's next-turn conditioning *is* the correction mechanism. Explicit reflection (levels 2–3) is needed only when the fix cannot be expressed as "next call, better arguments".

**Grading guide:** 15 pts — three levels named and defined with trigger/change/cost (9, 3 each); correct placement of the Season 01 path at level 1 with the structural reason (6). **Common traps:** claiming plan-step repair changes the *goal* (it changes steps — the goal is fixed); pricing strategy repair below plan-step repair. **Lesson:** `seasons/season-05/lessons/05-06-reflection-and-self-correction.md` §The Three Levels of Repair.

### Q8 — Reference answer

**The Reflexion contribution** (arxiv 2303.11366): after a failed attempt, the agent generates a *verbal* self-assessment — what went wrong and what to try instead — and stores that text; the next attempt is conditioned on it. The learning signal is language in context, so no gradients move and no training run is needed. **The memory stores** the critique, kept short: it is going into the next attempt's context, so it must pay for itself in changed behavior per token — "the log path I kept polling is the wrong signal; read the deploy events first" — not a narrative of the attempt. **Consumption:** the attempt builder injects the lessons into the system/user context (this quiz's Q10 is exactly the bug of storing without injecting). **Not gradient-based:** nothing in the model's weights changes; the "update" is an addition to context, which is why it is also reversible — discard the memory and the behavior reverts. **The academy's two additions:** the **max-reflection cap** (a bounded number of reflect-retry cycles — reflection costs full round-trips, and unbounded cycling is the infinite-loop failure mode) and the **convergence signal** (loop-evaluated and deterministic: success → stop; same failure signature after a reflection → stop and escalate, because reflection is not helping). Bare Reflexion has neither; without them a stubborn failure burns attempts and tokens indefinitely.

**Grading guide:** 15 pts — the verbal-feedback mechanism and no-gradients point (5); what the memory stores and why short (4); how the next attempt consumes it (2); the two added controls with what each prevents (4). **Common traps:** describing Reflexion as fine-tuning or best-of-n; memory storing raw transcripts; omitting that both additions are loop-side deterministic controls. **Lesson:** `seasons/season-05/lessons/05-06-reflection-and-self-correction.md` §The Reflexion Pattern and Its Memory; §Convergence Criteria.

### Q9 — Reference answer

The claim confuses **repair** with **verification**. Self-correction establishes that the agent *changed its behavior after feedback* — nothing more. It does not establish the output is correct, because the verifier and the author are the same model reading the same context: a self-consistent wrong answer (the missed second host) passes the very check that produced it. A model cannot certify its own output against a referent it does not hold outside itself. **External checks the harness runs instead:** pydantic validation of every model-generated argument (the arguments are untrusted input — 01-14); the schema-typed final answer via `format=<IncidentReport schema>` — types the conclusion, catches malformed output; the deterministic security battery — named attacks with assertions on controls, not on model behavior (05-10); and the tool results themselves as ground truth (the system prompt's rule: never state what you did not read in a tool result). **Where this places verification:** at the boundaries the model does not control — argument validation *before execution*, output validation *after the loop*, security assertions *around the loop* — while reflection stays *inside* the loop as bounded repair. The teammate's sentence is only defensible if "trustworthy" means "the process improved", never "the answer is correct".

**Grading guide:** 15 pts — repair-vs-verification distinction (5); same-model-same-context reason the model cannot self-verify (4); the external checks, at least three named with their boundary (4); the placement conclusion (2). **Common traps:** "more reflection = more trust"; proposing a system prompt as the verifier (prompt-hardening, not a control — 04-05). **Lesson:** `seasons/season-05/lessons/05-06-reflection-and-self-correction.md` §Self-Correction Is Repair, Not Verification.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) Trace:** every attempt calls `run_attempt(goal)` with the same inputs; temperature 0.0 and a fixed seed make decoding deterministic, so attempt 2 reasons over exactly the context attempt 1 saw and produces exactly the same plan, the same calls, and the same failure. Attempt 3 repeats it. The loop is a deterministic counter, not a learning process: nothing the agent *learned* (the critique) ever reaches the next attempt. The responsible line is **(1)** — `outcome = await run_attempt(goal)` — the call passes only `goal`, never anything derived from `memory`. **(8 pts: the identical-attempts trace with the determinism point (4); line (1) named as responsible (4).)**

**(b) The missing wiring:** in Reflexion, the memory's *entire function* is to be read by the next attempt — stored critique in, changed strategy out. Here the memory is write-only: `memory.append(critique)` at **(2)** records the lesson, and nothing anywhere passes `memory` (or its contents) into `run_attempt`. The pipeline has a source and a sink but no channel between them. The cap *looks* like the bug because the run "wasted" three attempts — but the cap did its job (it bounded the damage and raised a distinct exception); the bug is that the attempts could not differ. With the wiring fixed, the cap remains necessary: a bounded number of genuinely *different* attempts. **(8 pts: memory write-only diagnosis (5); "the cap bounds, the wiring learns" separation (3).)**

**(c) The fix — carry the lessons into the next attempt:**

```python
        outcome = await run_attempt(goal, lessons=memory.lessons())

async def run_attempt(goal: str, lessons: list[str]) -> Outcome:
    messages = [system_prompt(goal, lessons=lessons), user(goal)]
```

(injecting the critique into the context the attempt conditions on — the system prompt block, not raw history). **The further improvement — the convergence signal:** before spending another attempt, compare the new failure's signature with the previous one (tool + error class, recorded per attempt); if identical, stop immediately and escalate (raise, or hand to HITL) instead of consuming the remaining cap. Check it in the loop body right after `reflect(...)` returns — i.e., at the point where the decision "another attempt or stop" is made. That turns "3 identical failures then an exception" into "2 failures, then a deliberate, cheap stop with a diagnosis". **(8 pts: corrected call + signature/injection (5); the same-failure convergence signal with its check location (3).)**

**Common traps:** "fixing" the bug by raising `MAX_ATTEMPTS` (more identical attempts — cost without change); moving the critique into the *transcript* only (durable record, but still never read by the next attempt); replacing the cap with the convergence signal (the cap stays — the signal is the in-flight stop, the cap the hard bound). **Lesson:** `seasons/season-05/lessons/05-06-reflection-and-self-correction.md` §The Reflexion Pattern and Its Memory; §Convergence Criteria.

---
*End of answer key.*
