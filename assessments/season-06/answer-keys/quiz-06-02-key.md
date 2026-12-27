# Answer Key — Quiz 06-02

**Chapter:** 06-02 The Supervisor Pattern · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-06/lessons/06-02-the-supervisor-pattern.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** Decompose (the typed TaskPlan, one model call with `format=<schema>`), delegate (protocol work: dispatch, track, collect — the runtime does everything after selection), aggregate (the typed fold). The prohibition — no domain tools, no fleet scopes — makes the widest-view agent the least-dangerous one. **Trap:** A is the model's job description, not the supervisor's architecture; the supervisor *selects*, the code dispatches.
**Lesson:** 06-02 §4.1.

### Q2 — Correct: B

**Why:** The authority grant is intent declared in the envelope ("restart payment-service upon approval"); the scope is a claim on the specialist's token. The delegation cannot transfer capability: a grant can widen what the specialist may *propose*, never what its token can *do*. **Trap:** C reverses the enforcers — the scope is enforced by the fleet's gate; the grant shapes the plan and the boundary's expectations.
**Lesson:** 06-02 §4.2, §12.2.

### Q3 — Correct: B

**Why:** Terminal states never reopen; a redo is a new delegation with `predecessor` set. The audit gains: the trajectory is a tree of tasks (each retry linked, each replan superseding), not a mutable log — the forensic question "what happened on the second attempt and why" answers from links, not from overwritten state. **Trap:** D names a real authority but misses the point — the rule is about the *record's integrity*, not the permission model.
**Lesson:** 06-02 §4.3 (design decision 1).

### Q4 — Correct: B

**Why:** `_validate_grants` runs at decomposition: grants must sum ≤ the team's budget, and delegation targets must resolve against the roster — both fail before anything runs. Downward, each specialist's own budget manager (05-09) enforces its grant as the cap. **Trap:** A is post-hoc — by the time spend is measured, the overspend already happened; the conservation check is structural (06-06's word) because it runs first.
**Lesson:** 06-02 §4.2, §9.2.

### Q5 — Correct: B

**Why:** Every retry re-spends the grant, re-runs the specialist, and compounds the failure rate (the probability of N failures in a row is multiplicative). The ladder's escalation rung ends the sequence with the partial fold — the human sees what the team learned. **Trap:** D is half-true (retries are *especially* dangerous for writes — approvals must not carry across retries) but the rule is general, not write-specific.
**Lesson:** 06-02 §4.4, §12.4.

### Q6 — Correct: B

**Why:** The Tasks extension's design decisions, preserved raw: the poll (tasks/get) forces the timeout, the cancellation check, and the status question to exist in the contract; cancellation is cooperative (the server acknowledges intent, the work ends at its own boundary) — in-process, the specialist's loop cap is exactly that boundary. **Trap:** D is false in the study and in the hand-rolled version — the mid-flight input path (`input_required` → `tasks/update`) is exactly where the HITL gate's human answer rides.
**Lesson:** 06-02 §4.3 (design decisions 2–3).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Fields:** `delegation_id` (correlation — every audit record about the task joins on it); `to` (resolved against the roster; unknown = protocol error); `sub_goal` (one imperative sentence — the acceptance criterion the result must satisfy); `budget_grant` (the token/iteration cap the specialist's manager enforces); `authority_grant` (what the delegation may *attempt*); `deadline_ms` (the wall-clock bound; the supervisor cancels past it); `context` (the minimum shared facts — never the transcript); `retries`/`predecessor` (the ladder's links); `depends_on` (the sibling DAG). **The two grants:** `budget_grant` and `authority_grant` — both are *intent*: the grant declares what the delegation may spend and may attempt, while the hard boundaries (the token's scopes, the specialist's own cap) are properties of the specialist and its token. **The attack it stops:** scope laundering — "delegate your `fleet:write` to diagnostics." The grant can *say* the delegation includes a restart; the diagnostics token still cannot write, and the fleet's gate refuses. If grants were capabilities, delegation would be a privilege-escalation path (the confused deputy, 04-06, at team scale).

**Grading guide:** 15 pts — the fields walked with their reasons (6); the two grants identified as intent-not-capability with the token as the boundary (5); the laundering attack named (4).
**Lesson:** 06-02 §4.2, §12.2.

### Q8 — Reference answer

**Rule 1 (typed findings):** the plan declared each delegation's finding type at decomposition time; the aggregation's schema composes those types — prose lives only inside bounded `notes`. **Rule 2 (deterministic where possible):** counts, statuses, artifact lists, and any merge expressible as code is code; the model call (with `format=<schema>`) handles only the genuinely judgmental merge (severity rollups, the executive summary). **Rule 3 (confidence composition):** the answer's confidence is the fold's declared policy — `min` over the relied-on findings is the honest number for a chain (one weak link caps the chain); the policy is a plan field, not a hidden constant. **What the eval loses on untyped prose:** everything measurable — handoff loss cannot be diffed (nothing was typed), trajectory grading cannot count what "happened" between the findings, the seam metrics have no surfaces, and the eval's task family degrades to string-matching against mush. The typed fold is what makes the run *gradeable* — 06-09's whole harness reads the fold's outputs.

**Grading guide:** 15 pts — three rules stated (6); the eval loss explained concretely (6); the min-confidence rationale (3). **Common traps:** "deterministic where possible" reduced to "faster" — the point is reliability and gradeability.
**Lesson:** 06-02 §4.5.

### Q9 — Reference answer

**The rhyme:** the delegation's `to` resolves against the roster exactly as a tool call's name resolves against the 05-04 registry. Shared properties (any two): (1) **the allowlist property** — an unregistered name is a protocol error, never a silent no-op (and in both cases, the loud failure prevents the silent drop and surfaces spoofing-adjacent attempts at validation time); (2) **the description-is-the-interface property** — the supervisor's decomposition prompt contains only the cards' declared metadata (finding types, scope class, cost), exactly as the model's tool list contains only the tool descriptions (02-05) — the capability's internals never enter the prompt; (3) **the validation-before-execution property** — the plan's declared finding types are checked against the cards at decomposition, like arguments validated before a handler runs. **What opacity prevents:** the supervisor's prompt cannot leak specialist internals (the prompt is rendered from cards), and a specialist's *implementation* change never breaks the supervisor's expectations (the card is the contract) — and in the attack dimension, a card that overclaims (a finding type it cannot produce) fails at decomposition-time validation rather than at runtime with a malformed result.

**Grading guide:** 15 pts — the rhyme named (3); two shared properties with the mechanism (8); the opacity prevention stated in prompt and attack terms (4).
**Lesson:** 06-02 §4.6; 05-04's registry as the precedent.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 5 pts:** Specification and system design (Cemri category 1) — the validator is the *spec review at schema time*: the vague sub-goal ("look into it") is the taxonomy's single most common specification failure, and the validator rejects it before anything runs. The decomposition model must re-emit a verifiable goal — the rejection is the review, and the review happens at the cheapest possible moment.

**(b) — 10 pts:** "Check the entire fleet" passes (starts with "check") but delegates an unbounded sweep — a bad delegation: no bound on the work, no testable completion criterion beyond "everything." The field that catches it: `budget_grant` (the conservation validator and the specialist's cap bound the work), and the `sub_goal`'s `max_length=300` plus the acceptance semantics (the result envelope's finding must satisfy the criterion — "the entire fleet" has no composable finding type the plan declared). Full marks also accept: `deadline_ms` bounds the wall-clock — a delegation that cannot finish inside its deadline is caught by the tracker, not the verb.

**(c) — 10 pts:** Without the validator, the vague sub-goal survives into dispatch: the specialist receives "look into it," its script/model interprets it (which tools? how deep? when done?), the run produces *something* — a bag of observations with no acceptance criterion to fold against. The timeline: (1) the specialist over- or under-scopes (the ambiguity is resolved by the model's guess, not the plan); (2) the aggregate cannot check the result against a criterion that was never stated — the fold accepts whatever came back; (3) the failure surfaces at eval or incident review, days later, as "the diagnostics delegation was unhelpful" — with no schema-level record of *why*. With the validator, the same vagueness dies at decomposition with a named error, the model re-plans with the verbs' discipline, and the failure never executes. The difference is the failure's *distance from its cause*: one model call away (with), or one incident away (without).

**Grading guide:** (a) 5 — category 1, spec-review-at-schema-time. (b) 10 — a passing-but-bad goal plus the catching field (budget/deadline/finding-type semantics all acceptable with justification). (c) 10 — the traced timeline with the ambiguity-resolution step and the late-surfacing failure, contrasted with the decomposition-time death.
**Lesson:** 06-02 §4.2, §11.
