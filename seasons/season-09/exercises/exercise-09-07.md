# Season 09 — Exercise 09-07: The Observability Contract

**Lesson:** `seasons/season-09/lessons/09-07-the-observability-contract.md`
**Lab:** `labs/season-09/lab-09-07-observability-contract.ipynb`
**Est. total time:** 4–5 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic. The honest note: the dashboards are the fixtures' tenants' numbers; the machinery is real; the rendering's seam is the isolation's newest defense — tested.

---

## Exercise 1: The dashboard's build (75 min)

**Statement:** The per-tenant dashboard: the aggregation (the waits, the quota, the refusals, the chargeback) from the *tenant's own* ledgers — the provenance's paths cited, the digest's pin, the rendering's emptiness test.

**Deliverables:**
1. `dashboard.py` — the `TenantDashboard.render(tenant, ledgers)`: the waits' percentiles (the queue's window's ticks), the quota's use, the refusals' count, the chargeback's join — every field with the *record's citation*; the digest (the snapshot's pin).
2. `test_dashboard.py` — the two:
   - **The provenance's path:** the number → the ledger → the chain (the drill-down asserted — the tenant's re-derivation matches the dashboard's number).
   - **The rendering's seam:** the aggregation's bug injected (the waits' percentile computed over *both* tenants' ticks — the namespace's predicate missing): the emptiness test *fires*; the fix (the predicate at the aggregation's source), the re-pass.

**Assertions:**
- Every field's citation resolves (the record's location — the number's path).
- The rendering's emptiness test is the *same* assertion as the export's (the dashboard is the leak's newest surface).

---

## Exercise 2: The window report's audit (60 min)

**Statement:** The five clauses' loop: the observed vs. the promised, the three branches (held / carve-out / breached), the typed findings, and the *trend's* watch (the margin's history — the breach's leading indicator).

**Deliverables:**
1. `window_report.py` — the `audit_clause` (the three branches) + the `window_report` (the clauses' loop) + the trend's record (the margins' history per clause).
2. `test_window.py` — the two scenarios:
   - **The trend's finding:** the clause 1 held (3.8 vs. 4.0) but the margin's history narrows (0.6 → 0.4 → 0.2) — the *pre-breach* action (the shares' re-tuning, the tenant's notification — the machinery's honesty *before* the claim).
   - **The breach's typed finding:** the clause 1 breached (4.3) with the *partial* carve-out (the weather documented at 2 quanta; the fleet's share 0.3) — the typed record, the remedy's terms.

**Assertions:**
- The trend's finding is the report's *own* output (the margin's history — not the operator's hindsight).
- The breach's typed finding names the *partial* split (the weather's share vs. the fleet's — the 09-06 attribution, feeding the report).

---

## Exercise 3: The dispute's rendering (45 min)

**Statement:** The 09-06 query as the *display*: the records' walk (the digests shown, the numbers side by side), the clause's application (the text and the numbers), the verdict — the evidence inviting the third party's verification.

**Deliverables:**
1. `dispute_render.py` — the `render_dispute(query_result)`: the one-page evidence (the export's digest vs. the pin, the joined numbers, the receipt's parameters, the clause's text, the verdict).
2. `test_render.py` — the rendering's citations (every displayed number's record's location present — the third party's re-verification invited by the paths), and the rendering's own scope (the two records disclosed per the arbitration's clause — the governed disclosure).

**Assertions:**
- The display's every number has the path (the verification's invitation is the evidence's strength).
- The rendering's disclosure is *scoped* (the arbitration's clause — the deliberate cross-tenant disclosure, governed by the contract it serves).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the dashboard) | 35 | the provenance's paths; the rendering's seam tested |
| 2 (the window report) | 35 | the trend's own finding; the typed breach with the split |
| 3 (the rendering) | 30 | the citation paths; the governed disclosure |

**Total: 100 · Pass ≥ 80.**
