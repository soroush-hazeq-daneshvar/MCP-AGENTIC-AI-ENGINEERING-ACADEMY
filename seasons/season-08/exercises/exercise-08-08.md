# Season 08 — Exercise 08-08: The Weights Question

**Lesson:** `seasons/season-08/lessons/08-08-the-weights-question.md`
**Lab:** `labs/season-08/lab-08-08-the-weights-question.ipynb`
**Est. total time:** 3–4 hours · **Stack:** Python 3.12, pydantic v2. Offline, deterministic. No PyTorch, no numpy — the policy is the deliverable.

---

## Exercise 1: The card's build (60 min)

**Statement:** Write the season's own tiny model's card — *before* the model exists (the order's discipline: the review's substitute, written first):

**Deliverables:**
1. `card.py` — the `ModelCard` (the lesson's §9 form): the model name (`regional-triage-mlp-0.1`), the intended use (the triage score's seat, the synthetic scope), the `DataSummary` (the synthetic trajectories' provenance: the seeded functions, the curated count, the filters, the excluded — the honest denominator), the eval's placeholders (the families' fields, to be filled by chapter 09's training), the known limits (the 65 parameters, the synthetic data, the scale's honesty).
2. `test_card.py` — the completeness checks: every field present, the limits non-empty (the card without limits is the marketing), the data's summary carrying the filters.

**Assertions:**
- The card's `known_limits` names **at least three** (the tiny scale, the synthetic data, the constraint's line) — the honesty's floor.
- The data's summary states the *excluded* count alongside the curated (the denominator's honesty — the "50k trajectories" without the exclusions is the count's lie, pre-empted).
- The intended use is *narrow* (the triage's seat, the regional fleet — not "general improvement").

---

## Exercise 2: The trade's table (45 min)

**Statement:** The lesson's §4.4 comparison, applied to *your* fleet's context: the config's ceiling audit (where the 07-10 loop has done its work — the knobs' reached limits), the behavior's gap (the tasks the knobs cannot close), and the governance's maturity checklist.

**Deliverables:**
1. `trade.md` — the filled table:
   - **The ceiling:** three knobs the policy-space learning has already optimized (each with its measured gain — the 07-10 loop's real work).
   - **The gap:** one behavior the knobs cannot close (the diagnosis's pattern that no threshold reaches — the weights' would-be case, stated concretely).
   - **The maturity checklist:** the card (built? — exercise 1), the pin (the four elements — designed?), the gate (the three legs — designed?), the rollback (the artifact — planned?).
   - **The decision:** the two-liner (what you would do, what the decision's audit requires).

**Assertions:**
- The ceiling's knobs are *measured* (the gain's number, not the adjective).
- The gap is *concrete* (the pattern's example, the knob's failure — the weights' case made or refuted).
- The decision names the *audit's* requirement (the governance's prerequisites) — not just the want.

---

## Exercise 3: The poisoning's filter-check (45 min)

**Statement:** The curation's rails against the poisoning shapes (the lesson's §12): the three poisoned trajectories' forms (the lucky, the escalation-heavy "success," the unreproducible "win"), each run against the 07-10 filters — the pass/fail matrix, the card's claims' cross-check.

**Deliverables:**
1. `poison_check.py` — the three shapes' fixtures (the seeded forms) + the curation's filters (the four rails, from the 07-10 anchor).
2. `test_poison.py` — the matrix: each shape × each filter — the exclusion's verdict + the one-line reason; and the card's cross-check: the mis-described card's summary (the count that includes the excluded) vs. the store's re-run — the discrepancy's catch.

**Assertions:**
- Each poisoning shape is excluded by **at least one named filter** (the lucky → the shape check; the escalation-heavy → the never-the-lucky's judgment call, reasoned; the unreproducible → the fixture's determinism check).
- The card's lie is *caught by the join* (the claimed count vs. the store's curated count — the two-record doctrine, applied to the governance's own artifact).
- The filters' reasons are stated per shape — the poisoning's *anatomy* (which rail catches which attack).

---

## Exercise 4: The supply chain's depth walk (30 min)

**Statement:** The lesson's §4.2 depth ranking, made concrete: the four layers' artifacts (the config knob, the learned knob, the vendor's card, the weights) — each with its review's form (the diff's readability), its provenance's record, and its rollback's cost — the table, filled from the season's own machinery.

**Deliverables:**
1. `depth.md` — the four-row table + the one-paragraph summary: where the review goes blind (the weights' row) and what the card buys (the diff's proxy — the review's reconstruction).

**Assertions:**
- Each row cites the season's *actual* machinery (the 07-10 change's record; the 07-07 pin; the 08-08 card) — not the hypothetical.
- The weights' row states the **three blindnesses** (the diff's unreadability, the lineage's diffusion, the blast radius's totality) — each named.

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the card) | 30 | the limits' floor; the denominator's honesty |
| 2 (the trade) | 30 | the measured ceiling; the concrete gap |
| 3 (the poisoning) | 25 | the matrix's reasons; the card's lie caught |
| 4 (the depth) | 15 | the season's own machinery cited |

**Total: 100 · Pass ≥ 80.**
