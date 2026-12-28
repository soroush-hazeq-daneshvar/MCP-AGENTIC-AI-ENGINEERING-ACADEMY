# Answer Key — Quiz 07-03

**Chapter:** 07-03 Delivery Semantics · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-07/lessons/07-03-delivery-semantics.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** Natural idempotence: the effect's key is already the message's own identity (the board's entry ID — a re-delivered entry is a duplicate-entry refusal, the board's own dedupe); constructed: the handler *keys* the effect (the fleet restart) on the delegation's message ID — check the effects table, miss → execute + record, hit → replay the recorded result. The restructure discipline: name the effect key, or you have an incident waiting for its first retry. **Lesson:** §4.1.

### Q2 — Correct: B

**Why:** Two structures for two threats: the window (bounded, TTL'd, in-memory) detects *retries* — fast, ephemeral, the common case; the terminal table (persistent — in the project, the audit chain itself) detects *replays* — the poison replay's chosen moment is the window's expiry, and the defense that outlives it is the record that outlives everything. Conflating them is the attack's best friend (the window alone leaves the post-window replay undefended). **Lesson:** §4.2, §4.5.

### Q3 — Correct: B

**Why:** The poison replay's shape: a *valid* old frame (successful, ACKed, the effect done) re-sent *after* the window — content-identical to a retry, so only *state* distinguishes it: the terminal table's persistent record ("d-42 is terminal — replay the receipt or refuse per policy") and the causal recency check (the closed correlation thread refuses new arrivals). **Trap:** A is the exact error — dedupe is the *honest* answer in-window (the machinery working) and *nothing* past it. **Lesson:** §4.5.

### Q4 — Correct: B

**Why:** The flag's audience is the *audit*: the original and the replay are distinct events in the record (the delivery forensics: "which arrival did the sender believe it was?" — the poison-replay investigation's first question), while the *sender* treats both as success (the ladder terminates — the ambiguity resolved: the original did land). The honesty is the audit's, not the protocol's. **Lesson:** §4.3, §7.

### Q5 — Correct: B

**Why:** The crash window ([effect, record]): without the intent record, the retry's question "did it execute?" is unanswerable from the receiver's own state (the heap died with the record) — and the re-execution is the double write. The write-ahead: the intent record *pre-execution* is the tombstone, and the *arbiter* (the fleet's independent records — the two-record doctrine) answers the question at recovery. Execute-then-record is not a style choice; one of the two is correct under crash. **Lesson:** §4.4 (07-04's §4.4 in full), §10.2.

### Q6 — Correct: B

**Why:** The heartbeat's redundancy is *in the stream*: the next beat carries the same liveness information — a lost one is a non-event, and a duplicated one is noise (the monitor's counter resets either way). At-least-once + dedupe on heartbeats would pay the delivery machinery's cost for zero benefit — the class table's row is the discipline of not over-engineering. **Lesson:** §4.6.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The walk:** t0: the delegation d-42 arrives → the terminal table misses, the window misses → the handler executes (the fleet write: count 1), the result recorded under d-42, the receipt sent. The ACK dies in transit. t1: the ladder's retry re-sends d-42 → the terminal table *hits* (terminal: completed) → the recorded receipt REPLAYED, `replayed: true`, audited (the dedupe-hit event with the original's timestamp). The sender's ladder terminates on the replayed ACK. **The ledger's items:** 1 execution + 1 replay (the reliability's cost, itemized) + 1 retry (the sender's side) — the eval's `dedupe_hits` and `replayed_results` distributions read them. **The fleet's count: 1** — the independent record (the simulator's own log) proves the exactly-once effect regardless of what the team's records claim. (The concurrent variant: if the retry arrives *while* the handler runs, the window's "in-flight" answer holds the key; the completion's receipt terminates the ladder on the original thread.)

**Grading guide:** 15 pts — the layers' order and answers (8); the ledger's three items (4); the fleet's count as the proof (3).
**Lesson:** §8.1, §10.1.

### Q8 — Reference answer

**The budget line:** the window is the reliability machinery's own memory — bounded (entries × key size) or it is the wedge applied to the wedge-defense: 1024 × ~100 bytes ≈ 100 KB (a rounding error, *if* bounded); a million adversary-sent unique IDs ≈ 100 MB (the wedge). The LRU eviction is the bound's enforcement, and the *eviction rate* (the churn) is a metric — nobody watches it until the chapter names it. **The adversary's play:** flood unique message IDs to churn the window, evicting the legitimate keys — the victim's own slow retry (past the evicted key's TTL) then escapes the window and *re-executes*: the wedge converted into a double-execution. **The two defenses:** at the window — the per-sender rate limit (the frames-per-window bound, 07-02's floor: the flood cannot reach the eviction rate); beside it — the *terminal table's* persistence (the effectful keys are defended past the window by the chain's own record: the eviction only endangers the retry's fast path, never the effect's exactly-once).

**Grading guide:** 15 pts — the budget arithmetic (5); the churn attack's full path (5); the two defenses (5).
**Lesson:** §4.2, §12.3.

### Q9 — Reference answer

**The economy:** the terminal table needs no separate durable store — the audit chain's own records *are* the effects' terminal state ("d-42: executing" the intent; "d-42: completed" the result): the reliability machinery and the audit machinery are one structure, and the durability (surviving crash and restart) comes free with the record-keeping the system already owed (no double-write, no WAL file, no reconciliation job). **The security property:** an attack on one is an attack on both, and both defend — the adversary who deletes the terminal record (to force a re-execution) breaks the *chain* (the hash verification fails loudly: the record's removal is detected); the adversary who forges one (to fake a terminal state and suppress a legitimate effect) fails the two-record join (the fleet's independent count disagrees: the merge's `disagreements` metric fires). The single structure gives the reliability its durability and the forensics its integrity — the design's economy is its security.

**Grading guide:** 15 pts — the economy (the one-structure argument, 7); the deletion attack caught by the chain (4); the forgery caught by the two-record join (4).
**Lesson:** §7 (the internal details), §12.2.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** The window-first receiver checks the TTL'd seen-set before the persistent record: on the poison replay (past the window), the window *misses* (the key expired — the attack's chosen moment) and the handler *re-executes* — the double write, exactly the attack the terminal table exists to prevent. Terminal-first means the persistent check precedes the ephemeral: the expired window cannot bypass the durable record, and the replay finds "terminal" regardless of the window's state. The order *is* the defense: the persistent layer must be the outermost, because it is the only layer whose coverage is unconditional.

**(b) — 8 pts:** The "in-flight" answer's moment: the original is *still executing* — there is no result to replay (the handler has not returned; the record has not been written). Answering with a result is impossible by the timing, and answering with a *guess* (e.g., an old result) would be a lie the audit cannot support. The sender's ladder treats "in-flight" as "retry, but on the *completion thread*": the retry is not a fresh delegation — it awaits the original's receipt (the same correlation), which arrives when the execution completes. The in-flight answer prevents the second handler from starting (no double-execution of the concurrent duplicate) and steers the retry to wait rather than re-execute.

**(c) — 7 pts:** Swapping (record the result, then execute) is the *pre-execution record*: the terminal table would hold a "result" that was never produced — and on a crash *before* the execute, the table says "terminal" while the effect never happened: the replay would answer with a fabricated success and the *suppressed effect* (the delegation that never ran, answered as done). The failure's name: the **phantom terminal** — the inverse of the crash window (a record without an effect), and it is worse: the double write is a visible excess; the suppressed effect is a silent lack. The intent-record discipline (07-04) is the honest form of pre-execution recording: the intent is labeled as intent ("executing"), not as a result — the state distinguishes the two.

**Grading guide:** (a) 10 — the poison replay's window-bypass + the order as the defense. (b) 8 — the timing's impossibility + the ladder's completion-thread steering. (c) 7 — the phantom terminal + the intent-vs-result distinction.
**Lesson:** §4.1–4.3, 07-04 §4.4.
