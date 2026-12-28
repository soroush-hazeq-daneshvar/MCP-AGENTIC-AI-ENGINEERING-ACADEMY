# Quiz 08-03 — Answer Key

**Season 08 · Chapter 03** · *For instructor use — keep separate from the student files.*

| # | Answer | The rationale |
|---|---|---|
| 1 | **A** | R + W > N: the pigeonhole — two subsets whose sizes sum above N must intersect; the shared replica carries the write to the read. |
| 2 | **B** | W=2 (the majority of 3), R=2: 2+2=4 > 3 — the intersection holds; the commit survives one replica's loss. |
| 3 | **B** | The shared replica acknowledged the write (it is in W) and answered the read (it is in R) — the freshness is arithmetic, not luck. |
| 4 | **B** | Each ACK is a chain entry (durable); the write's record names the replicas and positions (auditable); the re-delivery returns the position (idempotent). |
| 5 | **B** | The refusal is the design working: the lineage stays 1; the availability's dip is the honesty's price — 11 loud failures against one silent fork. |
| 6 | **B** | The three rungs: local (R=1, the region's copy), leader (R=1, the designated), majority (R=2, the intersection's guarantee) — each priced by the matrix. |
| 7 | **A** | The correctness-bearing slots buy the majority's freshness; the build-check is the enforcement — the local read on a hot slot is a bug wearing latency's costume. |
| 8 | **A** | The suffix's links must resolve against the behind replica's chain — the 07-06 merge's discipline, one layer down; the tamper is refused, named. |
| 9 | **B** | The "at most this stale" promise: the in-flight count + the interval's lag — derived, stated, never the "usually fresh". |
| 10 | **A** | The crash quorum trusts the ACK's honesty; the liar's tolerance needs the Byzantine quorums (3f+1, the compared votes) — the metadata keeps the claim straight. |

**Scoring:** 10 questions × 10 points. **Pass ≥ 80.** Remediation: the lesson's §11 (the mistakes — especially the local-board failover) and the lab's partition scenario.
