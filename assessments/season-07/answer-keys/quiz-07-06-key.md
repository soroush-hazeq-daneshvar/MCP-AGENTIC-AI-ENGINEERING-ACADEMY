# Answer Key — Quiz 07-06

**Chapter:** 07-06 The Multi-Process Runtime · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-07/lessons/07-06-the-multi-process-runtime.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The topology's invariants (the token partition across processes, the singular board, the prohibition deployed) are the security controls — a misconfigured deployment (two write tokens, a local board) is an attack's precondition, and the build-time assertion makes it die with its name. The battery's misconfigured variants test the *build's* refusals — the cheapest security test in the season. **Lesson:** §4.1, §12.1.

### Q2 — Correct: B

**Why:** The compositions move the bottoms (the mailbox's queue-bottom becomes the wire; the runner's bottom becomes the pipe) while the APIs hold: the 06-03 obligations test passes unchanged over the wire, the 06-02 DAG test passes with the transports' seeded reordering — the boundary is a deployment change, and the *reused* tests are the proof. **Lesson:** §4.2, §9.2.

### Q3 — Correct: B

**Why:** The merge is a causal sort over the citations: the delegation IDs, the epochs, the correlation threads reconstruct happened-before (Lamport 1978 — the canonical lineage); the timestamps appear only in the human's rendering. The timestamp merge is the merge that disagrees with itself the first time two processes race. **Lesson:** §4.3.

### Q4 — Correct: B

**Why:** Two levels: within-process (each chain's own hash links — 04-08's `verify()`) and cross-process (the citations resolve; the two-record joins agree — the fleet's count vs. the actor's record). The adversary who corrupts one side breaks the hash, the dangling reference, or the digest join — three independent detections, any one sufficient, and the `disagreements` metric is the alarm. **Lesson:** §4.3, §12.2.

### Q5 — Correct: B

**Why:** The harness's causal poll: the merged chain is queried until the story's predicates land (the delegation's receipt, the fleet's count, the recovery's verdict), bounded by the seeded deadline — the wait ends on the *causality*, not the clock. The sleep-based test is "a flake with a deadline": the OS's jitter vs. the sleep. **Lesson:** §4.4, §11.

### Q6 — Correct: B

**Why:** The gate's logic: the causal assertions should hold every run (the links order what happened; the OS's interleavings are absorbed by the assertion style) — a scenario whose stories differ has a hidden time dependency, and the gate catches it in CI. The reproducibility is the season's contract: the multi-process tests that cannot reproduce teach anecdotes, not controls. **Lesson:** §4.4, §9.2.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The new forensic power:** the question *"from which process?"* — each record names its origin (its chain), so the postmortem answers not just "who did it" (the token) but *where it ran* (the process, its restart history, its deployment context): "the remediation agent on host-2, restarted 40 seconds prior" — the context the crash and the recovery add, invisible in the per-process chains. **The verification that makes it trustworthy:** the two-level check — each chain's own hashes (the within-process truth) plus the merged fold's citation resolution and two-record joins (the cross-process agreement): the story is not a concatenation but a *verified join*. **The join keys (any two):** the `delegation_id` (the supervisor's delegation record cites it; the specialist's receipt cites it — the delegation's story assembled across processes); the elevation ID (the consent → the elevation → the vendor's action — 07-08's forensic chain); the args digest (the team's record and the fleet's record — the two-record doctrine's key); the correlation threads (the message-level causality).

**Grading guide:** 15 pts — the "which process" question with its example (5); the two-level verification (5); two join keys named with their spans (5).
**Lesson:** §4.3, §8.1.

### Q8 — Reference answer

**What the links do NOT order:** genuinely concurrent events — two entries with *no citation between them* (two parallel tool calls, no dependency): the happened-before relation is a partial order, and the two entries are unordered in it. The merge's deterministic tiebreak (`sorted`) picks an order for the rendering, but the *causal* truth is "these were concurrent" — and a test that asserts one specific order for them is asserting something the system never claimed. **The two fixes:** (1) *The seeded keys* — the entries' IDs derive from the seeded RNG (deterministic across runs), so the tiebreak's choice is stable: right when the rendering's stability matters (the reproducibility gate's strict form: identical stories); (2) *The partial-order tolerance* — the gate's comparison accepts both orders for the unordered pair (the stories are *causally equivalent*, not byte-identical): right when the concurrency is genuine and the strict form would be asserting luck. **When each is right:** the seeded keys when the *system* should be deterministic (the academy's default — the determinism contract); the tolerance when the *test* is honest about the concurrency it contains (the interleaved case's lesson: "what the links don't order didn't have an order").

**Grading guide:** 15 pts — the unordered pair's causal truth (5); the two fixes with their mechanisms (6); the when-each-is-right (4).
**Lesson:** §10.2, §9.2.

### Q9 — Reference answer

**What the direct-call test skips:** the boundary's whole machinery — the transports (the framing, the round-trips, the backpressure), the delivery ladders (the retries, the dedupe, the replays), the process lifecycle (the hearts, the probes, the restarts), and the merge (the chains' collection, the causal sort, the verification): the test exercises the supervisor's *logic* against in-process function calls — a different system than the deployed one. The green suite is honest about the logic and silent about the boundary: the failure modes the season built for (the lost frame, the crashed process, the duplicated delivery) are structurally untested. **What the goal-message form restores:** the test drives the system through its own interface — the goal arrives as a message on the supervisor's pipe, the assertions read the merged chain — so every layer the deployment contains is *in* the test's path: the transport's framing, the ladder's retries, the monitor's bands, the merge's joins. The rule: the tests use the system's own interfaces, or they test a different system — the discipline that keeps the tests honest about what they test.

**Grading guide:** 15 pts — the skipped machinery (the four layers, 8); the goal-message form's restoration (4); the rule stated (3).
**Lesson:** §11 (the fourth bullet), exercise 07-06 #6.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** A citation cycle means the protocol itself is broken — A claims to follow B while B claims to follow A: no *real* run can contain it (causality is acyclic by physics), so its presence in the citations means a bug in the citation *generation* (a forged link, a mis-joined ID) or a corruption (the attack's trace). "Recovering" by breaking the cycle (by timestamp — the arbitrary tiebreak) would silently *accept* an impossible history: the merged story would present a causal order that cannot have happened, and every downstream forensic answer built on it inherits the lie. The loud failure is the correct response because the merge's product is the *truth claim* — a cycle in the input invalidates the claim, and the honest output is the refusal with the cycle's members named (the three keys in the message: the investigation's starting points).

**(b) — 8 pts:** The merge's determinism is a security property because the merged story is the *forensic record*: two merges of the same chains that produce different orders are two different histories, and the adversary's opportunity is the *ambiguity* — "which merge is the truth?" is the question a non-deterministic merge leaves open, and the answer's arbitrariness is the wedge (the record that supports the accusation and the record that refutes it, both "valid" merges). The `sorted` tiebreak closes it: the same inputs produce the same story, every time, in every reviewer's hands — the reproducibility of the *evidence* is the evidence's integrity. (The security corollary of the byte-identity test, one layer up: the layer below the truth must not have a voice.)

**(c) — 7 pts:** The three citation kinds (any order): (1) *the delegation IDs* — the supervisor's delegation records cite the `delegation_id` that the specialists' receipts also cite (the task's story across processes); (2) *the epochs* — the board's events cite the epochs that the writers' ACK responses carried (the state's story); (3) *the correlation threads* — the message-level citations (the REPLY's `in_reply_to`, the elevation's consent linkage) that the envelopes' own fields provide. **The generator:** the *processes themselves* — the citations are not a post-hoc reconstruction: they are the records' own fields (the envelope's correlation, the delegation's ID, the ACK's epoch), collected by the **merge collector in the supervisor's process** (the run's owner) at run-close plus the live citations the supervisor's own records carry.

**Grading guide:** (a) 10 — the impossible history + the silent acceptance's lie. (b) 8 — the forensic ambiguity + the evidence's reproducibility. (c) 7 — three kinds + the processes/supervisor as the source.
**Lesson:** §4.3, §7, §9.2.
