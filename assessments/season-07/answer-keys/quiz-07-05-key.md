# Answer Key — Quiz 07-05

**Chapter:** 07-05 Distributed State · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-07/lessons/07-05-distributed-state.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The in-process lock protected exactly the check-and-append's atomicity; cross-process, that atomicity moves *into the board server*: the check-and-append is one function in one process, and the server's single-threaded loop is the critical section — "a coarse, slow, honest lock" the boundary gave rather than took. The epochs then add the *ordering observability* the lock never provided. **Lesson:** §4.1.

### Q2 — Correct: B

**Why:** The response's epoch is the *causality token*: the writer's subsequent messages can cite it, the reader's freshness questions have a number to join against ("my view is at 7; the board is at 12 — 5 writes I missed"), and the guarantee (causal freshness) is checkable in the numbers rather than assumed in the prose. **Lesson:** §4.3.

### Q3 — Correct: B

**Why:** The board's refusal to pick a silent winner is the same refusal Season 06 made: the conflict is *data* — both entries in the lineage, both current, the detection fold (unchanged 06-08 code, reading the epoch-annotated view) routes it to the arbitration, which resolves it as another board event (an entry superseding both, citing both — the resolution *in* the lineage). The timestamps-tiebreak (A) is the roulette 07-01 warned about. **Lesson:** §4.4.

### Q4 — Correct: B

**Why:** The causal-freshness guarantee is the precise, checkable statement: a reader's own writes are included in its subsequent reads (the read's epoch ≥ its write's ACK epoch) — the property the single loop gave for free (the reads served after the writes), now honored by the server's construction and *verified* by the numbers. **Trap:** A is linearizability — stronger, unneeded, and unpayable here; the guarantee is causal, not global. **Lesson:** §4.3 (rule 3).

### Q5 — Correct: B

**Why:** The defense is structural: no local boards exist — clients hold *marked projections* (caches, `{slots, view, epoch, at}`), and the partition's failures are loud (the ladder's deadline → the rung; the projection cannot refresh → the degradation). The heal is the epoch ping (the true epoch), the staleness number, the repair read — "no merge, no conflict resolution ceremony, because there was never a second authority." **Lesson:** §4.6.

### Q6 — Correct: B

**Why:** The entries are the materialized view of the chain's own records: the reconstruction on restart replays the chain (the fold byte-identical, the epoch set to the chain's length — "no reset, ever"), and the `verify()` runs *before* the fold is served: a corrupted chain fails the verification and the board refuses to start on a broken past. The durability (07-04's write-ahead) and the integrity (04-08's hashes) are one structure. **Lesson:** §4.7.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The lock's actual provision:** the atomicity of one operation — the check-and-append (the ownership check, the supersede-target lookup, the append) with no interleaving: the *no-awaits-inside* discipline was what made it meaningful. **What the epochs add:** the *cross-operation ordering observability* the lock never gave — in-process, the ordering was silent (one loop, one order, taken for granted); cross-process, the epochs make every write's and read's position in the sequence a *number the caller holds* — the causality tokens, the freshness joins, the staleness arithmetic. **The observable the epochs give:** the **staleness number** (`current_epoch − read_epoch`) — the disagreement between readers that the in-process design could not have (one fold, always fresh) is now a *measured distribution* (the eval's `read_staleness`): the disagreement you can see is the disagreement you can price, repair, and tune — the one you cannot see is the split brain you did not know you had.

**Grading guide:** 15 pts — the check-and-append atomicity (5); the epochs' addition (ordering as numbers, 6); the staleness as the observable (4).
**Lesson:** §4.1, §4.3.

### Q8 — Reference answer

**The number:** 5 (12 − 7): five writes happened that this projection did not see. **The two priced choices:** (1) *Re-read* — fresh (the repair: the slots re-fetched at epoch 12), the cost is the budget (the read's tokens, the round-trip); (2) *Proceed on the annotated view* — the projection's own epoch rides with the decision, the cost is the *risk*: if the five missed writes touched the slots the plan depends on, the decision is made on stale facts. **The policy dimension:** the *slots* — the staleness is priced by *relevance*: the missed writes' slots vs. the plan's slots (the hot/cold distinction). The five writes in other slots are irrelevant staleness (proceed safely); the five in the plan's slots are load-bearing staleness (re-read, or escalate the uncertainty). The projection's policy (`repair_if_stale`) is the dimension's encoding: the hot slots re-read, the cold proceed on the annotation.

**Grading guide:** 15 pts — the number (3); the two choices with their prices (6); the slots as the policy dimension (6).
**Lesson:** §4.5, §10.2.

### Q9 — Reference answer

**What the adversary learns:** the board's *write rate* (the epoch's growth over time — the ping is a cheap, high-frequency freshness question that doubles as a system-load probe: N pings, the epoch deltas, the writes-per-second is public to anyone who can ping). **The two bounds:** (1) the per-connection *frame rate* (07-02's floor: the ping's frequency is capped — the reconnaissance cannot sample at will); (2) the ping's *answer size* is a number only (the epoch — never the entries, never the slots' contents: the freshness question answers with the minimum). **The detecting metric:** the *epoch-ping rate per connection* — the audit's pattern metric (a connection whose pings spike above the nominal freshness cadence is probing; the detection is the same observability the heartbeat gives, turned outward). The lesson's honesty: the heartbeat's observability cuts both ways — the same cheapness that makes liveness-monitoring free makes load-probing cheap, and the rate limit is the dial that prices both.

**Grading guide:** 15 pts — the write rate as the leak (5); the two bounds (5); the metric (the rate's pattern) + the both-ways honesty (5).
**Lesson:** §12.3, §4.5.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** The current epoch (not the original's) is the right answer because the response's job is to bring the *sender* up to date: the re-delivering sender's ladder asked "did my entry land?" — the answer is "no, and here is where the board actually is" (the current epoch), which lets the sender (1) update its own causality token (its projection's staleness arithmetic now has the true number) and (2) decide the retry with facts: the duplicate refusal is a *terminal* answer for that message ID (the entry either exists — a prior delivery landed — or the ID collides; either way the re-send is not the remedy), so the ladder does NOT retry the same frame — the 07-03 logic treats the refusal as a decision point (inspect, re-derive, or accept the duplicate-entry state), not a timeout. The epoch in the refusal converts a failure into a freshness update — the sender learned something the success path could not have taught.

**(b) — 7 pts:** The honest scale note: at the academy's scale (hundreds of entries), the O(n) scan is microseconds — a non-issue; at production scale (tens of thousands), the scan becomes the assert path's bottleneck and an index (entry_id → position, a dict) is the fix. The invariant that makes the index safe: the entries are *append-only* — the index is built once and extended per append (never invalidated by mutation, because mutation does not exist): the same property (append-only) that made the board epoch-compatible makes its index trivially maintainable — the design's economy, one level down.

**(c) — 8 pts:** A bump-on-duplicate would corrupt the freshness arithmetic: the epoch is the *count of effective writes* — the causal-freshness guarantee ("your ACK's epoch ≤ your read's epoch") and the staleness number ("5 writes I missed") both derive their meaning from the epoch's monotone correspondence with *actual state changes*. A refused re-delivery is not a state change: bumping the epoch would (1) make readers see "writes happened" that did not (the staleness number lies — a reader who wrote at epoch 7, pinged at "13," would re-read for 6 phantom writes and find its own entries unchanged); (2) break the causal guarantee's checkability (the numbers no longer correspond to the effects they order). The epoch advances on *effects*, only — the refusal's response carries the epoch as *information*, never as mutation.

**Grading guide:** (a) 10 — the bring-up-to-date rationale + the ladder's non-retry decision. (b) 7 — the scale note + the append-only invariant. (c) 8 — the phantom writes + the guarantee's breakage.
**Lesson:** §4.2, §4.3, §13.
