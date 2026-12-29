# Season 08 Architecture — 03: The Tenants, the Seams, and the Fairness

> Season 08 architecture reference · Companion lessons: 08-06 (the fleet), 08-07 (the isolation) · The verified anchors: Punica (2310.18547), Token Latency Fairness (2609.18112), CacheSolidarity (2603.10726) · The canonical lineage: DRF (2011)

## 1. What this document fixes

The multi-tenant layers: the **tenant as principal** (the four properties — data, authority, economics, audit), the **seam's three layers** (the token, the fold, the merge), the **fairness scheduler** (the weighted queue, the bounded wait, the SLA's enforcement), and the **isolation's proofs** (the export's emptiness, the chargeback's join, the battery's tenant branch). Together they are the sharing's discipline: *what one tenant's presence costs another — nothing that is not priced, nothing that is not bounded, and nothing that leaks.*

## 2. The principal and the seam

The tenant is not a user; it is a **trust boundary inside the fleet** — the same 07-07 law one layer down: bound each tenant's, verify across the seam. The seam's three layers: the authority (the token's namespace check — the cross-tenant call's typed 403), the data (the fold's prefix filter + the shared slots' rule — the fleet's tokens write the shared facts; the tenants read them), the audit (the merge's citation check — the cross-tenant join refused; the shared hub's digests are the minimal cross-seam truth).

The anti-lattice's tenant rungs (`tenant:*/board:write`, `chain:read`, `quota:modify`) are subtracted at the mint's construction — the authority that never crosses, structurally.

## 3. The economics and the fairness

The SLA's axes (the delegations, the calls, the latency's share, the window) are the contract, enforced at the gate: the **typed refusal** at the line (the terms, the count, the window — the tenant's right to know), never the silent throttle. The noisy neighbor's bound is the **fairness queue**: the per-tenant sub-queues, the deficit's arithmetic (the share's credit accrues, the service costs 1.0), the max-min property (no share raises without another's falling below), and the **bounded wait derived** (the current service + the 1/share catch-up) — the SLO's number, computed in config, asserted under the burst.

## 4. The isolation's proofs

The battery's tenant branch (the five scenarios, the four-part shape): the three leak attempts (the read, the write, the citation — each refused, audited), the noisy neighbor's A/B (the SLO held), the quota's exhaustion (the degraded completion). The two positive proofs: the **export's emptiness** (the tenant's story: its records + the shared digests, provably no foreign record) and the **chargeback's join** (the fleet's count vs. the tenant's ledger — the agreement asserted; the disagreement's two meanings named).

The honest limit: the **side channel** (the timing's leak — the verified CacheSolidarity's warning) — the academy's floor is the observability (the per-tenant latency ledger) and the granularity's bound (the shared facts' buckets); the production's countermeasures remain the inherited class, named in the metadata.

## 5. What lives where (the chapter map)

The principal, the seam, the SLA: 08-06. The queue, the gates' placement, the export, the battery's branch: 08-07. The adapter's tenant form (the LoRA specialization, the per-tenant card): 08-08/09/10. The composed tenant block (the interleave at t=810): 08-11.
