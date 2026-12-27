# Season 06 — Remediation Bank

**Season:** 06 — Advanced Agent Architectures · **Usage:** work the failed component's chapter section *before* any retake. Each section: the diagnosis (why learners fail it), the re-read map (the exact lesson sections), the drill (the exercise that rebuilds the skill), and the self-check (the question that says you are ready).

---

## Chapter 06-01 — Topologies and the Decision

**Diagnosis:** conflating prompt-count with agency; choosing topologies from demos instead of failure modes; skipping the workflow test.
**Re-read:** 06-01 §4.1 (the two-prompt clarification), §4.3 (the five topologies with their canonical failures), §4.4 (the delegation-graph test).
**Drill:** exercise-06-01 #2 (the closed-graph audit) — enumerate three graphs, get three verdicts.
**Self-check:** given any proposed "team", you can state in two sentences whether it is a workflow or a system, and what the verdict changes about the engineering.

## Chapter 06-02 — The Supervisor Pattern

**Diagnosis:** the god-prompt; free-text delegations; unbounded retry; aggregation-by-prose.
**Re-read:** §4.1 (the three duties + the prohibition), §4.2 (the envelope's fields with their reasons), §4.4 (the ladder's rungs), §4.5 (the fold's rules).
**Drill:** exercise-06-02 #1 and #3 — build the supervisor, drive all four rungs.
**Self-check:** you can trace why a steered supervisor is contained (the prohibition's story) and why a vague sub-goal dies at validation (which failure category that prevents).

## Chapter 06-03 — Inter-Agent Communication

**Diagnosis:** free-text messages; trusting in-process channels; the transcript handoff; unbounded inboxes.
**Re-read:** §4.1 (the envelope's fields), §4.2 (the act table's obligations), §4.3 (the mailbox's five rules), §4.5 (the brief + receipt).
**Drill:** exercise-06-03 #3 (the handoff acceptance test) and #5 (the heap-convenience hunt).
**Self-check:** you can name the attack each envelope field prevents, and detect the phantom-fact misalignment from a receipt diff.

## Chapter 06-04 — Shared State and the Blackboard

**Diagnosis:** the shared dict; overwriting instead of superseding; the vibes scheduler; unbounded reads.
**Re-read:** §4.2 (the schema: slots, evidence, lineage), §4.3 (the write protocol), §4.4 (the scheduler's three properties), §4.5 (projections).
**Drill:** exercise-06-04 #5 (the dict-vs-board forensics) — the four questions the dict cannot answer.
**Self-check:** you can walk a refined measurement's lineage and state what quiescence is and why it is a fold.

## Chapter 06-05 — Multi-Agent Tool Use

**Diagnosis:** a bridge per agent; the unprefixed merge; visibility-at-gate-only; no aggregate limiter.
**Re-read:** §4.1 (the pool's arithmetic), §4.2 (prefixes + the visibility filter), §4.3 (the token partition + identity propagation), §4.4 (the two-bucket limiter).
**Drill:** exercise-06-05 #1 (the four-token partition on the shared simulator) and #2 (the collision rule).
**Self-check:** you can trace one approved restart through all seven checks and say what the fleet's record proves that the team's chain cannot.

## Chapter 06-06 — The Planning Layer

**Diagnosis:** the root-replan reflex; unbounded depth; grants as vibes; folds that drop evidence.
**Re-read:** §4.1 (the tree's formal properties), §4.2 (inheritance's invariants), §4.3 (the cascade), §4.4 (the fold + fidelity).
**Drill:** exercise-06-06 #2 (the cascade, one failure per level) and #5 (the double-restart).
**Self-check:** you can state which level absorbs a leaf failure and why, and what the variance tree measures.

## Chapter 06-07 — Memory Systems

**Diagnosis:** the transcript-as-memory; the uncurated stream; orphan insights; importance as vibes.
**Re-read:** §4.1 (the three stores + the inversion), §4.2 (the three factors), §4.4 (consolidation + the orphan rule), §4.5 (paging).
**Drill:** exercise-06-07 #3 (the two-incident A/B) — the measured cost curve.
**Self-check:** you can explain why retrieval beats replay (cost, relevance, safety) and what the receipt of a poisoned fact's quarantine looks like in the audit.

## Chapter 06-08 — Conflict Resolution and Consensus

**Diagnosis:** debate as the default; rhetoric in the weights; bare voting; escalation as failure.
**Re-read:** §4.1 (detection as a fold), §4.2 (the re-measure's dominance), §4.3 (the weight function), §4.4–4.6 (debate, voting, escalation).
**Drill:** exercise-06-08 #2 (the dominance table) and #4 (the fluent liar).
**Self-check:** you can price a steered peer's contribution on all three axes and explain why the correlated vote is voided, not counted.

## Chapter 06-09 — Agent Evaluation

**Diagnosis:** the model judge; best-run reporting; endpoint-only grading; instrumentation sprawl.
**Re-read:** §4.1 (the benchmark lessons), §4.2 (the suite), §4.3 (the four families), §4.4 (`pass^k`), §4.6 (the two gates).
**Drill:** exercise-06-09 #3 (the scripted flake) and #5 (the seam regression the task metrics missed).
**Self-check:** you can design a scenario's typed ground truth and state which family catches a handoff-field regression and why the endpoint cannot.

## Chapter 06-10 — Multi-Agent Security

**Diagnosis:** "we tested injection in Season 04"; trusting in-process channels; unbounded coordination; deletion as memory defense.
**Re-read:** §4.1 (the attack tree), §4.2–4.6 (the five branches), §4.7 (the two-record doctrine).
**Drill:** exercise-06-10 #2 (the authority battery) and #6 (the missing seam — your own attack).
**Self-check:** you can script one attack end to end with its control's assertion and the two-record agreement check.

## Chapter 06-11 — The Multi-Agent Runtime

**Diagnosis:** the god builder; policy leaking into the runtime; the staged demo; skipped constitution records.
**Re-read:** §4.1 (the composition root), §4.2 (the team loop), §4.3 (the four orders), §4.4 (the config surface), §4.6 (the three commands).
**Drill:** exercise-06-11 #1 (the builder with invariant assertions) and #4 (the fourth specialist).
**Self-check:** you can name the three files a new specialist touches and the reason each of the three commands exists.

## Chapter 06-12 — The Manifesto

**Diagnosis:** the doctrines as wall art; the checklist as rubber stamps; limits as shame; recitation without attacks.
**Re-read:** §4.1 (the five doctrines with their triples), §4.2 (the twelve questions), §4.3 (the honest limits), §8.2 (the decay map).
**Drill:** exercise-06-12 #1 (the checklist answered with artifacts) and #3 (the scripted quarter).
**Self-check:** you can name each doctrine's decay signal and the cadence that reads it — and answer the framework question with the twelve, not a slogan.

---

## Retake variants (for instructors)

Each retake uses a *variant* fixture, not the original: a different seeded fleet (different hosts, different services, the same schema), different scripted incidents (the same acts and contracts), and the same assertion surfaces. Variant generation is mechanical: re-seed the simulator, re-script the reasoners' canned paths from the same templates, keep the ground truth's *shape* (the cause/evidence/fleet-state checks) with different values. The contracts transfer or they do not — that is the retake's measurement.
