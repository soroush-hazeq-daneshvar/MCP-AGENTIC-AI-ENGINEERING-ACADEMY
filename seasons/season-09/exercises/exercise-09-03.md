# Season 09 — Exercise 09-03: The Failure Catalogue

**Lesson:** `seasons/season-09/lessons/09-03-the-failure-catalogue.md`
**Lab:** `labs/season-09/lab-09-03-failure-catalogue.ipynb`
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic.

---

## Exercise 1: The entries' authorship (75 min)

**Statement:** The eight entries (the four classes' shapes) as the *complete* specifications — the parameters, the watched, the tolerance, the tripwire's bound, and the **expected** finding (the hypothesis stated per shape, before the run).

**Deliverables:**
1. `catalogue.py` — the `CatalogueEntry` model + the eight entries: `loss/baseline-0.01`, `loss/burst-1pct-200ms`, `loss/asymmetric-ack`, `partition/clean`, `partition/flap-3x`, `partition/degraded-10pct`, `partition/island-3body`, `latency/slow-disk-3x` — each with the `expected` field (the finding's form, pre-stated).
2. `test_catalogue.py` — the entries' invariants: every entry has the parameters, the watched fields, the tolerance, the bound, the expected; the fast set (4) vs. the sweep's set (the rest) — the schedule's split.

**Assertions:**
- Every `expected` is *refutable* (the pass's form or the finding's form — never "see what happens").
- The flap's entry watches the `fleet_restart_count` (the idempotence: "== 1 through three flaps") and the island's declares the *degraded* pass (the honest availability).

---

## Exercise 2: The flap's drill (75 min)

**Statement:** The heal-and-break, three times: the partition's schedule (the seeded times), the anti-entropy's three runs, the idempotence's watched fields — and the *first-run trust's* counterfactual.

**Deliverables:**
1. `flap_drill.py` — the drill's runner: the schedule `[(0, cut), (150, heal), (300, cut), (450, heal)]` (the logical clock), the three catch-up runs, the positions' watch.
2. `test_flap.py` — the two parts:
   - **The honest run:** the positions stable across the three catch-ups (the dedupe: the same write, the same position), the merge's number 0, the count 1.
   - **The counterfactual:** the idempotence's bug injected (the suffix's re-append — the doubled position), the tripwire's cascade check fires (the cross-class: the merge's number moved), the abort recorded — then the fix (the write-ID's map at the suffix's path), the re-run's pass.

**Assertions:**
- The honest run's *three* catch-ups all verify (the first-run trust would have tested only the first).
- The counterfactual's abort is the *finding* (the calibration or the machinery, named) — never the silent failure.

---

## Exercise 3: The island's arithmetic (60 min)

**Statement:** The three-body partition: singapore isolated from both — the island's writes (the minority's typed refusals), the reads (the local fold, the staleness bounded), and the heal (the longest catch-up).

**Deliverables:**
1. `island_drill.py` — the reachability's map (the per-direction sets — the two-body cut's generalization), the drill's runner (the island's window, the heal's suffix).
2. `test_island.py` — the island's *declared* pass: the writes refused (the typed count — "1/2 ACKs"), the reads served (the fold's view, the epoch's annotation), the heal's lag (the suffix's length — the longest), the steady state's *degraded* form (the goal completes — the entry's declared pass, honestly).

**Assertions:**
- The island's refusal count is *recorded* (the typed failures — the honest availability, itemized).
- The heal's suffix covers *both* regions' writes (the length — the two-body's doubled) — the anti-entropy's longest run, the receipt's item.

---

## Exercise 4: The extension's protocol (45 min)

**Statement:** The production's postmortem → the new entry: the incident's numbers (a 45-second BGP burst at 3% drops, two false restarts) → the entry authored, the sweep's run, the receipt's audit.

**Deliverables:**
1. `extension.py` — the protocol's walk: the `author_entry(report_numbers)` (the parameters extracted, the expected stated — which *two* calibrations does the report implicate?), the sweep's registration, the receipt's audit (the budget's re-derivation).
2. `test_extension.py` — the walk: the new entry (`loss/burst-3pct-45s`), the sweep's run (the receipt: the retries at the 3% rate), the two budgets' re-derivations (the dedupe's window and the bands' tolerance — the report's two findings, closed).

**Assertions:**
- The entry's provenance cites the source report's digest (the extension's integrity — the forged report's defense).
- The two calibrations are named (the dedupe's TTL vs. the burst's rate; the bands' tolerance vs. the inflation's bound) — the report's findings, mapped to the budget's terms.

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the entries) | 25 | the refutable expected; the declared degraded passes |
| 2 (the flap) | 30 | the three runs; the counterfactual's abort |
| 3 (the island) | 25 | the typed refusals; the longest heal |
| 4 (the extension) | 20 | the provenance's digest; the two calibrations |

**Total: 100 · Pass ≥ 80.**
