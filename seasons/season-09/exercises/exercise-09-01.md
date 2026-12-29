# Season 09 — Exercise 09-01: The Weather

**Lesson:** `seasons/season-09/lessons/09-01-the-weather.md`
**Lab:** none (the audit chapter — the exercises are the contract's draft)
**Est. total time:** 3–4 hours · **Stack:** Python 3.12, pydantic v2. Offline — the drills' contract is the deliverable. The honest note: the weather is simulated throughout (the harness transfers; the actual production weather remains inherited, named).

---

## Exercise 1: The steady state's draft (75 min)

**Statement:** For the Season 08 project's fleet (`seasons/season-08/season-project/fleet-team-regional/`), write the drill's step 1: the steady state's definition — the measurable outputs at rest (the doctrine's numbers), the strict fields vs. the toleranced ones, and the capture's form.

**Deliverables:**
1. `steady_state.py` — the `SteadyState` model: the strict fields (the contract: the isolation, the merge's number — asserted exact), the toleranced fields (the latency's numbers within the budgeted bound — the noise's honest home), the `capture(run)` function (the fleet's run → the fields).
2. `test_steady_state.py` — the control run's capture (the fleet at rest): every strict field green, every tolerance within the bound — the baseline the drills will compare.

**Assertions:**
- The strict fields include: `goal_completes`, `isolation_violations == 0`, `chain_merge_disagreements == 0`.
- The toleranced fields include: `false_timeout_rate == 0.0` (the budget's cardinal), `logical_ms <= the budget line` (the observed-vs-budgeted).
- The capture is the *run's summary* (the `TeamResult`'s own fields) — never the internals' survey (the method's step 1: the measurable output).

---

## Exercise 2: The catalogue's audit (60 min)

**Statement:** The lesson's §4.1 four classes, mapped to the Season 08 coverage: for each class's shapes, state what the S08 battery scripted (the covered) and what it did not (the gap — the drill harness's work items).

**Deliverables:**
1. `coverage.md` — the four classes' table: the shape, the S08 coverage (the test's name or "NOT SCRIPTED"), and the gap's fleet-level risk (what the unscripted shape would do).

**Assertions:**
- The partition class's gaps include at least: **the flap** (the idempotence's stress — never run) and **the island** (the three-body — the two-body is the special case).
- The loss class's gaps include: **the burst** (the clustered drops — the dedupe's TTL test) and **the asymmetry** (the response's death alone).
- The clock class's gap: **the skew** (the reporting's tolerance — never tested; the causal merge is immune, the windows are not).

---

## Exercise 3: The budget's receipt, by hand (60 min)

**Statement:** The lossy link's drill, by hand: the drop rate 1% within a 200ms logical burst — compute the receipt *before* the harness automates it.

**Deliverables:**
1. `receipt_by_hand.py` — the arithmetic: the expected drops (the rate × the window's messages), the expected retries (the drops' ladder), the expected dedupe's hits (the duplicates absorbed), the expected overhead (the retries' backoff + the RTT terms — 08-02's headroom arithmetic applied).
2. The comparison's frame: the hand receipt vs. the future harness's receipt (the tolerance ±20% — the tripwire's bound, pre-stated).

**Assertions:**
- The hand receipt's overhead is *derived* (the headroom's term × the expected retry count — the 08-02 arithmetic, not a guess).
- The tolerance is stated *with* the derivation's reasoning (why ±20%: the seeded profile's variance, the burst's clustering).
- No wall-clock sleep anywhere — the arithmetic is the hand's, the harness's preview.

---

## Exercise 4: The chaos method's application (45 min)

**Statement:** The fetched principles (https://principlesofchaos.org/, 2026-12-29) applied to your own fleet: the four steps' walkthrough for ONE catalogue entry (your choice — the slow disk, the flap, or the island), with the honest placement of the *production* principle (the inherited destination).

**Deliverables:**
1. `method_walk.md` — the entry's four steps: the steady state (the fields, quoted from exercise 1), the hypothesis (the refutable form, pre-stated), the inject (the parameters), the disproof (the comparison's assertion) — and the advanced principles' placement (the blast radius's bound, the automation's form, the production preference's honest statement).

**Assertions:**
- The hypothesis is *refutable* (the steady state's fields named — "survives" means the fields hold, not "seems fine").
- The production principle is placed honestly: the academy's drills run on the deterministic harness; the production's traffic is the practice's full form — the *inherited destination*, stated.

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the steady state) | 30 | the strict/toleranced split; the outputs, not the internals |
| 2 (the coverage) | 25 | the flap and the island named; the risks concrete |
| 3 (the receipt) | 25 | the derivation, never the guess; the tolerance's reasoning |
| 4 (the method) | 20 | the refutable hypothesis; the production's honest placement |

**Total: 100 · Pass ≥ 80.**
