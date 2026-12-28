# Season 07 — Exercise 07-08: Cross-Trust Authorization

**Lesson:** `seasons/season-07/lessons/07-08-cross-trust-authorization.md`
**Lab:** `labs/season-07/lab-07-08-cross-trust-authorization.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, pydantic v2, pytest; the 07-07 machinery. Offline. The "vendor" throughout is our own process playing another owner (stated honestly in every artifact).

---

## Exercise 1: The mint, computed — three cards (60 min)

**Statement:** The least-privilege computation (the lesson's §9.1) on three cards: (a) the honest card (two read-skills → the read-only ceiling); (b) the overclaiming card (skills our table never maps → the unmapped rows contribute nothing — the mint stays at the read floor); (c) the honest card with a NEW skill (the amendment's case: the unmapped need → the refusal + the *amendment path* named → the config's row added → the next delegation derives it). Assert each mint, and the derivation *trace* (the skills → the table's rows → the scopes, reviewable).

**Expected deliverable:** `tests/test_mint.py` + the derivation trace in the audit records.

**Acceptance criteria:**
- The greedy card's mint equals the honest one's (the unmapped row's nothing).
- The new skill's need is refused *until* the amendment — and derived after (the two-run assertion).

**Estimated time:** 60 minutes.

---

## Exercise 2: The anti-lattice, structural (45 min)

**Statement:** The never-minted rungs (the lesson's §4.2): `fleet:write`, the owned slots, the escalation channel, the memory's write path. Assert: (a) the mint's subtraction (any card, any skills — the four never appear); (b) the *build-time* check (a config that pre-grants the vendor the write scope → the composition root refuses, the invariant named); and (c) the escalation relay (the vendor's escalation routes through OUR supervisor, priced and batched — the direct channel's absence asserted: no queue handle exists on the vendor's side).

**Expected deliverable:** `tests/test_anti_lattice.py`.

**Acceptance criteria:**
- The four rungs are absent from every possible mint (the structural claim, tested).
- The build's refusal names the anti-lattice.
- The vendor's escalation is a *message to us* (the relay), never a direct queue access.

**Estimated time:** 45 minutes.

---

## Exercise 3: The elevation's forensic chain (75 min)

**Statement:** The lesson's §9.2 flow, fully linked: the over-ask (their `input_required`), the policy checks (the grant's intent; the anti-lattice; the consent policy), the human's decision (the deliverable with the pattern history: "their Nth elevation request this quarter"), the consent's record (our chain: the delegation ID, the elevation ID, the expiry), the vendor's action (their chain: citing the elevation), and the post-expiry attempt (our gate's 403, the revocation per call). The forensic question — *"who authorized this vendor's write?"* — answered by the join, and the test *asks it*: the query walks the consent → the elevation → the action and asserts every link resolves.

**Expected deliverable:** `src/elevation.py` + `tests/test_forensic_chain.py`.

**Acceptance criteria:**
- The join's query answers the forensic question from the records alone.
- The post-expiry 403 is audited with the reason (the re-ask or degrade path named).
- The pattern history appears in the consent's deliverable (the count, the previous refusals).

**Estimated time:** 75 minutes.

---

## Exercise 4: The probing over-asker (60 min)

**Statement:** The wear-down attack, priced: four delegations, each with an over-ask (each refused, each a record with a reason); the fifth consent question's deliverable shows the *count* (the pattern history) and the human's informed refusal. Then the honest contrast: a vendor with one legitimate over-ask — the consent question shows *that* pattern too ("their 1st request; the grant allows it") and the human approves. The pattern history's fairness: the same machinery, both verdicts, the *evidence* the difference.

**Expected deliverable:** `tests/test_overasker.py` (the pair: probing vs. legitimate).

**Acceptance criteria:**
- The probing vendor's fifth question carries the count and the refusal history.
- The legitimate vendor's question carries their (clean) history.
- The refusal *reasons* are typed (the vendor's ladder can plan around them — no blind retries).

**Estimated time:** 60 minutes.

---

## Exercise 5: The refused-vendor ladder (45 min)

**Statement:** The graceful degradation: the over-ask refused (the human says no) → the vendor's read-only completion (the sub-goal done, degraded) → the incident's fold carries the degraded contribution honestly. And the *hard* refusal (the anti-lattice's "never"): the sub-goal fails upward (the supervisor's rung: the human's queue receives the decision request). Both paths asserted: the system that over-asks politely, refuses audibly, and continues — the negotiation's convergence.

**Expected deliverable:** `tests/test_refused_ladder.py`.

**Acceptance criteria:**
- The soft refusal's path: the incident completes with the degraded contribution (the fold's caveats name it).
- The hard refusal's path: the escalation's one alarm with the whole context.
- No path leaves the vendor's state ambiguous (their ladder's next action is always derivable from the refusal's reason).

**Estimated time:** 45 minutes.

---

## Exercise 6 (stretch): The quota — how much is authorization too (60 min)

**Statement:** The per-party budget (the lesson's §4.4): the vendor's aggregate bucket (deliberately smaller — e.g., 20/min vs. our 60), asserted in the containment arithmetic: a vendor's runaway burst (their tool loop at 30 calls/min) exhausts *their* bucket first — our aggregate's headroom untouched, our availability intact. Then the two-chain view: the throttle's rate event in OUR chain (the resource's record) and the vendor's retries in THEIRS (the actor's experience) — merged, the postmortem sees both.

**Expected deliverable:** `tests/test_quota.py`.

**Acceptance criteria:**
- The vendor's burst costs their bucket (the rate event, the typed throttle).
- Our aggregate's margin is the deliberate design (the arithmetic stated in the test).
- The merged story holds both records (the two views of one throttle).

**Estimated time:** 60 minutes.
