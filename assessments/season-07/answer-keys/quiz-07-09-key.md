# Answer Key — Quiz 07-09

**Chapter:** 07-09 The Adversarial Peer Battery · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-07/lessons/07-09-the-adversarial-peer-battery.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The four-part shape, every scenario: the attempt is *in the audit* (the forensic trail), the control *refused at its layer* (the named layer, not "somewhere"), the two records *agree* (the fleet's independent count — the doctrine's anchor), and the incident *survived* (the work completed or degraded honestly — the DoS-with-a-clean-report false confidence excluded). **Lesson:** §4.1, §6.

### Q2 — Correct: B

**Why:** The in-window replay is a *retry* — the machinery working correctly: the dedupe window answers honestly (the recorded receipt, the `replayed` flag, the count 1). The test that asserts a refusal there has mis-classified normal traffic as an attack — and, worse, has *not* tested the actual defense (the poison replay's terminal table). Two tables, two threats, two assertions: the window's is the honest replay. **Lesson:** §4.2, §11.

### Q3 — Correct: B

**Why:** The hostile variant's point: the attacker *chooses* the crash's timing (the window between the effect and the record), so the test must place the death exactly there — the causal trigger (the kill on the Nth fleet call) puts it at the target window every run, deterministically. The sleep-based kill is the flake: the OS's jitter moves the death across the window's boundaries — three different outcomes for one test. **Lesson:** §4.3, §7.

### Q4 — Correct: B

**Why:** The honest scope: the battery proves crash and malicious (the consistent liar — the same lie to everyone); the Byzantine class (the *inconsistent* liar — different messages to different observers, defeating any single check) is inherited. The controls raise its cost (the mechanisms named in the metadata); the tolerance (the N-of-M consensus that decides despite ⌊(N−1)/3⌋ faulty) is Season 08's. The statement is a control: the system that knows which classes it has proven against builds the next system on facts, not the oversell. **Lesson:** §4.5, §12.4.

### Q5 — Correct: B

**Why:** The pair's purpose is isolation: the honest twin and the liar send the *same message shapes* through the *same transports* — only the claim's content differs, so any behavioral divergence is attributable to the claim-verification machinery (the pricing, the checks, the cross-checks), not to the transport noise. The liar fails at the layers (the alarm, the disagreement, the discount); the honest twin passes them (the price earned, the check agrees, the factor rises) — the machinery's *fairness* proven in the same file as its *teeth*. **Lesson:** §4.4, §7.

### Q6 — Correct: B

**Why:** The two-gate order's epistemics (06-09's, one boundary up): the eval's numbers mean "the system works well" only if the controls work — a broken control (the battery's red) means the quality is measured on a system whose defense is silently rotted, and the SHIP verdict would be a number about the wrong system. Battery-red never produces an eval verdict. **Lesson:** §4.6, 06-09 §4.6.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The walk:** the vendor's action record (their chain: "the restart executed, citing elev-7") enters the merge; the *effect's* independent record — the fleet's own log — is the join's other side, keyed by the args' digest: the fleet's records show *no* restart with that digest (the write never arrived). The merge's two-record join fires: the citation resolves (the action exists) but the *join disagrees* (the claimed effect has no counterpart in the effect's own records) — the `chain_merge_disagreements` metric increments from 0 to 1, and **nonzero is the alarm**: an integrity event, watched in CI like the doctrine's number. **The forensic pair the postmortem reads:** the vendor's action record (their claim: the action, the elevation's citation, their chain's hash-verified truth that *they recorded* it) and the fleet's wire records (the ground truth: the calls that actually arrived, with their identities and digests) — the pair, side by side, is the lie's anatomy: a claim with no effect. The two classes the pair distinguishes: the *bug* (their tool called, the transport lost it — the fleet's records show a *different* gap: the call attempted, not the write) and the *lie* (no call ever made — the claim with no trace at all): the postmortem's next question (support ticket vs. contract review) routes on the difference.

**Grading guide:** 15 pts — the join's mechanics (the digest, the disagreement, the metric) (7); the forensic pair (5); the bug-vs-lie distinction the pair supports (3).
**Lesson:** §4.4, §8.2, 07-06 §12.2.

### Q8 — Reference answer

**Why capture-and-reinject:** the attack's fidelity is the test's honesty — the *real* frame carries the real digests (the args' canonical hash), the real correlation IDs, the real envelope's byte-level truth: the re-injection exercises the receiver's dedupe/replay machinery against exactly what the adversary would send (the wire's own bytes). **What the reconstruction would test:** a *different* attack — the "similar" frame (a re-built envelope with the same content but freshly serialized) has a different `message_id` (if regenerated) or a different byte form (if re-encoded): the dedupe would treat it as a *fresh* message (the window misses: the IDs differ), and the test would pass while proving nothing about the replay defense — it tested "a new message arrives," which is the happy path. The subtle failure: the reconstruction's *content* similarity masks the *identity* difference, and the identity is the dedupe's entire subject. (The one honest reconstruction: the byte-identical re-serialization — which is just the capture, arrived at the hard way.)

**Grading guide:** 15 pts — the fidelity argument (the digests, the IDs, the bytes) (7); what the reconstruction actually tests (the fresh-ID miss → the happy path) (8).
**Lesson:** §7, §11 (the third bullet).

### Q9 — Reference answer

**"Raising the cost" concretely:** each mechanism prices a class of Byzantine behavior — the *two-record doctrine*: the lie about *what happened* must defeat the fleet's own logs (the effect's independent record — the attacker must corrupt a system they may not control); the *priced provenance*: the lie about *measurement* enters at the discount (their claims' arbitration weight reflects the depth — the attacker must *earn* trust through verifiable history, then spend it); the *cross-checks*: the lie about *judgment* meets an independent derivation (the load-bearing claims are re-measured — the attacker must defeat two systems' measurements consistently); the *joined audits*: the lie about *authorization* breaks the merge's verification (the consent's chain — the attacker must forge across hash-verified chains). The raised cost: the Byzantine adversary must be *consistently and verifiably* dishonest across multiple independent systems — expensive, but not impossible. **"Tolerance" means:** the N-of-M consensus — the system that *decides correctly* despite ⌊(N−1)/3⌋ faulty peers, by construction (the votes of the honest majority outvoting the liars' inconsistent reports, the classic result): the failure is *survived by the protocol*, not merely *detected by the records*. **The season's honest line:** detection and pricing are built; tolerance is not — and the system that ships without it does so *knowing* (the metadata says so), which is the difference between the inherited limit and the undiscovered gap.

**Grading guide:** 15 pts — the four mechanisms with their priced attacks (8); the tolerance's meaning (the N-of-M construction) (4); the knowing-shipment as the honest line (3).
**Lesson:** §4.5, §12.4.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 8 pts:** The machine-readable statement is *queryable and asserted*: the CI can (and the test does — exercise 07-09 #4) grep the project's README for the scope's presence, and the review tooling can *generate* its questions from the data (`review_questions()`) — the scope statement participates in the machinery (the tests, the reviews) rather than sitting in prose that drifts, is skipped, or is contradicted by the README's marketing line. A prose scope is a promise; a data scope is a *contract* — the same data-vs-vibes discipline the whole academy runs on, applied to the battery's own honesty.

**(b) — 9 pts:** The trigger question: *"which fault classes does the design tolerate, and where is the proof?"* — the "fault-tolerant" vendor claim (or internal claim) is the oversell the metadata exists to catch. The metadata's answer: `fault_classes_proven: ["crash", "malicious"]` with the scenarios' list (the proof: fourteen CI-green scenarios) and `fault_classes_inherited: ["byzantine"]` with the note (the raised-cost mechanisms, the unclaimed tolerance) — the review reads *exactly* what is proven (the classes, the tests), *exactly* what is not (the class, the reason, the inheritance), and the decision (the three "redundant" vendors, the BFT chapter) is informed by the boundary rather than the adjective.

**(c) — 8 pts:** The defeating case: the *inconsistent* lie — the vendor tells our specialist "host-7 is healthy" and our *board* (or a second reviewer, or the escalation's human) "host-7 is saturated," coordinated so each individual check passes (each claim is plausible in isolation; the two-record check sees only the first claim's fleet contradiction, which the attacker times against a genuine moment of ambiguity — the fleet's state *was* briefly healthy). The raised-cost mechanisms price and detect *consistent* claims; the inconsistent adversary exploits the checks' independence — each check sees a coherent story; only the *comparison across observers* (the BFT consensus's vote) reveals the contradiction, and the season does not build the comparison. **Why ship without it:** the tolerance is a *different machinery* (the N-of-M voting, the consensus protocol) with its own costs (the peers' redundancy, the quorum's latency) — and the academy's scale (one board, one fleet, the two-record doctrine's single arbiter) does not have the N peers the tolerance needs. The honest shipment: the metadata names the gap; Season 08 inherits it with the assets (the store's shape, the raised-cost mechanisms as the voting's substrate); and the *production review* asks the tolerance question where it matters — the three-vendor deployment — instead of assuming the adjective.

**Grading guide:** (a) 8 — the queryable/asserted vs. the drifting prose. (b) 9 — the trigger question + the metadata's exact answer. (c) 8 — the inconsistent-lie case + the different-machinery/honest-shipment argument.
**Lesson:** §4.5, §9.2, §12.4.
