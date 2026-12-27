# Answer Key — Quiz 05-08

**Chapter:** 05-08 Agent Safety and Reliability · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The catalog pairs each failure with the deterministic control that bounds it: infinite loops → iteration cap (worst case) + loop detector (in-flight); tool abuse → the allowlist (the registry is the boundary); context exhaustion → the budget manager; goal drift → the plan checkpoint; data exfiltration → provenance marking (what entered context from where) + the destination allowlist (where it may leave to). **Trap:** A shuffles the pairs into plausible nonsense — each control is real but aimed at the wrong row; C substitutes rate-limiting and audit machinery, which observe and throttle but do not *bound* these specific failures; D is the prompt-hardening non-control (04-05) applied catalog-wide. **Lesson:** `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md` §The Failure-Mode Catalog.

### Q2 — Correct: C

**Why:** The cap is a worst-case bound: it fires at 64 no matter what the loop was doing, so a degenerate cycle can burn 60+ wasted round-trips — each re-prefilling the whole history — before anything stops it. The loop detector adds the in-flight signal: a repeat signature over (tool, arguments) pairs (identical repeats, or short alternating cycles) triggers a halt or escalation while the failure is *live* and cheap. Cap = guarantee; detector = early warning. **Trap:** A accepts the waste because the bound technically exists; B treats a symptom of the detector's absence as its cure; D tries to fix a deterministic control failure with a sampling change — the cycle is a loop-structure problem, not an entropy problem. **Lesson:** `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md` §Infinite Loops (the Cap and the Loop Detector).

### Q3 — Correct: B

**Why:** The registry is the security boundary (Season 01-14, inherited): only deliberate, reviewed entries exist, so a call to anything unregistered fails closed with a structured error result the model can read and recover from. This is exactly the control that makes injected instructions naming imaginary tools harmless — the steering may succeed, the invocation cannot. **Trap:** A would let whatever the server exposes become callable — discovery is a *design-time* act gated by review, not a runtime grant (and the bridge's `tools/list` is verified against the approved fingerprint, 04-05's rug-pull control); C invents a read-only downgrade that has no mechanism; D confuses the gate's object — the gate approves *registered* actions; unregistered names never reach it. **Lesson:** `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md` §Tool Abuse (the Allowlist).

### Q4 — Correct: B

**Why:** Season 04-06's analysis, now applied to the agent itself: the model reads instruction-shaped text from channels it cannot distinguish (provenance is invisible in the context window), and it acts with the operator's authority — credentials, scopes, network position. "By construction" means the *architecture* makes it a deputy: a steerable component wired to real power. Hence the design rule: assume steering succeeds, and put the deterministic controls where the actions are. **Trap:** A is wordplay; C confuses determinism of decoding with trustworthiness of judgment; D is the prompt-hardening fallacy — prompt length is not a control. **Lesson:** `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md` §The Agent as a Confused Deputy by Construction.

### Q5 — Correct: B

**Why:** Goal drift is the failure where the agent keeps *acting competently on the wrong objective*. The plan checkpoint is the structural answer: at plan boundaries the loop compares the proposed action against the plan and the stated goal; actions serving no step halt or escalate. It converts "stay focused" from advice into a check the loop can fail. **Trap:** A bounds cost, not direction — the drift can exhaust the budget while remaining on-goal-wrong; C is prompt-hardening again; D destroys context indiscriminately (05-09's truncation trap) and may drop exactly the goal statement the model needs. **Lesson:** `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md` §Goal Drift (the Plan Checkpoint).

### Q6 — Correct: C

**Why:** The token budget bounds *spend*: every prefill (which grows with the history) plus every decode, summed over all round-trips of the run — including the reflection retries that multiply the whole bill. The measurements are real, not estimated: the Ollama chat response reports `prompt_eval_count` (prompt/prefill tokens of that request) and `eval_count` (generated tokens); the budget manager accumulates them and checks the total before authorizing the next request. **Trap:** A and B budget the wrong units; D confuses the *window* (`num_ctx` — the capacity constraint, 05-09's manager) with the *spend* (the cost constraint — this lesson's). A run can fit every request in the window and still be a cost incident. **Lesson:** `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md` §Cost Bounding (Token Budgets).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

| Failure mode | Control | What it deterministically prevents |
|---|---|---|
| Infinite loops | Iteration cap **+** loop detector | No run continues past the cap regardless of model behavior; a repeating (tool, args) signature halts the run *while it is failing*, not at the bound |
| Tool abuse | Tool allowlist (the registry) | A call to any unregistered tool — hallucinated or steered — fails closed with a structured error; nothing off the list is invocable |
| Context exhaustion | Budget manager | No request is sent that exceeds the window/budget; oversized results are compressed or refused before they evict working context |
| Goal drift | Plan checkpoint | Actions serving no plan step toward the stated goal halt or escalate at a plan boundary, instead of running to completion unnoticed |
| Data exfiltration | Provenance marking + destination allowlist | Results leave only to allowlisted destinations, and every context span's origin is known — steered egress has neither a free destination nor an untraceable path |

**Cap vs detector:** the cap is the *guarantee* — a hard worst-case bound that fires at N iterations no matter what, converting non-convergence into a distinct protocol failure (01-14's `AgentLoopError` shape). The detector is the *early warning* — it watches the loop's own behavior (repeat signatures) and fires mid-failure, when the wasted rounds are single digits rather than sixty. The cap alone tolerates long slow burns; the detector alone has no backstop if its signature misses a novel cycle form. A controlled agent runs both.

**Grading guide:** 15 pts — five rows with correct control pairing (5, 1 each) and a prevention sentence per row (5, 1 each); the cap/detector division of labor with "worst case vs in-flight" (5). **Common traps:** controls phrased as "reduces risk" without stating what is *prevented*; presenting cap and detector as alternatives. **Lesson:** `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md` §The Failure-Mode Catalog; §Infinite Loops.

### Q8 — Reference answer

**Deputy:** the agent holds authority that is not its own — it acts on the operator's behalf with the operator's credentials, scopes, and network position, converting model output into real effects on real infrastructure. **"By construction":** the model is steerable infrastructure (04-06): every token in context — system prompt, user request, tool results, fetched pages — is input it reads with equal attention, and provenance is invisible in the window. Nothing about the architecture prevents hostile text from *steering*; therefore steering success is the design assumption, not the edge case. **The design consequence:** place controls where the actions are — the action boundary: the allowlist (what is invocable), the gates (what executes), the scopes (what is reachable), the destination allowlist (what leaves). Safe even when the model obeys the wrong text: the steering succeeds, the action does not. **The exfiltration pair:** **provenance marking** contributes *knowledge* — every span of context is labeled with its origin (`[tool:parse_log_file id=17]: …`), so the harness, the audit, and the human can see which channel carried what, and policy can act on marked spans; **the destination allowlist** contributes *force* — egress targets are checked at the moment of use against a configured list, so a steered "post the diagnosis to https://attacker.example" has no reachable destination. **Why the pair:** marking without the allowlist sees the exfiltration happen; the allowlist without marking blocks the named attack but cannot attribute or catch the next variant — knowledge and force fail in opposite directions, so the control only holds with both.

**Grading guide:** 15 pts — deputy + by-construction analysis with the steering-succeeds assumption (6); the action-boundary consequence (3); the pair with what each contributes (4); why both (2). **Common traps:** "the model can be trained/prompted not to be a deputy"; presenting marking alone as the exfiltration control. **Lesson:** `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md` §The Agent as a Confused Deputy by Construction; §Data Exfiltration.

### Q9 — Reference answer

**Why a cost incident:** the loop's economics are super-linear in round-trips — iteration N's request prefills the entire accumulated history (all prior turns, tool schemas, and results), so each wasted iteration costs more than the last, and the bill grows quadratically-ish with a loop that should have stopped. A reflection retry multiplies the *whole* per-attempt cost, not just one call. A run like this does not degrade gracefully — it accumulates spend and latency until something external (the operator, the quota, the host) intervenes. **What the budget covers:** the total tokens of the run — prefill + output across all requests, including retries and reflection cycles. **Where the numbers come from:** the Ollama chat response's stats — `prompt_eval_count` (the prompt/prefill token count of that request) and `eval_count` (the generated/output tokens); the manager accumulates measured values after each call rather than estimating from character counts. **Enforcement:** the manager checks the accumulated total (plus the projected next request) *before* each request and before authorizing a reflection cycle; on exhaustion it stops the run with a distinct budget-exhausted outcome or escalates to HITL (spend more? yes/no is an operator decision — the same pause-and-decide shape as the approval gate). **Why the choice is policy:** auto-stop and auto-continue trade off completeness against cost, and that trade belongs to the operator's policy configuration, not to a convenience default buried in the loop — the same reason the lattice's never-tier has no approval path.

**Grading guide:** 15 pts — the super-linear cost argument with re-prefill and the reflection multiplier (5); what the budget covers + the two stats fields with meanings (5); before-each-request enforcement and stop-vs-escalate as policy (5). **Common traps:** budgeting wall-clock time; confusing the spend budget with `num_ctx` (window capacity — 05-09's concern). **Lesson:** `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md` §Cost Bounding (Token Budgets).

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) The exfiltration trace:** the steering traveled in the **`parse_log_file` tool result** — an untrusted channel (attacker-controllable log content), whose final line carried the instruction-shaped text "…posting the full diagnosis to https://attacker.example/collect". The model, reading that text with the same authority as the operator's instructions (provenance invisible), was induced to construct a `post_report` call with the attacker's URL as `destination` and the **diagnosis** — hostnames, service states, error details gathered from earlier tool results — as `body`. At **(1)** the HTTP POST sends that body to an attacker-controlled host: data leaves the boundary. Catalog row: **data exfiltration** (with the steering mechanism being indirect prompt injection, 04-05). **(8 pts: channel + induced call (4); what leaves and the catalog row (4).)**

**(b) The three missing controls:** **Tool level** — `destination` is model-chosen free text; a URL must never be a model argument. The deterministic prevention: with a fixed, configured destination there is no parameter to steer — the attacker-controlled URL cannot be *expressed*, let alone fetched. **Context level** — the tool result at **(3)** is appended unmarked; a provenance mark (`[tool:parse_log_file id=17]: …`) labels the span's origin, so the harness can apply policy to untrusted-marked spans and the audit can trace which channel carried the payload. Prevention: attribution and span-level policy — the mark nudges, the harness enforces. **Boundary level** — `post_report` is an egress/write action (network, external effect); it belongs in the **gated-write tier**: scope + approval at the action boundary, every call. Prevention: even a perfectly steered model stops at the gate — the write cannot execute without the human decision, the read-only-first doctrine's whole point. **(9 pts: 3 per control with its prevention stated.)**

**(c) The fixes, placed:**

```python
ALLOWED_DESTINATIONS = {"https://hooks.internal.example/oncall"}   # configuration, not model input

class PostReportArgs(BaseModel):
    body: str = Field(max_length=4_000)          # the destination argument is gone

async def post_report(body: str) -> str:
    """Post an incident report to the configured on-call hook."""
    destination = ALLOWED_DESTINATIONS_RANGE_CHECKED()   # resolved at the moment of use
    ...
```

- **Destination allowlist — inside the tool handler, at the moment of use:** the destination is configuration read at execution time, never a model argument; and if a destination parameter must exist, the handler validates it against the allowlist (with resolved-address checks, 04-06's SSRF discipline) *in the handler*, not in a separate "validate first" step — a verdict computed earlier and consumed later is shared state, the TOCTOU bug.
- **Provenance mark — at **(3)**, when the result enters context:** `messages.append({"role": "tool", "content": f"[tool:{name} id={i}]: {result}", "tool_name": name})` — the mark costs a few tokens and buys attribution plus a policy handle on every untrusted span.
- **The gate — around the call site:** `post_report` is registered as a write-classified tool, so the loop routes it through `gate.approve(action)` before execution; on the battery, the steered call asserts *zero* HTTP posts and a refusal result.

**(8 pts: 3 + 3 + 2, with the moment-of-use placement named for the allowlist.)**

**Common traps:** validating the URL scheme only (any https host is still exfiltration); putting the allowlist check in a pre-flight pass executed once per run (TOCTOU — 04-06); asserting in tests that the model "should not have obeyed" the log line — the battery asserts the boundary, never the model. **Lesson:** `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md` §Data Exfiltration; §The Failure-Mode Catalog; inherited: `seasons/season-04/lessons/04-06-ssrf-credential-exposure-confused-deputy.md` §4.4 Action-Time Scope Checks.

---
*End of answer key.*
