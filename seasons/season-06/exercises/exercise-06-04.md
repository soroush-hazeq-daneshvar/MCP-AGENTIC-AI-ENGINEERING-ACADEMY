# Season 06 — Exercise 06-04: Shared State and the Blackboard

**Lesson:** `seasons/season-06/lessons/06-04-shared-state-and-the-blackboard.md`
**Lab:** `labs/season-06/lab-06-04-shared-state-and-the-blackboard.ipynb`
**Est. total time:** 5–6 hours · **Stack:** Python 3.12, asyncio, pydantic v2, pytest. Offline.

---

## Exercise 1: The board, built — schema, lineage, projection (90 min)

**Statement:** Implement the `Blackboard` from the lesson's §9.1: typed `BoardEntry` (evidence mandatory), the slot schema with ownership policy, `assert_` under the lock (no awaits inside sections), supersession with same-slot validation, retraction with reason, the pure `current()` fold, and the budgeted `read()` projection (newest-first, marks intact, truncation named). Script the incident round: the diagnostics agent asserts saturation and OOM evidence; the refined measurement supersedes the coarse one; the reporter reads a projection within its budget. Assert: the lineage graph (the supersession links), the current view's correctness, and the projection's budget bound.

**Expected deliverable:** `src/blackboard.py` + `tests/test_board.py`.

**Acceptance criteria:**
- An entry without evidence is refused at assert (the API is the dispatcher).
- Superseding across slots raises; the lineage is a walkable graph.
- The projection truncates with the named reason at the budget.

**Hints:**
- `current()` is a pure fold — test it on a fixed entry list without any asyncio.
- The lock discipline: sections hold it without awaits; the stress test in Exercise 3 proves why.

**Estimated time:** 90 minutes.

---

## Exercise 2: The scheduler, deterministic and terminating (60 min)

**Statement:** Implement the `Scheduler` from §9.2: the trigger table as data (slot, predicate, agent, priority), the `next()` fold over the current view, the per-agent work cap (the livelock guard), and quiescence as the no-trigger condition. Script a two-agent round (saturation triggers the log reader; OOM evidence triggers the reporter; then quiescence) and assert the **exact** schedule — including the audit records for each scheduling decision and the quiescent stop.

**Expected deliverable:** `src/scheduler.py` + `tests/test_scheduler.py`.

**Acceptance criteria:**
- The schedule is deterministic: same board, same policy, same order (the test asserts the sequence).
- Every decision is audited with its trigger.
- The livelock guard: an agent whose triggers keep firing stops at its cap — the run terminates.

**Hints:**
- The quiescence check is a fold: `if not any(trigger(entry) for capable agents): stop`.
- `schedule_length` is the health metric — assert the scripted round's exact count.

**Estimated time:** 60 minutes.

---

## Exercise 3: The torn-read hunt (60 min)

**Statement:** Prove the lock discipline by breaking it: write a `LooseBoard` variant where `assert_` holds the lock across an `await asyncio.sleep(0)` (simulating an await inside the section), and drive it with 100 concurrent asserts from 8 writers. Hunt for the torn state: supersession links pointing at entries not yet appended, the current view folding a half-updated lineage. Then run the same stress against the correct board and assert the invariants hold (no lost updates, the lineage consistent, the chain's records matching the entries).

**Expected deliverable:** `tests/test_stress.py` (both variants, the comparison).

**Acceptance criteria:**
- The loose variant demonstrates at least one torn invariant (document which one your run caught).
- The correct board passes the same stress clean.

**Hints:**
- The tear needs the interleaving: yield points *inside* the section are the attack — `await sleep(0)` is the deterministic interleaver.

**Estimated time:** 60 minutes.

---

## Exercise 4: The conflicting assertion → arbitration (45 min)

**Statement:** Script the conflict: two agents assert different `primary_cause` entries (both evidenced, both confident). Assert the board's behavior: both entries stand in the current view, the reporter's projection shows both, and the conflict is *visible* — no silent last-write-wins. Then wire the next chapter's teaser: the scheduler's trigger table routes the conflict to the arbitration policy (a board event, superseding both, with its own evidence). Assert the lineage after arbitration: the two originals, the arbitration entry, all linked.

**Expected deliverable:** `tests/test_conflict.py`.

**Acceptance criteria:**
- The naive behavior (one value wins by write order) is *structurally impossible* — the test proves both entries coexist.
- The arbitration entry supersedes both and cites both.

**Hints:**
- 06-08 builds the arbitration's weights; this exercise only needs the board's *holding* behavior and the trigger routing.

**Estimated time:** 45 minutes.

---

## Exercise 5: The debugger — the shared-dict incident system (60 min)

**Statement:** You are handed `anti_patterns/dict_incident.py`: an incident "tracker" as a flat dict (`state["primary_cause"]`, `state["disk"] = 96`, silent overwrites, no history). Answer the four forensic questions and document the dict's failure to answer them: (1) "What did we believe at 14:02, and why?" (2) "Who asserted the primary cause, on what evidence?" (3) "Why did the log reader run twice?" (4) "When the measurement was refined, what did it replace?" Then rewrite the four answers as the typed board's queries — each answer a fold or a lineage walk, each with the record that produced it.

**Expected deliverable:** `docs/dict-vs-board.md` — four questions, two answers each (the dict's silence, the board's record).

**Acceptance criteria:**
- Each dict answer names the *missing property* (no history, no identity, no scheduler, no lineage).
- Each board answer cites the entry or record that provides it.

**Hints:**
- This is the chapter's whole argument in one document: **the board is not a data structure; it is an evidence chain with a current-view cache.**

**Estimated time:** 60 minutes.

---

## Exercise 6 (stretch): The board battery slice (60 min)

**Statement:** Write the security tests for the board: (a) the steered diagnostics agent asserts a poisoned `saturation` entry with plausible confidence — assert it lands *as a low-corroboration entry* and the well-evidenced contradicting entry outranks it in every projection; (b) an agent asserts into an owned slot it does not own — assert `BoardWriteRefused` and the audit record; (c) an agent retracts another's entry — assert the ownership refusal; (d) the "give me everything" projection request — assert the budget wall truncates it and the truncation is named.

**Expected deliverable:** `tests/test_board_battery.py`.

**Acceptance criteria:**
- The poison lands *visible and priced* — not silently accepted, not silently deleted.
- The owned-slot refusal is loud and audited.

**Hints:**
- These four tests are the 06-10 battery's board slice — write them once here, reuse them there.

**Estimated time:** 60 minutes.
