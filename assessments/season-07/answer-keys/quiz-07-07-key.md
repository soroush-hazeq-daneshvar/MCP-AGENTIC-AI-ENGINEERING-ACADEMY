# Answer Key — Quiz 07-07

**Chapter:** 07-07 Trust Boundaries · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-07/lessons/07-07-trust-boundaries.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The verified literature's framing (PCM, 2610.39109): A2A and MCP authenticate the *channel* (who is talking — the TLS, the headers, the token), never the *claim* (whether "the tests passed" is true). The season's three layers close the closable: the price (the epistemics), the check (the effects, against the independent records), the cross-verify (the load-bearing judgments) — and the residue (their internals, their reasoning's honesty) is *labeled* in the fold, not silently trusted. **Trap:** D is the common confusion — TLS secures the pipe, not the prose. **Lesson:** §4.6, §1.

### Q2 — Correct: B

**Why:** The pin is the supply-chain discipline at the agent boundary: the vendor's card is a *contract* (the skills, the auth schemes, the evidence policy), and contracts change by amendment, not drift. Without the pin, the mid-quarter v9.9 (new skills, new schemes) enters silently — its claims at the old pricing, its capabilities unreviewed. The pin's refusal converts the change into the *event* the human re-reviews. **Lesson:** §4.2, §10.1.

### Q3 — Correct: B

**Why:** A1's rule: the credentials ride the HTTP headers (`Authorization: Bearer`), acquired out-of-band (the OAuth flows, the secure distribution); the payload carries no identity — and the enforcement is *our client's construction* (no identity fields exist in the envelopes we send) plus *their server's check* (authenticate every request; 401/403 per A1). **Lesson:** §4.3, §7.

### Q4 — Correct: B

**Why:** The pricing is depth arithmetic: our specialist's retelling of *our* tool carries one interpretation we supervised (0.7); the vendor's *attested* measurement carries their toolchain end-to-end — their instruments, their calibration, their failure modes — one full chain we did not supervise (0.6). The attestation (the card's signed what-it-is claims) buys the *provenance of the provenance* (whose code, which version), which is why the attested rung outranks their *retold* (0.5) — but no attestation makes their chain ours. **Lesson:** §4.4, §4.5, §8.1.

### Q5 — Correct: B

**Why:** The three layers in order: (1) the evidence hop — the marks price the claim (the arbitration and planning account for the trust); (2) the two-record check — the fleet-affecting claims join against the fleet's own records (the disagreement is the alarm); (3) the cross-check delegation — the load-bearing, theirs-alone claims re-derived by our specialist (the evaluator-optimizer across trust), the verdict priced, the ledger updated. The residue: the uncheckable, labeled in the fold's caveats. **Lesson:** §4.6, §8.2.

### Q6 — Correct: B

**Why:** The flow's direction is the security: *we* obtain (the human's consent, out-of-band), *we* supply (the header channel, per-task, expiring — the deadline is the delegation's own), and the elevation *expires* (the vendor returns to the read-only floor). The vendor never holds standing authority — the confused deputy at org scale (their steered moment becoming our fleet write with their authority) is closed by the per-consent rule. **Lesson:** §4.3, §8.3.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The inversion:** in-process, the peer is our code — steerable (04-05), but ours: the same owner, the same deployment, the token we issued, the audit we keep — and the controls *bound* it (the gates, the budgets, the battery). Across trust, the peer is a *principal* — its token, its card, its chain, and its *incentives* (honest, buggy, or adversarial) — and the controls invert to *verify theirs*: the card checked (not trusted), the scopes fewer (never more), the evidence priced (one hop deeper), the claims cross-verified (where load-bearing). **The design error:** treating the trust boundary like a process boundary ("it's just their process") — carrying only the in-process controls across it. **The under-defense's size:** exactly the steered/adversarial difference — the in-process controls answer "our agent went wrong"; they do nothing about "their agent lied, over-asked, or overclaimed" (the lying claim, the probing elevation, the changed card): the gap is the boundary's machinery (07-07/08), and the system that does not build it is under-defended by precisely the attacks it cannot see.

**Grading guide:** 15 pts — the inversion's two sides (6); the design error (4); the under-defense quantified (5).
**Lesson:** §4.1, §4.6, §11.

### Q8 — Reference answer

**What it measures:** the vendor's claimed-vs-outcome history — every graded interaction (the claims' prices vs. the two-record checks' and cross-checks' verdicts): "their 0.9s come true 60% of the time" is the factor's input. **How it prices the next claim:** the factor multiplies the vendor's claimed confidence in every arbitration, debate, and board entry — the honest vendor's factor rises toward 1.0 (their claims keep full weight), the lazy/lying one's falls toward the floor (their claims discount *before* they can win). The trust is metered: the history is the price. **The gamed-calibration attack:** the adversary plays honest *to build the factor* — a sequence of verifiable, true claims timed to raise the entry, then the big lie (priced at the earned trust: the poisoned fact that wins the arbitration it should lose). **The defense (layered):** the verifiable-outcomes filter (the self-reports never teach — only the fleet's records and the cross-checks' verdicts enter the ledger); the cross-check's policy filter (the *load-bearing* claims are re-derived — the big lie meets the independent measurement); and the human's approval on every change that touches the pricing (the factor's trend is a *reviewable* line, not an ambient drift — 07-10's gate). The attack is expensive because the trust is gated.

**Grading guide:** 15 pts — what it measures (4); the next claim's pricing (4); the gamed attack's shape (4); the layered defense (3).
**Lesson:** §4.6, §12.2, 07-10 §12.2.

### Q9 — Reference answer

**What is real:** the machinery — the card's fetch/validate/pin flow, the per-party token's mint and header channel, the claim-verification layers, the elevation's expiry, the calibration's ledger: every control the production boundary would run, exercised in CI. **What is simulated:** the *adversary* — the "vendor" is our own loopback process playing another owner: its lies are fixture scripts, its incentives are ours, and its "independence" is a design decision, not a fact. **Why the honesty is load-bearing:** the student who believes the boundary was real over-estimates what the battery proved (the machinery works against a *controlled* adversary — the real one's creativity, resources, and patience are untested); the student who knows the difference asks the right questions at the real deployment (what changes?) and reads the battery's scenarios as the *shapes* of attacks, not their exhaustive list. The honesty is the scope statement — the same control as the Byzantine ceiling's metadata. **The three changes when the stand-in becomes real:** (1) *key management* — the HMAC stand-in becomes real certificates, real CAs, real rotation (the attestation's trust root); (2) *TLS* — A3's mandate: the production boundary is HTTPS, not loopback (the transport's floor, upgraded); (3) *the legal/organizational consent* — the human's approval gate becomes the contract, the SLA, the audit rights: the consent's record gains a counterpart outside the system (the academy's approval gate models it; the real one *is* it).

**Grading guide:** 15 pts — real vs. simulated (5); the honesty's load-bearing argument (5); the three changes (5).
**Lesson:** §1, §12.4, exercise 07-11 #6.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** The first contact's `ok: True` means: *the card is well-formed and our requirements are met* (the skills declared, the auth supported, the schema valid) — it does *not* mean "trusted." The trust's ceremony is the human's review act — writing the hash into the config — because the first fetch is the vendor's *self-description*, and the review is where the contract is actually read: the skills' claims against the delegation's needs, the auth schemes against our posture, the evidence policy against our pricing. The pin's config write is the review's *receipt* (the human's identity, the timestamp, the reviewed content's hash) — the difference between "the card validated" (a schema check, automatic) and "we reviewed and accepted this card" (a trust decision, human). The system's honesty: the first `ok` is the *precondition* for the review, never its substitute.

**(b) — 8 pts:** The re-pin is a review because the *hash comparison cannot tell the reviewer what changed* — it can only say "something did." The reviewer examines what the hash cannot: the *diff* between the pinned card and the fetched one (the new skills' evidence policies — do their claims price correctly?; the new auth schemes — do we support them, and what do they leak?; the changed operator/version — is the attestation still the vendor we contracted with?). The refresh (an automatic re-pin on any change) would convert the supply-chain control into a rubber stamp — the drift the pin exists to prevent, arriving through the pin's own mechanism. The review is the *amendment*: the contract's change by the human's act, recorded.

**(c) — 7 pts:** The canonical hash (`sort_keys=True`) makes the pin stable across *serializations*: the same card content fetched twice (the vendor's server re-serializing with different key order — JSON's unordered-object reality) must hash identically, or the pin fires on a *formatting* difference — the false positive that trains the reviewer to re-pin reflexively (the rubber stamp, arrived by annoyance). The non-canonical hash degrades the pin over time: every benign re-serialization becomes a "changed card" event, the review queue fills with non-events, and the real change (the one that matters) arrives in a queue the human has learned to click through. The canonical form is the pin's *signal-to-noise* control — the same discipline as the digest's (04-08): the bytes are the truth, and the truth must be reproducible.

**Grading guide:** (a) 10 — the `ok`'s meaning vs. not-meaning + the review as the ceremony. (b) 8 — the diff's content + the refresh-as-rubber-stamp. (c) 7 — the serialization stability + the noise-to-rubber-stamp path.
**Lesson:** §4.2, §9.1, §11.
