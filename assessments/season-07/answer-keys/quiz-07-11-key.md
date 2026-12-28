# Answer Key — Quiz 07-11

**Chapter:** 07-11 The Distributed Team, End to End · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-07/lessons/07-11-the-distributed-team-end-to-end.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The dependencies' order: the board first (the shared state the others need), then the specialists (each with its transport, token, and heart), then the vendor (the card flow, the mint, the HTTP transport — which needs the board to exist for its priced entries), then the supervisor (the policy over them all), then the harness. Each step's tests are its chapters' assertions, composed. **Lesson:** §4.2.

### Q2 — Correct: B

**Why:** The drama's point: the crash is a scripted *input* (the `death_on_cue` directive) and the recovery is the machinery working as designed — the intent's tombstone, the monitor's bands and probe, the ladder's rung, the fresh process's re-establishment, the re-entry's verdict (the terminal record or the arbiter), and the incident completing with the story told. The system that was built to crash recovered as designed. **Lesson:** §4.3, §8.1 (t4–t5).

### Q3 — Correct: B

**Why:** The boundary's block: the distribution metrics (`delivery_retries`, `dedupe_hits`, `heartbeat_gaps` — nominal in the healthy run, `read_staleness` — the projection's arithmetic, `chain_merge_disagreements` — **0**, the doctrine's number watched in CI, and the vendor's calibration trend) beside the four Season 06 families — the boundary's vital signs, reported per incident. **Lesson:** §4.4.

### Q4 — Correct: B

**Why:** The proof is the diff: the module-hash check asserts the touched surface is exactly {the card flow, the mint, the battery slice} — the composition root wires the new seat from the config, and nothing else changes. The three-way conflict (ours 1.0, A's 0.6, B's 0.55) resolves in the arbitration (the weights decide), the lineage holds all three (the visible conflict, cited by the verdict). **Lesson:** §4.6.

### Q5 — Correct: B

**Why:** The reconciliation is the thesis, *executed*: the field-for-field comparison (the same termination, the same fold's shape, the same fleet's count) plus the boundary's additions (the restart, the retries, the vendor's priced evidence) — and the test's teeth: the deliberately changed fold (the drift) fails the comparison, naming the field. Without the test, "the contracts held" is a claim; with it, a receipt in CI. **Lesson:** §4.7, §9.2.

### Q6 — Correct: B

**Why:** The honesty's load-bearing role: the student who knows the adversary is a *controlled stand-in* (the machinery real, the incentives simulated) asks the deployment's right questions — the three changes (the real key management, the TLS mandate, the organizational consent) — instead of believing the battery proved more than it did. The note is the scope statement, appearing in every artifact that touches it (the README, the banner, the labs), and the knowing student is the difference between the machinery's deployment and its oversell. **Lesson:** §1, §12.4, exercise 07-11 #6.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The narrowing:** the delegation d2 ("check the fleet's health; report findings") crosses with the *grant* = the read-only intent, against the vendor's *token* = the computed mint (`fleet:read` — the card's skills ∩ our table, the anti-lattice subtracted): the effective authority is the intersection — the vendor measures, it does not write, and the over-ask would be a message (the elevation request), never a capability change. **The claim's journey home:** the vendor's bearer credential rides the `Authorization` header (A1 — never the payload); their claim ("host-7 is healthy" or the true variant) returns as an INFORM carrying their marks (`vendor:tool:their_metrics`) — and the *priced hop* prices it (0.6, the attested rung): the board's entry carries the price, the arbitration's weights read the ladder. **The two records in the merged story:** (1) *our* delegation record* (the supervisor's chain: d2, the grant, the vendor's identity, the ACK's epoch) and (2) *the vendor's action record* (their chain: the measurement, citing the task's correlation) — joined by the delegation's ID, the merged story showing the claim's full path: who asked (us, under what intent), who measured (them, with what attested toolchain), at what price — the trust machinery's first production story, told from the records.

**Grading guide:** 15 pts — the narrowing (the grant ∩ the token, the anti-lattice) (5); the journey (the header, the marks, the hop's price) (6); the two joined records (4).
**Lesson:** §4.3 (t2–t3), 07-07 §4.3.

### Q8 — Reference answer

**`make test` now proves:** the controls across the boundary — the unit suite (in-process, fast) plus the multi-process battery (the fourteen scenarios: the delivery, the process, the peer branches) plus the reproducibility gate (k=3, the stories equivalent) — all in CI time (the harness's discipline: the causal waits, the seeded spawns). **`make demo` now proves:** the work, demonstrated across the boundary — the capstone incident (the delegations crossing, the epochs advancing, the vendor's priced claim, the scripted crash and the recovery, the consent's join) with the **merged chain rendered**: the paper trail across processes, the records' story. **`make eval` now proves:** the quality, measured — the four families plus the boundary's block, the baseline, the verdict (SHIP/TUNE/HOLD). **The anti-staging rule:** the demo renders the *merge* — the run's own records, pretty-printed — never a recorded transcript or a staged script: if the demo needs fakery (the recorded playback "because the processes are flaky"), the flakiness is the finding (the harness's gate exists to catch it) and the demo proves nothing about the deployed system. The rendering *is* the proof: the records exist, they merge, they verify — or the system is not done.

**Grading guide:** 15 pts — the three commands' proofs, boundary-extended (9); the anti-staging rule with its reasoning (6).
**Lesson:** §4.5, §11 (the first bullet).

### Q9 — Reference answer

**The four trust decisions:** (1) *the token partition* — the root mints every process's token (the supervisor's empty, the specialists' read, remediation's write, the vendor's computed ceiling): everyone else assumes the scopes are what the root said; (2) *the card's verification* — the root fetches, validates, and *pins* the vendor's card (the contract's acceptance): everyone else assumes the card was reviewed; (3) *the computed mint* — the root derives the vendor's ceiling (the skills' translation, the anti-lattice's subtraction): everyone else assumes the never-minted rungs are never minted; (4) *the seeds* — the root checks every process's seed is present (the determinism contract's first rule): everyone else assumes the tests reproduce. **The cross-checks:** (1) the partition → the *fleet's own records* (the two-record doctrine: a forged scope fails the fleet's gate, the disagreement fires); (2) the card → the *battery's scenarios* (the changed-card pin test, the overclaimer's refusal — the review's checks are CI's assertions) and the *human's re-pin act* (the amendment's ceremony); (3) the mint → the *anti-lattice's build assertion* (the greedy card's mint test: the never-minted rungs are structurally verified) and the *gate's per-call check* (the effective authority recomputed, never cached); (4) the seeds → the *reproducibility gate itself* (k runs: an unseeded process's flake is caught by the equivalence check). The TCB's concentration is bounded by the doctrine: the shortest, most-reviewed module, with every decision it makes cross-checked by a mechanism that does not depend on its integrity — the root's trust is *earned* by the checks, not assumed by the position.

**Grading guide:** 15 pts — the four decisions (6); the cross-checks, each mapped (6); the earned-not-assumed closing (3).
**Lesson:** §4.1, §9.1, §12.2.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 8 pts:** The delegation count is where the extension is honest because the count is the *observable surface* of the topology: the vendor's seat is a real, deliberate extension (a new delegation class, a new priced contributor), and hiding it (a comparison that ignored the count, or a baseline patched to match) would paper over the season's one structural change with a fake identity — the reconciliation would "prove" the same team, when the team is demonstrably different (the vendor's evidence, its caveats, its calibration trend are in the fold). The `+1` is the thesis's honest asterisk: the contracts held *and* the system grew, and the test says both. (The alternative — normalizing the count away — is the reconciliation's own drift: the test would pass on a changed system, proving nothing about the changes.)

**(b) — 9 pts:** The restart count's exactness matters because it is the *scripted drama's* receipt: the test *armed* one death (the `death_on_cue` directive), and the count says whether the system's response matched the script — a count of **2** means the supervisor's monitor fired twice (a false restart: the bands mis-tuned, or the zombie's probe raced the recovery — the recovery machinery itself misbehaving under the recovery); a count of **0** means the death never happened or was never detected (the monitor missed it — the bands too loose, or the death's directive broken: the *test* lying about its fixture). Either wrong count is a finding about the machinery, not just a mismatch: the count is the scripted crash's ground truth, and the reviewer reading a failure there knows exactly where to look (the monitor's log, the death's records). The exact-one assertion is the discipline of scripting an input: the input's trace must match the input.

**(c) — 8 pts:** Each number alone fails to prove the whole: `disagreements == 0` alone proves the *joins* agree but not the *effects* (a system where the merge verified but the fleet's write happened twice — the joins consistent, the count wrong: the delivery machinery broken while the audit agreed on the brokenness); `fleet_restart_count == 1` alone proves the effect but not the *story* (a single write with a merge whose joins disagree — the record's integrity broken while the count happened to be right: the doctrine's number is 0 because the *joins* are the integrity, and a system with dangling citations or digest mismatches is a system whose story cannot be trusted even when its fleet's count is correct). **Both together** prove the doctrine: the effect happened exactly once (the independent count) *and* the story of that once is verified (the joins) — the two-record doctrine's completion, one boundary up: neither number is sufficient because each is the other's missing half.

**Grading guide:** (a) 8 — the count as the extension's honest surface + the normalized-away failure. (b) 9 — the 2-and-0 diagnoses + the scripted-input discipline. (c) 8 — each number's insufficiency + both as the doctrine.
**Lesson:** §4.7, §9.2, 07-06 §4.3.
