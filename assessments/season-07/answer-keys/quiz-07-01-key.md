# Answer Key — Quiz 07-01

**Chapter:** 07-01 The Process Boundary · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-07/lessons/07-01-the-process-boundary.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The five takings are what the boundary removes: delivery (the function call becomes a channel write), liveness (the stuck coroutine becomes an opaque process), time (one loop's clock becomes N clocks), state (the heap-local list becomes shared-across-processes), trust (our code becomes their principal). Each maps to a Season 06 contract that pays it back — the season's running proof the contracts were designed, not accreted. **Trap:** A is the network's generic list — the takings are about the *design's* freebies, not the network's properties.
**Lesson:** 07-01 §4.1.

### Q2 — Correct: B

**Why:** The audit's headline: some seams (the escalation, the delegation's envelope contents) are already protocol-shaped; the rest (mailbox, dispatcher identity, board, pool, chain) need machinery — chapters 02–06 build it; *zero* need redesign. The finding is the *result* of the audit, not its assumption: the assertion in `headline()` only passes because each seam's classification was earned against the code. **Lesson:** §4.2.

### Q3 — Correct: B

**Why:** The ack-can-always-be-lost argument: the receiver executes, the ack dies in transit, the sender retries, the receiver sees the message twice. Exactly-once *delivery* cannot exist; exactly-once *effect* does — at-least-once + idempotent handlers + the dedupe key (`message_id`) + the result replay, with the fleet's independent count as the proof. **Lesson:** §4.3.

### Q4 — Correct: B

**Why:** The crash is EOF (the process's exit — the transport's value); the hang is the heartbeat's missed beats plus the probe's failure (the evidence-based suspicion); the slow is *deliberately tolerated* (the miss-1 note — killing on one miss is DoS-by-impotence). Each is a typed event with a protocol response: restart, probe, note. **Lesson:** §4.4.

### Q5 — Correct: B

**Why:** N processes, N clocks, no shared order: the causal merge is built from the *links* (the correlation IDs, the in-reply-to, the predecessor chains) — happened-before (Lamport 1978, the canonical lineage) reconstructed, not observed. The timestamps are annotations for the postmortem's human, never ordering for the verifier. **Lesson:** §4.5.

### Q6 — Correct: B

**Why:** In-process, the peer is our code: steerable (04-05), but ours — the controls *bound* it. Across trust, the peer is a principal: its token, its card, its chain, and its *incentives* — the controls invert to *verify theirs* (the checked card, the fewer scopes, the priced evidence hop). Carrying only in-process controls across trust under-defends by exactly the steered/adversarial difference. **Lesson:** §4.6.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The five takings and their paybacks (any two, with artifacts):** (1) *Delivery* → `Envelope.message_id` (`channel.py`): the unique-per-envelope key, present from day one for exactly this — the dedupe key that makes at-least-once safe. (2) *Liveness* → the REQUEST/QUERY `deadline_ms` + the obligations table (`channel.py`'s `pending`): the silent peer becomes a typed REFUSE, not a hang. (3) *Time* → `correlation_id`/`in_reply_to` (the same file): the causal tree reconstructs happened-before without a shared clock. (4) *State* → the board's supersession lineage + evidence marks (`blackboard.py`): the append-only design is what makes an epoch protocol possible without redesign. (5) *Trust* → the opacity discipline (06-03's card-as-interface; 06-05's token partition): everything arrives in a message, the scopes are disjoint — precisely what makes the trust machinery an *extension*, not a patch.

**Grading guide:** 15 pts — all five named (5); two with the specific artifact AND the mechanism (5 each, 10).
**Lesson:** §4.1, the exercise 07-01 #2's table.

### Q8 — Reference answer

**The four rules:** (1) *Local only* — every process spawns on the same machine (pipes, loopback); no network beyond the loopback; the "vendor" is our own process, honestly stated. (2) *Seeded timing* — every retry, timeout, and jitter source is seeded; the OS's noise is absorbed by the assertion style. (3) *Scripted per process* — each process's reasoner is a ScriptedReasoner with its own script; the composition of scripts plus the coordination code is deterministic at the causal level. (4) *Causally asserted* — the tests assert what the links order, never what the clock says; and the suite runs in CI time (reproducible AND fast). **The flake detector:** the causal `pass^k` — k runs per scenario; the causal logs (the link-ordered event lists) must be equivalent. A scenario whose causal assertions vary is a bug in the *scenario* (a hidden wall-clock dependency), not weather — the gate finds it in CI, not in the pager. The season that cannot test deterministically teaches vibes because its failure demonstrations would be unrepeatable: the crash that fired yesterday, the duplicate that arrived twice once — anecdotes instead of controls.

**Grading guide:** 15 pts — the four rules (6); the detector and what it compares (4); the vibes argument (the unrepeatability of anecdotes) (5).
**Lesson:** §4.7, §9.2.

### Q9 — Reference answer

**The one-word difference: incentives.** Both boundaries share opacity (you cannot see the peer's heap); across a process boundary the peer is *our* code in another process (its failures are our failures, its token is one we issued); across a trust boundary the peer is another owner's code with its own goals — honest, buggy, or adversarial, and inspecting its heap tells you nothing about its *intent*. **The design error:** treating the trust boundary like a process boundary ("it's just their process") — carrying only the in-process controls (the gates, the budgets, the battery's own-agent attacks) across it. **The under-defense:** those controls bound *our steered agent*; they do nothing about *their* failures (the lying claim, the over-asking, the overclaiming card) — the gap is exactly the steered/adversarial difference, and it is where the boundary's machinery (07-07/08: the verified card, the computed mint, the priced hop, the expiring elevation) earns its keep.

**Grading guide:** 15 pts — incentives as the difference (4); the design error named (5); the under-defense quantified as the steered/adversarial gap with its control class (6).
**Lesson:** §4.6, §12.4.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 12 pts:** *Append-only* prevents the in-place mutation across the boundary: two writers on a mutable field would be the lost-update race — the append-only design means "arrival order" is the only order that matters, and the process boundary *gives* the serialization (the server's single loop). *The supersession lineage* answers "what did we believe at T, and why did it change?" across concurrent writers: each revision is a new linked entry — the history survives any interleaving, and the current view is a fold. *The evidence marks* enable the *pricing* across the boundary: each entry's provenance chain is what the receiver's ladder reads (the direct vs. the retold vs. the vendor hop) — without marks, the cross-process claim has no epistemics to price.

**(b) — 8 pts:** The board would need redesign if its design were *in-place mutation* (the shared dict: `state["disk"] = 96`): mutation has no history to survive concurrency, no lineage to resolve the two-writer case, and the fold's very premise fails — the current view would be "whoever wrote last," unauditable and unfixable without redesigning the state model itself (the Season 06 property whose absence flips the classification: append-only). (Full credit names the mutation-based board and the append-only doctrine it lacks.)

**(c) — 5 pts:** Chapter 07-05 (Distributed State) — the epoch protocol: every read is epoch-annotated ("this view is as of epoch N"), and the *staleness is a number* — the observable that detects the disagreement is the **epoch lag** (`current_epoch - read_epoch`): the readers who disagree are the readers whose cached projections trail the server's epoch, and the metric is the difference, visible in the eval's `read_staleness_distribution`.

**Grading guide:** (a) 12 — each property's boundary answer (4 each). (b) 8 — the mutation-based board + the append-only doctrine. (c) 5 — 07-05 + the epoch lag as the number.
**Lesson:** §4.2 (the board row), 07-05 §4.3.
