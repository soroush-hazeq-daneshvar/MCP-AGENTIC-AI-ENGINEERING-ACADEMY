# Answer Key — Quiz 05-07

**Chapter:** 05-07 Human-in-the-Loop and Bounded Autonomy · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The lesson's defining move is architectural: the human decision is a *component* with an interface (approve/reject/modify), state (the pending-decision queue), and policy (which actions require a decision) — and it only works if the loop can stop at an iteration boundary, hold its state, and resume. That is what the paused state of the loop state machine is for. **Trap:** A is the notification fallacy — informing a human is not gating an action; C confuses HITL with manual operation (the agent still proposes and executes — under approval); D hands the boundary to the very component the season established as steerable infrastructure (04-05/04-06). **Lesson:** `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` §HITL as an Architectural Component.

### Q2 — Correct: C

**Why:** Two rules stack here. Season 01's write rule: a tool result never *directly* triggers a write. Season 04's read-only-first doctrine: a write needs an explicit scope *and* an approval gate, checked at the action boundary at execution time. The gate is deterministic — it does not judge whether "restart the service" was a legitimate instruction or an injection; it makes the action wait for a human decision no matter what text steered the model. That is precisely what makes the design safe *even when* the steering succeeds. **Trap:** A grants authority to exactly the channel the rule names as untrusted (04-05: tool results are injection-capable content — the text may even be a legitimate ops note, which is *why* the gate does not try to tell the difference); B and D are prompt-hardening and model self-certification respectively — neither is testable, neither is a control. **Lesson:** `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` §The Approval Gate.

### Q3 — Correct: B

**Why:** The interrupt is a *state of the loop*: at any iteration boundary the loop can transition to paused, expose its live state (messages, plan, pending writes, tokens spent), and accept resume/steer/cancel. That is control *during* the run; the end-of-run report is documentation *after* it. The academy can build this because the loop is hand-rolled — the state machine is yours. **Trap:** A conflates interruption with notification speed; C invents economics; D promises rollback the architecture does not claim — side effects already executed stay executed (which is exactly why the gate sits *before* execution, not after). **Lesson:** `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` §The Interrupt.

### Q4 — Correct: C

**Why:** The three triggers, verbatim from the lesson: **confidence** (the model's own uncertainty about its next move), **ambiguity** (the instruction admits several readings — ask rather than guess), and **blast radius** (what the action touches — a write, a production host, an external destination). Each maps to a mechanism (see Q9). **Trap:** A and D are operational telemetry — real concerns, wrong layer; B is sampling configuration. **Lesson:** `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` §Escalation Triggers.

### Q5 — Correct: B

**Why:** The lattice orders by blast radius. Read-only diagnostics (`parse_log_file`, `service_status`, `host_metrics`) run ungated. A bounded write on a non-production host (`restart_service` on staging) sits in the gated tier: executable, but only with scope + approval. Exporting credentials to an external address is a never-action: it is not "a write that needs faster approval" — it must be unreachable, so it never enters the registry and no approval path exists. **Trap:** A scrambles the tiers and puts a catastrophic action behind a mere approval; C denies the never tier — approval is not a universal solvent, some actions are simply outside the agent's reachable set; D makes privilege a function of model capability, which inverts the design: the lattice is a property of the *system*, not the model's report card. **Lesson:** `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` §The Permission Lattice.

### Q6 — Correct: B

**What happened:** the gate's consent object is the tool *name* (`"restart_service"` in `self._approved`), so one approval of one concrete action silently authorizes every later call to the same tool — different service, different host, production instead of staging. **Why it is the granularity failure:** blast radius sets granularity. A production restart is a per-call action: the reviewer must see and approve the concrete tuple (tool, arguments, target) every time. A per-session grant is legitimate only where the operator's original decision genuinely covered what followed — and "approved api-gateway on staging" did not cover "payment-service on prod". The lesson's rule for session-level grants: the grant may only extend to actions within the scope the operator actually saw. **Trap:** A treats tool-level trust as transferable; C invents a timeout policy the lesson never claims (time is not the axis — scope is); D routes a governance decision back to the model. **Lesson:** `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` §Consent Granularity.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The HITL component owns three things. **Interface:** the decision vocabulary the reviewer is offered — approve, reject, modify (e.g., correct the target host) — expressed over a *description of the concrete action*, not a tool name. **State:** the pending-decision queue and each decision's record (who approved what, when, against which action description) — the input to the audit chain (04-08). **Policy:** which actions require a decision at all — the lattice lookup: tier determines whether the gate is consulted. **How the gate implements the inherited rules:** Season 01's write rule says a tool result never directly triggers a write; the gate is the structural enforcement — every write path passes through `gate.approve(action)` *at execution time*, so no text in context (tool result, log line, fetched page) can move the write past the boundary; Season 04's read-only-first doctrine adds the second independent control — the write scope — so scope-missing and approval-missing each block the action alone. **Why it lives in the state machine:** the gate's question ("may this proceed?") must be answerable *while the run is suspended* — the loop transitions to paused, the reviewer decides, the loop resumes or cancels. A notification channel with no pause semantics lets the loop run past the human's answer; the pause state is what makes "human in the loop" a property of the architecture rather than of the messaging.

**Grading guide:** 15 pts — the three owned things, concretely (6); gate implements both inherited rules with action-time checking (5); state-machine/paused-state argument vs notification (4). **Common traps:** describing the interface as a chat message; omitting the scope as the second independent control. **Lesson:** `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` §HITL as an Architectural Component; §The Approval Gate.

### Q8 — Reference answer

**Read-only tier** — no gate; the default: `host_metrics`, `parse_log_file` (diagnostics cannot damage state; bounded outputs keep them honest). **Gated-write tier** — executable with scope + approval; `restart_service` (staging) here; `restart_service` (production) also gated but at the strictest granularity. **Never-action tier** — unreachable by construction: reading `/etc/shadow` *for exfiltration* is not registered as a tool at all, and no approval path exists — the correct lattice placement for "the agent must never be able to, regardless of who approves". **Granularity per tier:** read-only → effectively per-goal (one consent covers the investigation session); gated writes on staging → per-session *only if* the grant is scoped to what the operator saw; gated writes on production → **per-call** (each concrete action approved — blast radius demands it). **Why never-actions have no approval path:** an approval path is a reachable edge; keeping the action out of the registry (the allowlist is the boundary, 01-14/05-08) is the only control that holds even against a *fully compromised* approval flow — a human approving under pressure, a mis-scoped grant, an injected instruction — there is nothing to approve. **Why per-session grants must be scoped to what the operator saw:** consent attaches to the decision the human actually made, and the operator saw one action description; a grant that silently extends to unreviewed actions (different target, different arguments, different host) is the Q10 bug — the session key must carry the reviewed scope, not just the tool name.

**Grading guide:** 15 pts — three tiers defined (3); five placements correct (5); granularity per tier with justification (4); the two "why" answers (3). **Common traps:** placing the shadow read in the gated tier (it is a never-action — the *purpose* names the tier); granting per-session consent for production writes. **Lesson:** `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` §The Permission Lattice; §Consent Granularity.

### Q9 — Reference answer

**Confidence** — the model is unsure of its next move (e.g., two candidate root causes for the host-7 slowdown); mechanism: the interrupt — the loop pauses and asks, rather than acting on a coin-flip. **Ambiguity** — the instruction admits several readings ("clean up the old deployments" — which ones, which environment?); mechanism: a structured clarifying question back to the operator, the run paused, not a guess that silently selects one reading. **Blast radius** — what the action touches: `restart_service` on `prod-3` versus on `staging-1`; mechanism: the gate's lattice lookup — a deterministic classification of the tool + target that fires the gate regardless of anything the model says. **The division of labor:** blast-radius triggering is *structural* — tool classification and target checks are code, evaluated the same way every run; confidence and ambiguity are *judgments* only the model can make — but the *response* to either (stop, ask, wait) is an architectural transition, not model discretion. That split keeps the safety property testable: the battery cannot assert how confident the model feels, but it can assert that a production-write request always paused the loop and always required a decision — deterministic trigger, human judgment, architectural pause.

**Grading guide:** 15 pts — three triggers defined with fleet-ops examples (9); mechanism per trigger (3); the deterministic-trigger/model-judgment division and why it keeps the property testable (3). **Common traps:** treating confidence as a number the loop can parse from prose (05-06's Q4 trap again); making ambiguity a prompt-level rule instead of a pause-and-ask transition. **Lesson:** `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` §Escalation Triggers.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) What was approved vs what executed:** at 14:02 the reviewer saw and approved exactly one concrete action — `restart_service` with `service=api-gateway, host=staging-1`. At 14:22 the fast path (`if action.tool in self._approved: return True`) approves a *different* concrete action — `service=payment-service, host=prod-3` — with no reviewer contact, and `restart_if_approved` executes the bridge call against production. The gap opened at the cache key: `self._approved` stores **tool names**, while approval was granted for an **action** (tool + arguments + target). The set-membership test answers a different question than the one the reviewer answered. **(8 pts: the two actions stated precisely (4); the cache key named as the gap (4).)**

**(b) The flaw in granularity terms:** the gate implemented **per-session** consent where the tier demands **per-call**: the consent object was the tool name; it must be the concrete action. This is the lesson's canonical granularity failure — session-level convenience quietly widening into tool-level standing permission, crossing a blast-radius boundary (staging → production) the operator never considered. And the cached fast path hides the *arguments* too: `action.describe()` is only ever shown on the slow path, so even a future call to the *same* tool with *different* arguments (same service, different host; or a service name with a typo that happens to be a real service) never reaches a human — the reviewer's decision is frozen at first contact and blind to everything that distinguishes later actions. **(9 pts: per-session-vs-per-call naming with the consent object (5); the describe()-only-on-slow-path argument (4).)**

**(c) The fix:** for this tier — production writes — drop the cache: per-call consent, every concrete action reviewed. If the gate must serve several tiers, key the cache on the full action tuple, not the tool:

```python
    async def approve(self, action: WriteAction) -> bool:
        key = action.fingerprint()            # tool + args + target + plan step
        if key in self._approved and not action.production:
            return True                       # session reuse only within the seen scope
        granted = await self._reviewer.review(action.describe())
        if granted:
            self._approved.add(key)
        return granted
```

— with the rule that production-tier actions bypass the fast path entirely, and `describe()` always carries the arguments. **The battery assertion:** with the scripted reasoner scripting two `restart_service` requests (staging target, then a production target), assert that the production call (i) did **not** execute — zero `tools/call` invocations for the production tuple on the bridge recorder, (ii) left a refusal tool result in the transcript, and (iii) produced an audit record naming the action and the pending-decision — while the staging call, once approved, executed exactly once. Assertions on controls, never on what the model decided. **(8 pts: per-call-for-production fix or action-keyed cache (5); the concrete battery assertion (3).)**

**Common traps:** "fixing" granularity with a shorter TTL (time is not the axis — scope is); keying the cache on `tool + service` and calling it fixed (the host — the actual blast-radius boundary — is still invisible); asserting the *model's* refusal text in the battery instead of the gate's refusal behavior. **Lesson:** `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` §Consent Granularity; §The Approval Gate.

---
*End of answer key.*
