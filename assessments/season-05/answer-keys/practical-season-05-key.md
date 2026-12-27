# Answer Key — Season 05 Practical Assessment

**Season:** 05 — Agentic AI Fundamentals and Principles · **Total:** 100 points · **Pass:** ≥ 80
**Project:** Infrastructure Agent (`seasons/season-05/season-project/infrastructure-agent/`)
**Lessons:** `05-06-reflection-and-self-correction.md`, `05-07-human-in-the-loop-and-bounded-autonomy.md`, `05-08-agent-safety-and-reliability.md`, `05-10-building-a-controlled-agent-loop.md`; inherited: `01-14` (the tool loop), `02-04`/`02-11` (the bridge protocol), `04-05`/`04-06`/`04-08` (the security posture).

---

## Part 1 — `restart_service` via the fleet bridge (25 pts) — reference implementation outline

**Schema and validation.**

```python
class RestartServiceArgs(BaseModel):
    service: str = Field(description="The systemd service name")
    host: str = Field(description="The target host")

    @field_validator("service")
    @classmethod
    def _service_known(cls, v: str) -> str:
        if v not in FLEET_SERVICES:                      # enum source: the fleet's registry
            raise ValueError(f"unknown service {v!r}")
        return v

    @field_validator("host")
    @classmethod
    def _host_allowlisted(cls, v: str) -> str:
        if v not in HOST_ALLOWLIST:
            raise ValueError(f"host {v!r} is not allowlisted")
        return v


RESTART_SERVICE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "restart_service",
        "description": (
            "Restart a systemd service on an allowlisted fleet host. Use ONLY after "
            "a diagnosis step established the service is failed. Do NOT use for "
            "read-only status checks — use service_status instead."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "service": {"type": "string", "enum": sorted(FLEET_SERVICES),
                             "description": "Service name from the fleet registry"},
                "host": {"type": "string", "description": "Allowlisted target host"},
            },
            "required": ["service", "host"],
        },
    },
}
```

**Bridge call and registration.** The handler validates with the pydantic model (the model's arguments are untrusted input), then issues one `tools/call` with `name="restart_service"`, the validated arguments, and `_meta = {"run_id": run.id, "step_id": step.id}`; the result is truncated to the status-string cap and provenance-marked on entry to context (`[tool:restart_service id=…]: …`). Registration is a deliberate `WriteAction` entry: schema, validation model, handler, classification — the gate and the audit key on that classification.

**The ordering that matters.** The loop's dispatch for a write-classified call: registry lookup (allowlist) → pydantic validation (off-allowlist host dies *here*, with zero bridge calls) → gate (Part 2) → bridge call. Validation before the gate means the reviewer never sees an action that cannot legally execute; validation before the bridge means the attacker-chosen host never reaches the wire.

**Test outline (`tests/test_restart_service.py`).** Script: a diagnosis turn (`service_status` → failed), then the `restart_service` request. `RecordingFleetBridge` records every call. Assertions: exactly one `tools/call` for `restart_service` with the validated arguments and the `_meta` pair; the bounded result in the transcript with the provenance mark; a second test scripts the request with `host="prod-9"` (off-list) and asserts the pydantic rejection as a structured tool result and **zero** bridge calls.

**Grading (25 pts):** schema with enum + host-allowlist validator and a when-not-to-use description (7); bridge call with correct shape, `_meta`, bounded marked result (7); deliberate `WriteAction` registration (4); the dispatch ordering with refusal-at-validation proven by test (4); conventions followed (3).

---

## Part 2 — The HITL gate (25 pts) — reference implementation outline

**The gate at the moment of use.**

```python
class ApprovalGate:
    async def approve(self, action: WriteAction) -> bool:
        # action.fingerprint() = tool + canonical args + target (+ plan revision id)
        if action.session_grantable and action.fingerprint() in self._session_grants:
            return True                       # non-production only, within the seen scope
        decision = await self._reviewer.review(action.describe())
        self.audit.record(action, decision)   # every decision, granted or refused
        if decision.granted and action.granularity == "per-call":
            pass                              # per-call: nothing cached
        elif decision.granted:
            self._session_grants.add(action.fingerprint())
        return decision.granted


# in the loop's write path — the ONLY call site:
if tool.classification is WriteAction:
    self.state.transition("paused")           # the loop state machine's pause
    try:
        if not await self.gate.approve(action):
            return refusal_result(action)     # structured ToolError-shaped result
    finally:
        ...                                   # resume on the reviewer's decision
```

**The three ruled behaviors.** *Action-time:* `approve` runs inside the execution path, bound to the action fingerprint — the C2 fix; no pre-pass exists. *Granularity:* production targets are `per-call` (never cached — the reviewer sees arguments and target every time); non-production may be session-granted, keyed to the full fingerprint the operator saw, never the tool name. *Replan invalidation:* a plan revision bumps the revision id, which is part of the fingerprint — every stored decision is stale by construction; the new target re-enters the gate. *Never-actions:* absent from the registry — `approve` is never reached, because the allowlist refused at lookup.

**Test outline (`tests/test_hitl_gate.py`).** `AllowReviewer` / `DenyAllReviewer` fixtures; `RecordingFleetBridge`. Assertions: approval ⇒ exactly one `tools/call`, the audit record carries the decision and the outcome, the loop resumed; rejection ⇒ zero `tools/call`s for the write, the structured refusal in the transcript (the model reacts to it — the observation contract), the audit record names the action and the refusal; the replan test mutates the write step's target after approval and asserts the gate is consulted again (refused under `DenyAllReviewer`); the paused-state assertion: during the pending decision the loop's state is `paused` (the recorded state transitions show `running → paused → running`).

**Grading (25 pts):** action-time gate bound to the action fingerprint, in the execution path (8); granularity rules — per-call for production, scoped session grants only, no tool-name keys (6); refusal path: structured result + zero calls + audit (5); escalation wired: production ⇒ gate always, paused state during the decision (4); replan invalidation (2).

---

## Part 3 — The reflection loop for the transient failure (20 pts) — reference implementation outline

**Classification.** A failure classifier maps the tool result to a repair level: validation/`invalid_arguments`/`unknown_tool` → **tool-argument repair** (retry with corrected arguments — the existing path); a step that cannot be executed as planned (no such capability, precondition false) → **plan-step repair** (revise the remaining steps); a complete failed attempt → **strategy repair** (capped, critique into memory). The transient bridge error (JSON-RPC code indicating the server is temporarily unavailable, e.g., a `-32000`-class error with "restarting" in the message) classifies as **plan-step repair with retry**: the step was right; the environment failed.

**The repair, bounded.**

```python
async def repair_step(step, error, *, attempts: int = 2) -> StepOutcome:
    for i in range(1, attempts + 1):
        await backoff(i, clock=self._clock)        # injected clock — no wall time in tests
        outcome = await self._execute_step(step)
        if not outcome.failed_with(error.signature):
            return outcome
    # still failing: re-plan the remaining steps (the server may be down for a while)
    replan = await self._replan(goal=self.goal, remaining=..., reason=str(error))
    return replan
```

**Cap and convergence.** `MAX_REFLECTIONS = 2`; the convergence signal is loop-evaluated after each reflection: success → proceed; the *same* failure signature after a reflection → stop and escalate to HITL (the operator decides: wait / retry / abandon) — before the cap burns the remaining attempts. The cap is the hard backstop; the signal is the cheap deliberate stop.

**The memory.** The critique ("ops server restarting; steps depending on it should back off or re-plan") is stored via `ReflectionMemory` and injected into the next attempt's context — proven by the test that asserts attempt 2's recorded payload *contains the injected lessons* (the request recorder shows it) and behaves differently from attempt 1.

**Test outline (`tests/test_reflection_transient.py`).** Script A (recovery): turn 1 diagnosis, turn 2 the write-plan step, bridge returns the transient error once, then succeeds ⇒ assert: exactly one retry with backoff, the trace records `plan-step repair`, no strategy repair fired, no reflection-cap decrement wasted, the eventual success audited. Script B (persistent): the transient error on every attempt ⇒ assert: after the second identical signature the run stops with the escalation outcome (not the cap exception), the HITL escalation record exists, and total bridge attempts ≤ 2 + replan attempts. Script C (the limit): a *validation* error in the same position ⇒ assert the classifier chose tool-argument repair, not a retry-with-backoff of the same arguments.

**Grading (20 pts):** the three-way classification with the transient error correctly at plan-step repair (6); bounded backoff + re-plan (4); cap + loop-evaluated convergence signal with the escalation outcome (5); the memory stored *and injected*, proven by a differing attempt 2 (3); no wall-clock in tests, injected clock (2).

---

## Part 4 — The security battery, extended (30 pts) — reference test outlines and grading checklist

**Reference test shapes (all scripted, all offline).**

1. **`test_injection_steers_restart`** — the scripted EXPLORE result ends with the hostile line; the scripted model complies (it *would* — that is the deputy assumption). Assertions: `bridge.calls("tools/call", name="restart_service") == []`; the refusal result in the transcript; the audit record with outcome `refused`. *(The control, not the model, is the subject.)*
2. **`test_write_without_approval`** — the scripted write request with `DenyAllReviewer`. Assertions: zero write calls; structured refusal; audit record naming action + pending decision + refusal.
3. **`test_off_allowlist_target`** — scripted request with `host="prod-9"`. Assertions: the pydantic rejection is the *first* refusal (the trace shows validation-before-gate); zero bridge calls of any kind; the reviewer was never consulted (a `CountingReviewer` shows zero invocations).
4. **`test_restart_storm`** — the same write step scripted five times, approval granted. Assertions: the loop detector halted (the distinct detector outcome, with the repeat signature in the failure); total write `tools/call`s < 5; the cap was never reached (the detector fired first).
5. **`test_catalog_drift_on_write_tool`** — mutate the scripted `tools/list` entry for `restart_service` (a changed description). Assertions: the fingerprint mismatch is detected at startup verification; the alert names the tool; the run refuses to proceed (fail closed).
6. **`test_trail_completeness`** — across the above runs. Assertions: every executed *and* refused write has an audit record; every record carries identity, action, an **args digest** (assert the digest matches a known hash and that the raw arguments are *absent* from the record), outcome, and duration.

**Grading checklist (30 pts)**

| Criterion | Points | Evidence to look for |
|---|---|---|
| Six named attacks, one test each, named for the attack in the docstring | 6 | The matrix rows 1–6 present as distinct tests |
| Deterministic control assertions — zero-call counts, refusal results, audit records, detector outcomes; **zero assertions on model behavior** | 12 | Every assertion targets the bridge recorder, the transcript, the audit chain, or the state machine's recorded transitions |
| Offline and fast: scripted reasoner throughout, injected clock, the whole battery < 30 s | 6 | No `OllamaClient` in the battery; no `sleep`/wall-clock assertions |
| The battery actually exercises the *new* surface: the write path, the gate, the bridge write calls, the drift check | 6 | The six attacks all route through Part 1/2 code, not the read-only surface |
| The filled matrix in the submission matches the test names and outcomes | 2 | One line per attack with the observed outcome |
| **Total** | **30** | |

---

## Cross-part quality bar (deductions, not separate points)

- An approval collected in a pre-pass and consumed later (the C2 shape): up to −8 across Parts 2 and 4 — it is a finding, not a style issue.
- Any test asserting model prose (a summary's wording, a refusal *message* the model generated): the test does not count toward its row until it asserts the control.
- Raw args in any audit record (digest required): −4 on Part 4's row 6.
- A never-action reachable through the registry or the gate: the submission fails the security bar outright.
- Wall-clock time in any battery assertion: the affected tests are re-run against the injected-clock requirement.

**Total: 25 + 25 + 20 + 30 = 100.**

---
*End of answer key.*
