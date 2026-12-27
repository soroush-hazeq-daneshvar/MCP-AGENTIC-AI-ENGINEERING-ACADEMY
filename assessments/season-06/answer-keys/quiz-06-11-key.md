# Answer Key — Quiz 06-11

**Chapter:** 06-11 Building the Multi-Agent Runtime · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-06/lessons/06-11-building-the-multi-agent-runtime.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** A construction-time assertion runs exactly once, at build, in the one place the invariant is defined — there is no runtime path that bypasses it (no code path "forgets" to check), and the error names the invariant at the cheapest moment. The battery still attacks the running system (construction is the floor, not the substitute); the builder guarantees the system *starts* correct. **Lesson:** 06-11 §4.1, §12.1.

### Q2 — Correct: B

**Why:** The recursion of 05-03's ladder at the system boundary: `goal_complete` (the fold met the acceptance), `iteration_cap` (scheduling rounds exhausted — 06-04's quiescence guard, one level up), `budget_exhausted` (the team's ledger — the sum of the members'), `human_stop` (the operator's flag, honored at the next boundary), plus `escalated` — the team-level addition (a conflict or sub-plan failure reaching the human). **Lesson:** 06-11 §4.2.

### Q3 — Correct: B

**Why:** The configuration surface's enforcement: every dial (caps, weights, slices, bounds) lives in the versioned config; the runtime holds none. Leaked constants are "the system's most common rot" — a cap hardcoded "temporarily" becomes a dial nobody can see, tune, or audit. **Lesson:** 06-11 §4.4, §11.

### Q4 — Correct: B

**Why:** The demo is a real run whose printed trail *is* the audit tree, the ledger, and the fleet's records — the same objects the tests assert, pretty-printed. A staged demo (a separate script) is theater: it proves nothing about the system, and its existence means the system cannot demonstrate itself. **Lesson:** 06-11 §4.6, §11.

### Q5 — Correct: B

**Why:** The builder constructs the tokens, the pool, the dispatcher — the components whose integrity everything else assumes. Its mitigation is *process*, not code: the shortest, most line-reviewed module (review density as a security property), plus the two-record doctrine cross-checking what it wires. The builder itself has no independent record — hence the review focus. **Lesson:** 06-11 §12.3, exercise 5.

### Q6 — Correct: B

**Why:** The open/closed proof: the roster (the capability card), the config (the token, the view, the budget slice, the scheduler trigger), and the battery (the new role's scripts and attacks) — the builder wires the role from the config alone, and the test *asserts* nothing else changed (the module-hash check). Opening one seat, closing nothing. **Lesson:** 06-11 §4.5, §8.2.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The questions it answers:** (1) *"What dials were set for this run?"* — the postmortem's first question: the config hash is in the chain, so the run's weights, budgets, bounds, and suite version are recoverable from the record — not from memory, not from the current (changed) config file. A run is reproducible against its own first entry: the same suite, the same seed, the same config hash → the same report (the forensic flight-recorder property). (2) *"Which system version produced this outcome?"* — the roster, the token partition, and the suite version ride with the hash: the eval's baseline comparisons and the battery's results are attributable to an exact constitution, so a regression investigation starts from *what differed*, mechanically. **The process rule it enables:** no coordination change ships without its delta — the config is versioned like code, its hash is the run's identity, and every dial turn carries an eval report; the constitution record is what makes "the dial turned with evidence" a *checkable* claim rather than a hope.

**Grading guide:** 15 pts — two questions answered from the record's contents (5 each); the process rule with the reproducibility link (5).
**Lesson:** 06-11 §4.4, §7, §12.2.

### Q8 — Reference answer

**The controls:** (1) *The eval gate* — every config change is a PR that carries the battery (green) and the eval delta (the report's families moved or they did not): the dial turn is reviewable *as evidence*, not as a diff of numbers whose meaning nobody can reconstruct. (2) *Bounds on the bounds* — the config validator rejects values outside sane envelopes (`max_rounds=99` fails; the escalation rate cannot go to infinity; the queue bounds have maxima): the dials cannot be turned into attack enablers by a hostile or careless commit. **The quiet attack:** a PR that raises the escalation rate limit and loosens the debate round bound — no code changes, no battery test fires (the controls still *work*), and the system's livelock and flood defenses are now tuned to fail under load — the attack ships as a performance tweak, and the next real incident's escalation flood goes unbatched. With the controls: the eval delta shows the round-bound change's cost/shape drift; the validator rejects the rate limit as out-of-envelope — the quiet attack becomes a loud PR. (The deeper point: *the config is code* — governance is the security layer for exactly this surface.)

**Grading guide:** 15 pts — both controls with their mechanisms (6); the scripted dial-turn attack traced (6); the config-as-code closing point (3).
**Lesson:** 06-11 §12.2, §10.2.

### Q9 — Reference answer

**What it is:** each specialist is a full Season 05 agent — its own loop (observe/reason/act with its own cap and budget), its own gates (scope on its token, approval for writes), its own termination reasons — wrapped at its boundary (mailbox, view, board, pool) rather than reduced to a callable. **Development:** a specialist is developed, profiled, and debugged *alone* — its own scripts, its own budget ledger — the composition's tests then cover only the seams, so a regression is localized by construction. **Testing:** each role's battery slice attacks it in isolation (the steered diagnostics script, the compromised remediation script) — the per-agent controls are proven per agent, then the team-level scenarios prove the composition. **Red-teaming:** the attacker's granularity is the agent — swap one script and the battery has steered exactly one member, which is precisely how the real attack works (06-10's fixture method). **The cost:** duplication — each specialist carries its own runtime machinery (the loop, the gates, the budget manager) rather than sharing one; N agents pay N copies of the substrate's code and configuration. The design accepts it deliberately: the duplication *is* the isolation (a shared loop would be a shared failure domain — one bug wedges the team), and the substrate's smallness (Season 05's honest scope) makes N copies cheap.

**Grading guide:** 15 pts — the definition (3); the three buys (2 each, 6); the cost with the isolation-as-the-point argument (6).
**Lesson:** 06-11 §4.5, §7.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** Honest assessment: the regex catches *assignments* — the most common leak shape (a constant defined at module or function scope: `MAX_ROUNDS = 4`, `threshold = 0.7`) — because a policy number almost always lives in a named binding before use. It misses literals used inline (`while rounds < 10:`) and disguised constants (`rounds * 2`), so it is a *tripwire*, not a proof. It is still worth running because: (1) it is nearly free; (2) the leak it guards against is a *drift pattern* — constants accrete via assignment as "temporary" fixes, and the tripwire makes each accretion a CI failure, a conversation, and a config entry — the test's real product is *social* (nobody hardcodes a dial when the build goes red); (3) the misses are caught downstream by review (an inline literal in a review diff is visible in a way an accumulated constant file is not). A weak test that runs on every commit beats a perfect test nobody wrote.

**(b) — 8 pts:** `public_view()` excludes the *secrets and non-policy internals* — the token material (scopes are public policy; the tokens themselves are credentials), any private keys, and implementation objects that are not part of the constitution's meaning. They must not enter the constitution record because: (1) *secrecy* — the audit chain is read by reviewers, eval tooling, and postmortems: a hashed secret is hash-protected in *this* record but the chain's proliferation (every run's first record) multiplies exposure to preimage/guessing attacks on weak material; (2) *meaning* — the constitution's purpose is reproducibility of *policy*: two runs with the same public view but different token *material* are the same constitution (different sessions, same dials), and hashing the full object would distinguish them spuriously — breaking the "same hash ⇒ same behavior" reading the record exists for.

**(c) — 7 pts:** The validator sees *values*; the grep test sees *location*. A config validator answers "is `max_rounds=4` within [1, 8]?" — it cannot ask "why is there a `max_rounds` in the runtime at all?" The grep test catches the *existence* of policy outside the config — a perfectly valid number (4, in-envelope, harmless-looking) hardcoded into the runtime is exactly the leak: it shadows the config's dial (the config says 6; the runtime uses 4; the constitution record hashes a lie — the run is *not* reproducible against its own first entry), it is invisible to every validator (nothing invalid about the value), and it rots silently until someone turns the config dial and nothing changes. The two tests are complements: the validator guards the dials' *values*; the grep test guards the dials' *home*.

**Grading guide:** (a) 10 — catches/misses stated honestly + the social-tripwire argument. (b) 8 — secrets + meaning (same-policy-different-material runs). (c) 7 — values-vs-location, with the shadowing scenario.
**Lesson:** 06-11 §9.2, §11, §12.2.
