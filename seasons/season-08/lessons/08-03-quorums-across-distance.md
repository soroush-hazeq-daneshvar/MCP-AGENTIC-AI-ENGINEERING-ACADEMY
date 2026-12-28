# Chapter 08-03 — Quorums Across Distance

```yaml
prerequisites:
  - "Season 08 lessons 08-01/02 (the audit; the budget's machinery)"
  - "Season 07 lesson 07-05 (the epoch board — the design this chapter regionalizes)"
estimated_time: "3–4 hours"
lab: "lab-08-03-quorums-across-distance"
project_anchor: "the board quorum (the project's replicated board module)"
```

## 1. Chapter Introduction

The Season 07 board was one process: the single authority, the process as the lock, the split-brain rule held by the simple fact that there was exactly one. Chapter 08-01's fifth taking showed what the distance does to that design: the partition's shape becomes regional, the split-brain's window widens to the detection time, and the *temptation* — the local-board failover that keeps serving through the partition — is the divergence the whole 07-05 doctrine exists to prevent. This chapter builds the honest alternative: **the quorum-replicated board** — the write path that requires the majority's certificate (so the partition produces *unavailability*, loud and honest, never divergence), the read path that serves from the region's replica (the local fast, the global true — 08-01's Gift A), and the **consistency-latency dial as explicit config**: the per-slot-class policy that prices the fresh read (an inter-region round-trip) against the annotated read (instant, stale by the horizon).

The chapter's machinery is the classic quorum arithmetic — R + W > N, the read and write quorums whose intersection guarantees the freshness — built raw, at academy scale, on the Season 07 board's own contracts. The replica is a Season 07 `BoardServer` with an epoch and a fold; the quorum is the certificate collection; the reconciliation is the merge (07-06's causal sort, one layer down). Nothing new is invented; the classics' shapes (the canonical lineage: the quorum reads/writes, the leader epochs) are re-derived in the academy's idiom because the constraint is the teacher: no framework, no broker, no library — the quorum is ~200 lines of pydantic Python, and understanding it means being able to write those lines.

The honest limit, stated up front: the quorum tolerates the crash fault (the region's loss leaves the majority) but *not* the liar — the replica that acknowledges a write it did not record. That tolerance is chapters 04/05's work (the Byzantine quorums); this chapter's board assumes its replicas are honest-or-crashed (the crash model), and the assumption is *stated in the metadata*, because the crash-tolerant quorum that silently claims Byzantine tolerance is the oversell the battery exists to catch.

## 2. Learning Objectives

1. Build the quorum-replicated board: the replica set across regions, the write's majority certificate, the read's freshness levels (the local replica, the leader, the majority).
2. Derive and prove the quorum's core inequality (R + W > N): the intersection's guarantee — the read that cannot miss the completed write.
3. Build the consistency-latency dial as config: the per-slot-class read policy (the fresh-majority, the leader-read, the local-annotated), each with its latency (the matrix's row) and its staleness bound (the horizon's arithmetic).
4. Prove the partition's honesty: the minority region's write refuses (the deadline's loud miss), the majority continues, the heal is boring — the lineage count stays 1, structurally.
5. Reconcile with Season 07: the board's contracts (the assert, the read, the fold, the epoch) survive the replication — the reconciliation's shared fields match; the replica's fields are additions.

## 3. Prerequisites

- **Lesson 08-01** (§4.2's taking-5: the split-brain's window — this chapter's motivation) and **08-02** (the matrix, the logical clock, the budget — this chapter's substrate).
- **Lesson 07-05** — the epoch board: the entries, the fold, the supersession's lineage, the staleness's arithmetic. This chapter replicates that board; the contracts are carried, not redesigned.
- **Lesson 07-06** — the causal merge: the replicas' logs merge by the same links (the citations), one layer down.
- The canonical vocabulary (lineage): the quorum reads/writes, the leader-based replication (Kleppmann's chapters as the secondary anchor); CAP's consistency-availability vocabulary for the dial's framing.

## 4. Theory: Detailed Explanation

### 4.1 The quorum's arithmetic (the intersection, derived)

The board is replicated N times, one replica per region (N=3 in the season project: Virginia, Frankfurt, Singapore — the odd number's convenience, explained honestly: the majority of 3 is 2, and the partition's minority is 1 — the arithmetic that keeps the writes possible through any single region's loss).

**The write path:** the write goes to *all* N replicas; the write is **committed** when the majority — ⌈N/2⌉ = 2 — has acknowledged (the **write quorum** W=2). The acknowledgment is the replica's own chain entry (the append to its board log, hash-linked — the 07-05 economy: the acknowledgment *is* the audit). The **certificate** is the collected set of acknowledgments, each with the replica's name and its log position — the durable evidence the write landed.

**The read path, three levels** (the dial's rungs):
- **The local read** (R=1, any replica): the region's copy, served at the intra-region latency (2ms) — the freshest thing the region has, annotated with its epoch.
- **The leader read** (R=1, the leader's replica): the designated replica's copy — fresher on average (the writes reach it first, §4.3), at the leader's latency.
- **The majority read** (R=2, the quorum): the *intersection's* guarantee — the read that cannot miss a committed write.

**The inequality, derived:** the write's W=2 acknowledgments and the read's R=2 responses must share at least one replica (W + R = 4 > N = 3 — pigeonhole: two subsets of size 2 in a set of 3 intersect). The shared replica has the write (it acknowledged it), so the read sees it: **the completed write is visible to the majority read — always, structurally.** This is the quorum's whole magic: the freshness is *arithmetic*, not luck; the guarantee needs no synchronization beyond the certificate's collection, and it survives any single replica's crash.

The dial's honest statement: **R=1's read can be stale** (it may miss the just-committed write — the staleness bound is the write's propagation delay, §4.3's flow), **R=N/2+1's read cannot** (the intersection) — and the latency difference is the matrix's row (2ms local vs. 88ms inter-region): the freshness is *priced*, per slot-class, in config.

### 4.2 The write certificate (the commitment's evidence)

The write's flow, in the logical clock:

```
the write (the board's assert):
  t0    the client -> ALL replicas: the entry, the write ID
  t0+r  replica_i appends to ITS log: the chain entry (the hash link),
        the epoch+1, the ACK (the position, the digest)
  t0+r' the 2nd ACK arrives: W=2 -> COMMITTED
        the certificate: {replica_a: pos 41, replica_b: pos 41} + the digests
  the client's chain: the certificate's record (the write's own audit)
  the 3rd ACK (the straggler): the catch-up entry (no re-commit — the
        idempotence: the same write ID, the same position, the log's
        own dedupe)
```

The certificate's properties: **durable** (each acknowledgment is a chain entry — the tamper-evidence inherited), **auditable** (the write's record names its replicas and their positions — the forensic join "which replicas hold this write?" answers from the certificate), and **idempotent** (the re-delivered write to a replica that already logged it: the position returned, no second append — the 07-03 discipline, one layer down).

**The refusal's honesty (the partition):** if the region's partition removes the client from the majority — the client in the minority region, the two replicas unreachable — the write *cannot* commit: the deadline (derived per 08-02) expires, the write refuses with **the typed failure** ("no quorum: 1/2 ACKs within the budget"), and the caller degrades (the 07-05 discipline: the loud failure, never the local-board temptation). The refusal is a *record* (the client's chain: the attempted write, the deadline's miss, the degradation) — the partition's story is auditable, and the lineage count never moves.

### 4.3 The propagation flow (the leader, the catch-up, the staleness bound)

The replicas are equal, but the *flow* is not: the writes are sent to all, and the **leader** is simply the replica the client lists first (the season's honest simplification: no leader election — that is the Byzantine chapter's complexity, unneeded under the crash model; the canonical lineage's Raft/Paxos shapes are taught there). The leader's advantages: the lowest write latency (the client waits for the leader's ACK plus any one other — the leader is chosen co-located, so the pair completes at the intra-region latency), and the freshest reads (the leader sees every write first).

**The catch-up:** the straggler replica (the third ACK lost in the partition, the replica crashed mid-write) is *behind*: its log lacks the write. The catch-up is the replicas' own reconciliation — the **anti-entropy flow**: the behind replica asks the leader for the entries after its position; the leader serves the log's suffix; the behind replica appends (the same hash-links — the suffix *verifies*), the position catches up. The flow is the same causal merge (07-06) in miniature: the logs' union, ordered by the links, verified by the hashes.

**The staleness bound, derived:** a local read (R=1) at a replica that is behind by the propagation delay sees the epoch `e − d` where `d` is the behind-ness (the number of writes in flight to it) — and the bound is the *window*: the write's commit to the straggler's catch-up completes within the anti-entropy interval (the logical clock's budget, config). So the local read's staleness is bounded: `stale_by ≤ the in-flight writes + the anti-entropy's lag`, a number the dial's config states per slot-class — the "the local read is at most this stale" promise, derived rather than hoped.

### 4.4 The consistency-latency dial (the config, explicit)

```
THE DIAL (the read policy, per slot-class — config, checked at build)
─────────────────────────────────────────────────────────────────
  slot-class: hot     (the incident's cause, the fleet's state)
    read: majority (R=2)     latency: the inter-region RTT (~88ms)
    why: the decision-bearing slots — the staleness's price is paid
  slot-class: warm    (the context, the history)
    read: leader (R=1, the leader)  latency: the leader's RTT
    why: fresher than the local, cheaper than the majority
  slot-class: cold    (the audit's archive, the resolved)
    read: local (R=1, the region's)  latency: ~2ms
    why: the staleness is annotated and priced: the caller decides
```

The dial's semantics, per the budget's discipline: **the policy is a derivation, not a default** — the slot-class's assignment is design (the incident's hot slots: the cause, the primary candidates, the saturation; the cold: the retracted, the archived), the read level's latency is the matrix's row, and the staleness bound (the level's guarantee) is §4.3's arithmetic. The `budget` validator's new leg: every slot's read level has its latency in the slot's read deadline, and every *hot* slot's policy is `majority` (the build-time check: the decision-bearing staleness is never "local" by accident).

The CAP vocabulary, honestly placed: the dial is the consistency-latency trade (the "C" axis: the majority's freshness vs. the local's speed), made *explicit* per the academy's doctrine — the platform that hides the dial inside a "tunable consistency" checkbox is the platform the checklist interrogates; the config that names the slot-class, the level, the latency, and the bound is the honest form.

### 4.5 The partition's full story (the honest unavailability, end to end)

The season project's geo-battery scenario, specified here:

```
t0     the partition: frankfurt <-> {virginia, singapore} severed
t0+    frankfurt's client (the supervisor): the write attempt
       -> the leader (virginia) unreachable; the local replica alone
       -> 1/2 ACKs at the deadline -> the REFUSAL (typed, recorded)
       -> the degradation: the incident continues without the write
          (the 07-05 ladder: the re-plan, the local-only actions)
{virginia, singapore}: the majority INTACT
       -> the writes commit (2/2 ACKs at the intra latency)
       -> the fleet's other regions: unaffected
t1     the heal: the link restored
       -> frankfurt's replica: the anti-entropy catch-up
          (the suffix served, the hashes verified, the epoch caught)
       -> the client's retry: the write re-sent (the write ID's dedupe:
          the position returned — no double append), COMMITS
       -> the merge: the two partitions' logs union by the links;
          the lineage count: 1 throughout
```

The story's numbers (the eval's geo block): the writes' availability during the partition (the majority continued: 100% of the majority-region writes; the minority's: the honest 0% with the typed refusals — not the silent divergence), the lineage count (1 — structurally, the certificate's requirement), the staleness at the heal (bounded by the anti-entropy, caught up), and the degradation's cost (the deferred writes, itemized — the partition's price, honestly paid).

## 5. Fundamental Concepts

- **The quorum's inequality (R + W > N)** — the intersection's guarantee: the completed write's visibility to the majority read, by arithmetic.
- **The write certificate** — the collected acknowledgments (the replicas' chain entries): the durable, auditable, idempotent evidence.
- **The read's three levels** — local, leader, majority: the freshness-latency rungs, priced by the matrix.
- **The anti-entropy flow** — the behind replica's catch-up: the log's suffix, the hash verification, the causal merge in miniature.
- **The staleness bound** — the local read's "at most this stale" promise: the in-flight writes plus the anti-entropy's lag, derived in config.
- **The consistency-latency dial** — the per-slot-class read policy: the trade stated, priced, and build-checked, never hidden.
- **The honest unavailability** — the minority's typed refusal during the partition: the lineage's unity paid in availability, structurally.

## 6. Technical Architecture

```
THE REPLICATED BOARD (the season project's shape)
─────────────────────────────────────────────────
   the client (the specialist, the supervisor — any writer/reader)
      |  the write: the entry + the write ID (to ALL replicas)
      |  the read: the policy's level (per the dial's config)
      v
   ┌─ replica_virginia (the leader) ─┐  ┌─ replica_frankfurt ─┐  ┌─ replica_singapore ─┐
   │ the Season 07 BoardServer:       │  │  (the same code)     │  │  (the same code)    │
   │ the log (the chain), the fold,   │  │                      │  │                     │
   │ the epoch, the natural dedupe     │  │                      │  │                     │
   └───────────┬──────────────────────┘  └──────────┬───────────┘  └──────────┬──────────┘
               |  the ACKs (the positions)        |                        |
               +--------- the certificate: W=2 ----+------------------------+
               |                                  (the commit's evidence)   |
               |  the anti-entropy (the straggler's catch-up)              |
               +-----------------------------------------------------------+
   THE INVARIANTS (the build's checks):
     N is odd; the replicas span the distinct regions (one each)
     W = (N+1)/2 exactly (the majority, not more — the latency's price)
     every hot slot-class: read=majority (the dial's build-check)
     the anti-entropy's budget: the interval in the latency budget's table
```

## 7. Internal Execution Details

The replica is the Season 07 `BoardServer`, extended with two members: the **write ID's dedupe** (the log's position map: the re-delivered write returns the recorded position — the natural idempotence, one layer down from 07-03's message IDs) and the **suffix query** (the anti-entropy's API: `entries_after(position) -> the log's suffix with the hashes` — the catch-up's server side). The fold, the epoch, the supersession's lineage — unchanged: the replica *is* the board, three times.

The **client** (the quorum's driver) is new: the `QuorumWriter` (the fan-out to all, the certificate's collection, the commit's threshold, the typed refusal at the deadline) and the `QuorumReader` (the three levels, the dial's policy, the epoch's annotation — the staleness's arithmetic carried from 07-05). The logical clock's integration: every fan-out leg draws its latency from the matrix's row (the seeded profile), the certificate's collection waits on the *logical* ACKs, and the commit's time is the accounting's sum — the tests assert the budget's consumption ("the write committed at 96 logical ms against the 300ms line"), never the wall-clock.

The **eval's geo block** (the new family): the writes' availability during the partition (the majority vs. the minority), the lineage count (the constant 1), the heal's catch-up lag (the anti-entropy's logical duration), and the dial's costs (the three levels' observed latencies vs. the matrix's rows) — four numbers, the reconciliation's additions.

## 8. Diagrams

```
THE INTERSECTION (R + W > N, the pigeonhole)
─────────────────────────────────────────────
   the set: {virginia, frankfurt, singapore}  (N=3)
   the write's W=2: {virginia, singapore}     (the committed pair)
   the read's R=2:  {frankfurt, singapore}   (any pair)
                    └── the intersection: singapore ──┘
   singapore acknowledged the write (it is IN the W) and answered the
   read (it is IN the R): the read sees the write. ALWAYS — any
   W-pair and any R-pair in a 3-set intersect.

THE DIAL'S THREE RUNGS (the freshness-latency ladder)
─────────────────────────────────────────────────────
   majority (R=2):  ~88ms  | stale-by: NEVER (the intersection)
   leader   (R=1):  ~45ms  | stale-by: the in-flight to the others
   local    (R=1):  ~2ms   | stale-by: the bound (in-flight + lag)
   the policy per slot-class, in config, build-checked.
```

## 9. Code Examples

The quorum's core — the writer's certificate collection (the lab's build):

```python
class QuorumWriter:
    def __init__(self, replicas: dict[str, BoardReplica],
                 matrix: LatencyMatrix, clock: BudgetedTransport,
                 *, w: int, deadline_ms: int):
        self._replicas, self._matrix, self._clock = replicas, matrix, clock
        self._w, self._deadline = w, deadline_ms

    def write(self, entry: Entry) -> WriteResult:
        acks: dict[str, int] = {}
        for name, replica in self._replicas.items():
            latency = self._clock.draw(self._matrix, src="client", dst=name)
            position = replica.append(entry)      # idempotent (the write ID)
            acks[name] = position                # the replica's own chain entry
        committed = len(acks) >= self._w
        # (the logical form: all legs drawn; the certificate's threshold
        #  checked against the deadline's logical budget)
        if self._clock.elapsed > self._deadline:
            return WriteResult(committed=False, refusals=[...],
                               reason=f"no quorum: the deadline's miss")
        return WriteResult(committed=committed, certificate=acks)
```

*(The lab builds the honest interleaving: the legs' latencies vary by the seeded profile; the deadline's check is the logical budget's; the refusal is typed with the count and the reason.)* The reader's three levels and the anti-entropy's suffix flow are the lab's §13 and the project's `quorum.py`.

## 10. Practical Engineering Scenarios

**Scenario 1 — The hot slot's debate.** Two specialists disagree on the primary cause; the arbitration needs the *current* board (both candidates, un-superseded — the visible conflict). The dial's config: `primary_cause` is hot (majority read). The reader pays the 88ms and gets the guaranteed-fresh view; the conflict is seen whole, the arbitration's entry supersedes correctly. The counterfactual (the local read, the stale view): the arbitration supersedes a candidate the other region already superseded — the wasted resolution, the confused lineage. *The lesson:* the hot slot's policy is not a performance choice; it is a *correctness* choice — the build-check exists because the local read on a decision-bearing slot is a bug wearing latency's costume.

**Scenario 2 — The straggler's catch-up.** Singapore's replica crashed for a logical 500ms (the scripted crash, the season's model); the writes continued (Virginia + Frankfurt = the majority). On restart, Singapore is behind by 3 writes. The anti-entropy: the suffix query, the hash verification (the suffix's links match the log's chain — the tampered suffix refused), the append, the position's catch-up — 3 entries, the logical 12ms (the region's row). The eval's number: the heal's lag, 3 entries, bounded by the interval. *The lesson:* the catch-up is the *merge's* discipline at the replica layer — the same links, the same verification, the same "the union is boring because the parts are consistent."

**Scenario 3 — The minority's honest hour.** The partition isolates Frankfurt; the supervisor (Frankfurt) attempts the remediation's write: the refusal (1/2 within the budget), the typed record, the degradation (the incident continues: the diagnostics' read-only work proceeds, the remediation defers). For the partition's logical hour, Frankfurt's writes refuse — 11 typed failures, 11 records, 0 divergences. The heal: the anti-entropy, the retry's success (the dedupe: the write ID's position — the *same* logical write, committed once). *The lesson:* the availability's dip is the honesty's price — 11 loud failures against one silent fork; the reconciliation's number (`lineage_count: 1`) is the whole argument in one integer.

## 11. Common Mistakes

1. **The local-board failover** — the partition's temptation: "Frankfurt can't reach the quorum, so Frankfurt keeps a local board." The divergence — two authorities, both "sure," the lineage forked — is the failure the whole design exists to prevent. The refusal is the system *working*.
2. **The W=N mistake** — requiring all replicas' ACKs: the availability's collapse (any replica's crash stops the writes — the quorum's whole point lost) at no freshness gain (R + W > N already holds at W=2). The majority is the *derived* number, not a feeling.
3. **The dial's default** — one read level for all slots (the "tunable consistency" checkbox's trap): the hot slots stale (the correctness bug) or the cold slots slow (the latency waste). The dial is per slot-class, in config, build-checked.
4. **The catch-up's trust** — the straggler accepting the suffix without the hash verification: the tampered suffix (the adversary's or the corruption's) becomes the board's "truth." The verification is the merge's discipline — the links must resolve.
5. **The staleness's vagueness** — "the local read is usually fresh": the bound is *derived* (the in-flight plus the lag) and *stated* in the dial's config — the "usually" is the promise nobody can audit.
6. **The Byzantine conflation** — claiming the quorum tolerates the lying replica: the crash-model quorum's certificate trusts the ACK's honesty; the liar's tolerance needs the *Byzantine* quorums (3f+1, the signed/compared votes) — chapters 04/05, and the metadata's proven/inherited distinction is the honesty that keeps the claim straight.

## 12. Security Implications

- **The certificate as the tamper-evidence:** the write's record (the replicas' names, the positions, the digests) makes the committed write *provable* after the fact — the adversary who claims "the write never landed" meets the certificate; the adversary who forges a certificate must forge the chain entries (the hash links — the 04-08 discipline, one layer up).
- **The partition as the attack's aim, denied:** the deliberate isolation (the network manipulation) aims at the divergence; the quorum's requirement converts the attack's outcome to the *unavailability* (the attacker's cost: the majority's suppression — a loud, detectable operation) — and the writes that *did* commit during the confusion are certified (the certificate's evidence survives the partition's story).
- **The suffix's verification (the anti-entropy's gate):** the catch-up is the adversary's delivery vector (the tampered suffix, the forged positions) — the hash verification is the gate: the suffix whose links don't resolve is refused, named, recorded (the anti-entropy's own refusal record — the tamper's audit).
- **The dial's security leg:** the hot slots' majority-read is the *integrity* policy (the decisions see the truth), the build-check its enforcement — the adversary who wants the decision made on the stale view meets the config's refusal at build time.

## 13. Performance Considerations

- **The write's latency is the second ACK's arrival** — the fan-out is parallel (the legs draw concurrently in the logical clock), so the commit's time is the *second-fastest* leg's latency: the leader's co-location (the client and the leader in one region) makes the commit's floor the intra-region RTT — the placement's payoff (08-01's Gift C, quantified).
- **The read's latency is the level's price** — the dial's three rungs are the matrix's rows; the *aggregate* read latency is the dial's assignment (the hot/warm/cold mix), which is the design's lever: the incident's read load at the dial's mix (the budget's line), observed in the eval.
- **The anti-entropy's amortization:** the catch-up's interval (config) trades the flow's frequency (the bandwidth: the suffixes' size) against the staleness's bound (the lag) — the interval's derivation is the budget's term, and the interval's cost is *log's size per unit time*, small and predictable.
- **The state's footprint:** each replica holds the full board (the log and the fold) — the replication's honest cost (N× the storage), stated in the design's trade-offs; the digest-based verification keeps the *comparison* cheap (the positions and the hashes, never the full re-serialization).

## 14. Engineering Trade-offs

- **The freshness vs. the latency (the dial, restated as the config's trade):** the hot slots pay the majority's RTT for the guaranteed freshness; the cold slots take the local's speed with the annotated bound. The trade is *per slot-class* — the correctness-bearing slots buy correctness; the archive's slots buy speed. The dial's assignment is the design's signature.
- **The availability vs. the unity (the quorum's core trade):** W=2 keeps the writes possible through one region's loss; W=1 (the "available" configuration) breaks the intersection (R+W ≤ N: the stale read possible after the committed write) — the availability bought with the consistency's silent hole. The season's line: the unity is not for sale; the availability's dip is the honest price.
- **The leader's simplicity vs. the election's robustness:** the static leader (the config's first replica) avoids the election's complexity under the crash model — the cost is the leader's region's loss (the writes still commit — the majority is the leader + any one — but the *fast* path degrades to the inter-region pair). The Byzantine chapters re-open this: the leader under suspicion is a different design.
- **The odd N's arithmetic:** N=3 tolerates f=1 crash (the majority survives); N=2 tolerates none (the single loss halves the set — no majority). The odd replica count is the *arithmetic's* convenience, taught honestly: the production's choice is the f-tolerance budgeted against the cost.

## 15. Official References

- Lessons 08-01 (the split-brain's window — the motivation) and 08-02 (the matrix, the budget — the substrate).
- The canonical lineage (no live fetch; standard knowledge): the quorum protocol's classic literature (the read/write quorums' arithmetic); Kleppmann's *DDIA* (2017), the replication chapters (the leader/follower vocabulary, the read-your-writes and the monotonic reads) — the secondary anchor; CAP's consistency-availability framing (Brewer; Gilbert & Lynch) — the dial's vocabulary.
- The verified geo papers (2505.23554, 2610.14571) — the placement-tension context; the quorum's placement (the leader's co-location) is the fleet-layer form.
- The academy's own anchors: `07-05` (the board's contracts — carried, not redesigned), `07-06` (the merge — the anti-entropy's pattern), `07-03` (the dedupe's discipline, one layer down).

## 16. Practical Exercises

1. **The quorum's build** (90 min): the three replicas, the `QuorumWriter` (the certificate's collection, the typed refusal), the `QuorumReader` (the three levels) — the lab's §13: the intersection proven (the committed write visible to every majority read), the refusal honest (the minority's deadline's miss).
2. **The dial's assignment** (60 min): the slot-classes' policy config (hot/warm/cold), the build-check (every hot slot: majority), and the A/B: the hot slot read at the local level — the stale decision, demonstrated (the conflict's resolution gone wrong, the counterfactual).
3. **The partition's scenario** (75 min): the scripted isolation (the battery's geo branch), the 11 typed refusals, the majority's continuation, the heal's anti-entropy, the lineage count asserted 1 throughout — the four-part assertion shape, the geo edition.

*(The full exercise set: `seasons/season-08/exercises/exercise-08-03.md`.)*

## 17. Knowledge Review

1. Derive the intersection's guarantee: why must the W=2 set and the R=2 set share a replica in a 3-replica board? What does the shared replica's position prove?
2. The write certificate's three properties (durable, auditable, idempotent): name the mechanism behind each.
3. The dial's three rungs: the latency and the staleness bound of each, and the hot slot's build-check — why is the local read on a decision-bearing slot a bug rather than a trade?
4. The anti-entropy flow: the suffix's query, the hash verification, the catch-up — where have we seen this pattern before (one layer up), and why is the verification non-negotiable?
5. The honest unavailability: walk the partition's story (the minority's refusal, the majority's continuation, the heal) and state the one number that summarizes the design's honesty.

## 18. Chapter Examination

**Question 1 (the arithmetic):** The board is replicated N=5 (the production's fleet spans five regions; the budget tolerates f=2). Derive: the write quorum W and the read quorum R for the guaranteed-fresh read; the commit's availability condition (which region losses does the write survive?); and the dial's latency rows if the leader's pair is intra-region and the rest are inter.

**Question 2 (the design's defense):** The team proposes the "available mode": W=1 during the partition (each region commits locally, the heal "reconciles"). Name the two failures (the intersection's loss and the reconciliation's lie — the conflicting entries from the split regions, both "committed"), and write the two-sentence refusal the 07-05 doctrine dictates.

**Question 3 (the reconciliation):** The Season 07 board's contracts (the assert's refusal of the duplicate, the read's epoch annotation, the fold's lineage) are carried into the replica unchanged. State the reconciliation's shared fields (the board's semantics) and the additions (the certificate, the positions, the anti-entropy's lag), and explain why the additions never contradict the shared.

*(The exam's key, the rubric, and the remediation bank: `assessments/season-08/`.)*

*Chapter 08-03 of the MCP & Agentic AI Engineering Academy's Season 08. The honest notes: the regions are simulated (the logical clock's draws, never the wall-clock sleep); the quorum tolerates the crash fault, not the liar (the Byzantine tolerance is chapters 04/05 — the metadata states the difference). All third-party material cited remains the property of its respective owners.*
