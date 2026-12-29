# Season 08 Architecture — 02: The Quorum and the Tolerated Liar

> Season 08 architecture reference · Companion lessons: 08-03 (the quorums), 08-04 (the model), 08-05 (the build) · The canonical lineage: the quorum reads/writes; the Byzantine Generals (1982); PBFT (1999) · The verified anchor: 2512.17913

## 1. What this document fixes

The season's consensus layers: the **crash-model quorum** (the replicated board, the certificate, the dial, the anti-entropy, the partition's honesty) and the **Byzantine tolerance** (the model, the bound, the two-phase vote, the provable exclusion). Together they answer the boundary's hardest questions — *what is the truth, when the replicas disagree?* and *who is lying, when every local view is consistent?* — as machinery, not vigilance.

## 2. The crash-model quorum (the board, three times)

### 2.1 The intersection's arithmetic

N=3 replicas (one per region), W=2 (the write's majority), R=2 (the fresh read's quorum): W+R=4 > 3 — the pigeonhole's guarantee that the W set and the R set intersect, and the shared replica carries the committed write to the read. The freshness is *arithmetic*: no synchronization beyond the certificate's collection, and it survives any single replica's crash.

### 2.2 The certificate and the dial

The write's certificate: the collected ACKs (each a chain entry — the durable evidence), the positions, the digests — durable, auditable, idempotent. The read's three levels — local (the region's copy, the intra latency), leader (the designated's), majority (the intersection's guarantee) — priced by the matrix's rows, assigned per slot-class in config, and **build-checked** (the hot slots' policy is majority; the decision-bearing staleness is never "local" by accident).

### 2.3 The partition's honesty

The minority's write refuses (the typed failure, the counted record — "1/2 ACKs within the budget"); the majority continues; the heal is the anti-entropy (the suffix's hash verification — the merge's discipline, one layer down) and the retry's dedupe (the write ID's position — the same logical write, committed once). The lineage count stays **1, structurally** — the certificate's requirement converts the partition into the honest unavailability, never the silent divergence.

## 3. The Byzantine tolerance (the liar, outvoted)

### 3.1 The model and the bound

The three fault models as response functions: crash (honest-or-absent), malicious (the consistent lie), Byzantine (the per-observer lie — the audience is an input). The four shapes: the two-faced, the forged ACK, the withholding, the delayed poison. The bound, derived: the honest N−f must outnumber the liars' two faces (2f) — **N ≥ 3f+1**; the season's build: N=4, f=1, the commit at 2f+1=3, the phases at 2.

### 3.2 The two-phase vote

Phase 1 (the votes): each participant's value, bound to its subject by the digest. Phase 2 (the reports): each participant's transcript of what it heard. The comparison: the all-voters' intersection — the consistent core (the honest agreement) and the **exposure** (the two faces, with the reporters — the provable exclusion). The certificate: the core's decision + the exposure's evidence — durable, verifiable, *provable*.

### 3.3 The four shapes' defenses

The two-faced → the phase-2 comparison (the transcripts' contradiction). The forged ACK → the digest's verification (the vote binds the answer to its subject). The withholding → the deadline's completion (the honest 3 commit; the silence bounded and recorded). The delayed poison → the closed certificate (the late vote recorded, not counted — "decided" means decided).

### 3.4 The stack's composition

The raised costs (07-07/08's pricing, the joins, the ceilings) *remain* — they reduce the effective f; the tolerance (the vote) completes despite the liar; the two together are the fleet that is both expensive to attack and complete under attack. The metadata's upgrade — `byzantine` from inherited to proven — is earned by the branch's green, with the unscripted adversary still named.

## 4. What lives where (the chapter map)

The quorum's build and the dial: 08-03. The model, the shapes, the bound, the detection audit: 08-04. The vote, the certificate, the battery's Byzantine branch: 08-05. The battery's geo branch (the partition's scenario): 08-03's exercise and 08-09's project. The vote's composed role (the diagnosis's verdict in the incident): 08-11.
