# Season 09 — Exercise 09-11: The Production Fleet, End to End

**Lesson:** `seasons/season-09/lessons/09-11-the-production-fleet-end-to-end.md`
**Lab:** `labs/season-09/lab-09-11-production-team.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic — the composed game-day consumes the season's modules. The honest note: the harnesses are the inheritance — the actual weather/adversary/law/scale remain the production's own.

---

## Exercise 1: The composition's build (90 min)

**Statement:** The four modules' wiring — the *one* fleet, the layers' reuse (the drill's receipt feeding the dispute's carve-out; the red team's ledger feeding the calendar) — the game-day's runner.

**Deliverables:**
1. `composition.py` — the `OperationalTeam` (the S08 `RegionalTeam` + the weather, the threat, the contracts, the serving, the runbook modules — the composition's wiring) + the `run_game_day()` (the four phases' orchestration, each phase's records appended to the game-day's chain).
2. `test_composition.py` — the **layers' reuse** asserted (the dispute's query *cites* the drill's receipt — the carve-out's basis; the attribution *cites* the red team's observed costs — the non-duplication, machine-checked) and the **one-story** property (the game-day's merge — the single rendering from the chains).

**Assertions:**
- The phases run on the *one* fleet instance (the silos' anti-pattern absent — the reuse is the composition's proof).
- The receipt's reuse is asserted (the query's evidence field resolves to the drill's record).

---

## Exercise 2: The reconciliation's two lists (75 min)

**Statement:** The thesis, operational edition: the shared fields (the S08 semantics — held through the four phases) and the operations' additions (the four assignments' fields — green).

**Deliverables:**
1. `test_reconciliation.py` — the two lists' assertions:
   - **The shared fields:** the termination, the delegations, the cause, the report, the count, the false-timeout (0 — *through the weather*), the liar's exclusion, the isolation's 0, the merge's 0, the pin's verification — each compared to the S08 baseline's semantics.
   - **The additions:** the drill pass rate (≥ 0.85, the findings' closures), the attacks blocked (3), the over-budget refusals (≥ 1), the SLA's windows held, the swap's rollback drilled (with the timings).
2. The reconciliation's verdict (the two lists' summary — the thesis's sentence).

**Assertions:**
- No tolerance on either list (the exact-match on the shared; the green's assertion on the additions — the half-assertion is the half-truth).
- The false-timeout's 0 is asserted *through the four phases* (the weather, the attack, the dispute, the swap — the operational load).

---

## Exercise 3: The composed failure's drill (60 min)

**Statement:** The scenario 1's walk: the swap's candidate passes the gate but the *live* predictions degrade (the eval's fixture narrower than the traffic's features) — the doctrine's fields catch it, the rollback executes, the finding closes (the eval's fixture widened, the gate's leg strengthened), the *next* candidate gated by the stronger leg.

**Deliverables:**
1. `test_composed_failure.py` — the walk's four beats:
   - **The catch:** the display's red field (the doctrine's numbers — the composed forward's degradation).
   - **The rollback:** the previous pin's switch, the timings, the fleet never stopped.
   - **The closure:** the eval's fixture widened (the gate's leg — the finding's fix).
   - **The re-gate:** the *next* candidate under the stronger leg (the same adapter, the wider fixture — the legs' verdict).

**Assertions:**
- The failure is caught in the *drill* (the composed run's value — the gap found in the rehearsal, never the production).
- The closure's record links the finding to the fix (the two-record doctrine, composed edition).

---

## Exercise 4: The commands' contracts (45 min)

**Statement:** The three commands' deliverables, exercised and read as the reviewer: the test's *seven* branches (the 07-09 core, the 08 three, the 09 three — the battery before the eval), the demo's derivation (every line the records' walk), the eval's operations' blocks.

**Deliverables:**
1. `test_commands.py` — the three:
   - **`test`:** the seven branches green, the order (the battery before the eval) asserted by the runner's log.
   - **`demo`:** the four phases' rendering — each line's derivation asserted (the records' correspondence).
   - **`eval`:** the four operations' blocks + the doctrine's lines (the seven metrics) — the numbers, displayed and asserted.
2. `review.md` — the reviewer's one page: the seeded spot-check's five questions (from the checklist v4's thirty), the artifacts' locations, the verdicts.

**Assertions:**
- The demo's fidelity is machine-checked (the rendering's lines correspond to the chains' records).
- The doctrine's seven metrics are the suite's assertions *and* the eval's display (the claims with the proofs, per run).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the composition) | 30 | the one fleet; the reuse asserted |
| 2 (the reconciliation) | 30 | both lists exact; the 0 through the phases |
| 3 (the composed failure) | 25 | the catch, the rollback, the closure, the re-gate |
| 4 (the commands) | 15 | the seven branches; the demo's derivation |

**Total: 100 · Pass ≥ 80.**
