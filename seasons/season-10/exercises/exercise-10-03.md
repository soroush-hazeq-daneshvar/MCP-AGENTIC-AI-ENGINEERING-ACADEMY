# Season 10 — Exercise 10-03: The Recorded Weather

**Lesson:** `seasons/season-10/lessons/10-03-the-recorded-weather.md`
**Lab:** `labs/season-10/lab-10-03-recorded-weather.ipynb`
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic. The honest note: the traces are synthesized (the "fixture-recorded" label, riding the data — never "production-recorded").

---

## Exercise 1: The trace's build (75 min)

**Statement:** The three forms (the latency, the drop, the heal) with the generator (the seeded functions, the profile's shape) and the digest (the trace's own pin).

**Deliverables:**
1. `trace.py` — the `LatencyTrace`, `DropTrace`, `HealTrace` (each with the `source` [the honest label] and the `digest` [the pin]); the `generate_*` functions (the seeded — the same seed → the same trace).
2. `test_trace.py` — the generation's k-form (the identical digests across the runs), the labels' presence (the "fixture-recorded" form).

**Assertions:**
- The drop trace's *clustering* (the concentrated windows — the burst's actual shape, never the average's spread).
- The generator's seed is namespaced (the isolated `Random(seed)` — the global state's absence).

---

## Exercise 2: The replay adapter and the fidelity's comparison (75 min)

**Statement:** The trace-driven inject (the recorded values honored) and the two-rung comparison: the same entry, the seeded profile vs. the recorded trace — the findings' *agreement* (never the receipts' identity).

**Deliverables:**
1. `replay.py` — the `ReplayInject` (the cursor, the recorded values, the trace's tail's honest fallback); the `compare_rungs(entry)` (the seeded run vs. the recorded run: the findings' comparison's receipt).
2. `test_replay.py` — the three: the replay's determinism (the same trace → the identical findings — the k-form's perfect form), the comparison's receipt (the findings agree; the receipts' numbers differ *as expected* — the cause named), the conflation's anti-case (the identity assertion *fails* by design — the comparison's own subject).

**Assertions:**
- The comparison's receipt names the difference's cause (the sampling vs. the recording — the clustering).
- The identity's anti-case is *demonstrated* (the receipts' difference asserted — the wrong assertion's own catch).

---

## Exercise 3: The tamper's catch (45 min)

**Statement:** The trace's supply chain: the "improved" trace (the drops' counts reduced — the drill's findings "cleaned") caught by the digest's verification.

**Deliverables:**
1. `test_tamper.py` — the tampered trace's case: the digest's mismatch (the refusal named — the "the trace's integrity's breach"), the drill's halt, and the honest trace's re-run (the pin's match — the pipeline's continuation).

**Assertions:**
- The tamper's catch fires *before* the drill (the verification's placement — the inject's own gate).
- The refusal names both digests (the current and the pinned).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the trace) | 30 | the clustering; the namespaced seed |
| 2 (the comparison) | 35 | the agreement + the named difference; the identity's anti-case |
| 3 (the tamper) | 35 | the pre-drill verification; the named digests |

**Total: 100 · Pass ≥ 80.**
