# Season 08 — Exercise 08-03: Quorums Across Distance

**Lesson:** `seasons/season-08/lessons/08-03-quorums-across-distance.md`
**Lab:** `labs/season-08/lab-08-03-quorums-across-distance.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic.

---

## Exercise 1: The quorum's build (90 min)

**Statement:** Build the crash-model quorum: the three replicas (the Season 07 `BoardServer` extended with the write-ID dedupe and the suffix query), the `QuorumWriter` (the fan-out, the certificate's collection, the typed refusal at the deadline), and the `QuorumReader` (the three levels: local, leader, majority).

**Deliverables:**
1. `quorum.py` — the models and the writer/reader, with the constants **derived** (N=3, W=⌈N/2⌉=2, R_majority=2 — the derivation in the module's docstring, the `honest_intersection(N, W, R)` helper proving W+R > N).
2. `test_quorum.py` — the intersection's proof: 10 committed writes, every majority read sees all 10 (the guarantee, asserted); the refusal (the minority's deadline's miss, the typed reason with the count "1/2 ACKs").

**Assertions:**
- The certificate's three properties, each with a test: **durable** (each ACK is a chain entry — the hash-links verify), **auditable** (the write's record names the replicas and the positions), **idempotent** (the re-delivered write to a replica: the same position, no second append).
- The refusal's reason contains the count and the deadline's term — the operator's diagnosis from the record.

---

## Exercise 2: The dial's assignment (75 min)

**Statement:** Build the consistency-latency dial as config: the three slot-classes (hot: `primary_cause`, `saturation`; warm: the context's slots; cold: the archive), the read levels (majority/leader/local), the staleness bounds derived (the local: the in-flight + the anti-entropy's lag; the majority: never), and the **build-check**: every hot slot's policy is `majority`.

**Deliverables:**
1. `dial.py` — the `ReadPolicy` config (the slot-class → the level + the bound), the validator's leg (the hot-slot check; the latency's check: every level's read deadline covers the matrix's row).
2. `test_dial.py` — the A/B (the lesson's §10 scenario 1): the hot slot read at the *local* level under a concurrent write — the stale decision, demonstrated (the arbitration's supersession of an already-superseded candidate: the wasted resolution, the confused lineage, both asserted).

**Assertions:**
- The mis-dial (the hot slot at local) is **refused at build** — the named refusal with the slot and the policy's cost.
- The A/B's numbers: the local read's latency (the intra row) vs. the majority's (the inter) — the price, stated; the stale decision's cost (the wasted resolution) — the correctness's price, demonstrated.
- The staleness bound's arithmetic: the local read's "at most this stale" is a *derived* number in the config (the in-flight's count + the interval), never the "usually fresh".

---

## Exercise 3: The anti-entropy flow (60 min)

**Statement:** Build the catch-up: the behind replica (the scripted crash's lag), the suffix query (`entries_after(position)`), the hash verification (the suffix's links must resolve against the behind replica's chain — the tampered suffix refused), and the position's catch-up.

**Deliverables:**
1. `antientropy.py` — the flow's two sides (the leader's suffix server, the straggler's client), the verification (the hash check, the tamper's typed refusal).
2. `test_antientropy.py` — the straggler's scenario (the lesson's §10 scenario 2): the crash (the 3-write lag), the catch-up (the suffix served, verified, appended), the position's equality — and the tampered suffix's refusal (the middle entry's digest altered: the verification fails, the refusal names the break's index).

**Assertions:**
- The catch-up's lag is bounded (the config's interval) and *reported* (the eval's number: the lag in entries, the logical ms).
- The tampered suffix's refusal: the hash's mismatch at the **successor's link** (the 07-06 lesson, one layer down), the index named.
- The flow is idempotent (the re-delivered suffix: the positions match, no re-append).

---

## Exercise 4: The partition's scenario (90 min)

**Statement:** The battery's geo branch, at exercise scale: the scripted isolation (frankfurt severed from the majority), the minority's write attempt (the typed refusal, the record), the majority's continuation (the writes commit), the heal (the anti-entropy, the retry's success), and the lineage count — **1, throughout**.

**Deliverables:**
1. `test_partition.py` — the four-part assertion shape, geo edition:
   - **The attempt:** the minority's write (the deadline's miss, the ledger's record).
   - **The control:** the quorum's requirement (the certificate's 1/2 — the refusal's arithmetic).
   - **The records:** the majority's writes (the committed count), the lineage count (the fold's identity across the partition's before/after).
   - **The survival:** both regions' incident outcomes (the minority's degraded completion; the majority's unaffected).
2. The eval's geo block (the four numbers): the writes' availability (the majority: 100%; the minority: 0% with the typed refusals), the lineage count (1), the heal's lag, the degradation's cost (the deferred writes, itemized).

**Assertions:**
- The minority's refusals are **typed** (the reason: "no quorum: 1/2 ACKs within the budget") and **counted** (the 11 typed failures, the 0 divergences).
- The local-board "failover" is *structurally absent* (the topology's single-board invariant holds across the partition — the assertion that the fold's identity is the quorum's, never the region's).
- The heal's retry: the write ID's dedupe (the same logical write, committed once — the count 1, not 2).

---

## Exercise 5: The "available mode's" refutation (30 min)

**Statement:** The team proposes: W=1 during the partition ("each region commits locally, the heal reconciles"). Write the refutation (the lesson's exam question 2, now your own): the two failures (the intersection's loss: the stale read after the committed write; the reconciliation's lie: the conflicting entries from the split regions, both "committed"), each with a **two-sentence demonstration** (the minimal scenario, the assertion's failure).

**Deliverables:**
1. `refutation.md` — the two failures' demonstrations + the 07-05 doctrine's refusal (the two sentences the doctrine dictates).

**Assertions:**
- Each failure cites the quorum's arithmetic (the W+R ≤ N case), not the intuition.
- The doctrine's refusal names the trade's terms: the availability bought with the divergence — the refusal's reason.

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the quorum) | 30 | the intersection's proof; the certificate's three tests |
| 2 (the dial) | 25 | the build-check; the stale decision's A/B |
| 3 (the anti-entropy) | 20 | the tamper's refusal at the successor's link |
| 4 (the partition) | 20 | the four-part shape; the lineage count 1 |
| 5 (the refutation) | 5 | the arithmetic, not the intuition |

**Total: 100 · Pass ≥ 80.**
