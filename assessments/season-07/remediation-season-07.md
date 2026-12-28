# Season 07 — Remediation Bank

**Season:** 07 — Distributed Agents & Trust Boundaries · **Usage:** work the failed component's chapter section before any retake. Each section: the diagnosis, the re-read map, the drill, and the self-check.

---

## Chapter 07-01 — The Process Boundary

**Diagnosis:** conflating the process and trust boundaries; accepting "exactly-once delivery" folklore; testing with sleeps.
**Re-read:** §4.1 (the five takings), §4.3 (the trilemma), §4.5 (the links over the clocks), §4.7 (the determinism contract).
**Drill:** exercise-07-01 #1 (the audit, against the code) and #4 (the flake detector, pass and deliberate-fail).
**Self-check:** you can state the trilemma honestly, classify any proposed peer (process vs. trust), and name the flake detector's comparison.

## Chapter 07-02 — Transports

**Diagnosis:** custom framing; EOF as an exception; skipping the header validation "on loopback"; unbounded wire buffers.
**Re-read:** §4.1 (the codec's rules), §4.2 (the interface: the value/exception distinction), §4.5 (the header mirror), §4.6 (the byte-identity).
**Drill:** exercise-07-02 #1 (the codec's three corruptions) and #4 (the byte-identity, pass and deliberate-fail).
**Self-check:** you can defend each framing rule as a failure's encoding and the byte-identity as the contracts' transport-blindness proof.

## Chapter 07-03 — Delivery Semantics

**Diagnosis:** treating duplicates as errors; the dedupe window as the only defense; execute-then-record; the un-deduped ACK.
**Re-read:** §4.1 (the two idempotence constructions), §4.2 (the window vs. the table), §4.4 (the write-ahead), §4.5 (the poison replay).
**Drill:** exercise-07-03 #3 (the crash window, both orderings) and #4 (the poison replay, both sides of the window).
**Self-check:** you can walk the double-delivery with the ledger's items and state why the poison replay's defense outlives the window.

## Chapter 07-04 — Partial Failure

**Diagnosis:** killing on the first miss; the restart as resurrection; sleep-based crash tests; the unbounded restart.
**Re-read:** §4.1 (the policy/mechanism split), §4.2 (the bands), §4.3 (the restart inventory), §4.4 (the crash window), §4.6 (the budget).
**Drill:** exercise-07-04 #4 (the three crash points) and #5 (the crash loop + the mis-tuned budget).
**Self-check:** you can name the three crash verdicts with their sources (the chain, the arbiter) and why the budget's exhaustion is a degradation, not a halt.

## Chapter 07-05 — Distributed State

**Diagnosis:** the distributed-lock retrofit; the local-copy fallback; timestamp tiebreaks; the un-annotated read.
**Re-read:** §4.1 (the process as the lock), §4.3 (the epoch protocol), §4.4 (the visible conflict), §4.6 (the split-brain refusal).
**Drill:** exercise-07-05 #2 (the concurrent supersession) and #4 (the partition, refused).
**Self-check:** you can state the causal-freshness guarantee, the staleness arithmetic, and why the split never happened (the structural rule).

## Chapter 07-06 — The Multi-Process Runtime

**Diagnosis:** the implicit topology; the timestamp merge; the sleeping test; the un-merged truth.
**Re-read:** §4.1 (the topology's invariants), §4.3 (the merge's two levels), §4.4 (the harness).
**Drill:** exercise-07-06 #3 (the merge, including the interleaved limit) and #6 (the direct-call violation).
**Self-check:** you can name the merge's three citation sources and why the interleaved pair is "both orders the same story."

## Chapter 07-07 — Trust Boundaries

**Diagnosis:** trusting the card on first fetch; the payload-carried identity; the standing elevation; unpriced vendor evidence.
**Re-read:** §4.1 (the law's inversion), §4.2 (the verified card), §4.3 (the per-party token), §4.6 (the three layers + the residue).
**Drill:** exercise-07-07 #4 (the claim walk, the pair) and #5 (the attested ladder).
**Self-check:** you can price the four rungs, name the residue's handling (labeled, floored), and walk the secondary-credential flow's direction.

## Chapter 07-08 — Cross-Trust Authorization

**Diagnosis:** the widened ceiling "for usefulness"; the revocation as a message; the rubber-stamp consent; the unmapped need's runtime widening.
**Re-read:** §4.2 (the anti-lattice), §4.3 (the computed mint), §4.5 (the approval gate), §4.6 (the refused-vendor ladder).
**Drill:** exercise-07-08 #3 (the elevation's forensic chain) and #4 (the probing over-asker, the pair).
**Self-check:** you can name the four never-minted rungs and why the expiry is enforced at our gate per call — a fact, not a message.

## Chapter 07-09 — The Adversarial Peer Battery

**Diagnosis:** conflating the replay classes; the reconstructed frame; claiming Byzantine tolerance; the wall-clock battery.
**Re-read:** §4.2 (the honest replay), §4.5 (the Byzantine ceiling), §7 (the capture discipline).
**Drill:** exercise-07-09 #1 (the delivery branch, capture-and-reinject) and #4 (the scope metadata).
**Self-check:** you can script the poison replay with the two tables' distinct assertions and state the proven/inherited scope from the metadata.

## Chapter 07-10 — Audited Learning

**Diagnosis:** the learning without the gate; learning from the lucky; the config's silent drift; the learnable-surface sprawl.
**Re-read:** §4.1 (the doctrine), §4.3 (the curation), §4.4 (the gate + the battery leg), §4.6 (the limits).
**Drill:** exercise-07-10 #3 (the gate, including the quiet-fix refusal) and #5 (the two-quarter simulation).
**Self-check:** you can answer "why does the arbitration weigh corroboration at 0.4?" by the join and name the three never-learnables with their assertions.

## Chapter 07-11 — The Distributed Team

**Diagnosis:** the staged demo; the unseeded process; the standing authority "temporarily"; the skipped reconciliation.
**Re-read:** §4.1 (the root's invariants), §4.3 (the capstone), §4.7 (the reconciliation), §11 (the honest note).
**Drill:** exercise-07-11 #3 (the reconciliation, field by field) and #4 (the second vendor's module-hash).
**Self-check:** you can walk the capstone's t4–t5 from the merged chain and read the reconciliation's table as the thesis's receipt.

## Chapter 07-12 — The Second Manifesto

**Diagnosis:** the wall art; the boundary's oversell; the platform's abdication; the un-inherited limits.
**Re-read:** §4.1 (the seven doctrines), §4.3 (the limits), §8.1 (the decay map), §4.4 (the platform questions).
**Drill:** exercise-07-12 #3 (the decay review, the planted violation) and #4 (the doctrine essay).
**Self-check:** you can name each doctrine's decay metric, the four inherited limits with their assets, and the platform's questions.

---

## Retake variants (for instructors)

Each retake uses a variant fixture: a different seeded topology (different ports, different death-on-cue positions), different vendor scripts (the same honest/lying shapes, different claims), and the same assertion surfaces. The contracts transfer or they do not — that is the retake's measurement.
