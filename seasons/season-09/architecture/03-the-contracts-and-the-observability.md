# Season 09 Architecture — 03: The Contracts and the Observability

> Season 09 architecture reference · Companion lessons: 09-06 (the process), 09-07 (the observability) · The carried anchors: Token Latency Fairness (2609.18112), CacheSolidarity (2603.10726) · The canonical lineage: the SRE error budgets

## 1. What this document fixes

The third assignment's payment: the **contracts' process** (the SLA's negotiation-by-numbers, the disputes' resolution from the records, the liability's attribution) and the **observability contract** (the per-tenant dashboards, the window report's continuous audit, the dispute's rendering). Together they make the tenants' service *measured* rather than promised — the SLA's numbers continuously visible, the disputes resolving from the joins, the breaches typed before the claims.

## 2. The contracts' layers

```
   the SLA's CLAUSES (the derived terms + the verification's
     pointers): the latency's SLO (the queue's arithmetic), the
     isolation (the export's emptiness), the quota (the typed
     refusals), the chargeback (the join), the weather's carve-out
     (the documented receipt)
        |
   the DISPUTE's QUERY (the third party's walk): the export's
     verification (the digest — "the story is not the record") ->
     the join (the numbers' agreement) -> the weather's check (the
     carve-out's parameters) -> the verdict (the clause's
     application) -> the remedy (the contract's own terms)
        |
   the ATTRIBUTION (the liability's arithmetic): the components
     named (the burst, the weather, the mis-calibration), the
     proportions derived (the receipts' arithmetic), the remedy's
     split (the carve-out's share vs. the fleet's)
        |
   the LIFECYCLE: the negotiation (the numbers) -> the operation
     (the observability) -> the breach (the typed finding) -> the
     amendment (the PR form)
```

## 3. The observability's stack

The **dashboard's provenance**: every number cites its record (the number → the ledger → the chain); the rendering is the pure function of the tenant's own ledgers (the tenant's re-derivation matches); the digest's pin (the snapshot's integrity). The **window report**: the five clauses' loop (the observed vs. the promised), the three branches (held / carve-out / breached), the *trend's* watch (the margin's history — the breach's leading indicator, the pre-breach action's own data). The **rendering's seam**: the observability is the isolation's newest surface — the aggregation's namespace predicate (the emptiness test, the export's own assertion) and the shared facts' digests (the granularity's bound — the side channel's floor).

## 4. The three audiences' views

One substrate (the chains, the ledgers, the receipts), three scoped renderings: the **internal** (the runbook's fullness — the fleet's own data), the **tenants** (the bounded views — the tenant's own + the shared digests), and the **third party** (the dispute's evidence — the join's walk, the citations inviting the re-verification). The scoping is the rendering's own config — the 09-07 discipline, held at every audience.

## 5. What lives where (the chapter map)

The clauses and the query: 09-06. The dashboard and the report: 09-07. The receipts' sources (the drills' documentation): 09-02/03. The game-day's phase 3: 09-11.
