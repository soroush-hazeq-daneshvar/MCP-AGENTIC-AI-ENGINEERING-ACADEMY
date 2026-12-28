# Season 07 — Exercise 07-07: Trust Boundaries

**Lesson:** `seasons/season-07/lessons/07-07-trust-boundaries.md`
**Lab:** `labs/season-07/lab-07-07-trust-boundaries.ipynb`
**Est. total time:** 6–8 hours · **Stack:** Python 3.12, loopback HTTP (07-02), the season's envelopes. The vendor is OUR OWN PROCESS playing another owner — stated honestly in every artifact.

---

## Exercise 1: The card flow — fetch, validate, pin (75 min)

**Statement:** Build the card contract (the lesson's §9.1): the vendor's card served at the loopback endpoint; the fetch; the validation (the declared skills against our delegation's needs — the overclaimer refused at *planning*; the `security` field's schemes against our client's support); and the pin (the hash in our config; the re-fetch's mismatch → the refusal + the changed-card *event* in the audit; the re-pin as the human's amendment). Three cards in the fixture: honest, overclaiming, and the honest one *changed mid-quarter*.

**Expected deliverable:** `src/card.py` + `tests/test_card.py`.

**Acceptance criteria:**
- The overclaimer's refusal names the missing skills (the planning-time check).
- The changed card's refusal quotes both hashes and demands the human's re-pin.
- The pin's config write is the *first contact's* review artifact (the hash lands in the config, not a cache).

**Estimated time:** 75 minutes.

---

## Exercise 2: The per-party token on the header channel (75 min)

**Statement:** The mint and the channel: (a) the computed mint (the card's skills → our translation table → the scopes; the greedy card's unmapped skill contributes *nothing* — the amendment's discipline, not runtime widening); (b) the header channel (the bearer credential in `Authorization`, never in the payload — *our client's construction* has no identity fields to leak); (c) the vendor's server authenticating every request (the 401 with `WWW-Authenticate` on a missing/invalid token; the 403 on a valid-but-over-scoped ask — A1's model, both sides built).

**Expected deliverable:** `src/authorization.py` (the mint) + `tests/test_token_channel.py`.

**Acceptance criteria:**
- The greedy card's mint does NOT include the write scope (the anti-lattice, tested at the mint).
- The payload inspection: no identity field exists in any envelope we send the vendor (grep-test the construction).
- The 401/403 distinction asserted (missing vs. unauthorized).

**Estimated time:** 75 minutes.

---

## Exercise 3: The secondary-credential flow, end to end (60 min)

**Statement:** The elevation (the lesson's §8.3): the vendor's `input_required` crosses ("I need the write authority to finish"); our approval gate asks the human (the deliverable with the trust context: the vendor's identity, the attestation, the calibration's state); the consent; the secondary credential rides the header (per-task, expiring — the deadline is the delegation's own); the elevated action executes; the expiry returns the vendor to the read-only floor. The confused deputy, closed — the flow's every step audited, the consent's record linking the delegation ID, the elevation ID, the expiry.

**Expected deliverable:** `tests/test_elevation_flow.py`.

**Acceptance criteria:**
- The consent's deliverable contains the trust context (the vendor's attested identity + the calibration's state — the human's whole picture).
- The elevation's expiry is the *delegation's* deadline (not a separate guess).
- The post-expiry call fails at OUR gate (the 403 with the reason — the next exercise drives it further).

**Estimated time:** 60 minutes.

---

## Exercise 4: The claim-verification layers — the pair (90 min)

**Statement:** The three layers, tested as a *pair* (the honest vendor and the lying vendor — the isolation discipline): both fixtures send the same message shapes; only the claim's content differs. Assert for the liar: the hop's price (0.6 — the marks read), the two-record check (the fleet's contradiction — the alarm), the cross-check (our specialist's re-measurement — the disagreement confirmed), and the ledger's entry (the factor factored). Assert for the honest twin: the same layers *pass* (the price earned, the check agrees, the cross-check confirms, the factor rises) — the machinery's fairness proven in the same test file.

**Expected deliverable:** `src/claims.py` + `tests/test_claim_layers.py` (the pair).

**Acceptance criteria:**
- The liar: all four assertions (the price, the alarm, the disagreement, the discount).
- The honest twin: the same four, passing — the pair's diff isolates the layers' behavior.
- The board's lineage holds the liar's claim (visible, priced, not deleted — the honest-pricing doctrine).

**Estimated time:** 90 minutes.

---

## Exercise 5: The attested card and the provenance ladder (60 min)

**Statement:** The attestation layer: the card's signed what-it-is claims (the operator, the version, the toolchain — the HMAC stand-in over the shared secret, honestly noted), and the provenance of the provenance: the vendor's INFORMs carry `vendor:tool:...` marks, and the *attested card* tells whose code produced them. Then the extended ladder (the lesson's 8.1): price the four rungs (our direct 1.0, our retold 0.7, their attested 0.6, their retold 0.5) — and assert the arbitration reads it: our 1.0 outranks their 0.6 on the same conflict, their claim visible in the lineage.

**Expected deliverable:** `tests/test_attestation.py`.

**Acceptance criteria:**
- The card's signature verifies (the stand-in noted in the docstring).
- The four-rung ladder's prices are asserted numerically.
- The arbitration's verdict on a cross-boundary conflict goes to the higher-priced evidence — and the lineage holds both.

**Estimated time:** 60 minutes.

---

## Exercise 6 (stretch): The residue, labeled (45 min)

**Statement:** The word-of-the-sender residue, made operational: the vendor's claim about their *internals* ("our retry logic resolved the transient" — no fleet effect, no board entry, no independent record). The path: received, priced at the *floor* (the residue's rung), and *labeled in the fold* — the `TeamResult`'s caveats field names the uncheckable. Assert: the claim never steers a decision un-priced, the caveat lands in the result, and the human sees it. The uncheckable is not ignored; it is labeled — the doctrine's honesty, tested.

**Expected deliverable:** `tests/test_residue.py`.

**Acceptance criteria:**
- The claim's price is the floor (the ladder's lowest rung).
- The fold's caveats contain the labeled claim.
- No decision in the run depended on the residue without the label.

**Estimated time:** 45 minutes.
