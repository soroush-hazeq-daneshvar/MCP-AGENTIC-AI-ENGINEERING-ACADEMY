# Season 09 — Exercise 09-04: The Threat Model's Maintenance

**Lesson:** `seasons/season-09/lessons/09-04-the-threat-models-maintenance.md`
**Lab:** `labs/season-09/lab-09-04-threat-model-maintenance.ipynb`
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic. The honest note: the adversary is scripted with a budget (the economics is real arithmetic; the actual imagination stays inherited, named).

---

## Exercise 1: The ledger's build (75 min)

**Statement:** The kill chain's three paths, the edges priced with the rationales cited to the defenses — the expense ledger, the buyer's audit.

**Deliverables:**
1. `ledger.py` — the `KillChainEdge` + the three paths: the diagnosis's corruption (the lie's path: the pricing → the two-record → the cross-check → the calibration), the write's forgery (the mint's ceiling → the elevation's gate → the pin → the fleet's count), the tenant's leak (the seam's token → the fold → the merge → the export's filter) — each edge with the `cost_to_attacker` (the units declared) and the `rationale` (the derivation's record).
2. `test_ledger.py` — the paths' totals, the cheapest path's identification, the units' presence (every edge's cost has the declared units — the unauditable claim's guard).

**Assertions:**
- Every edge's rationale *cites the defense* (the module and the mechanism — "07-07's two-record check" — never the vague "we have checks").
- The cheapest path is derived (the totals' min), and the ledger's summary states the *question* (is any path cheaper than the goal's worth?).

---

## Exercise 2: The f-budget's re-estimation (75 min)

**Statement:** The semi-annual calendar's turn, executed: the evidence's collection (the quarter's incidents, the red team's costs, the landscape's report), the f-budget's question, the *reasoning recorded* — and the retention as the honest answer.

**Deliverables:**
1. `reestimate.py` — the `FBudgetRecord` model (the version, the evidence's digest, the reasoning, the approver) + the `reestimate(evidence) -> FBudgetRecord` (the decision: retain or inflate — the reasoning's form).
2. `test_reestimate.py` — the two scenarios:
   - **The retention:** the evidence (the competitor's coordinated attack targeted a higher-value fleet; our threat's economics do not justify N=7) → f=1 *retained*, the reasoning recorded, the version bumped.
   - **The inflation:** the evidence (our own red team found a path at 4.2 within the declared 5.0; the industry's report shows the coordinated shape) → f=2 *considered*, the N=7's cost derived (the replicas + the phases), the decision with the receipts.

**Assertions:**
- Both decisions carry the *reasoning* (the evidence's citations — never the gut's).
- The retention's record is as complete as the inflation's (the honest answer is not always the bigger budget).

---

## Exercise 3: The extension's protocol (60 min)

**Statement:** The imagination's feed → the battery's new shape: the incident's path (the attempted injection — the verified communication-attack form, 2502.14847's vector) → the scripted fixture → the four-part assertions → the proven list's honest update.

**Deliverables:**
1. `extension.py` — the protocol's walk: the incident's shape extracted (the injection's vector, the edges fired), the fixture scripted, the four-part scenario authored.
2. `test_extension.py` — the new scenario (the elevation's injection — the lesson 09-04 §10 scenario 2's shape): the attempt (the typed `input_required` with the forged payload), the control (the gate's consent check — the human's approval required, the path blocked), the records (the payload's digest, the refusal), the survival (the elevation never granted) — and the metadata's update (the proven list grows only as the shape is *earned*).

**Assertions:**
- The four parts are *separately asserted* (the shape's discipline).
- The proven list's update is *gated* (the scenario's green precedes the entry's move) — the scope's honesty.

---

## Exercise 4: The model's own governance (30 min)

**Statement:** The threat model's records as the governed artifact: the version, the reasoning, the signature — the PR form (08-10's law, threat-model edition); the model's own chain.

**Deliverables:**
1. `model_chain.py` — the model's record chain (the re-estimations' entries, the extensions' entries — each with the version, the digest, the approver).
2. `test_model_chain.py` — the chain's integrity (the entries' links verify), the silent edit's catch (the un-versioned change — the chain's break, detected).

**Assertions:**
- The re-estimation's and the extension's entries are in the *same* chain (the model's one story).
- The silent edit's catch: the chain's verification fails at the tampered entry — the 04-08 discipline, threat-model edition.

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the ledger) | 30 | the cited defenses; the declared units |
| 2 (the re-estimation) | 30 | both decisions with the reasoning |
| 3 (the extension) | 25 | the gated update; the four parts |
| 4 (the governance) | 15 | the one chain; the silent edit's catch |

**Total: 100 · Pass ≥ 80.**
