# Chapter 09-07 — The Observability Contract, Built

```yaml
prerequisites:
  - "Season 09 lesson 09-06 (the contracts — the terms this chapter reports)"
  - "Season 08 lessons 08-06/07 (the tenants — the numbers' substrate)"
estimated_time: "3–4 hours"
lab: "lab-09-07-observability-contract"
project_anchor: "the observability module (the season project's dashboards/reports)"
```

## 1. Chapter Introduction

Chapter 09-06 built the contracts' process — the clauses derived, the disputes' joins, the attribution's trails. This chapter builds the **operation's stage**: the observability contract — the machinery that makes the SLA's numbers *continuously visible* rather than dispute-discoverable. Three deliverables: the **per-tenant dashboards** (the tenant's own numbers — the waits, the quotas, the seam's refusals — rendered from the ledgers, exported on demand), the **SLA's window report** (the observed vs. the promised, per window — the breach's *early warning*, the typed finding before the dispute), and the **dispute's query, rendered** (chapter 06's join, displayed for the third party — the evidence the auditor reads).

The chapter's thesis is the observability's own: **a contract measured only in disputes is a contract half-operated.** The tenant whose SLA's numbers appear only when the lawyer asks has been served by archaeology; the tenant whose window report arrives (or is queryable) each period has been served by machinery — the breach's warning, the carve-out's documentation, the chargeback's agreement, all rendered *before* the question. The observability is the contracts' *runtime*: the same records (the ledgers, the chains, the receipts), the same joins — the difference is the *rendering's schedule*.

The honest note, stated: the dashboards are the *fixtures' tenants'* numbers (the simulated A and B) — the machinery is real (the ledger's aggregation, the window's rendering, the digest's pin), and the production's tenants' numbers flow through the same forms when they arrive.

## 2. Learning Objectives

1. Build the per-tenant dashboard: the waits' distribution, the quota's history, the seam's refusals' ledger, the chargeback's agreement — the tenant's own view, from the tenant's own records.
2. Build the SLA's window report: the observed vs. the promised, the breach's typed finding, the carve-out's documentation — the early warning's machinery.
3. Build the dispute's rendering: chapter 06's join, displayed for the third party — the records' walk, the clause's application, the verdict.
4. Prove the dashboards' integrity: the tenant's view bounded (the export's emptiness's form, observability edition), the digest's pin (the report's snapshot).
5. Integrate the eval's contracts block: the windows held, the breaches typed, the amendments recorded — the family's numbers.

## 3. Prerequisites

- **Lesson 09-06** — the clauses, the disputes, the attribution: this chapter reports them.
- **Lessons 08-06/07** — the seam, the queue, the export, the chargeback: the numbers' substrate.
- **Lessons 09-02/03** — the drills: the weather's documentation (the carve-out's receipts) feeds the reports.

## 4. Theory: Detailed Explanation

### 4.1 The per-tenant dashboard (the tenant's own numbers)

The dashboard's fields (rendered from the ledgers — never the survey):

```
THE TENANT's DASHBOARD (the window's one-page view)
─────────────────────────────────────────────────────────────────
THE WAITS: the distribution over the window (the p50/p99 of the
  queue's waits — the tenant's own delegations' experience)
THE QUOTA: the used vs. the granted (per incident; the typed
  refusals' count — the honest "no", itemized)
THE SEAM: the refusals' ledger (the tenant's own attempts — the
  cross-tenant reads refused, the shared-slot writes declined:
  the tenant's governance's evidence, rendered)
THE CHARGEBACK: the fleet's count vs. the tenant's ledger (the
  agreement's check — the two-record doctrine, displayed)
THE WEATHER: the window's documented injects (the drills' receipts
  — the carve-out's basis, shown before the dispute asks)
THE DIGEST: the dashboard's own pin (the snapshot's hash — the
  tenant's copy, tamper-evident)
```

The dashboard's *provenance* is the point: every number cites its record (the waits → the queue's ledger's ticks; the quota → the gate's entries; the seam → the refusals' chain) — the dashboard is the *rendering* of the tenant's own records, not the fleet's *summary of opinion*. The tenant's engineer can drill (the number → the ledger → the chain) — and the dashboard's digest is the snapshot's pin (the report the dispute's query verifies, 09-06 §4.2's step 1).

### 4.2 The SLA's window report (the early warning)

The window's report (the SLO's continuous audit — the breach's warning *before* the tenant's claim):

```
THE WINDOW's REPORT (per the SLA's window — the continuous audit)
─────────────────────────────────────────────────────────────────────
CLAUSE 1 (the latency's SLO): observed p99 wait 3.8 quanta vs.
  the promised 4.0 — HELD (the margin 0.2: the tightest clause)
CLAUSE 2 (the isolation): the export's emptiness test: PASSED
  (the 0 foreign records — the positive proof, per window)
CLAUSE 3 (the quota): 8/10 used; the refusals: 0 (the overage
  never reached — the typed "no" unused this window)
CLAUSE 4 (the chargeback): the counts agree (8 = 8 — the join
  green)
CLAUSE 5 (the weather): the window's injects: 1 documented (the
  lossy burst, the receipt — the carve-out's basis, pre-filed)
THE FINDINGS: none — the window green; the breach's early warning
  (the clause 1's margin 0.2 — the *trend* the next window watches)
```

The report's value is the *timing*: the breach's typed finding (if the clause 1 had failed: the observed 4.2, the promised 4.0, the weather's check, the carve-out's application or the remedy's terms) arrives *in the window* — the tenant is notified by the machinery, not surprised by the claim. The early warning's honest form: the trend's watch (the margin's narrowing — the 0.2's trend the next window's risk) is the *report's* finding, the quiet predecessor of the breach's finding.

### 4.3 The dispute's rendering (the third party's display)

Chapter 06's query, rendered for the auditor (the join's *walk*, displayed):

- **The records' walk:** the export's verification (the digest's match — displayed with the digests), the ledger's join (the two sides' numbers, side by side), the weather's check (the receipt's parameters), the clause's application (the text and the numbers).
- **The verdict's rendering:** the clause's application as the *readable* verdict (the carve-out holds / the breach with the remedy) — the auditor's one-page evidence: the two records, the join, the law (the SLA's clause), the verdict.
- **The re-verification:** the third party's *independent* check (the digest's re-computation, the join's re-run) — the rendering invites the verification (the displays cite the record's locations), and the evidence's integrity is the display's own foundation.

### 4.4 The dashboards' integrity (the bounded view, observability edition)

The observability's own seam: the tenant's dashboard must obey the isolation it *reports* — the tenant A's dashboard contains *no* tenant B's numbers (the export's emptiness's form, applied to the rendering): the waits, the quotas, the refusals are the *tenant's own*; the shared facts (the weather's injects, the fleet's capacity) appear as the *digests* (the shared hub's form — the granularity's bound, the side channel's floor, 08-06 §12). The dashboard's own test: the rendering's emptiness (the same assertion as the export's — no foreign record in the display's data), the digest's pin (the snapshot's integrity), and the tenant's *re-derivation* (the dashboard's numbers from the tenant's own records — the rendering as the pure function of the export).

### 4.5 The operations' integration (the runbook's preview)

The observability is the runbook's *display layer* (chapter 10's build, previewed): the on-call's view (the doctrine's numbers, the fleet's blocks — the *internal* dashboard), the incident's command (the game-day's live rendering — the drills and the red team's findings, displayed as they land), and the tenants' views (this chapter's per-tenant dashboards) — three audiences, one substrate (the chains, the ledgers, the receipts), the renderings scoped per the audience (the internal's fullness, the tenants' bounded views, the third party's evidence).

## 5. Fundamental Concepts

- **The dashboard's provenance** — every number cites its record: the rendering as the pure function of the tenant's own ledgers.
- **The window report** — the observed vs. the promised, per clause: the breach's *typed* finding, the early warning's trend.
- **The dispute's rendering** — the join's walk displayed: the records, the clause, the verdict — the evidence the auditor verifies.
- **The dashboards' seam** — the observability's own isolation: the bounded views, the digests' granularity, the rendering's emptiness test.
- **The three audiences** — the internal (the runbook's fullness), the tenants (the bounded views), the third party (the evidence): one substrate, scoped renderings.

## 6. Technical Architecture

```
THE OBSERVABILITY's STACK (the season project's observability module)
─────────────────────────────────────────────────────────────────────
   the SUBSTRATE: the chains · the ledgers (the queue's, the gate's,
     the seam's refusals') · the drills' receipts
        |
        v
   the AGGREGATION (per window): the waits' distribution · the
     quota's use · the refusals' count · the chargeback's join
        |
        v
   the RENDERINGS (three audiences):
     the TENANT's dashboard (the bounded view: the tenant's own +
       the shared digests; the rendering's emptiness tested)
     the WINDOW's report (the clauses' audit: the observed vs. the
       promised; the typed findings; the trends)
     the DISPUTE's rendering (the third party's evidence: the join's
       walk, the clause's application, the verdict)
        |
        v
   the INTEGRITY: the digest's pin per snapshot · the rendering's
     provenance (the numbers -> the records, always)
        |
        v
   the EVAL's contracts block: the windows held · the breaches
     typed · the amendments recorded
```

## 7. Internal Execution Details

The season project's `observability.py`: the `TenantDashboard` (the aggregation from the ledgers — the waits' percentile computation over the queue's ledger's ticks, the quota's sums, the refusals' filters; the rendering's emptiness assertion — the dashboard's data checked against the tenant's namespace before the display); the `WindowReport` (the clauses' loop — the observed computed, the promised read from the `SLAClauses`, the finding's branch: held/breached/carve-out; the trend's record — the margin's history); the `DisputeRendering` (the 09-06 query's display form — the records' citations, the verdict's rendering). The digest's pin: the canonical serialization of the dashboard's data, hashed — the snapshot the dispute's query verifies.

## 8. Diagrams

```
THE THREE AUDIENCES' VIEWS (one substrate, scoped renderings)
───────────────────────────────────────────────────────────────
   the SUBSTRATE: [the chains | the ledgers | the receipts]
        |
        +--> the TENANT A's view: A's waits, A's quota, A's
        |      refusals + the shared digests (the weather's
        |      receipts, the fleet's capacity) — NO B's numbers
        +--> the TENANT B's view: (the bounded form, B's own)
        +--> the INTERNAL view (the runbook's): the doctrine's
        |      numbers, the fleet's blocks, the findings — the
        |      fullness (the fleet's own data, the fleet's own eyes)
        +--> the THIRD PARTY's view (the dispute's): the join's
               walk, the clause's application — the evidence,
               rendered for the verification
```

## 9. Code Examples

The window report's clause's audit (the lab's core):

```python
def audit_clause(clause_id: str, promised, observed,
                weather_receipt: dict | None) -> dict:
    """One clause's window audit: the observed vs. the promised,
    the branch's form (held / breached / carve-out), the trend."""
    if observed <= promised:
        margin = promised - observed
        return {"clause": clause_id, "status": "held",
                "observed": observed, "promised": promised,
                "trend": f"the margin {margin}: the next window's watch"}
    # the breach's question: does the carve-out apply?
    if weather_receipt and weather_receipt.get("documented"):
        return {"clause": clause_id, "status": "carve-out",
                "observed": observed, "promised": promised,
                "evidence": weather_receipt["inject"],
                "finding": "the weather documented — the typed "
                           "carve-out, filed in the window"}
    return {"clause": clause_id, "status": "breached",
            "observed": observed, "promised": promised,
            "finding": "the typed breach: the record, the remedy's "
                       "terms — the tenant notified by the machinery"}

# the window's loop: the five clauses' audits, the findings' summary
def window_report(clauses, observed_values, weather):
    return [audit_clause(cid, p, observed_values[cid], weather)
            for cid, p in clauses.items()]
```

The *typed* breach (the machinery notifies) and the *trend's watch* (the margin's record) are the report's honest form — the SLA's operation, never the archaeology.

## 10. Practical Engineering Scenarios

**Scenario 1 — The margin's trend.** The window report shows the clause 1 held (3.8 vs. 4.0) but the margin's history narrows (0.6 → 0.4 → 0.2 over three windows). The trend's finding (the early warning): the waits' p99 rising — the cause's drill-down (the queue's ledger: the tenant A's bursts growing; the shares' drift — the fairness's convergence, 08-07's watch). The *pre-breach* action: the shares' re-tuning (the queue's weights' amendment — the contract's own PR, before the breach's remedy), the tenant B's notification (the trend, the action, the timeline — the machinery's honesty *before* the claim). *The lesson:* the observability's value is the *trend* — the window report's margin's history is the breach's leading indicator, and the pre-breach action is the contract's cheapest remedy (the re-tune vs. the credit).

**Scenario 2 — The dashboard's drill.** The tenant's engineer reads the dashboard (the p99 wait 3.8) and drills: the number → the queue's ledger's window's ticks → the delegations' waits → the chain's entries (the timestamps' logical clock — the provenance's full path). The engineer's own re-derivation (the percentile from the ticks — the same number) *matches*: the dashboard is the pure function, verified by the tenant's own arithmetic. The engineer's trust is *earned* by the drill — and the next dispute's query starts from the trust the dashboard built. *The lesson:* the provenance's path is the dashboard's product — the tenant who can drill trusts the number they cannot be *shown* otherwise.

**Scenario 3 — The rendering's seam, tested.** The tenant A's dashboard's test runs (the rendering's emptiness — the display's data checked for the foreign records): the test *fails* — the waits' percentile included the tenant B's ticks (the aggregation's filter's bug: the window's ledger read without the namespace's predicate). The bug's fix (the filter at the aggregation's source, not the rendering's edge), the test's re-pass, the seam's *observability edition* held. The near-miss's record (the test's firing, the fix's entry) — the side channel's *observability* form (the dashboard is the leak's newest surface, and the rendering's test is the seam's newest defense). *The lesson:* the observability is itself a tenant-facing surface — the isolation's discipline applies to the *renderings* as to the folds and the exports, and the rendering's emptiness test is the seam's extension.

## 11. Common Mistakes

1. **The opinion's summary** — the dashboard as the fleet's *summary* ("everything looks healthy"): the rendering's provenance is the discipline — every number cites its record, and the summary without the path is the marketing.
2. **The dispute-only measurement** — the SLA's numbers computed only when the claim arrives: the window report is the *continuous* audit; the dispute is the *query* over the *already-rendered* evidence — the archaeology is the anti-pattern.
3. **The silent breach** (the contracts' edition, restated) — the window report's finding suppressed (the breach quietly absorbed): the typed finding is the tenant's right and the fleet's honesty; the suppression is the throttle's contractual form.
4. **The rendering's unscoped data** — the dashboard's aggregation without the namespace's predicate (the scenario 3 bug): the observability is the seam's newest surface, and the rendering's emptiness test is the *same* assertion as the export's.
5. **The digest's omission** — the dashboard without the snapshot's pin: the report the dispute cannot verify (the story without the record); the digest is the evidence's precondition.
6. **The trend's neglect** — the margin's history unrecorded (the report as the snapshot, not the series): the trend is the early warning's own data — the breach's precursor, watched.

## 12. Security Implications

- **The dashboard as the side channel's newest surface:** the waits' distribution, the quota's use, the refusals' counts — each is the tenant's behavior's *signal*; the cross-tenant leakage through the rendering (the aggregation's bug) is the side channel's observability form — the rendering's emptiness test (the same assertion as the export's) is the defense, and the shared facts' *digests* (the granularity's bound) are the channel's floor.
- **The report's forgery:** the window report doctored (the breach's finding suppressed, the observed's number massaged) — the defense is the digest's pin (the snapshot the tenant holds, verifiable) and the *two-record* form (the report's numbers re-derivable from the tenant's own ledgers — the dashboard is the pure function, and the tenant's re-derivation is the forgery's catch).
- **The third party's channel:** the dispute's rendering (the evidence for the auditor) is the *deliberate* cross-tenant disclosure — the contract's dispute's clause authorizes it (the records' disclosure per the arbitration's terms), and the rendering's scope is the clause's own text: the disclosure governed by the contract it serves.

## 13. Performance Considerations

- **The aggregation's cost:** the window's percentile over the queue's ledger's ticks — the O(n) pass over the window's entries (the hundreds at the academy's scale, the millions at the production's — the *windowed* aggregation is the production's own form: the incremental's compilation, the pre-aggregated's rollups, noted as the lineage).
- **The rendering's cost:** the dashboard's display (the data's shaping) — the microseconds; the *digest* (the canonical serialization's hash) — the milliseconds per snapshot; the per-window cadence's total is the observability's own line item (the fleet's overhead, the contract's cost).
- **The trend's storage:** the margin's history (the windows' series) — the per-clause per-window entries, the kilobytes per quarter: the decay map's own data (the trends feed the calendar's review).
- **The eval's contracts block (the numbers):** the windows held (the green's count), the breaches typed (the findings' records), the trends watched (the margins' histories), the amendments' records (the PRs' trails) — the family's numbers, the operations' display.

## 14. Engineering Trade-offs

- **The report's cadence:** the per-window (the continuous audit — the machinery's form) vs. the on-demand (the query's form — the dispute's archaeology): the season's line is the per-window (the early warning's value) with the on-demand as the *rendering's* option (the historical windows' queries).
- **The dashboard's depth:** the drillable rendering (the number → the record — the provenance's full path) vs. the flat display (the number only): the drill is the trust's machinery (the scenario 2's lesson), and the flat is the marketing's form — the depth is the tenant's right, the cost the rendering's design.
- **The internal's fullness vs. the tenants' bounds:** the runbook's internal view (the fleet's own numbers — the fullness) vs. the tenants' bounded views (the scoped data): the two renderings share the substrate, and the *scoping is the rendering's own config* — the same machinery, the audience's predicate.

## 15. Official References

- The carried multi-tenant set (2609.18112 — the latency SLO's form: the window report's serving-layer ancestor; 2603.10726 — the side channel: the rendering's seam's warning).
- The canonical lineage: the SRE books' alerting's philosophy (the pages on the *symptoms* — the breach's finding, not the cause's guess) and the error budgets (the margin's trend's ancestor); DORA's four keys (the delivery's observability — the vocabulary).
- The academy's own anchors: `09-06` (the clauses — the reported terms), `08-06/07` (the seam, the queue — the substrate and the emptiness's form), `09-02/03` (the receipts — the carve-out's documentation), `07-06` (the chains — the provenance's path).

## 16. Practical Exercises

1. **The dashboard's build** (75 min): the aggregation (the waits, the quota, the refusals, the chargeback), the rendering's emptiness test, the digest's pin — the lab's §13: the tenant's view, bounded and provenance-cited.
2. **The window report's audit** (60 min): the five clauses' loop, the typed findings' branches (held/carve-out/breached), the trend's history — and the scenario 1's pre-breach walk (the margin's narrowing, the action's record).
3. **The dispute's rendering** (45 min): the 09-06 query as the display — the records' walk, the clause's application, the verdict; the third party's re-verification invited by the citations.

*(The full exercise set: `seasons/season-09/exercises/exercise-09-07.md`.)*

## 17. Knowledge Review

1. The dashboard's provenance: why must every number cite its record, and what does the tenant's re-derivation prove?
2. The window report's three branches (held/carve-out/breached): name each's finding's form — and the trend's role as the breach's leading indicator.
3. The rendering's seam: what bug did scenario 3 expose, and why is the rendering's emptiness test the *same* assertion as the export's?
4. The three audiences' views: the internal, the tenants, the third party — the substrate shared, the scoping's difference.
5. The dispute's rendering: what invites the third party's verification, and why is the invitation the evidence's strength?

## 18. Chapter Examination

**Question 1 (the window's audit):** The window's numbers: the clause 1 observed at 4.3 (promised 4.0); the drill's receipt shows the documented lossy burst; the ledger *also* shows the bands' mis-calibration (the restart of the tenant's specialist). Write the window report's entries: the clause 1's finding (the carve-out's *partial* application — the weather's share vs. the fleet's), the typed findings' records, and the trend's watch (the margin's history — was the breach's precursor visible?).

**Question 2 (the dashboard's design):** Design the tenant's dashboard for the *new* tenant (the shares at 20%, the quota at 5): the fields (the waits, the quota, the refusals, the chargeback), the provenance's paths (each number's record's citation), the digest's pin, and the rendering's emptiness test's form. State the shared facts' granularity (the digests' bound) and the side-channel's honest floor.

**Question 3 (the honesty, operational):** The sales team claims: "our tenants have full visibility into their SLAs." Write the honest version: what the dashboard shows (the tenant's own numbers, the provenance's paths, the drills' receipts), what it does *not* (the other tenants' behavior — the isolation's discipline; the fleet's internals — the scoped rendering), and the one sentence the tenant's engineer may say after the drill (the scenario 2's trust).

*(The exam's key, the rubric, and the remediation bank: `assessments/season-09/`.)*

*Chapter 09-07 of the MCP & Agentic AI Engineering Academy's Season 09. The honest notes: the dashboards are the fixtures' tenants' numbers; the machinery (the aggregation, the rendering, the pin) is real; the rendering's seam is the isolation's newest defense — tested. All third-party material cited remains the property of its respective owners.*
