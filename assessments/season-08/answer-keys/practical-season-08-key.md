# Season 08 — Practical Examination: Answer Key

**For instructor use — keep separate from the student files.**

## The Reference Solution's Shape (the grading's anchor)

The practical's reference is the season project's own modules at the exam's scale — the grader's standard: *the student's miniature must exhibit the same contracts, the same honest notes, and the same determinism*, with the scale's freedom (the class names, the fixtures' details).

## Task 1 — The substrate (20)

**The full-credit form:**
- The clock: the `advance(ms)` accounting, the seeded draws per (pair, index) — **the grep-clean** (`time.sleep` absent; `random.Random(seed)` instances, never the global). *(5)*
- The matrix + the validator: the three pairs' rows, the `deadline_for` with the four terms *shown in the derivation's comment*, the refusal's message with the path, the configured, and the derived numbers. The 500ms read refusal: the derived ≥ 578 (the work + the RTT + the allowance + the headroom — the student's work-term's assumption stated). *(5)*
- The chain: the hash-linked records, `verify()` returning the *successor's* break (the record 0's tamper detected at 1 — the S07 lesson held). *(5)*
- The fleet: the scope gate (the `fleet:write` requirement), the count 1 across the duplicated call, the wire records' identity. *(5)*

**The common deductions:** the wall-clock leak (−10, the discipline's breach); the unseeded draw (−5); the tamper's detection asserted at the wrong index (−2, the lesson's point); the refusal's message without the derived number (−3).

## Task 2 — The quorum and the liar (30)

**The full-credit form:**
- The writer: the fan-out (the three legs), the W=2 threshold, the certificate's fields (the positions, the digests), the typed refusal ("no quorum: 1/2 ACKs within the budget" — the count and the deadline's term), the re-delivery's idempotence (the same position, no second append). *(10)*
- The vote: the two phases *separately implemented* (the votes' gather, then the reports' gather), the comparison's intersection (the all-voters' walk: the consistent core, the exposure with the faces *and the reporters*), the certificate's decision from the core (the honest 3), the exclusion *provable from the records*. *(10)*
- The four shapes: each a scenario with the defense asserted — the two-faced (the comparison's exposure), the forged ACK (the digest's mismatch), the withholding (the deadline's completion on the honest 3), the delayed poison (the closed certificate: the late vote recorded, not counted). *(10)*

**The common deductions:** the one-phase shortcut (−10, the defense's absence — the two-faced shape's stall); the exposure without the reporters (−3, the provable's incompleteness); the forged ACK's defense by the arrival-count (−5, the crash certificate's trust); the late vote's re-open (−5, the closed certificate's breach).

## Task 3 — The tenants (25)

**The full-credit form:**
- The registry: the two tenants' SLAs, the mint with the anti-lattice's subtraction *at construction* (the frozenset's difference — the cross-tenant rungs never in any token), the greedy cards' battery (the overclaiming card's mint: the unmapped skill contributes nothing). *(10)*
- The queue: the deficit's arithmetic (the share's accrual, the service's cost), the A/B's two waits (the naive's 50 services vs. the fair's bounded — the *derived* SLO: the current + the 1/share catch-up), the convergence's assertion (the 100-quanta ratio within ±2). *(10)*
- The gates: the cross-tenant read's typed refusal (the seam's layer named), the shared slot's write refusal (the fleet's tokens only), the export's emptiness (the positive assertion over every record's namespace). *(5)*

**The common deductions:** the silent throttle's form for the quota (−5, the contract's dishonesty); the SLO as the magic constant (−4, the derivation's absence); the export tested only by the refused attack (−3, the positive form's absence); the mint's runtime check (−5, the subtraction must be structural).

## Task 4 — The weights and the reconciliation (25)

**The full-credit form:**
- The model: the seeded init, the hand-written backward (the MSE's derivative, the ReLU's gate, the two layers' chain rule — the derivation's comments), the k=2 identical digests (the canonical serialization, the three seeds). *(10)*
- The registry + the pin: the entry's three checks (the uncarded, the partial pin, the curve — each named), the runtime's load check (the drifted tensor's refusal with *both* digests — the current and the pinned). *(10)*
- The reconciliation: the composed run's result asserted in *one test*: the shared fields (the five, matching the S07 semantics) + the additions (the four blocks, each green). *(5)*

**The common deductions:** the k=2's digests compared by the loss's similarity (−5, the byte-for-byte form); the drift's refusal without the digests (−3); the reconciliation's cherry-pick (the shared without the additions, or vice versa: −5, the thesis's half-truth); the numpy's import (−10, the constraint's breach — the pure-Python discipline is the exam's floor).

## The Honesty's Grade (within the tasks)

The `PRACTICAL.md`'s half page: the three proofs (the arithmetic, the decisions, the refusals — each with *the run's* numbers) and the four limits (the weather, the adversary, the contracts, the scale — each with the asset). The missing limits' statement: −5 (the honest scope is the exam's own question 13); the proofs without the run's numbers: −3 (the claims without the evidence).

## The Grading's Discipline

- The suite's runtime: **< 2 seconds** real (the logical clock's accounting) — the sleep's presence is the automatic −20 (the determinism's breach).
- The honest notes: the docstrings' four (the regions, the liar, the tenants, the weights) — the missing note is −2 each (the academy's form).
- The derivation's comments: the four terms, the bound's pigeonhole, the SLO's catch-up, the backprop's chain rule — the unreadable derivation is the un-auditable code (the style's floor).

**Pass ≥ 80.** The remediation bank's entries map the deductions to the lessons' sections.
