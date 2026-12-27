# Answer Key — Quiz 06-01

**Chapter:** 06-01 From One Agent to Many · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-06/lessons/06-01-from-one-agent-to-many-topologies-and-the-decision.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The definition is a control-flow claim: multi-agent begins when a second reasoner's output can select actions, and the coordination between the reasoners is itself specified code. Prompt-counting (A) is the marketing fallacy; server count (C) and process boundaries (D) are deployment facts, not architectural ones — a tool server contains no reasoner that decides anything. **Trap:** D tempts anyone who equates distribution with agency; the chapter's line is *does a second model's output select anything*, not *where does it run*.
**Lesson:** 06-01 §4.1.

### Q2 — Correct: B

**Why:** Anthropic's taxonomy (verified 2026-12-27): workflows are "systems where LLMs and tools are orchestrated through predefined code paths"; agents are systems where LLMs dynamically direct their own processes. The developer's code owns every handoff; the prompts observe each other not at all. **Trap:** D states a true data dependency and draws the wrong conclusion — data flow is not control flow.
**Lesson:** 06-01 §4.1 (the two-prompt clarification).

### Q3 — Correct: B

**Why:** The decision rule: a second agent is justified when at least one buy is load-bearing AND its cheap alternative has been tried and measured insufficient. Context isolation's alternative is 05-09's budget strategies; parallelism's is one agent's tool fan-out; verification's is the deterministic check (`format=<schema>`, tests, lints). **Trap:** A inverts the rule; D denies the alternatives exist, which would make the buys unconditional — the chapter's whole decision framework exists because they are not.
**Lesson:** 06-01 §4.2.

### Q4 — Correct: C

**Why:** The enumeration test: list which agent delegates to which, with what sub-goal, for every goal class. A closed graph (same shape every time) is a workflow — build it with fixed paths for predictability, testability, and auditability. An open graph (shape depends on content) is a multi-agent system — pay the protocol tax deliberately, on the open edges only. **Trap:** A confuses the topology choice (which comes after the decision) with the decision itself.
**Lesson:** 06-01 §4.4.

### Q5 — Correct: B

**Why:** Cemri et al. (arXiv 2503.13657, verified 2026-12-27) cluster 150+ failure points into specification and system design (the largest), inter-agent misalignment, and task verification. **Trap:** D lists attack *classes*, not root causes — the taxonomy is diagnostic (why systems fail), and its largest category is specification, not malice.
**Lesson:** 06-01 §4.5.

### Q6 — Correct: B

**Why:** The supervisor sees every sub-goal and every result — the widest view, hence the juiciest injection target. If it can also act, one steer becomes fleet writes with the highest authority. If it cannot act, steering it yields only *delegations*, and each lands on a specialist's gate where scope and approval still decide. **Trap:** A and D are real benefits but not the reason; C is false — the spec constrains nothing of the sort.
**Lesson:** 06-01 §4.6 (the seed audit), elaborated in 06-02 §4.1.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Buys:** context isolation (two budgets instead of one overflowing transcript); prompt specialization (SOPs that conflict in one prompt); parallelism (independent serial-reasoning subtasks run concurrently); independent verification (a second model that did not produce the answer checks it — more robust than self-checking). **Costs:** protocol design (envelopes, addressing, correlation, error semantics — all your code); N budgets (caps, detectors, gates per agent plus a team budget); expanded attack surface (injection via inter-agent channels); error compounding (every handoff is a lossy channel). **Cheap alternatives and measurements:** (1) *context isolation* → 05-09's strategies (compression, selective retention, deflation): run the task on one agent with the strategies enabled and measure whether the transcript fits the managed window at acceptable quality — only a measured failure justifies the second budget. (2) *independent verification* → the deterministic check: if the output can be validated by schema, tests, or fleet-state assertion (06-09's strongest grader), the check is stronger than any model's opinion and costs nothing — only genuinely open-ended judgment ("is this the right fix for the intent?") needs a second reasoner.

**Grading guide:** 15 pts — all four buys and all four costs named (6); two alternatives with concrete measurement approaches (6); the "measured insufficient" rule stated (3). **Common traps:** listing buys without costs (or vice versa); proposing an alternative without saying how its insufficiency would be measured.
**Lesson:** 06-01 §4.2.

### Q8 — Reference answer

**The failure:** the naive board lets every agent read everything and write freely: each agent's read grows with the board's contents (unpriced context — reads are not budget events), entries overwrite silently (no lineage), and no component decides who works next or when to stop — so agents re-read, re-assert, and the board becomes the system's unmanaged context hole while the run livelocks. **The Season 05 inheritance:** the budget mathematics of 05-09 — the board's *reads* must be bounded, selected projections (a declared slice of the reading agent's budget), exactly as the working context was managed; and the shaping of 05-02 — entries are bounded, attributed, provenance-marked facts, not free strings. **The scheduler's contribution:** the blackboard's classic insight (Hearsay-II's control component) is that *who works next* is a decision with state, policy, and an audit trail: a deterministic, audited, terminating policy over (board, roster) — plus the quiescence condition, without which the topology has no stop condition at all. The naive shared-dict has none of these: it is a data structure, not a coordination substrate.

**Grading guide:** 15 pts — the failure described concretely (4); the 05-09/05-02 inheritance for reads and entries (5); the scheduler's three properties and the quiescence point (6). **Common traps:** answering "locking" (the lock is 06-04's write discipline — the canonical failure named in §4.3 is the read/scheduler side); omitting quiescence.
**Lesson:** 06-01 §4.3 (blackboard row); 06-04 §4.4–4.5.

### Q9 — Reference answer

(Any two-of-three chapters per category with a fleet-response-specific failure earn full marks; one strong mapping per category earns 10.) **Specification/system design** → the typed envelopes and role contracts (06-02, 06-03): the delegation validator rejects the vague sub-goal ("look into it") at decomposition time — preventing the classic fleet failure where an under-specified delegation ("check the fleet") produces a specialist run that measures everything and answers nothing. **Inter-agent misalignment** → the blackboard's single source of truth with lineage (06-04) and the handoff brief + receipt (06-03): preventing two specialists resolving the incident against *different pictures* (the diagnostics agent targeting host-7 while the remediation agent acts on a stale host-8 claim), and the handoff that drops the noisy-window caveat so the successor's plan relies on a number it misreads. **Task verification** → the eval harness (06-09) and the independent verification pattern (06-08): preventing the team that *reports* resolution while the payment service is still failed — the `remediation_correct` check against the simulator's own state is the deterministic verification, and the conflict protocol's re-measure is the model-side one.

**Grading guide:** 15 pts — three categories, each with a control + chapter (9) and a concrete fleet-specific failure (6). **Common traps:** naming chapters without the failure; generic failures ("agents might disagree") that do not reference the fleet domain.
**Lesson:** 06-01 §4.5.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 5 pts:** `None` means the spec is degenerate (no agents registered) — the test is undefined, not passed or failed. It is distinct from `False` (a genuine multi-agent verdict) because callers must treat `None` as "cannot judge," not as an answer: conflating it with `False` would let an empty spec masquerade as a decided system.

**(b) — 10 pts:** Any system where every node has ≤ 1 outgoing delegation edge but the *edge that fires* depends on content. Example: a triager agent that always delegates to exactly one of two specialists — `diagnostics` if the goal mentions metrics, `remediation` if it mentions a restart. Out-degree is 1 everywhere (the probe returns `True`), but the routing is a model decision discovered at runtime — under the chapter's definition, the second reasoner's output selects actions, so it is genuinely multi-agent (in fact it is Anthropic's *routing* pattern with agents as the routes). The probe checks structural fan-out, not content-dependence — the lesson says exactly this, which is why the full test is the exercise's, not the method's.

**(c) — 10 pts:** It implements the roster-as-allowlist principle (delegation to an unregistered target is a protocol error, never a silent no-op) — the same principle as the tool registry in 05-04 and the M4 error split (structural problems fail loud). Failing loudly prevents: the silent-drop failure (a delegation to a typo'd name quietly does nothing, and the supervisor waits forever on a result that will never come); and the spoofing-adjacent failure (an attacker inserting a plausible-but-unregistered agent name into a plan — the loud error surfaces the attempt at validation time instead of at incident time). The `ValueError` is the difference between a config bug found at build time and a mystery found in the postmortem.

**Grading guide:** (a) 5 — `None` as degenerate/undefined, distinct from `False`. (b) 10 — any content-dependent routing under a ≤1-out-degree graph, with the model-selection point explicit. (c) 10 — the allowlist/loud-failure principle plus at least one concrete prevented failure.
**Lesson:** 06-01 §9.1, §4.4.
