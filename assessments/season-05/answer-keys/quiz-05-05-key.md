# Answer Key — Quiz 05-05

**Chapter:** 05-05 Planning: ReAct and Plan-and-Execute · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-05/lessons/05-05-planning-react-and-plan-and-execute.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** ReAct's contribution is the interleaved trajectory: thought → action → observation → thought…, with the reasoning written *between* actions so each action is grounded in everything observed so far. That interleaving is what makes the trajectory adaptive — the next thought can react to the last observation. **Trap:** A describes plan-then-execute, the pattern ReAct is contrasted with; B is the opposite of ReAct (it needs the action channel); D confuses ReAct with Reflexion (arXiv 2303.11366 — verbal self-feedback, and even that is not gradient updates). **Lesson:** `05-05-planning-react-and-plan-and-execute` §4.1 ReAct (arXiv 2210.03629).

### Q2 — Correct: C

**Why:** The plan-then-execute decomposition (arXiv 2305.04091) restructures the run: first a structured plan (a typed list of steps), then an executor that runs the steps, then — the piece the pattern needs to survive reality — a **replanner** that revises the remaining steps when observations contradict the plan. The economic argument: the expensive deliberation happens once, up front. **Trap:** A confuses capacity with structure; B denies the distinction this chapter exists to teach; D invents a second-model requirement. **Lesson:** `05-05-planning-react-and-plan-and-execute` §4.2 Plan-and-Execute (arXiv 2305.04091).

### Q3 — Correct: B

**Why:** ReAct's per-step reasoning buys **adaptivity**: because a thought precedes every action and every observation enters the trajectory, surprises are absorbed in place — the next thought re-plans implicitly, using the failed step and the unexpected reading as inputs. That is the payment for the growing context: each iteration appends its thought and observation, so every subsequent prefill gets longer. **Trap:** A is backwards (Plan-and-Execute is the cheaper one); C confuses plan *representation* with trajectory style; D is false — on tasks where the next step genuinely depends on the last observation, adaptivity dominates. **Lesson:** `05-05-planning-react-and-plan-and-execute` §4.3 The Trade-off Space.

### Q4 — Correct: D

**Why:** The plan is consumed by code, so it must be machine-readable and validated: `format=<JSON Schema>` (constrained generation) eliminates the two free-text failure modes — unparseable output and schema violations — and pydantic enforces the model (bounded step counts, typed fields). A typed step list gives the executor an indexable sequence and the replanner a structure to revise. **Trap:** A is false (`format: "json"` with an instructing prompt is the free-ish-text alternative the lesson covers); B argues the wrong direction — the schema costs tokens and is worth it; C misses the executor entirely. **Lesson:** `05-05-planning-react-and-plan-and-execute` §4.4 Plan Representation.

### Q5 — Correct: D

**Why:** The replanner is the recovery component: it fires when a step fails or an observation contradicts a plan assumption, consumes the goal plus the completed steps as facts plus the failed step and its failure, and emits a revised **remaining** plan. It never edits completed history — the transcript is append-only, so history stays evidence and the revision applies to the future only. **Trap:** A is the falsified-history error (and the transcript violation); B and C dissolve the executor/replanner division the pattern is built on. **Lesson:** `05-05-planning-react-and-plan-and-execute` §4.5 The Replanner.

### Q6 — Correct: A

**Why:** Planning and replanning are decision-making under a schema, not sampling for diversity — `temperature 0.0–0.2` with a pinned `seed` (reproducibility within a build) is the lesson's setting; higher temperature is reserved for exploratory narrative turns, if at all. **Trap:** B maximizes exactly the variance planning must suppress; C ignores that sampling options are part of the agent's contract (`num_ctx`, `num_predict` also apply); D's `num_predict: 1` would truncate the JSON mid-object. **Lesson:** `05-05-planning-react-and-plan-and-execute` §4.4 Plan Representation; the anchor sheet's options row.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**ReAct:** *Thought 1:* "Slowness on host-7 — start with utilization." → Action: `host_metrics(host="host-7", metric="cpu")` → Observation: `host-7 cpu: 91%`. *Thought 2:* "CPU is pinned; find what is running — check the obvious service first." → Action: `service_status(service="nginx")` → Observation: `nginx: active, restarts=3 in the last hour`. *Thought 3:* "Restarting nginx fits CPU spikes — read its log for crash patterns." → Action: `parse_log_file(path="/var/log/nginx/error.log", pattern="error", max_lines=50)` → Observation: [bounded, marked log excerpt]. **Plan-and-Execute:** the planner emits a typed plan — `[1: fetch host-7 CPU and memory metrics (host_metrics); 2: check nginx and worker service statuses (service_status); 3: if restarts present, read nginx error log (parse_log_file); 4: correlate and conclude]` — and the executor runs steps 1 and 2, recording each observation. **At the contradiction** (metrics show CPU *idle*, refuting the plan's "nginx is the load source" assumption): ReAct's next thought simply absorbs it — the trajectory was never committed to the assumption; it reasons from the new observation and acts accordingly. Plan-and-Execute's executor is *not* a reasoner: it detects the divergence and hands the goal, the completed steps, the failed/contradicted step, and the failure to the **replanner** — the component ReAct does not need because its reasoning is already interleaved with acting.

**Grading guide:** 15 pts — three ReAct triples with real tools and coherent reasoning (6), a typed plan with the executor processing two steps (5), the divergence answer with the replanner named as Plan-and-Execute's extra component (4). **Common traps:** ReAct traces without thoughts between actions (that is just a tool loop); a plan whose steps are prose rather than typed, executable entries. **Lesson:** `05-05-planning-react-and-plan-and-execute` §4.1 ReAct; §4.2 Plan-and-Execute.

### Q8 — Reference answer

**Adaptivity:** ReAct reacts inside every iteration (each thought re-decides); Plan-and-Execute reacts only at replan points — adaptive where it matters, but coarser between them. **Context growth:** ReAct appends a thought and an observation per step, so the prefill grows with every iteration; Plan-and-Execute reasons once (one plan request) and then executes — per-step context grows by the observations only. **Inference cost:** ReAct spends one deliberation round-trip *per step*; Plan-and-Execute spends one planning call plus cheap executor rounds, plus occasional replanning calls — cheaper on long tasks, until replanning becomes frequent (then the pattern's economy erodes). **Error recovery:** ReAct recovers by construction — the failure is just the next observation; Plan-and-Execute *requires* the replanner, and without one a diverged plan executes anyway. Selection rule: tasks where **each step's outcome genuinely determines the next step** (open-ended diagnosis, exploration) default to ReAct; tasks with **known step structure** where surprises are the exception default to Plan-and-Execute, with the replanner as the mandatory insurance. The academy teaches both because the axis is the task's determinism — the same determinism check from 05-01, now deciding a planning style rather than an architecture.

**Grading guide:** 15 pts — four axes, each with the genuine trade stated (8, 2 each), the selection rule tied to the task's determinism (7). **Common traps:** declaring Plan-and-Execute "strictly better" on cost without the recovery caveat; claiming ReAct never needs to reconsider (its cost *is* the re-deciding). **Lesson:** `05-05-planning-react-and-plan-and-execute` §4.3 The Trade-off Space; cross-reference `05-01` §4.4.

### Q9 — Reference answer

The model:

```python
class PlanStep(BaseModel):
    id: int
    action: str = Field(description="One sentence: what this step does")
    tool: str = Field(default="reason", description="Registry tool to call")

class Plan(BaseModel):
    goal: str
    steps: list[PlanStep] = Field(min_length=1, max_length=10)
```

The request: `POST /api/chat` with the planning system prompt, the task, `"format": Plan.model_json_schema()` (or `"format": "json"` with a prompt instructing the JSON shape), `"options": {"temperature": 0, "seed": 7}`, `"stream": false` — then `Plan.model_validate(response.message.content)`. Structured output wins for the **executor** because the executor is code: it needs a finite, indexable, validated step list — `min_length=1` guarantees a non-empty plan, `max_length` bounds it, and a schema violation fails validation loudly instead of producing a plan the executor silently misreads. The **replanner** consumes the same machinery in reverse: a validated `PlanRevision` in, revised remaining steps out. Sources: ReAct (Shunyu Yao, arXiv 2210.03629) contributes the interleaved reasoning-acting *pattern*; Plan-and-Solve Prompting (Lei Wang, arXiv 2305.04091) contributes the plan-then-execute *pattern* — both are research-tier sources for the patterns only; the implementation here is the academy's own raw Python + Ollama, and no framework's documentation is authority for any of it.

**Grading guide:** 15 pts — a bounded, typed Plan model (5), the request shape with `format` and low temperature + pydantic validation (4), why the executor needs it (3), papers cited as pattern-only authority (3). **Common traps:** a plan model with unbounded steps; citing the papers for implementation claims ("the paper says use pydantic" — it does not). **Lesson:** `05-05-planning-react-and-plan-and-execute` §4.4 Plan Representation; §4.5 The Replanner.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** `"format": PlanRevision.model_json_schema()` turns the call into **constrained generation**: the model cannot emit prose around the JSON (no "Here is the revised plan:" wrapper) and cannot emit JSON that violates the schema — the two free-text failure modes (unparseable output, structurally invalid revisions) are eliminated at the API layer, before pydantic ever runs. `min_length=1` on `remaining` guarantees the revision is non-empty: a replanner permitted to return an empty plan would strand the run — the executor would have zero steps, the goal unmet, and no terminal condition would explain why; the bound forces any replan to commit to at least one next step (or fail loudly in validation).

**(b)** Because history is **append-only**: the completed steps and their observations are evidence of what happened, and a replanner that re-emitted them would be revising evidence — the transcript's integrity (and everything downstream that consumes it: debugging, tests, the audit trail) depends on history being immutable. So the design splits cleanly: the replanner *reads* the past as facts (`completed`, the failed step, the failure string) and *writes* only the future (`remaining`). The executor validates the returned `PlanRevision`, replaces the remaining steps, and continues the loop under the same bounds — the failure itself stays in the transcript as an observation.

**(c)** Consumes: the `goal`; `completed` = steps 1–2 with their observations (as facts); the `failed_step` = step 3 with its arguments; `failure` = the `tool_failed` string (including the retry's failure); `remaining` = steps 4–5. Returns: a validated `PlanRevision` — a one-sentence diagnosis of why the remaining plan was wrong, plus a new list of remaining steps (replacing steps 4–5). Next: the executor validates the revision, adopts the new remaining steps, and continues; the failed step's attempt and its failure are already recorded in the append-only transcript, so the revision carries no obligation to hide or rewrite them.

**Grading guide:** (a) 9 pts — constrained generation eliminating the two named failure modes (5), the empty-plan stranding argument for `min_length=1` (4). (b) 8 pts — append-only/history-as-evidence (4), the read-past/write-future split with the executor's validate-and-continue (4). (c) 8 pts — the consumed fields enumerated with the failure string included (4), the returned revision + validate/adopt/continue with the failure already recorded (4). **Common traps:** claiming `format` only "helps parsing" without naming the schema-violation mode; letting the replanner re-emit completed steps; recording the revision *over* the failed attempt. **Lesson:** `05-05-planning-react-and-plan-and-execute` §4.4 Plan Representation; §4.5 The Replanner; cross-reference `05-03` §4.5 (the append-only transcript).

---
*End of answer key.*
