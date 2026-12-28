# Season 08 — Exercise 08-05: Byzantine Tolerance, Built

**Lesson:** `seasons/season-08/lessons/08-05-byzantine-tolerance-built.md`
**Lab:** `labs/season-08/lab-08-05-byzantine-tolerance.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic — the adversary is our own process, scripted.

---

## Exercise 1: The quorum's build (120 min)

**Statement:** Build the chapter's core: the `Vote`/`Report`/`ByzantineQuorum` classes — the two-phase vote (the votes, then the reports), the comparison (the transcripts' intersection: the consistent core + the exposure), the certificate (the core's agreement + the liar's provable exclusion), and the constants **derived** (N=4, f=1, commit=2f+1=3, phases=2 — the derivation in the config, never the magic).

**Deliverables:**
1. `voting.py` — the models and the quorum:
   - `Vote(vote_id, subject_digest, value, voter, phase)` — the digest binds the answer to its subject (the forged ACK's defense).
   - `Report(vote_id, transcript, reporter, transcript_digest)` — the tamper-evidence.
   - `ByzantineQuorum.decide(subject)` — the gather (N=4, the deadline), the two phases, the `_compare` (the lesson's §9 code: the all-voters' intersection, the consistent core, the exposure with the faces and the reporters).
   - `Certificate(decision, core, exposure, committed, reason)` — the evidence's shape.
2. `test_voting.py` — the three cases:
   - **The consistent liar:** the wrong value to all — outvoted 3-1, the decision completes, the dissent recorded (the liar's vote *counted*, the tolerance's easy case).
   - **The two-faced liar:** the different values to different reporters — the exposure's records (the faces, the reporters), the exclusion, the honest 3's core — the decision completes (the tolerance's real case).
   - **The honest set:** no liar (the control) — the 4-0 core, the certificate standing.

**Assertions:**
- The two-faced exposure: the `exposure` list contains the liar's **two faces** with the **reporters** who saw each — the provable exclusion (the forensic question answered from the records).
- The certificate is **durable** (every vote and report is a chain entry — the hashes verify) and **idempotent** (the re-delivered vote: the same vote_id, the recorded position, no double-count).
- The constants: `assert quorum.n == 4 and quorum.commit == 3 and quorum.phases == 2` — the derivation's comment in the test.

---

## Exercise 2: The four shapes' scenarios (90 min)

**Statement:** The battery's Byzantine branch, at exercise scale: the scripted liar's four shapes against the built quorum — each scenario with the four-part assertion shape (the attempt, the control, the records, the survival).

**Deliverables:**
1. `test_battery_byzantine.py` — the four scenarios:
   - **The two-faced** (§Ex1's case, now the four-part form): the attempt (the per-observer script, its chain entries), the control (the phase-2 comparison), the records (the exposure's evidence + the decision's certificate), the survival (the goal completed with the liar voting).
   - **The forged ACK:** the vote with the digest that does not match the subject — the certificate's content check (the digest's verification), the vote refused, the commit gathers the honest 3.
   - **The withholding:** the vote that never arrives — the deadline's completion (the honest 3's commit), the absence *recorded* (the deadline's expiry entry), the decision's latency (the budget's line, observed).
   - **The delayed poison:** the vote at `deadline − 1` (the logical clock's budget) — the closed certificate (the decision stands), the late vote *recorded but not counted* (the chain's entry, the audit's answer to the complaint).
2. The branch's metadata (the test module's header): the four scenarios' pass criteria + the honest scope (the scripted shapes; the unscripted adversary remains inherited).

**Assertions:**
- Each scenario's four parts are **separately asserted** (the attempt's records, the control's firing, the records' agreement, the survival's completion) — the shape, held.
- The forged-ACK's A/B: the crash certificate (the arrival-counting form) *commits the phantom vote* — the counterfactual's demonstration (the one-phase-shortcut's cost, shown).
- The delayed poison's forensic: the three records (the deadline's line, the arrival's ledger, the closure's timestamp) answer the liar's complaint — the join, asserted.

---

## Exercise 3: The reinforced error's walk (60 min)

**Statement:** The lesson's §10 scenario 1 — the liar's cleverest shape (the reinforcement: the vote that agrees with each honest observer's own bias): the stall's attempt (the local 2-1 counts), the comparison's exposure (the two faces in the transcripts), the exclusion, and the *honest* disagreement's return to the visible-conflict machinery (07-05's fold + the arbitration).

**Deliverables:**
1. `test_reinforced.py` — the walk: the two honest camps (the disk-believers, the memory-suspects), the liar's reinforcing votes (one face per camp), the stall (the observers' counts), the comparison (the exposure), the honest 3's *disagreement* (the visible conflict, not the liar's confusion), the arbitration's resolution (the cross-checks' weights, the supersession's entry).

**Assertions:**
- The vote's machinery decides **who is lying** (the exposure), not **what is true** (the honest conflict) — the distinction, demonstrated: the certificate's decision is the *exclusion*, and the honest disagreement is the data the 07-05 machinery resolves.
- The arbitration's entry supersedes within the lineage (the honest conflict's resolution — the 07-05 discipline, intact under the liar).

---

## Exercise 4: The leader's aggregation (the stretch, 45 min)

**Statement:** The all-to-all reports (2 × 4 × 4 = 32 messages) vs. the leader's aggregation (the reports to the leader, the leader's summary broadcast — the PBFT lineage's optimization): the message count's halving, the trust's assumption stated (the leader's crash-model honesty — the Byzantine leader is the *next* chapter's adversary, out of the exercise's scope, honestly noted).

**Deliverables:**
1. `leader_variant.py` — the aggregation's form (the reports to the leader, the summary's broadcast, the certificate from the summary).
2. `trade.md` — the two paragraphs: the message count's arithmetic (32 → 16), the assumption's cost (the leader-trusting form — the crash model's honesty smuggled into the Byzantine build; the all-to-all as the honest default, the optimization as the stated trade).

**Assertions:**
- The aggregated certificate's decision matches the all-to-all's (the same exclusion, the same core) — the correctness preserved.
- The trade's statement names the assumption (the honest leader) and the failure it would cost (the Byzantine leader's forged summary — the shape the all-to-all refuses by construction).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the quorum) | 35 | the exposure's provable records; the constants derived |
| 2 (the four shapes) | 35 | the four-part shape held; the forged-ACK's counterfactual |
| 3 (the reinforced error) | 20 | the exclusion-vs-truth distinction, demonstrated |
| 4 (the leader, stretch) | 10 | the count's arithmetic; the assumption stated |

**Total: 100 · Pass ≥ 80.**
