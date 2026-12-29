# Season 10 — Exercise 10-02: The Live Drill Connector

**Lesson:** `seasons/season-10/lessons/10-02-the-live-drill-connector.md`
**Lab:** `labs/season-10/lab-10-02-live-drill-connector.ipynb`
**Est. total time:** 5–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic — the fixture target, never the real service. The honest note: the connector maps and validates against the double; the real FIS's execution is the production's act.

---

## Exercise 1: The mapping's build (90 min)

**Statement:** The three entries' mappings (the baseline drop, the clean cut, the slow disk) — each field translated and *cited* to the fetched FIS docs: the action (the kind + the duration), the target (the tags — the narrowest selection), the stop condition (the alarm's threshold from the entry's bound).

**Deliverables:**
1. `mapping.py` — the `ConnectorMapping` (the entry_id, the action, the target, the stop_conditions, the citation — the fetched docs' concept, quoted); the `translate(entry)` (the pure function: no side effects).
2. `test_mapping.py` — the three mappings' invariants: every field present, every citation resolving (the fetched page's concept named), the target's *narrowness* (the specific path, never the account-wide wildcard).

**Assertions:**
- The citation quotes the FIS's own words (the "it contains the actions, targets, and stop conditions").
- The stop condition's threshold is *derived* from the entry's `tripwire_bound_pct` (the translation's arithmetic, shown).
- The flap's *gap* is named (the scheduled repetition — the FIS's single-action limitation; the chained-experiments workaround documented).

---

## Exercise 2: The fixture target and the acceptance (75 min)

**Statement:** The adapter's test double: the `FixtureFISTarget` (the template's creation, the experiment's start/stop, the alarm's threshold) — and the acceptance test: the same drill through the connector produces the identical findings.

**Deliverables:**
1. `fixture_target.py` — the double (the FIS's *interface*: the template, the start, the stop-condition check; the recorded rung's execution: the lossy wrapper on the S09 fleet; the honest label riding the output).
2. `test_acceptance.py` — the same entry run *directly* (the S09 harness) and *through the connector* (the fixture target): the findings identical (the method unforked), the label present, the receipt kept (the experiment's log).

**Assertions:**
- The acceptance's three checks: the findings' identity, the surface's declaration (the target named), the label's presence.
- The fixture's *gaps* are named (the FIS's behaviors the double does not model — the state machine, the rollbacks — the hand-off's notes).

---

## Exercise 3: The alarm's translation (60 min)

**Statement:** The tripwires' translation, proven by the abort: the miscalibrated run (the drop rate too high) fires the fixture's stop condition — and the *direct* S09 run with the same miscalibration fires the same tripwire: the translation held through the abort.

**Deliverables:**
1. `test_alarm.py` — the two runs (the connector's stop-condition record vs. the direct tripwire's finding): the *same* finding (the calibration's), the abort's record (the experiment's log — the target's own receipt).

**Assertions:**
- The alarm's threshold is the entry's bound (the translation's arithmetic).
- The abort's record adds the *experiment's log* (the target's own form — the receipt the direct run does not have).

---

## Exercise 4: The hand-off's first checklist (45 min)

**Statement:** The first real drill's protocol, fully fielded: the before (the planning — the target's own recommendation), the drill (the arming, the watching), the after (the receipt, the closure).

**Deliverables:**
1. `checklist.md` — the three sections with the *fillable* fields (the "your FIS account: ___", the "your alarm's name: ___") — the structure delivered, the names the production's own.

**Assertions:**
- Every checklist item has its field (the placeholder — the 10-10 preview).
- The before section cites the FIS's own warning (the pre-production recommendation, quoted).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the mapping) | 30 | the quoted citations; the narrow targets; the flap's gap |
| 2 (the acceptance) | 30 | the identical findings; the named gaps |
| 3 (the alarm) | 25 | the same finding, two surfaces |
| 4 (the checklist) | 15 | the fillable fields; the quoted warning |

**Total: 100 · Pass ≥ 80.**
