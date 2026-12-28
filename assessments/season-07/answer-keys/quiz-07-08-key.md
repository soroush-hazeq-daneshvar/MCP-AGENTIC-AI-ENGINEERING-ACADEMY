# Answer Key — Quiz 07-08

**Chapter:** 07-08 Cross-Trust Authorization · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-07/lessons/07-08-cross-trust-authorization.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The three disciplines carry 06-05's rule ("scope never flows with delegation") across trust, doubly: (1) delegations narrow — the effective authority is the intersection of the grant's intent and the token's ceiling, always; (2) elevations expire — the deadline enforced at *our* gate, per call (the revocation is a fact, not a message); (3) audits cross both ways — the consent's record (ours) joins the action's record (theirs) by the elevation's ID. **Lesson:** §4.1.

### Q2 — Correct: B

**Why:** The anti-lattice is the security design in negative form: `fleet:write` (the write crosses only by the per-task elevation), the board's owned slots, the escalation channel (their escalations relay through us), the memory's write path — the scopes that *cannot be minted* for the vendor. The never-existing authority cannot be stolen, coerced, over-asked, or drifted into being: the mint's structural refusal beats every runtime check (the check can be bypassed; the nonexistent cannot). **Lesson:** §4.2, §12.1.

### Q3 — Correct: B

**Why:** A2's MUST, made mechanical: the delegation's `authority_grant` (the intent) → the required skills (our translation table) → the derived scopes → the mint — with the derivation's trace auditable. The unmapped need (the legitimate skill our table never mapped) is refused at runtime with the *amendment path* named: the config's row added by review, the *next* delegation derives it. Runtime widening ("the obvious case") is the original sin — the widening that exists can be used. **Lesson:** §4.3, §10.4.

### Q4 — Correct: B

**Why:** The expiry is enforced at *our* gate, per call: the revocation list is ours alone, checked on every cross-trust request — the vendor learns the state only by our answers (the 403 with "elevation expired — re-ask or degrade"). The notification alternative is spoofable, replayable, and ignorable (their gate is theirs); the fact of *our* gate is not. **Lesson:** §4.5, §7.

### Q5 — Correct: B

**Why:** The wear-down attack's shape is the *slow* ask — many small, each plausible. The pattern history converts the asks into the consent's context: the count, the previous refusals' reasons — the human deciding on the fifth sees the four before it. The honest vendor asks rarely (the count reads 1); the prober's rate is the signal, priced into the question. **Lesson:** §4.6, §10.2.

### Q6 — Correct: B

**Why:** The "how much" axis: the vendor's `aggregate_per_minute` deliberately smaller than ours (their runaway tool loop exhausts *their* bucket first — our availability is intact by arithmetic, not by vigilance); the board-write rate for their open-slot entries; the escalation relay's batching (their urgency priced by *us*). The quotas are policy numbers — versioned, audited, part of the trust posture. **Lesson:** §4.4.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The four linked records:** (1) the *consent's record* (our chain: the human's identity, the delegation ID, the elevation ID, the expiry); (2) the *elevation's grant* (the elevation object: the scope, the action-class, the deadline — the delegation's own `deadline_ms` as the expiry); (3) the *vendor's action record* (their chain: the action, citing the elevation's ID); (4) the *effect's independent record* (the fleet's own log: the write, the identity, the digest — the two-record doctrine's completion). **The question the join answers:** *"who authorized this vendor's write?"* — answered from the records alone: the consent (who: the on-call, at t), the delegation (what for: d-42's grant), the elevation (until when: the deadline), the action (who acted: their record, the citation), the fleet (that it happened: the count). **Why a join, not a log review:** the log review *reads* — the join *verifies*: each link's resolution is a check (the citation resolves; the digest agrees), so the answer is self-verifying — the attacker who deletes one record breaks a link (the dangling reference), the one who forges another fails the join (the digest disagreement). The authorization's audit is a *query* whose result carries its own proof, not a narrative that depends on the reviewer's diligence.

**Grading guide:** 15 pts — the four records in order (6); the question (3); the join-vs-review argument (6).
**Lesson:** §4.5, §8.2.

### Q8 — Reference answer

**The runtime's answer:** the refusal — the derivation cannot mint what the table does not map, so the ask fails with the *amendment path* named ("the config's row, the review's packet"), and the delegation completes *degraded* (the vendor's contribution without the unmapped capability). **The amendment's path:** the human's review (the skill's evidence policy, the quota implications, the scope's blast radius) → the table's row added → the config's version bump → the *next* delegation derives it. The need waits for the amendment — deliberately. **Why runtime widening is the original sin, one boundary up:** in-process (Season 06), the widened capability was our own mistake; across trust, the widened capability is the *vendor's opportunity — the standing authority that the steered-or-adversarial moment converts into our fleet write with their token. "The obvious case" is how every confused deputy begins: the capability granted for the plausible reason outlives the reason, and the anti-lattice exists because the *existence* of the scope is the vulnerability, not the intent behind its grant. The amendment's delay is the price of the never-minted's safety — the legitimate need waits a review cycle; the illegitimate one never gets its door.

**Grading guide:** 15 pts — the runtime's refusal + the degradation (5); the amendment's path (5); the original-sin argument (the existence-is-the-vulnerability, 5).
**Lesson:** §4.3, §10.4, §11.

### Q9 — Reference answer

**What we verify about their gate:** (1) *the existence claim* — the card's attested gatekeeper assertion (their agent enforces authorization before touching their backends): verified by the attestation (the signed card's claim, the operator/version identity), never *trusted* — the claim's proof is behavioral; (2) *the effects' verification* — where their backends affect our incident (their tool's fleet-adjacent measurements), the two-record check and the cross-checks verify the *effects*, which is the only honest way to verify another party's internals: we cannot inspect their gate's code, but we can check that their claimed actions' consequences are consistent. **Why the absence is the laziest failure:** the un-enforced backend (the "gate" that exists on the card and nowhere else) means their claims about their tools' actions are *unconstrained by their own controls* — their INFORMs about "what their tool did" price at the floor (the vendor-retold rung, 0.5), because the claim's only support is their word about a system that does not even *pretend* to check itself. The lazy vendor's failure mode: not the lie (that would be adversarial) but the *unverified assertion* — the claim whose author never built the machinery to know whether it was true. The doctrine's response: the price is the honesty (the floor-pricing makes the laziness *visible* in every arbitration), and the cross-check's policy filter catches the load-bearing instances.

**Grading guide:** 15 pts — the existence claim's verification-by-attestation (5); the effects' verification (5); the absence as the laziest failure with its pricing (5).
**Lesson:** §4.7, §11.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** The union would enable the *over-ask as capability*: the vendor's token (read) ∪ a grant mentioning "restart" (write) = the effective authority includes the write — the delegation's *intent* would grant the capability regardless of the token's ceiling, and the vendor's steered moment (their agent proposing a write-shaped delegation) becomes their *authority*. The intersection makes the over-ask a *message* because the capability exists nowhere until two independent sources (the grant AND the token) both contain it: the token is minted at the anti-lattice's ceiling (never the write), so no grant — however worded — can produce the write authority; the vendor's "I need fleet:write" is an *elevation request* (a typed message routed to the policy and the human), never a capability change. The intersection is the doctrine "scope never flows with delegation" in one operator.

**(b) — 8 pts:** The production form: the grant's *structured* authority fields (the delegation envelope's `authority_grant` as a typed action-class — "restart_service:upon-approval", "read:the-fleet" — not a free-text keyword), with the derivation table mapping action-classes to scopes. The keyword form's failure: the false negative — the grant that *should* imply the write but doesn't contain the word "restart" (e.g., "remediate the payment-service failure"): the correct elevation path (or the correct token need) is missed, and the system's *honest* path (the amendment or the consent) is bypassed by the vendor's *frustration* — the workaround culture that breeds the quiet fix ("just widen the token, the keyword parser misses it"). The structured form is the derivation's *auditability*: the trace shows the action-class → the scope, with no parser's interpretive gap.

**(c) — 7 pts:** The per-call computation is the security property *freshness*: the authority decision is derived at the moment of use from the current grant and the current token state — so the revocation (the elevation's expiry, the token's suspension) takes effect at the *next call*, not the next session. The cached-decision failure: the cache outlives the revocation — the expired elevation keeps authorizing because the cache's "allowed" answer was computed before the expiry (the "cached for the session" pattern): the post-expiry write succeeds, the forensic chain shows a consent that *had* expired, and the doctrine's number (the fleet's count) is wrong. The microseconds of per-call computation buy the revocation's immediacy — the same rule as 06-05's per-request credentials, one layer up.

**Grading guide:** (a) 10 — the over-ask-as-capability + the message-not-capability. (b) 8 — the structured form + the false-negative's culture. (c) 7 — the freshness + the cached-decision's post-expiry write.
**Lesson:** §4.1, §7, §9.1.
