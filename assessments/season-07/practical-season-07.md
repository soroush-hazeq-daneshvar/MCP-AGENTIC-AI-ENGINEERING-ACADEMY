# Season 07 Practical — The Trust Boundary, Integrated

**Season:** 07 — Distributed Agents & Trust Boundaries · **Total points:** 100 · **Pass:** ≥ 80 · **Est. time:** 5–7 hours

> **Student instructions**
>
> - This practical builds on the season's machinery (the project's substrate or your own implementation of its contracts). You may use the repo, the lessons, and your code. You may **not** consult the answer key (`assessments/season-07/answer-keys/practical-season-07-key.md` is instructor material).
> - Everything runs **offline, deterministic, on loopback** — the "vendor" is your own process playing another owner (stated honestly in every deliverable).
> - Deliverables are code + tests + a short written report. Tests must pass; the report documents what the tests prove.
> - Four parts, in order; each builds on the last.

---

## Part 1 — The transport and the delivery, proven together (25 pts)

1. **(8 pts)** The codec and the three transports (pipes, loopback TCP, loopback HTTP per the T-facts): the framing rules enforced (the round-trip identity, the three corruptions loud and named, the partial-frame completion), and the **byte-identity test** across all three — the same envelope, identical bytes.

2. **(9 pts)** The delivery machinery over a lossy fixture: the scripted drop/duplicate/delay; the ladder's retries (seeded backoff); the three-layer receiver (the window, the terminal table, the result cache); the double-delivery resolution asserted (one execution, the replay counted, the fleet's independent count = 1).

3. **(8 pts)** The poison replay and the crash window, as a pair: the captured frame re-sent past the window (the terminal table's defense — the count still 1, the replay audited); and the crash at the hazard point (the kill on the fleet-call count: the intent's tombstone, the arbiter's verdict, the reconstructed record — the count still 1). The two attacks together: the delivery machinery's honest edge, both proven.

## Part 2 — The distributed board under parallel writers (25 pts)

4. **(8 pts)** The board server on the transport: the epochs advance on writes (the responses' numbers asserted); the reads causally fresh (the writer's own read includes its write); the reconstruction on restart (the fold byte-identical, the epoch = the chain's length, never reset).

5. **(9 pts)** The concurrent supersession from two clients: both entries land, the visible conflict (both current in the fold), the detector's Conflict (the 06-08 fold, client-side, reading the epoch-annotated view), and the arbitration's resolution in the lineage (superseding both, citing both).

6. **(8 pts)** The partition and the staleness: the loopback pause (the causal trigger) — the loud failures (the writes' deadlines, the reads' degradation), the one lineage (no local boards, anywhere), the boring heal (the epoch ping, the staleness number, the repair read); and the staleness policy's priced choices (the hot slots re-read, the cold proceed — the budget itemized).

## Part 3 — The trust boundary, end to end (25 pts)

7. **(9 pts)** The vendor deployed (the honest note stated): the card flow (fetch → validate → pin; the overclaimer's planning-time refusal; the changed card's pin event), the computed mint (the derivation's trace auditable; the anti-lattice subtracted), the header channel (the bearer credential; no identity in any payload — the construction grep-tested).

8. **(8 pts)** The claim walk, as the pair: the honest vendor (the price earned, the check agrees, the cross-check confirms, the factor rises) and the liar (the alarm, the disagreement, the discount) — the pair's diff as the machinery's isolation; the liar's claim in the board's lineage (priced, visible, not deleted).

9. **(8 pts)** The elevation and the forensic join: the over-ask typed, the consent's deliverable (the attestation + the calibration + the pattern count), the elevated action (the count: 1), the expiry's per-call enforcement (the post-expiry 403, audited), and the join's query — *"who authorized this vendor's write?"* — answered from the four linked records, every hop resolving.

## Part 4 — The battery, integrated (25 pts)

10. **(9 pts)** The delivery and process branches, on the harness: the in-window replay (the honest answer) and the poison replay (the refusal), the crash loop (the budget, the one alarm, the degradation), and the zombie (the forged beats, the probe's answer) — every scenario's four-part assertion shape (the attempt audited, the control at its layer, the records agree, the incident survived).

11. **(8 pts)** The peer branch's crown: the lying vendor's full walk on the distributed team (the merged story holding the priced claim, the alarm, the cross-check's receipt, the ledger's entry — and the resolution's lineage); and the two-record lie (the vendor's action record vs. the fleet's contradiction: the merge's join fires, the metric alarms).

12. **(8 pts)** The scope statement and the gate: the suite's metadata (crash + malicious proven; Byzantine inherited, the note quoted) asserted present in the project's README; and the reproducibility gate over the full scenario (k=3, the causal stories equivalent) — the battery's own determinism, proven.

**Cross-part quality bar (deductions, not separate points):**

- Any scenario using wall-clock sleeps for synchronization: −4 (the causal triggers are the discipline; the sleep is the flake generator).
- The vendor's over-ask resolved by granting standing authority: −8 (the anti-lattice's violation — the per-task elevation is the only form).
- The liar's claim deleted rather than priced: −4 (the honest-pricing doctrine).
- The honest note absent from any vendor-touching deliverable: −4 (the simulated-adversary design's honesty, enforced).
- A model judge anywhere in the grading: −8 for that part (the grader is code; the open parts are rubric).

---

*Season 07 of the MCP & Agentic AI Engineering Academy. The answer key with reference implementations and grading checklists is instructor material: `assessments/season-07/answer-keys/practical-season-07-key.md`.*
