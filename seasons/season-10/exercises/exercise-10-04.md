# Season 10 — Exercise 10-04: The Incident Ingestion

**Lesson:** `seasons/season-10/lessons/10-04-the-incident-ingestion.md`
**Lab:** `labs/season-10/lab-10-04-incident-ingestion.ipynb`
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic. The honest note: the fixture incidents (the synthesized reports — the honest labels); the pipeline prepares the gate's inputs — the review is the gate.

---

## Exercise 1: The pipeline's build (90 min)

**Statement:** The three stages: the parse + the validation (the two-record cross-check), the entry's authoring (the 09-03 form, mechanized), the re-pricing's trigger.

**Deliverables:**
1. `pipeline.py` — the `IncidentReport` (the fixture schema), the `parse(report, telemetry)` (the validation's cross-check — the tolerance stated), the `author_entry(parsed)` (the parameters, the expected, the provenance's digest), the `trigger_repricing(parsed)`.
2. `test_pipeline.py` — the fixture incident's full walk (the report → the entry → the gate's preparation), the *forged* report's catch (the claimed rate vs. the telemetry's — the named refusal, the halt).

**Assertions:**
- The validation's tolerance is *stated* in the code (the 10% band — the honest report's noise, never the forgery's license).
- The entry's provenance cites the report's digest (the entry's own supply chain).

---

## Exercise 2: The gate's defense (60 min)

**Statement:** The bypass's anti-case: the "fully automated extension" (the report → the entry → the catalogue, no review) — the refusal, and the pipeline's honest form (the preparation, never the decision).

**Deliverables:**
1. `test_gate.py` — the two: the *bypass's* case (the entry added directly — the gate's absence caught by the metadata's form: the entry without the scenario's green), and the honest form (the pipeline's output is the *gate's preparation* — the entry, the trace, the scenario's draft; the review's decision).

**Assertions:**
- The bypass's catch: the catalogue's entry *without* the four-part scenario's record — the metadata's own honesty (the ungated addition).
- The honest form's output is the *preparation* (the three artifacts — the entry, the trace, the draft — never the catalogue's mutation).

---

## Exercise 3: The closure's quality (60 min)

**Statement:** The PostScore's form: the two closures (the empty "fixed" vs. the content-full) — the quality's verdict, and the empty closure's own finding.

**Deliverables:**
1. `closure.py` — the `track_closure(entry, fix, verification)` (the lifecycle's record: the open → the fixed → the verified; the quality's *content* field).
2. `test_closure.py` — the two closures' verdicts: the empty (the learning's absence — the finding), the content-full (the lesson recorded — the pass).

**Assertions:**
- The empty closure's verdict names the absence (the "the learning's content absent — the PostScore's finding").
- The content-full closure's record carries the *what was learned* (the calibration's drift, the fix's derivation — the specific).

---

## Exercise 4: The intake's checklist (30 min)

**Statement:** The hand-off's second protocol: the first real incident's intake — the inputs (the report's schema, the telemetry, the timeline), the pipeline's run, the review.

**Deliverables:**
1. `intake.md` — the checklist with the fillable fields (the "your postmortem's template: ___", the "your telemetry's source: ___") — the structure delivered.

**Assertions:**
- The inputs' section names the *schema* as the pipeline's contract (the unstructured report is the human's first task — the filling, then the pipeline).
- The review's section is the *gate* (the human's decision — the pipeline's preparation).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the pipeline) | 30 | the stated tolerance; the forged catch |
| 2 (the gate) | 25 | the bypass's catch; the preparation's form |
| 3 (the closure) | 25 | the empty's finding; the content's specificity |
| 4 (the intake) | 20 | the fillable fields; the schema's contract |

**Total: 100 · Pass ≥ 80.**
