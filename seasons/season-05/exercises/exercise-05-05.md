# Exercise 05-05 — Planning: ReAct and Plan-and-Execute

**Linked lesson:** [05-05-planning-react-and-plan-and-execute.md](../lessons/05-05-planning-react-and-plan-and-execute.md)  
**Estimated total time:** 4–5 hours  
**Prerequisites:** Lessons 05-01..05-04 (the loop, the executor, the envelope — both patterns are configurations of them); the fleet test fixtures from exercise-05-04 if available; Python 3.12 with `pydantic` (v2) and `pytest`. All exercises run **offline** against scripted reasoners.

---

## Exercise 05-05-1 — The planner: a typed plan in one call

**Statement:** Implement `PlanStep`, `Plan`, and the `Planner` from Example 1 of the lesson: one `/api/chat` call with `format: Plan.model_json_schema()`, **no `tools`**, `temperature: 0.0`; validation into `Plan` or a loud failure; and the envelope check — a plan naming an unregistered tool raises at planning time. Test offline: a scripted reasoner returning a valid plan JSON (three steps for the diagnosis goal), an invalid one (a step missing `expected_outcome`), and a plan naming `restart_nginx` against an envelope that does not contain it.

**Starter code:**

```python
class PlanStep(BaseModel):
    id: int = Field(ge=0)
    description: str = Field(min_length=1, max_length=300)
    tool: str | None = None
    expected_outcome: str = Field(min_length=1, max_length=300)


class Plan(BaseModel):
    goal: str = Field(min_length=1)
    steps: list[PlanStep] = Field(min_length=1, max_length=8)
```

**Acceptance criteria:**
- The valid-plan script produces a `Plan` with steps in `id` order; the planner's recorded request contains `"format"` and does **not** contain `"tools"`.
- The invalid plan raises with a message that includes the pydantic error (which field, which constraint) — not a bare `ValueError`.
- The envelope violation raises *before any executor call exists* — assert by construction: the test never builds an executor.
- The schema bounds work: a scripted plan with 9 steps fails validation (`max_length=8`); state in a comment why the bound is a budget control (the executor's step count is bounded by the schema, not by hope).

**Hints:**
- The scripted response's `content` must be the *JSON string* of the plan — the planner validates it exactly as the two-stage finish validates a final answer; same discipline, different artifact.
- `temperature: 0.0` for planning is a stated decision from the lesson's §13 — put it in the payload and assert it in the recorded request.

**Estimated time:** 35 minutes.

---

## Exercise 05-05-2 — Debugging: the replanner that never stopped

**Statement:** The runner below replans on every failed step with no budget. Against a script whose steps always fail, it loops until memory or patience runs out. Diagnose, add the bounded-replan policy from the lesson (default `max_replans=1`), and make the *policy* testable: on exhaustion, the run stops with a distinct termination event and the transcript shows every replan with its trigger.

**Starter code:**

```python
class BuggyRunner:
    def __init__(self, planner: Planner, executor_loop) -> None:
        self._planner = planner
        self._executor_loop = executor_loop

    def run(self, goal: str):
        plan = self._planner.plan(goal)
        while True:
            step = next_pending(plan)
            report, reason, transcript = self._executor_loop.run(
                frame(step, plan))
            if reason.value == "goal_achieved":
                mark_done(plan, step)
                continue
            # failed -> just replan and hope:
            plan = self._planner.plan(goal, prior=self._prior(plan, transcript))
            # ... no counter, no exit, no record of the revision
```

**Tasks:**
1. Name the missing control in the lesson's vocabulary (the replan budget; the recorded revision event) and state what the unbounded version does to cost (planner calls are prefill over the growing `prior` — each replan is more expensive than the last).
2. Add `max_replans` (default 1), the `events` list (`plan`, `step_done`, `step_failed`, `replan`, `finish`), and the exhaustion exit.
3. Tests: (a) a script with one transient failure then success — exactly one replan event, run completes; (b) a script that always fails — termination with a distinct `plan_exhausted` event after `max_replans + 1` executor step-runs; (c) the revisions are *recorded*: the events list contains plan-v1 and plan-v2 step counts.

**Acceptance criteria:**
- Test (b) terminates deterministically in milliseconds — the buggy version would run until the scripted reasoner's `pop` raises; that raise is *not* the control (assert the event, not the exception).
- Every `replan` event names its trigger (`step_failed` on step id N).
- The runner never mutates plan-v1 in place: the revision is a new `Plan` object, and the test asserts v1's steps are unchanged after the run.

**Hints:**
- The distinction between "the script ran out and raised" and "the policy stopped the run" is the whole exercise: the first is an accident, the second is a control.
- Counting executor *step-runs* (`max_replans + 1` in test b) is the cleanest termination assertion — derive it from the events list, not from a wall clock.

**Estimated time:** 45 minutes.

---

## Exercise 05-05-3 — ReAct: the trace, recorded and asserted

**Statement:** Implement `ReactLoop` from Example 2 of the lesson against the scripted reasoner, with the system prompt eliciting a Thought before each call. Run the diagnosis task (service_status → host_metrics → parse_log_file → stop → finish) and assert the trace: every iteration's record contains a non-empty `thought` (the script's assistant `content`), the `action` name, and the `observation_chars` of the shaped result. Then prove the grounding property structurally: the *second* Thought in the script must reference the first observation — assert that the loop *delivered* the first observation into the second request's messages (the mechanism of grounding), and that the script's own Thought text appears in the transcript verbatim.

**Starter script sketch:**

```python
SCRIPT = [
    {"message": {"role": "assistant",
                 "content": "Thought: check the service state first.",
                 "tool_calls": [{"function": {"name": "service_status",
                                              "arguments": {"service": "nginx"}}]}},
     "prompt_eval_count": 900, "eval_count": 40},
    {"message": {"role": "assistant",
                 "content": "Thought: service is fine; check CPU next.",
                 "tool_calls": [{"function": {"name": "host_metrics",
                                              "arguments": {"host": "host-7",
                                                            "metric": "cpu"}}]}},
     "prompt_eval_count": 1100, "eval_count": 45},
    # ... parse_log_file, then the stop + finish pair
]
```

**Acceptance criteria:**
- The trace has one record per action iteration with `thought`, `action`, `args` (or digest), `observation_chars` — and the thoughts are the scripted strings, verbatim.
- The grounding assertion: `reasoner.requests[1]["messages"]` contains the shaped `service_status` result as a `role: "tool"` message — the observation the second Thought cites was *in the context* when it was made.
- The linear-growth measurement: assert `len(requests[1]["messages"]) > len(requests[0]["messages"])` and record the growth per iteration in a comment (this is the O(N²) claim, made concrete on your own fixture).
- The stop works as in 05-03: two-stage finish, `format` and no `tools`, typed answer returned.

**Hints:**
- The verbatim-thought assertion is what makes the trace *reviewable* — the transcript preserves the model's stated grounds exactly, which is the audit property ReAct buys.
- For the growth measurement, sum the message lengths per request; one sentence in a comment converting that to the cumulative-prefill shape is enough at this stage — 05-05-5 does the full accounting.

**Estimated time:** 50 minutes.

---

## Exercise 05-05-4 — Design: the plan gate for the change process

**Statement:** Design the plan gate from the lesson's §10 scenario: a compliance requirement that a human approve the plan before any multi-step investigation runs against production. Specify: (1) the approval artifact — what the approver sees (the rendered plan: steps, tools, expected outcomes), what they record (approve/reject/annotate, identity, timestamp); (2) the enforcement point — where the gate sits in the runner (between planner and executor) and what the executor is *not allowed* to do without it; (3) replans versus the gate — does a revision require fresh approval? State the policy for the `max_replans=1` default and defend it; (4) the audit record — how the approval lands in the 04-08 chain (write-before-commit, identity, digest of the approved plan).

**Expected deliverable:** `docs/plan-gate-design.md` with the four sections, an ASCII flow of the gated runner (planner → **GATE** → executor ⇄ replanner → finish), and the failure modes: approver unavailable (timeout policy), rejection (the run ends and *what* is recorded), plan changed after approval (the digest check).

**Acceptance criteria:**
- The enforcement point is unambiguous: the executor refuses to start while `approved_plan_digest is None` — a mechanical check, not a prompt.
- The replan policy takes a position: revisions within budget re-use the approval **only if** the revision's digest is re-verified against an *annotated* approval, or fresh approval is required — either is defensible; waffling is not.
- The audit section names the digest discipline: the approved plan is hashed (canonical JSON), the hash is what the chain records, and a post-hoc "was this the plan they approved?" question is answerable from the record.
- The model cannot self-approve: state the enforcement (approvals arrive from the human channel — an operator CLI or ticket ID — never from `message.content`), mirroring Season 01-14's exercise 6 rule.

**Hints:**
- This design composes with everything you own: the digest from 05-03, the audit chain from 04-08, the authority dial from 05-01. The gate is one bit (`approved: bool`) plus one hash — the design work is in the *flow*, not the data.
- The rejection path is a first-class outcome: rejected runs are recorded too (the plan, the rejection, the reason) — a change process that only records approvals is blind to half its decisions.

**Estimated time:** 45 minutes.

---

## Exercise 05-05-5 — Advanced: both patterns, one task, the measured trade

**Statement:** Implement both patterns on the *same* diagnosis task with the same scripted tool responses, and produce the lesson's §4.3 table *measured*: for each pattern, from the transcripts, report (a) reasoner calls (including planner/replan/finish calls), (b) total `prompt_eval_count` summed across calls (the real prefill proxy), (c) total `eval_count`, (d) steps to completion. Run three scenarios: no drift (every tool succeeds), one drift (a step fails once, then succeeds), and persistent drift (repeated failures). Then write the verdict: which pattern wins in each scenario, and does the measurement agree with the lesson's table?

**Starter code:**

```python
@dataclass
class PatternCost:
    pattern: str                      # "react" | "plan_execute"
    reasoner_calls: int
    prompt_tokens: int                # summed prompt_eval_count
    output_tokens: int                # summed eval_count
    steps: int


def measure(script: list[dict], runner) -> PatternCost:
    ...  # drive, then sum from reasoner.requests and the transcript
```

**Acceptance criteria:**
- The no-drift scenario: Plan-and-Execute's `reasoner_calls` is `1 (planner) + steps + 1 (finish)`; ReAct's is `steps + 1 (finish)` — assert both arithmetically from the recorded request counts.
- The one-drift scenario shows the crossover honestly: Plan-and-Execute pays the replan call; state in the verdict whether it still beat ReAct on *prompt tokens* for your fixture, and why (smaller per-call contexts vs ReAct's accumulated trace).
- The persistent-drift scenario: Plan-and-Execute terminates via the replan budget (`plan_exhausted`); ReAct terminates via the cap or failure threshold — both recorded, neither hanging.
- The verdict cites its own numbers — every claim in the table row has the measurement next to it. "Adaptive but expensive" is now two columns of integers.

**Hints:**
- Keep the tool responses *identical* across both patterns — the comparison is pattern cost, not fixture luck. Build the script once; parameterize only the drift.
- `prompt_eval_count` is the honest prefill proxy (the verified stats field); if your scripted entries carry realistic growing counts (900, 1100, 1300, …), the totals will show ReAct's quadratic shape without any modeling.

**Estimated time:** 60 minutes.

---

## Where this leaves the season

You now have, offline and deterministic: the anatomy (05-02), the instrumented loop (05-03), the envelope and its repair loop (05-04), and both planning patterns (this file) — every one asserted on controls, none on model behavior. The next chapter (05-06) adds reflection — verbal self-feedback per Shinn et al., arXiv:2303.11366 — on exactly this substrate.
