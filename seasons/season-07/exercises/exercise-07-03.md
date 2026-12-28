# Season 07 — Exercise 07-03: Delivery Semantics

**Lesson:** `seasons/season-07/lessons/07-03-delivery-semantics.md`
**Lab:** `labs/season-07/lab-07-03-delivery-semantics.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, asyncio, pydantic v2, pytest; the 07-02 transports. Offline, deterministic.

---

## Exercise 1: The idempotent restructure (60 min)

**Statement:** Take three naive handlers and restructure each into an idempotent one, naming its effect key: (a) the board assert (natural idempotence — the entry ID; the re-delivery is the duplicate-entry refusal); (b) the fleet restart call (constructed idempotence — the delegation ID; the check-then-replay structure); (c) the human escalation (the conflict ID; the re-delivery replays the batched receipt). For each: the before (the naive code), the after (the keyed structure), and the test that proves it (deliver twice, assert one effect, the fleet's/board's/human's independent count).

**Expected deliverable:** `src/idempotent.py` (the three restructures) + `tests/test_idempotent.py`.

**Acceptance criteria:**
- Each handler's effect key is named in a docstring.
- Each test's assertion is on the *independent* count (the board's entries, the fleet's writes, the queue's deliveries) — not on the handler's return value.

**Estimated time:** 60 minutes.

---

## Exercise 2: The three-layer receiver on a lossy transport (90 min)

**Statement:** Build the full receiver (the lesson's §9.1: the window, the terminal table, the result cache) and drive it through a scripted lossy/duplicating transport: a fixture transport that (seeded) drops the first send, duplicates the second, and delays the third. The sender's ladder (§9.2) rides the fixture; the assertions are causal: one execution, the replays counted, the in-flight answer for the concurrent duplicate, and the fleet's independent count = 1 across all deliveries.

**Expected deliverable:** `src/idempotent.py` (extended) + `src/ladder.py` + `tests/test_delivery.py`.

**Acceptance criteria:**
- The dropped-then-retried delivery executes exactly once (the window + the terminal table).
- The concurrent duplicate (the retry racing the slow original) gets "in-flight" — no double-execution.
- The ladder's ledger itemizes: 2 retries, 1 replay (the reliability's cost, named).

**Hints:**
- The fixture transport is a wrapper around a list-backed channel — the drop/duplicate/delay is scripted by position, not by time.
- The terminal table's persistence: a dict that *survives* a simulated receiver restart (the test's next exercise uses it).

**Estimated time:** 90 minutes.

---

## Exercise 3: The crash window — both disciplines, asserted (75 min)

**Statement:** The honest hard case (the lesson's §10.2): a receiver that crashes between the effect and the record. Implement BOTH orderings: (a) execute-then-record (the naive discipline) — crash the receiver mid-window, restart it, re-deliver, and assert the *double execution* (the fleet's count: 2 — the hazard, demonstrated); (b) the write-ahead (the intent record before the effect, the arbiter consulted at recovery) — the same crash, the same restart, and assert the count: 1 (the verdict: reconstruct from the arbiter's confirmation). The two runs, side by side, are the discipline's proof.

**Expected deliverable:** `tests/test_crash_window.py` (both orderings, the counts asserted).

**Acceptance criteria:**
- Ordering (a): the count is 2 — the hazard is *demonstrated*, not asserted in prose.
- Ordering (b): the count is 1, and the recovery's audit shows the intent record + the arbiter's verdict (the reconstruction is an event, visible).
- The docstring states the rule: record-with-effect is correctness, not style.

**Estimated time:** 75 minutes.

---

## Exercise 4: The poison replay, both sides of the window (60 min)

**Statement:** The dedupe's shadow, scripted: capture a valid, successful frame (the restart delegation, ACKed, the fleet's count 1); re-send it (a) inside the window — assert the *honest replay* (the recorded receipt, `replayed: true`, the count still 1 — the machinery working); (b) past the window — assert the terminal table's defense (the replay's verdict, the refusal or the honest replay-ACK per the class policy, the count still 1). The two re-sends together are the two-tables-two-threats doctrine, tested.

**Expected deliverable:** `tests/test_poison_replay.py`.

**Acceptance criteria:**
- The in-window replay is *answered honestly* (the receipt, the flag) — not an error (misclassifying the machinery's normal work).
- The past-window replay consults the *terminal* table (the audit names it) — the window's expiry is the attack's chosen moment, and the defense outlives it.
- The count: 1 across both attacks.

**Estimated time:** 60 minutes.

---

## Exercise 5: The message-class table, completed (45 min)

**Statement:** Complete the table (the lesson's §4.6) for the Season 06 project's actual messages — every message class in `channel.py`, `blackboard.py`, and `consensus.py`, each with: the delivery semantics, the dedupe key (if any), the idempotence form (natural/constructed/n-a), and the one-sentence defense of the row. At least 8 rows.

**Expected deliverable:** `docs/message-classes.md` (the table) + a config-data version (`src/message_classes.py`, the table as pydantic models — the season's config carries it).

**Acceptance criteria:**
- The heartbeats/INFORMs row is at-most-once with the *redundancy* defense (the next beat covers the loss).
- The escalations row's defense names the fatigue risk (a duplicate alarm is 06-10's flood, arrived by accident).
- The ACKs row's dedupe is *at the sender* (the symmetric discipline).

**Estimated time:** 45 minutes.

---

## Exercise 6 (stretch): The symmetric ACK (45 min)

**Statement:** Prove the symmetry: the receiver's dedupe protects the effect; the *sender's* dedupe protects the ladder's termination. Script: the ACK delivered twice (the fixture duplicates it) — assert the ladder terminates once (the second ACK is a no-op at the sender, the ledger records one success); and the ACK dropped then re-sent (the receiver's replay of the receipt) — assert the ladder accepts the replay-ACK (the `replayed` flag read, the ambiguity resolved: the original *did* land).

**Expected deliverable:** `tests/test_ack_symmetry.py`.

**Acceptance criteria:**
- The duplicated ACK does not double-count (the ledger's single entry).
- The replay-ACK terminates the ladder (the flag's meaning: success either way, the audit's distinction).

**Estimated time:** 45 minutes.
