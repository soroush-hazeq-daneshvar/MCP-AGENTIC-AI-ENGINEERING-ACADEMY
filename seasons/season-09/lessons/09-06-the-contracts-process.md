# Chapter 09-06 — The Contracts' Process

```yaml
prerequisites:
  - "Season 09 lessons 09-01..05 (the drills and the red team — the evidence's sources)"
  - "Season 08 lessons 08-06/07/12 (the tenants, the isolation, the manifesto's assignment)"
estimated_time: "3–4 hours"
lab: "lab-09-06-contracts-process"
project_anchor: "the contracts module (the season project's SLA/dispute machinery)"
```

## 1. Chapter Introduction

The third manifesto's third assignment: **the real tenants' contracts** — the production tenants that arrive with lawyers, SLAs' negotiations, disputes' demands, and adversaries of their own. Season 08 built the tenants' machinery (the seam's layers, the fairness queue, the export's emptiness, the chargeback's join) — the *isolation*, proven. This chapter builds the **process** around the machinery: the SLA's *negotiation by numbers* (the queue's real arithmetic as the contract's terms, not the sales' promises), the **disputes' resolution from the records** (the export's evidence, the third party's query — the forensic join rendered for the auditor), and the **liability's attribution** (the incident's blast radius traced through the joined chains — whose fault, which record, what remedy).

The chapter's framing is deliberately legal-adjacent without pretending to be law: the academy's contracts are the *fixture negotiations* (the honest note, stated everywhere) — but the *process's forms* are the real machinery: the negotiation's evidence (the queue's bounded waits, the observed SLOs — the numbers the SLA's clauses encode), the dispute's evidence (the export's records — the tamper-evident chain the third party can verify), and the attribution's evidence (the two-record doctrine's joins — the cause's trail). The fleet that has these forms *serves* the real contracts when they arrive; the fleet that does not negotiates with promises and disputes with opinions.

## 2. Learning Objectives

1. Build the SLA's negotiation-by-numbers: the queue's real arithmetic (the bounded waits, the convergence, the overage's price) as the contract's clauses — the terms the tenant can verify.
2. Build the disputes' resolution: the export's evidence (the tenant's story, the shared digests), the third party's query (the forensic join rendered — the dispute's answer from the records).
3. Build the liability's attribution: the incident's blast radius through the joined chains (the weather's finding, the tenant's burst, the fleet's failure — the cause's trail, the remedy's basis).
4. Formalize the contract's lifecycle: the negotiation (the numbers), the operation (the observability — chapter 07's report), the breach (the typed finding, the remedy's terms), and the amendment (the governance's PR form — the contract's own change process).
5. State the honest limits: the fixture negotiations (the academy's contracts are the process's rehearsal); the actual law is the jurisdiction's — the forms transfer, the counsel is the tenant's own.

## 3. Prerequisites

- **Lessons 08-06/07** — the tenants' machinery: the seam, the queue, the export, the chargeback — the contracts' substrate.
- **Lessons 09-01..05** — the drills (the weather's findings as the liability's evidence) and the red team (the attack's attribution).
- **Lesson 07-06/07** — the merge and the two-record doctrine: the attribution's joins.
- **Lesson 08-12 §4.3** — the assignment's contract (the assets: the seam's layers, the export's form, the queue's numbers).

## 4. Theory: Detailed Explanation

### 4.1 The SLA's negotiation by numbers (the contract's terms, derived)

The SLA's clauses are the queue's arithmetic, stated as the contract:

```
THE SLA's CLAUSES (the negotiation's exhibit A — the derived terms)
─────────────────────────────────────────────────────────────────────
CLAUSE 1 (the latency's SLO): "the steady tenant's bounded wait <=
  4 quanta" — DERIVED: the fairness queue's arithmetic (the current
  service + the 1/share catch-up — 08-07 §4.1); the tenant's
  verification: the drill's receipt (the burst's scenario, observed)
CLAUSE 2 (the isolation's guarantee): "zero foreign records in the
  tenant's export" — DERIVED: the seam's three layers (the token,
  the fold, the merge); the verification: the export's emptiness
  test (the positive proof, 08-07 §4.4)
CLAUSE 3 (the quota's terms): "the 10 delegations per incident; the
  overage refused with the typed record" — DERIVED: the quota gate
  (08-06 §4.3); the verification: the refusal's audit trail
CLAUSE 4 (the chargeback's agreement): "the fleet's count and the
  tenant's ledger agree" — DERIVED: the two-record join (08-07
  §4.5); the verification: the dispute's query (§4.2)
CLAUSE 5 (the weather's carve-out): "the SLO's suspension during
  the partition's minority — the typed refusals, the itemized
  degradation" — DERIVED: the quorum's honest unavailability
  (08-03 §4.5); the verification: the drill's report (the receipt)
```

The negotiation's *form*: each clause is a **number the fleet can prove** (the drill's receipt, the export's test, the refusal's trail) — the tenant's counsel reads the derivations (the appendices cite the machinery), and the SLA's promises are the *tested* statements, not the marketing's. The negotiation's honest session: the tenant asks "what happens during a partition?" — the fleet answers with the carve-out's *derivation* (the quorum's arithmetic, the drill's receipt, the typed refusal's example) — the contract that anticipates the weather is the contract that survives it.

### 4.2 The disputes' resolution (the third party's query)

The dispute arrives: "our delegation was slow on the 12th; your SLO promised 4 quanta; we measured 9." The resolution's machinery:

```
THE DISPUTE's QUERY (the forensic join, rendered for the auditor)
─────────────────────────────────────────────────────────────────────
STEP 1 (the tenant's export — the tamper-evident story):
  the tenant's chains (the 12th's delegations, the queue's waits)
  + the shared digests (the fleet's capacity's record) — the
  EXPORT the tenant holds (the snapshot, the digest's pin)
STEP 2 (the fleet's side — the same window's records):
  the queue's ledger (the 12th's ticks, the served order), the
  drills' report (was there weather? the inject's receipt), the
  SLO's window report (chapter 07's build — the observed numbers)
STEP 3 (the JOIN — the two records' comparison):
  the tenant's export vs. the fleet's ledger: the waits agree?
  (the 9 quanta confirmed by both) — the weather's carve-out:
  the drill's receipt shows the lossy-link burst on the 12th
  (the documented inject, the degradation's bound)
STEP 4 (the VERDICT — the clause's application):
  CLAUSE 1 breached? — NO: the carve-out (CLAUSE 5) applies (the
  weather documented, the degradation itemized, the SLO's
  suspension's terms met) — the dispute resolves in the fleet's
  favor, WITH THE EVIDENCE the tenant can verify
STEP 5 (the REMEDY — if the breach held): the clause's terms
  (the credit's formula, the SLA's penalties — the contract's
  own text, applied to the joined numbers)
```

The query's honesty: the *third party* (the auditor, the arbiter) verifies the evidence independently — the tenant's export (the digest the fleet pinned), the fleet's ledger (the chain the tenant can check), the join's records (the two sides' agreement — or the disagreement's *named* meaning, 08-07's two diagnoses). The dispute that resolves from the *records* is the dispute that never becomes the *argument*.

### 4.3 The liability's attribution (the cause's trail)

The incident crosses the seam: the tenant B's incident was slow *because* the tenant A's burst (the noisy neighbor) *and* the weather (the lossy link) *and* a fleet's mis-calibration (the bands' restart of the healthy process — 09-03's finding). The liability's question: *whose fault, in what proportion?* The attribution's machinery:

- **The blast radius's trail:** the incident's records joined across the chains (B's chain: the slow delegation; the queue's ledger: A's burst's ticks; the drill's report: the inject's parameters; the monitor's chain: the restart's evidence) — the cause's components, each with its record.
- **The proportion's arithmetic:** the components' contributions (the burst's share: the queue's ticks between B's arrivals; the weather's share: the inject's documented degradation; the mis-calibration's share: the restart's overhead) — the itemized attribution, derived from the receipts.
- **The remedy's basis:** the contract's terms applied to the attribution (the carve-out covers the weather's share; the noisy-neighbor's share is the *fleet's* management (the queue's terms — the SLO's clause 1's number was breached because the fleet allowed the burst beyond the shares); the mis-calibration's share is the *fleet's* fault entirely) — the remedy's split, evidenced.

The attribution's honesty: the components are *named* (never the vague "performance issue"), the proportions are *derived* (the receipts' arithmetic), and the remedy is the *contract's* (the clauses' application) — the liability that resolves from the records is the liability that never becomes the litigation.

### 4.4 The contract's lifecycle (the four stages)

The contract as the governed artifact (the 08-10 PR form, contractual edition):

1. **The negotiation:** the numbers' session (§4.1) — the clauses derived, the exhibits (the drills' receipts, the export's tests) attached, the tenant's counsel's verification.
2. **The operation:** the observability's report (chapter 07's build) — the per-window numbers, the tenant's own view, the breach's early warning (the typed finding before the dispute).
3. **The breach:** the finding's form (the observed vs. the promised, the clause's number) — the *typed* breach (the record, the remedy's terms, the timeline), never the silent degradation (the SLA's honesty mirrors the quota's: the typed refusal, not the throttle).
4. **The amendment:** the contract's change (the quota's raise, the share's renegotiation, the carve-out's extension) — the governance's PR form (the version, the diff, the signature — the contract's own chain), the same process the fleet's configs follow (07-10's law, contractual edition).

### 4.5 The honest limits (the forms vs. the law)

The academy's contracts are the *fixtures* — the negotiation's sessions scripted, the disputes' scenarios seeded, the counsel's moves simulated (the honest note, stated). What transfers: the *forms* — the negotiation's evidence (the numbers the drills prove), the dispute's evidence (the tamper-evident exports, the joined records), the attribution's trail (the cause's components, the derived proportions), the lifecycle's governance (the contract's own PR). What remains the tenant's own: the *law* (the jurisdiction's contract law, the counsel's advice, the court's procedures) — the academy builds the evidence's machinery; the attorney works the evidence. The fleet that arrives at counsel with the *records* is the client that pays for the analysis, not the archaeology.

## 5. Fundamental Concepts

- **The negotiation by numbers** — the SLA's clauses as the derived terms: the queue's arithmetic, the seam's proofs, the quota's typed refusals — the promises the drills can prove.
- **The third party's query** — the dispute's resolution from the records: the tenant's export, the fleet's ledger, the join's verdict, the clause's application.
- **The liability's attribution** — the cause's components (the burst, the weather, the mis-calibration), the derived proportions, the remedy's split.
- **The typed breach** — the SLA's honest finding: the record, the terms, the timeline — never the silent degradation.
- **The contract's lifecycle** — the negotiation, the operation, the breach, the amendment: the governed artifact's four stages.
- **The forms vs. the law** — the evidence's machinery transfers; the counsel is the tenant's own: the honest limit, stated.

## 6. Technical Architecture

```
THE CONTRACTS' MACHINERY (the season project's contracts module)
─────────────────────────────────────────────────────────────────
   the S08 substrate: the seam · the queue · the export · the
     chargeback's join
        |
        v
   the SLA's CLAUSES (the derived terms + the exhibits:
     the drills' receipts, the export's tests)  [§4.1]
        |
        v
   the OPERATION's report (ch. 07: the per-window numbers, the
     tenant's own view, the breach's early warning)
        |
        v  [the dispute arrives]
   the THIRD PARTY's QUERY: the export + the ledger + the join ->
     the verdict (the clause's application) + the remedy's terms
        |
        v  [the incident crosses the seam]
   the ATTRIBUTION: the components' trail (the burst, the weather,
     the mis-calibration) -> the proportions -> the remedy's split
        |
        v
   the LIFECYCLE's governance: the amendment as the PR
```

## 7. Internal Execution Details

The season project's `contracts.py`: the `SLAClauses` model (the five clauses' numbers — each with its *derivation's citation* and its *verification's pointer*: the drill's entry, the export's test, the quota's trail); the `DisputeQuery` (the two sides' records — the export's digest's verification, the ledger's join, the verdict's rendering — the third party's *readable* output: the records' walk, the clause's application, the finding); the `Attribution` (the components' itemization, the proportions' arithmetic from the receipts, the remedy's split — the liability's one-page rendering). The fixtures (the honest note): the negotiation's sessions, the dispute's scenarios, the attribution's incidents — the seeded scripts, the lab's and the project's own tests.

## 8. Diagrams

```
THE DISPUTE's TIMELINE (the resolution's form)
─────────────────────────────────────────────────────────
   t0: the tenant's claim ("the 12th was slow — the SLO said 4")
   t1: the EXPORT's verification (the digest matches the fleet's pin)
   t2: the LEDGER's join (the waits agree: 9 quanta, both sides)
   t3: the WEATHER's check (the drill's receipt: the lossy burst,
       documented, the carve-out's parameters met)
   t4: the VERDICT (the clause 5's application: the carve-out holds;
       the SLO's suspension documented — the dispute resolves)
   t5: the RECORD (the dispute's chain entry: the claim, the join,
       the verdict — the precedent the next negotiation cites)
```

## 9. Code Examples

The dispute's verdict (the join's application — the lab's core):

```python
def resolve_dispute(export_digest: str, fleet_pin: str,
                    tenant_wait: int, promised: int,
                    weather_receipt: dict | None) -> dict:
    """The third party's query: the evidence's verification, the
    join's comparison, the clause's application — the verdict from
    the records, never the argument."""
    # STEP 1: the export's integrity (the tenant's story, verified)
    if export_digest != fleet_pin:
        return {"verdict": "unverifiable-evidence",
                "reason": "the export's digest does not match the "
                          "fleet's pin — the story is not the record"}
    # STEP 2: the join (the numbers' comparison)
    breached = tenant_wait > promised
    if not breached:
        return {"verdict": "no-breach", "observed": tenant_wait,
                "promised": promised}
    # STEP 3: the carve-out's check (the weather's documentation)
    if weather_receipt and weather_receipt.get("documented"):
        return {"verdict": "carve-out-holds", "observed": tenant_wait,
                "promised": promised,
                "evidence": weather_receipt["inject"],
                "clause": 5,
                "reason": "the weather was documented (the drill's "
                          "receipt), the degradation itemized — the "
                          "SLO's suspension's terms met"}
    # STEP 4: the breach's remedy (the contract's own terms)
    return {"verdict": "breach-with-remedy", "observed": tenant_wait,
            "promised": promised, "clause": 1,
            "remedy": "the credit's formula (the SLA's text) applied "
                      "to the joined numbers"}
```

The verdict's every branch is the *records'* output: the digest's verification, the join's comparison, the receipt's check, the clause's application — the dispute that resolves before the argument starts.

## 10. Practical Engineering Scenarios

**Scenario 1 — The negotiation's session.** The tenant's counsel asks the hard question: "what happens when *another* tenant bursts?" The fleet's answer: the exhibit (the drill's receipt — the burst's scenario, the bounded wait observed at 4, the SLO's clause 1 derived) *and* the carve-out's question ("and if the weather hits at the same time?" — the combined scenario's receipt: the burst *plus* the lossy link, the wait at 6, the carve-out's partial application — the *honest* answer that the combined case is the negotiation's real territory). The clause amended: the combined case's terms (the weather's share documented, the burst's share the fleet's) — the contract that anticipates the *composition* is the contract the game-day validates. *The lesson:* the negotiation's exhibit is the drills' receipt — and the *combined* weather is the SLA's real stress test (the single-class receipts are the appetizers).

**Scenario 2 — the dispute's resolution, worked.** The tenant's claim (the 12th's wait at 9); the export's verification (the digest matches — the story is the record); the join (the fleet's ledger confirms the 9 — no dispute about the *fact*); the weather's check (the drill's receipt: the lossy burst on the 12th, documented, the degradation's bound — the carve-out's parameters); the verdict (the clause 5: the suspension holds — the dispute resolves, the record entered). The tenant's *own* verification: their engineer re-runs the digest's check, reads the inject's parameters, agrees — the dispute that ends in the *numbers*, not the emails. *The lesson:* the resolution's machinery is the two-record doctrine's *contractual* form — the tenant's export and the fleet's ledger, the join the arbiter, the clause the verdict's law.

**Scenario 3 — the attribution's split.** The incident's postmortem: the tenant B's remediation was slow (the 9-quanta wait); the components (the tenant A's burst: 3 quanta of the wait — the queue's ticks; the lossy link: 2 — the inject's documented degradation; the bands' mis-calibration: the restart of B's specialist — 4 quanta, the fleet's own finding from the 09-03 drill). The remedy's split: the weather's share (2) is the carve-out's; the burst's share (3) is the *fleet's* management (the shares' enforcement — the SLO's clause 1 was breached on the fleet's side); the mis-calibration's share (4) is the fleet's fault entirely. The credit: 7 of the 9 quanta — the *derived* remedy, the records' output. *The lesson:* the attribution is the liability's arithmetic — the components named, the proportions derived, the remedy split by the *cause's* evidence, never the negotiation's bluster.

## 11. Common Mistakes

1. **The promise without the derivation** — the SLA's number plucked from the marketing ("99.9% fast"): every clause is a *derived* term (the queue's arithmetic, the seam's proof) with the verification's pointer — the promise the drill cannot prove is the promise the dispute will break.
2. **The dispute's argument** — the resolution by the emails' volume (the loudest claim wins): the machinery exists (the export, the join, the verdict) — the fleet that argues instead of querying has the records and does not use them.
3. **The attribution's blur** — "the incident was due to performance issues": the components must be *named* (the burst, the weather, the mis-calibration) and the proportions *derived* — the blur is the liability's evasion, and the records exist to prevent it.
4. **The silent breach** — the SLA violated quietly (the throttled SLO, the unreported degradation): the breach is *typed* (the record, the terms, the timeline) — the silent breach is the quota's silent throttle, contractual edition.
5. **The contract's folklore amendments** — the quota raised by the support ticket's promise ("we'll make it 12 for you"): the amendment follows the PR form (the version, the diff, the signature) — the contract is the governed artifact, and the ticket is not the governance.
6. **The law's pretension** — the academy's fixtures presented as the legal advice: the forms transfer (the evidence's machinery); the counsel is the tenant's own — the pretension is the fixture's dishonesty.

## 12. Security Implications

- **The export as the legal evidence:** the tenant's story (the tamper-evident export) is the *discovery's* exhibit — the chain's integrity (04-08's hashes, the digest's pin) is the evidence's admissibility's technical precondition: the fleet that cannot prove its records' integrity cannot use them.
- **The dispute's insider:** the forged export (the tenant's doctored story) — the digest's verification catches it (§4.2's step 1: "the story is not the record"); the fleet's own *suppressed* ledger (the records withheld) — the two-record doctrine's asymmetry breaks: the tenant's export *is* the record the fleet cannot suppress (the export the tenant holds is the fleet's own honesty's hostage).
- **The attribution's adversarial use:** the liability's split (the fleet's share *named*) is the admission the plaintiff's counsel needs — the fleet that cannot attribute honestly cannot settle efficiently: the attribution is the *cost control's* own machinery, and the records serve both sides.
- **The negotiation's espionage:** the SLA's exhibits (the drills' receipts) disclose the fleet's *capacity's* envelope — the competitor's counsel reads the bounded waits and prices the campaign: the disclosure is the transparency's price (the buyer's audit vs. the competitor's intel), and the season's line is the *open* exhibits (the trust's form) with the operational details scoped.

## 13. Performance Considerations

- **The query's cost:** the dispute's resolution (the digest's check, the join, the verdict) — the milliseconds: the contractual machinery's runtime is the *records'* reading, and the records exist (the chains); the query is the rendering, not the re-computation.
- **The observability's overhead (chapter 07's preview):** the per-window reports (the SLA's numbers rendered continuously) — the ledger's aggregation per window, the kilobytes per report; the breach's early warning is the *cheap* form (the report generated whether or not the dispute arrives).
- **The attribution's cost:** the postmortem's join (the components' trails across the chains) — the merge's own machinery (07-06), re-run for the incident's window: the seconds, the game-day's form.
- **The eval's contracts block (the new family):** the SLA's windows held (the observed vs. the promised, the breach's count), the disputes' resolutions (the queries' verdicts, the evidence-based), the amendments' records (the PR form's trail) — the family's numbers, the operations' display.

## 14. Engineering Trade-offs

- **The SLA's strictness:** the tight promises (the derived numbers, the tight tolerances) sell the contract but risk the breaches; the loose (the wide carve-outs) protect but do not sell: the season's line is the *derived* strictness — the number the machinery can hold (the drill's receipt), the carve-out the weather *actually* requires (the catalogue's shapes, priced).
- **The export's freshness:** the live view (the current records, always queryable) vs. the snapshot (the digest's pin, the tamper-evident story): the dispute's evidence wants the *snapshot* (the story fixed at the time); the operation wants the *live* (the breach's early warning) — the two forms, both built, honestly split.
- **The attribution's depth:** the itemized components (the named causes, the derived proportions) vs. the summary (the "multi-factor" verdict): the itemized serves the remedy's split; the summary serves the relationship's preservation — the records support both, and the rendering's choice is the counsel's.

## 15. Official References

- The carried multi-tenant set (resolved 2026-12-28): Token Latency Fairness (2609.18112 — the SLO's serving-layer form), CacheSolidarity (2603.10726 — the side channel: the SLA's honest exclusion), Punica (2310.18547 — the serving's form).
- The canonical lineage: the SRE books' error budgets (the SLO's ancestor's vocabulary); the SLA's legal forms (the contracts' structure — cited as the shape, never the advice).
- The academy's own anchors: `08-06/07` (the tenants' machinery — the substrate), `09-02/03` (the drills — the receipts the clauses cite), `07-06/07` (the merge, the two-record doctrine — the join), `08-10` (the PR form — the amendment's governance).

## 16. Practical Exercises

1. **The clauses' derivation** (75 min): the five clauses from the machinery (the queue's arithmetic, the seam's proofs, the quota's trail, the join's agreement, the carve-out's terms) — the lab's §13: each clause with the derivation's citation and the verification's pointer.
2. **The dispute's query** (60 min): the seeded scenario (the 12th's claim) — the export's verification, the join, the carve-out's check, the verdict — and the *forged* export's variant (the digest's mismatch: the unverifiable-evidence verdict).
3. **The attribution's split** (60 min): the three-component incident (the burst, the weather, the mis-calibration) — the trails joined, the proportions derived, the remedy's split rendered — the one-page postmortem the counsel reads.

*(The full exercise set: `seasons/season-09/exercises/exercise-09-06.md`.)*

## 17. Knowledge Review

1. The five clauses' derivations: name each and its verification's pointer (which drill, which test, which trail).
2. The dispute's five steps: the export's verification, the join, the weather's check, the verdict, the record — and the forged export's catch.
3. The attribution's three components (the burst, the weather, the mis-calibration): what is each's remedy's side, and why?
4. The lifecycle's four stages: the negotiation, the operation, the breach, the amendment — and why the breach must be *typed*.
5. The honest limits: what transfers (the forms) and what is the tenant's own (the law) — the forms vs. the counsel.

## 18. Chapter Examination

**Question 1 (the clause's authorship):** Write the SLA's clause for the *combined* case (the burst plus the weather): the derivation (the combined drill's receipt), the carve-out's terms (the shares' split), and the verification's pointer. State the honest answer the negotiation session gives when the counsel asks "what if both happen?"

**Question 2 (the dispute's resolution):** The tenant's export shows the wait at 9; the fleet's ledger agrees; the drill's receipt shows the documented lossy burst; but the ledger *also* shows the bands restarted the tenant's specialist (the mis-calibration). Walk the full resolution: the carve-out's partial application, the mis-calibration's liability, the remedy's split — and the record's form.

**Question 3 (the honesty, contractual):** The academy's contracts are fixtures — but the forms are the real machinery. Name the three forms that transfer (the negotiation's evidence, the dispute's join, the attribution's trail) and the two that do not (the law, the counsel) — and write the two-liner the fleet's sales team may honestly say.

*(The exam's key, the rubric, and the remediation bank: `assessments/season-09/`.)*

*Chapter 09-06 of the MCP & Agentic AI Engineering Academy's Season 09. The honest notes: the contracts are fixture negotiations (the sessions scripted, the disputes seeded); the forms — the derived clauses, the joined disputes, the attributed liability — are the machinery that serves the real contracts when they arrive. All third-party material cited remains the property of its respective owners.*
