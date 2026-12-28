# Season 08 — Remediation Bank

**The MCP & Agentic AI Engineering Academy · Season 08**
*The failure's diagnosis → the lesson's section → the exercise's re-do → the re-check. The bank maps every common failure to its remedy.*

---

## The Distance and the Budgets (chapters 01–02)

| The failure's symptom | The diagnosis | The remedy | The re-check |
|---|---|---|---|
| "The fleet times out healthy calls in production" | The median-tuned deadline (the p99's traffic missed) — the flattery's mistake | Lesson 08-02 §4.2 (the four terms); exercise 08-01 #3 (the tail's demonstration) | The false-timeout rate at 0 in the seeded fat-tail run |
| "The monitor restarts processes at every peak" | The bands at the loopback's constants — the pager storm | Lesson 08-02 §4.3 (the bands' multiples); exercise 08-02 #3 (the tiered re-tune) | The A/B: the S07 bands' false restarts ≥ 3 vs. the re-tuned's 0 |
| "The budget was right at deploy; the drift broke it" | The write-only budget — the matrix's decay uncaught | Lesson 08-02 §4.6 + 08-12 §4.4 (the decay map); exercise 08-02 #4 (the re-measurement's drill) | The quarterly flag's firing on the seeded drift |
| "The tests flake on the latency" | The wall-clock leak (the real sleeps in the suite) | Lesson 08-02 §4.5 (the logical clock); the practical's grep discipline | The grep-clean + the k=3 identical ledgers |

## The Quorums (chapter 03)

| The symptom | The diagnosis | The remedy | The re-check |
|---|---|---|---|
| "The read missed a write that committed" | The dial's mis-assignment (the hot slot at local) or W+R ≤ N | Lesson 08-03 §4.1/4.4; exercise 08-03 #2 (the dial's build-check) | The intersection's test: the 10 writes visible to every majority read |
| "The partition forked the board" | The local-board failover (the silent divergence) | Lesson 08-03 §4.5 (the honest unavailability); exercise 08-03 #4 (the partition's scenario) + #5 (the refutation) | The lineage count 1 throughout; the minority's typed refusals |
| "The straggler's catch-up corrupted the board" | The suffix's trust without the hash verification | Lesson 08-03 §4.3 (the anti-entropy); exercise 08-03 #3 | The tampered suffix's refusal at the successor's link |

## The Liar (chapters 04–05)

| The symptom | The diagnosis | The remedy | The re-check |
|---|---|---|---|
| "The vote stalls; every observer is consistent" | The two-faced shape vs. the one-phase vote | Lesson 08-04 §4.1/4.3 + 08-05 §4.3; exercise 08-05 #1/#2 | The phase-2 exposure: the faces with the reporters; the honest 3's commit |
| "The certificate committed a phantom write" | The arrival-counting certificate (the forged ACK) | Lesson 08-05 §4.2 (the digest-bound vote); exercise 08-05 #2's A/B | The forged digest's refusal; the counterfactual's demonstration |
| "The silent liar stalls the decision" | The gather's politeness (waiting for all N) | Lesson 08-05 §4.4 (the deadline's defense); exercise 08-05 #2 | The honest 3's commit within the budget; the absence recorded |
| "The late vote reopened the decision" | The certificate's closure missing | Lesson 08-05 §4.4 (the closed certificate) | The record-not-count; the three-record forensic |
| "We're Byzantine-tolerant" (claimed, not built) | The metadata's inflation | Lesson 08-04 §4.2 (the detection ≠ tolerance) + 08-12 §11 | The battery's branch green before the metadata's move |

## The Tenants (chapters 06–07)

| The symptom | The diagnosis | The remedy | The re-check |
|---|---|---|---|
| "The tenant's read leaked the neighbor's data" | The fold's filter without the authority's gate (or the single gate) | Lesson 08-06 §4.2 + 08-07 §4.2 (the every-seam placement); exercise 08-07 #2 | The four seams' refusals; the export's emptiness (the positive form) |
| "The neighbor's burst starved the steady tenant" | The naive queue (the fairness's absence) | Lesson 08-07 §4.1 (the deficit's arithmetic); exercise 08-07 #1 | The bounded wait ≤ the derived SLO; the ratio's convergence |
| "The tenant's quota silently throttled" | The throttle's dishonesty (the refusal's absence) | Lesson 08-06 §4.3 (the typed refusal); exercise 08-06 #1 | The refusal's record with the terms, the count, the window |
| "The side channel leaked the neighbor's activity" | The timing's observability absent; the granularity too fine | Lesson 08-06 §12 + 08-07 §12; exercise 08-06 #5 | The floor's statement: the per-tenant ledger + the buckets — and the inherited class named |

## The Weights (chapters 08–10)

| The symptom | The diagnosis | The remedy | The re-check |
|---|---|---|---|
| "The uncarded artifact was accepted" | The registry's bypass (the scale's exemption) | Lesson 08-08 §4.5 (the policy) + 08-10 §4.1; exercise 08-10 #1 | The uncarded's named refusal; the complete artifact's registration |
| "The new weights ship the bad behavior" | The gate's two legs (the battery's leg skipped) | Lesson 08-10 §4.2; exercise 08-10 #1 | The character's regression refused; the two remedies named |
| "The k=3 digests disagree" | The unseeded shuffle (the global state) | Lesson 08-09 §4.5; exercise 08-09 #4 | The injected bug caught; the re-run's identity |
| "The card's claims were inflated" | The card's verification absent (the marketing's form) | Lesson 08-10 §9 (the two-record check on the card); exercise 08-10 #3 | The count's cross-check; the discrepancies named |
| "The drifted weights loaded" | The runtime's pin check absent | Lesson 08-10 §4.4; exercise 08-10 #2 | The refusal with both digests; the tamper's record |

## The Composition and the Doctrine (chapters 11–12)

| The symptom | The diagnosis | The remedy | The re-check |
|---|---|---|---|
| "The demo narrated; the records were absent" | The staged transcript (the 07-11 discipline's breach) | Lesson 08-11 §4.2; exercise 08-11 #3 | The demo's derivability test: each line cites the records |
| "The reconciliation passed once, then was dropped" | The thesis's retirement (the per-run property's loss) | Lesson 08-11 §4.3; exercise 08-11 #2 | The assertion in the suite, forever |
| "The liar's faces counted in the doctrine's number" | The accounting's conflation | Lesson 08-05 §4.5; exercise 08-11 #2 | The expected (≥1) vs. the unexplained (0), separated |
| "The checklist is a formality" | The spot-check's absence (the rubber stamp) | Lesson 08-12 §4.2; exercise 08-12 #1 | The seeded pick; the artifact opened per question |
| "The limits were quietly re-invented" | The inheritance's skip | Lesson 08-12 §4.3 + §11; exercise 08-12 #3 | The hand-off's assets and the week-one steps |

---

## The Re-Check's Discipline

Every remediation's re-check is a *test*, not a conversation: the student re-runs the exercise's assertion, the grader verifies the number. The remediation's cycle: the diagnosis → the lesson's section (re-read) → the exercise's re-do → the re-check's green. The bank's entries are the season's *common* failures; the unusual ones follow the same cycle with the lesson's §11 (the mistakes) as the diagnosis's starting point.

*Season 08 of the MCP & Agentic AI Engineering Academy. The remediation's philosophy: every failure is a lesson's section wearing a symptom — the bank is the map.*
