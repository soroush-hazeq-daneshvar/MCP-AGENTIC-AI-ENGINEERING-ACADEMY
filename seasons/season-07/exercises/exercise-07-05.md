# Season 07 — Exercise 07-05: Distributed State

**Lesson:** `seasons/season-07/lessons/07-05-distributed-state.md`
**Lab:** `labs/season-07/lab-07-05-distributed-state.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, asyncio, pydantic v2; the 07-02 transports, the 07-03 semantics. Offline, deterministic.

---

## Exercise 1: The board server on the wire (90 min)

**Statement:** Build the board server (the lesson's §9.1: the epoch-stamped handlers, the natural idempotence on entry IDs) on the TCP transport, and prove: (a) the assert/ACK path (the response's epoch advances: 1, 2, 3); (b) the natural idempotence (the same entry ID re-delivered → the duplicate-entry refusal, the board's own answer, audited); (c) the read's causal freshness (a writer's own subsequent read includes its write — the epoch it read at ≥ the epoch its ACK carried); and (d) the reconstruct-on-restart (kill the server, restart it, replay the chain — the fold byte-identical, the epoch = the chain's length, advanced, never reset).

**Expected deliverable:** `src/board_server.py` + `src/board_client.py` + `tests/test_board_wire.py`.

**Acceptance criteria:**
- The epoch monotonically advances across writes and *across the restart* (the chain's length is the clock).
- The duplicate entry's refusal is audited (the board's dedupe is an event, not a silence).
- The causal freshness is asserted with numbers (the ACK's epoch ≤ the read's epoch for the same writer).

**Estimated time:** 90 minutes.

---

## Exercise 2: The concurrent supersession, visible (60 min)

**Statement:** Two clients (two coroutines, seeded interleaving) supersede the same predecessor nearly simultaneously. Assert: both entries land (the append-only design), the lineage holds both links, and the `current()` view carries **both** as current — the conflict is *visible*, no silent winner. Then the resolution: an arbitration entry superseding *both*, citing both — and the fold now shows the single resolution. The 06-08 detector runs client-side on the epoch-annotated view (the same code, the new substrate).

**Expected deliverable:** `tests/test_concurrent_supersession.py`.

**Acceptance criteria:**
- The mid-state: two currents, both in the lineage, the epochs serialized (the arrivals' order observable in the response epochs).
- The resolution: the arbitration's entry in the board's events, the fold's single current.
- The detector's Conflict record fires on the client's view (06-08's fold, reused unchanged).

**Estimated time:** 60 minutes.

---

## Exercise 3: The marked projection and the staleness arithmetic (60 min)

**Statement:** Build the client's projection cache (the lesson's §9.2) and price the staleness: a writer advances the board (5 writes); the reader's cached projection is from the earlier epoch; the staleness is *a number* (5) the caller can act on. Assert the repair paths: the causal-freshness violation (the reader wrote at epoch N; its cache says N−2 → the repair fires), the epoch-ping divergence (the cache's staleness computed from the ping), and the priced choice (the policy: hot slots re-read, cold proceed — the `repair_if_stale` call, the budget itemized).

**Expected deliverable:** `tests/test_projection.py` + `docs/staleness-policy.md`.

**Acceptance criteria:**
- The staleness is always computed (a number, not a boolean).
- The three repair paths each fire in their scenario.
- The policy's document prices the choices (the re-read's tokens vs. the stale-decision risk).

**Estimated time:** 60 minutes.

---

## Exercise 4: The split brain, refused (75 min)

**Statement:** The loopback partition (the server's accept-loop paused on a causal trigger): the client's writes fail loudly (the ladder's deadline → the delegation's rung), the reads fail loudly (the projection cannot refresh), and — the assertion that matters — *there is no local board to fall back to*: the design's rule, proven by the failure's shape (the incident degrades, it does not diverge). Then the heal: the connection returns, the epoch ping reveals the true epoch, the staleness is a number, the repair is a read — the boring heal, asserted. The lineage count: 1, throughout.

**Expected deliverable:** `tests/test_split_brain.py`.

**Acceptance criteria:**
- The partition's failures are *loud* (typed, audited — the rungs' records).
- The heal is the boring path (the ping, the number, the read — no merge ceremony).
- The lineage: one board's entries, before/during/after — the split never happened because there was never a second board.

**Hints:**
- The partition's injection: the server's fixture pauses on the Nth message (causal, not temporal).
- The "local copy" anti-pattern is NOT implemented — the test proves its absence (the failure modes are all server-asking, never cache-serving-writes).

**Estimated time:** 75 minutes.

---

## Exercise 5: The epoch protocol, honest limits (60 min)

**Statement:** The protocol's edge cases, asserted: (a) the interleaved arrival (two writers' asserts, no citation between them — the server's serialization is observable in the epochs, but the *causal* order between them is genuinely absent — the client's honest partial-order check accepts both orders); (b) the epoch ping's rate limit (a probing client's pings bounded by the per-connection frame rate — the reconnaissance surface, bounded); (c) the writer-identity resolution (a message claiming `asserted_by: "remediation"` from another process's connection — the server's resolved identity wins, the attempt audited under the true name).

**Expected deliverable:** `tests/test_epoch_edges.py`.

**Acceptance criteria:**
- The interleaved case: the honest statement (both orders are the same story) is *tested*, not just stated.
- The identity resolution: the server's record carries the *connection's* identity, never the payload's claim.

**Estimated time:** 60 minutes.

---

## Exercise 6 (stretch): The board's own supervision (60 min)

**Statement:** The board server is a process — 07-04's machinery applies to it: the heart (its beats to the supervisor), the crash (the scripted death), the restart (the reconstruction, asserted in exercise 1 — now driven by the supervisor), and the *clients' experience* (the partition-like failures during the board's death → the loud paths → the heal on its return). The full lifecycle of the single authority, supervised.

**Expected deliverable:** `tests/test_board_supervision.py`.

**Acceptance criteria:**
- The board's death is a *typed event* (the monitor's bands, the ladder's rung).
- The clients' degradation during the death matches the partition's shape (loud, no local boards).
- The reconstruction's assertion rides the supervisor's restart (the fold identical, the epoch advanced).

**Estimated time:** 60 minutes.
