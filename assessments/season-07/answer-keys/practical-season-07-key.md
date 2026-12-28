# Answer Key — Season 07 Practical

**Season:** 07 — Distributed Agents & Trust Boundaries · **Total:** 100 points · **Pass:** ≥ 80
**Usage:** instructor material — reference implementation outlines and grading checklists per part.

---

## Part 1 — The transport and the delivery (25 pts)

### Task 1 (8 pts) — the codec and the byte-identity

**Reference outline:** the codec per 07-02 §9.1 (encode: canonical JSON + one newline, the length cap; the Decoder: the buffer, the partition loop, `flush_on_close`); the three transports (the pipe wrapping a subprocess's stdio; the loopback TCP accept-loop; the HTTP single endpoint with the header mirror per T4–T6). **The byte-identity test:** one envelope, encoded once, sent through each, the received frames asserted byte-equal to the original.

**Checklist:**
- The three corruptions fail loud AND named (the bytes quoted, the count in the message) — 2 pts
- The partial-frame completion (the mid-frame feed, the next feed completes) — 2 pts
- The byte-identity across all three (the deliberate non-canonical break documented as the finding) — 3 pts
- The HTTP's header validation (the lying `Mcp-Name` → 400 + `HeaderMismatch`) — 1 pt

### Task 2 (9 pts) — the lossy fixture

**Reference outline:** the fixture transport (a list-backed channel with the scripted drop/duplicate/delay by position); the ladder (07-03 §9.2: the seeded backoff, the deadline); the receiver (§9.1: the window with the TTL and the LRU bound, the terminal table, the result cache). **The assertions:** the dropped-then-retried executes once; the concurrent duplicate answers "in-flight"; the ledger itemizes (the retries, the replay); the fleet's count = 1.

**Checklist:**
- The double-delivery resolution (one execution, the replay marked `replayed: true`) — 3 pts
- The concurrent duplicate's "in-flight" (no second handler) — 2 pts
- The ledger's itemization (the retries + the replays, named) — 2 pts
- The fleet's independent count asserted — 2 pts

### Task 3 (8 pts) — the poison replay and the crash window

**Reference outline:** the poison replay: the capture (the wire's recorded bytes), the re-send past the window's TTL (the fixture's clock advanced), the terminal table's defense (the replay or the refusal per the class policy), the count still 1. The crash window: the kill on the fleet-call count (the causal trigger), the intent's tombstone in the chain, the recovery's two-source verdict (the fleet confirms → reconstruct; denies → re-execute), the count 1 in every case.

**Checklist:**
- The capture is byte-real (the recorded frame, not a reconstruction) — 2 pts
- The poison replay's terminal defense (the audit names the table's consultation) — 3 pts
- The crash window's three points (fresh / re-execute / reconstruct) asserted — 3 pts

---

## Part 2 — The distributed board (25 pts)

### Task 4 (8 pts) — the server on the wire

**Reference outline:** the board server per 07-05 §9.1 (the epoch-stamped handlers, the natural idempotence on entry IDs) on the TCP transport; the client (§9.2: the marked projection, the staleness arithmetic). **The assertions:** the epochs advance (1, 2, 3 — the responses' numbers); the causal freshness (the writer's read ≥ its ACK's epoch); the reconstruction (kill, restart, the fold byte-identical, the epoch = the chain's length).

**Checklist:**
- The epoch monotonicity across writes and the restart — 3 pts
- The causal freshness with numbers — 2 pts
- The reconstruction's byte-identity + the chain's verification before serving — 3 pts

### Task 5 (9 pts) — the concurrent supersession

**Reference outline:** two clients (seeded interleaving), both superseding the same predecessor; the mid-state: both current in the fold (the visible conflict); the detector (06-08's fold, client-side) fires the Conflict; the arbitration's entry supersedes both, citing both — the resolution in the lineage.

**Checklist:**
- Both entries land, both current (no silent winner) — 3 pts
- The detector's Conflict on the epoch-annotated view (the reused 06-08 code) — 3 pts
- The resolution's entry in the lineage (citing both) — 3 pts

### Task 6 (8 pts) — the partition and the staleness

**Reference outline:** the loopback pause (the server's fixture pauses on the Nth message — the causal trigger); the client's loud failures (the write's ladder deadline, the read's degradation); the heal (the epoch ping: the true epoch; the staleness: a number; the repair: a read). The staleness policy: the hot slots re-read, the cold proceed — the budget itemized.

**Checklist:**
- The partition's failures are loud and typed (no local boards served anything) — 3 pts
- The one lineage (before/during/after) — 2 pts
- The heal's boring path + the staleness policy's priced choices — 3 pts

---

## Part 3 — The trust boundary (25 pts)

### Task 7 (9 pts) — the vendor deployed

**Reference outline:** the loopback HTTP process (the honest note in the docstring and the report); the card flow (the fetch, the validation against the required skills and the supported schemes, the pin's config write); the mint (the skills → the table → the scopes; the anti-lattice subtracted); the header channel (the bearer in `Authorization`; the payload grep: no identity fields).

**Checklist:**
- The overclaimer's planning-time refusal (the missing skills named) — 2 pts
- The changed card's pin event (both hashes, the re-review demanded) — 2 pts
- The computed mint (the greedy card's unmapped skill: nothing; the derivation trace) — 3 pts
- The payload grep (the A1 rule, enforced by construction) — 2 pts

### Task 8 (8 pts) — the claim walk, the pair

**Reference outline:** the two fixtures (the same message shapes; the claim's content the only difference); the honest twin's path (the price earned at 0.6, the two-record check agrees, the cross-check confirms, the factor rises); the liar's (the alarm, the disagreement, the discount factored); the liar's claim in the board's lineage (priced, visible).

**Checklist:**
- The honest twin's four layers pass (the factor rises — asserted numerically) — 3 pts
- The liar's four layers fire in order (the alarm, the disagreement, the discount) — 3 pts
- The pair's isolation asserted (the same-file, same-shapes discipline) + the priced-not-deleted claim — 2 pts

### Task 9 (8 pts) — the elevation and the join

**Reference outline:** the over-ask (the `input_required` with the reason); the consent's deliverable (the vendor's attestation, the calibration's state, the pattern count); the elevation (the ID, the expiry = the delegation's deadline); the elevated action (the fleet's count: 1); the post-expiry attempt (the 403 at our gate, the reason audited); the forensic query (the four records walked, every link resolving).

**Checklist:**
- The consent's deliverable carries the trust context (the attestation + the calibration + the count) — 2 pts
- The expiry is the delegation's deadline (not a separate guess) — 2 pts
- The post-expiry 403 at OUR gate (per call, audited) — 2 pts
- The join's query answers "who authorized this?" from the records — 2 pts

---

## Part 4 — The battery, integrated (25 pts)

### Task 10 (9 pts) — the delivery and process branches

**Reference outline:** the scenarios on the 07-06 harness (the causal triggers, the seeded spawns): the in-window replay (the honest replay — the receipt, the flag, the count 1); the poison replay (the terminal defense, the refusal or the honest ACK per policy); the crash loop (the death-on-start child, the budget's exhaustion, the one alarm with the history, the degradation); the zombie (the forged beats, the probe's timeout, the restart).

**Checklist:**
- The in-window replay's asserted outcome is the HONEST replay (not a refusal) — 2 pts
- The poison replay's terminal-table defense — 2 pts
- The crash loop's budget + degradation + one alarm — 3 pts
- The zombie's probe (the beats' stream is not liveness) — 2 pts

### Task 11 (8 pts) — the peer branch's crown

**Reference outline:** the lying vendor's full walk on the distributed team: the merged story holds the priced claim (the hop's 0.6), the two-record alarm (the fleet's contradiction), the cross-check's receipt (the disagreement), the ledger's entry (the discount), and the resolution's lineage (the conflict visible, the arbitration citing both). The two-record lie: the vendor's action record vs. the fleet's records (the join fires, the `disagreements` metric alarms, the forensic pair present).

**Checklist:**
- The full walk's five assertions in the merged story — 4 pts
- The two-record lie's join (the metric + the forensic pair) — 4 pts

### Task 12 (8 pts) — the scope and the gate

**Reference outline:** the suite's metadata (the `BatteryScope` model: crash + malicious proven; Byzantine inherited with the note); the README's scope statement (grep-tested — the oversell's guard); the reproducibility gate over the full scenario (k=3, the causal stories equivalent — and the deliberate wall-clock-dependent scenario failing the gate, documented).

**Checklist:**
- The metadata's presence + the README's scope assertion — 3 pts
- The gate's k=3 equivalence on the healthy scenario — 3 pts
- The deliberate flake's failure documented (which divergence, which hidden dependency) — 2 pts

---

## Cross-part quality bar (deductions)

- Wall-clock sleeps for synchronization: −4 per occurrence (the causal triggers are the discipline).
- Standing authority granted to the vendor: −8 (the anti-lattice's violation).
- The liar's claim deleted rather than priced: −4 (the honest-pricing doctrine).
- The honest note absent from a vendor-touching deliverable: −4.
- A model judge in the grading: −8 for that part.

**Overall pass:** ≥ 80. Below 80: route to `assessments/season-07/remediation-season-07.md`, targeted at the failed part's chapter.
