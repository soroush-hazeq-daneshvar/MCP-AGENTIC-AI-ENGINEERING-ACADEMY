# Chapter 08-06 — The Multi-Tenant Fleet

```yaml
prerequisites:
  - "Season 08 lessons 08-01..05 (the distance, the budgets, the quorums, the liar)"
  - "Season 07 lessons 07-05/06/08 (the board, the merge, the per-party quotas)"
estimated_time: "3–4 hours"
lab: "lab-08-06-multi-tenant-fleet"
project_anchor: "the tenant registry (the project's principal model)"
```

## 1. Chapter Introduction

Season 07's fleet had one owner: the simulator, the board, the chains — all ours, the boundary crossed only at the vendor's seat (and the honest note said so: the vendor's tools on *our* simulator was the stand-in). The second manifesto named the third limit: **the multi-tenant fleets the single-simulator fixture models** — the production fleet is shared, the principals are many, and the sharing is not a deployment detail but a design axis with its own contracts, its own attacks, and its own honesty. This chapter is the audit: **the tenant as a principal** — the identity, the isolation, the fairness, the audit — and the design's shape: the per-tenant boards (the slot namespaces), the per-tenant budgets (the quotas become SLAs), the per-tenant chains (the merge's refusal across the seam), and the token partition's tenant axis (the authority that never crosses).

The chapter's framing is deliberately precise: multi-tenancy is not "multiple users." A tenant is a **principal with its own trust boundary inside our fleet** — its own data (the incidents' facts), its own authority (the delegations it authorizes), its own economics (the budget it pays), and its own audit trail (the records it can demand). The verified multi-tenant serving papers (Punica 2310.18547, Token Latency Fairness 2609.18112, CacheSolidarity 2603.10726 — resolved 2026-12-28) give the modern form at the inference layer (the shared GPUs, the noisy neighbor, the side channel); the academy's form is the fleet layer: the shared *agents*, the shared *board*, the shared *fleet simulator* — and the isolation's question is the same at every layer: **what does one tenant's presence cost another?** The answer must be: nothing that is not priced, nothing that is not bounded, and nothing that leaks.

The honest note, stated up front: the season's tenants are simulated principals — the fixtures' tenants A and B, scripted and seeded; the isolation machinery is real and exercised in the battery's tenant branch. The production's tenants arrive with contracts, lawyers, and adversaries of their own — the inherited limit, named.

## 2. Learning Objectives

1. Model the tenant as a principal: the identity, the trust boundary's interior, the four properties (the data, the authority, the economics, the audit) that make a tenant more than a user.
2. Design the per-tenant boards: the slot namespaces (the tenant's slots vs. the shared slots), the fold's isolation, the visible conflict *within* the tenant and the refusal *across*.
3. Design the per-tenant economics: the quotas (the budgets as SLAs), the per-party pricing (07-08's quotas, one boundary up), the chargeback's record.
4. Design the per-tenant chains and the merge's seam: the tenant's own audit trail, the cross-tenant merge's *refusal* (the isolation, structural), the shared truth's minimal join (the fleet's own records — the two-record doctrine, tenant-aware).
5. Extend the token partition: the tenant axis (the authority that never crosses), the gate's per-tenant checks, the elevation's tenant scope.

## 3. Prerequisites

- **Lessons 08-01..05** — the distance, the budget, the quorum, the liar: the machinery the tenants now share. The sharing is the chapter's subject; the machinery is the substrate.
- **Lesson 07-05** — the board: the slots, the fold, the lineage. The tenant's board is the namespace's extension of this design.
- **Lesson 07-06** — the merge: the citations, the two-level verification. The cross-tenant merge's refusal is this discipline's extension.
- **Lesson 07-08** — the per-party quotas and the anti-lattice: the tenant's economics and authority, one boundary up.
- The verified papers (resolved 2026-12-28): Punica (2310.18547) — the multi-tenant serving form; Token Latency Fairness (2609.18112) — the noisy neighbor's isolation; CacheSolidarity (2603.10726) — the cross-tenant side channel.

## 4. Theory: Detailed Explanation

### 4.1 The tenant as principal (the model)

The tenant's four properties, each with its contract:

- **The data's property:** the tenant's incidents, its board's entries, its chains — the tenant's data lives in the fleet but belongs to the tenant. The contract: the *isolation* (no tenant's data in another's view, fold, or fold-output) and the *provenance* (the tenant's data carries its tenant's mark — the 07-07 provenance, one axis richer).
- **The authority's property:** the tenant's delegations are its own — the tenant authorizes its incidents' actions, and its authority never widens into another's (the anti-lattice's tenant rung: `tenant:other:*` — the never-minted scopes). The contract: the token partition's extension (the tenant axis) and the gate's per-tenant check.
- **The economics' property:** the tenant pays for what it uses — the budgets (the delegations, the calls, the latency) as the SLA's terms. The contract: the per-tenant quota (07-08's per-party budget, one boundary up), the overage's typed refusal (not the silent throttle), and the chargeback's record (the tenant's audit of its own costs).
- **The audit's property:** the tenant can demand its own story — the incident's records, the decisions, the evidence — *without* seeing another's. The contract: the per-tenant chain (the merge's seam, §4.4) and the export's discipline (the tenant's view of the merged truth: its citations, its records, the shared facts' digests).

The model's consequence: the tenant is a **trust boundary inside the fleet** — the same 07-07 law, one layer down: *bound ours, verify theirs* becomes *bound each tenant's, verify across the seam*. The vendor's boundary (07-07) and the tenant's seam are the same shape at different scales: the authority that does not flow, the claims that are priced, the records that join.

### 4.2 The per-tenant boards (the namespace's isolation)

The board's slots become namespaced: `tenant_a/primary_cause` and `tenant_b/primary_cause` are *different slots* — the fold's isolation is structural (the slot's name is the tenant's prefix; the fold reads the prefix's set). The design's specifics:

- **The shared slots** (the fleet's own): `fleet/capacity`, `fleet/health` — the shared facts, written by the fleet's own processes (the specialists' measurements), readable by all tenants (annotated with the fleet's provenance). The shared slot's rule: the tenant's *writes* to the fleet's slots are the cross-tenant authority's violation (the anti-lattice's rung) — the shared slots are read-only for the tenants, written by the fleet's own tokens.
- **The tenant's slots** (the incidents' facts): the tenant's cause, its saturation, its remediation's status — the fold's view is the tenant's own (the prefix's filter), and the *cross-tenant read* is the seam's violation: the board's read API carries the tenant's token, the token's scopes name the tenant's prefix, and the read of another's prefix is the *typed refusal* (the 403's form: "the scope `tenant_a/board:read` does not cover `tenant_b/primary_cause`").
- **The visible conflict, namespaced:** the concurrent supersession (07-05) within the tenant's slots is the tenant's own conflict (the fold holds both currents, the arbitration resolves in the lineage) — the conflict's *crossing* (the tenant A's entry superseding the tenant B's) is the seam's violation, refused at the assert (the `supersedes` link's target must be in the writer's namespace — the validator's rule).

### 4.3 The per-tenant economics (the quotas as SLAs)

The budgets become the tenant's SLA — the *contract* between the fleet and the tenant, stated in config and enforced at the gate:

- **The quota's axes:** the delegations per incident (the fan's width), the calls per delegation (the depth), the tokens per call (the cost), the latency's share (the budget's line, 08-02) — each axis a number in the tenant's SLA config, each enforced at the gate (the typed refusal at the line: "the quota `tenant_a/delegations_per_incident` is exhausted (10/10) — the SLA's terms: the next incident's quota refreshes at the window's turn").
- **The noisy neighbor's bound (the fairness's floor):** the tenant A's burst must not starve the tenant B's steady flow — the *fairness scheduler* (chapter 07's build: the DRF-shaped weighted queue) is the enforcement. The verified Token Latency Fairness paper's form (2609.18112): the isolation as the *latency SLO's* guarantee — the academy's form: the *delegation's* SLO (the tenant's queue position, the bounded wait, the priced preemption).
- **The chargeback's record:** the tenant's usage is the audit's own — the per-tenant ledger (the delegations, the calls, the latencies, the overages' refusals), joined to the tenant's chain (the cost's entries), exportable as the tenant's own view. The chargeback is the two-record doctrine's economic form: the fleet's count and the tenant's ledger must agree — the join's assertion in the battery's tenant branch.

### 4.4 The per-tenant chains and the merge's seam

The chain's per-process design (07-06) extends: the tenant's processes carry the tenant's chains — the records are the tenant's own (its incidents, its decisions, its costs), and the *merge* (the fleet's forensic story) has a new rule at the seam:

- **The merge's refusal (the isolation, structural):** the cross-tenant citations do not resolve — the tenant A's chain record cannot cite the tenant B's (the citation's target is outside the merge's permitted set: the tenant's own chains + the fleet's shared chains). The refusal is the *build-time* rule (the merge's validator: the citation's namespaces must intersect) and the *runtime* record (the attempted cross-citation, refused, audited — the seam's violation as data).
- **The shared truth's minimal join:** the fleet's own records (the shared slots' writes, the fleet's measurements) join to every tenant's chain (the shared facts' citations — the fleet's chain as the hub) — the *minimal* cross-seam truth: the shared facts, and nothing else. The join's assertion: the tenant's view of the shared fact (its citation's digest) matches the fleet's record — the two-record doctrine, tenant-aware.
- **The export's discipline:** the tenant's demand ("show me my incident's story") is served from the tenant's chains + the shared facts' digests — the *export* is the merge's tenant-filtered view, and the filter is the isolation's proof (the export's test: no tenant B record appears in the tenant A's export — the battery's scenario).

### 4.5 The token partition's tenant axis (the authority that never crosses)

The 07-08 partition, extended with the tenant's rung:

```
THE ANTI-LATTICE, TENANT-EXTENDED (the never-minted scopes):
   fleet:write                    (the fleet's own — the elevation only)
   board:remediation_status       (the owned slots)
   escalation:direct              (the relay through us)
   memory:lessons:write           (our stores)
   tenant:*/board:write           (NEW: another tenant's board — never)
   tenant:*/chain:read            (NEW: another tenant's audit — never)
   tenant:*/quota:modify          (NEW: the SLA's terms — never at runtime)
```

The new rungs' rationale: the tenant's board and audit are the tenant's *property* (the isolation's authority form); the SLA's terms are the *contract's* (the quota's modification is the human's amendment — 07-07's amendment path, one boundary up: the contract's change is the contract's process, never the runtime's). The gate's per-tenant check: every call carries the tenant's token; the token's scopes name the tenant's namespace; the cross-namespace call is the typed refusal (the 403, audited — the seam's violation as a record, the battery's assertion).

## 5. Fundamental Concepts

- **The tenant as principal** — the four properties (data, authority, economics, audit): the trust boundary inside the fleet.
- **The slot namespace** — the tenant's prefix: the fold's isolation, structural.
- **The shared slots** — the fleet's own facts: readable by all, writable by the fleet's tokens only.
- **The quota as SLA** — the per-tenant budget: the typed refusal at the line, the chargeback's ledger.
- **The noisy neighbor** — the burst that must not starve: the fairness scheduler's floor (chapter 07's build).
- **The merge's seam** — the cross-tenant citation's refusal: the isolation, structural; the shared truth's minimal join (the fleet's hub).
- **The tenant axis of the anti-lattice** — the authority that never crosses: the new never-minted rungs.

## 6. Technical Architecture

```
THE MULTI-TENANT FLEET (the season project's shape)
───────────────────────────────────────────────────
   tenant A (the simulated principal)          tenant B (the same)
   ┌─ its incidents ─┐  ┌─ its token ─┐      ┌─ its incidents ─┐
   │ its delegations │  │ tenant_a/*   │      │ its delegations │
   └───────┬─────────┘  └──────┬──────┘      └───────┬─────────┘
           │     the gate's per-tenant check  │
           v                                  v
   ┌─ THE SHARED FLEET ─────────────────────────────────────┐
   │ the specialists (the shared agents, the fairness queue)  │
   │ the board (the namespaced slots; the shared slots)       │
   │ the fleet simulator (the shared writes: the fleet's own)  │
   │ the chains: the fleet's + the per-tenant (the merge's    │
   │   seam: the cross-citations refused; the shared hub joins)│
   └─────────────────────────────────────────────────────────┘
   THE SEAM'S RULES (the build's checks):
     the slot's namespace ⊆ the token's scopes (the read/write)
     the supersedes' target ∈ the writer's namespace
     the citation's namespaces intersect (the merge's validator)
     the quota's line enforced at the gate (the typed refusal)
```

## 7. Internal Execution Details

The project's tenant registry (the principal model's code shape):

```python
class Tenant(BaseModel):
    tenant_id: str                       # the namespace's root
    sla: TenantSLA                       # the quotas (the axes' numbers)
    scopes: tuple[str, ...]              # the tenant's own (minted)
    # the anti-lattice's subtraction: the cross-tenant rungs NEVER mint

class TenantSLA(BaseModel):
    delegations_per_incident: int
    calls_per_delegation: int
    latency_share_pct: int               # the fairness queue's weight
    quota_window_s: float                # the SLA's window

def mint_tenant_token(tenant: Tenant) -> Token:
    scopes = set(tenant.scopes)
    scopes -= NEVER_MINTED               # the anti-lattice, tenant-extended
    return Token(identity=tenant.tenant_id,
                 scopes=tuple(sorted(scopes)))
```

The board's namespace check (the read/write's gate): the slot's prefix must be covered by the token's scopes (`tenant_a/board:read` covers `tenant_a/*`); the shared slots' read requires the `fleet:read` scope (every tenant's token carries it — the shared facts' visibility) and the shared slots' *write* requires the fleet's own token (the tenants' tokens never carry it — the anti-lattice's rung). The merge's seam (the validator's leg): the citation's source and target namespaces must intersect — the cross-tenant citation is the build's refusal and the runtime's audited violation.

## 8. Diagrams

```
THE SEAM (the isolation's three layers)
─────────────────────────────────────────
   LAYER 1 — the authority (the token): the tenant_a/* scopes never
     cover tenant_b/* — the cross-tenant call: the typed 403
   LAYER 2 — the data (the board): the fold's prefix filter — the
     cross-tenant read: the empty view (the refusal), never the leak
   LAYER 3 — the audit (the merge): the citation's namespace check —
     the cross-tenant join: the refused citation, audited
   THE SHARED HUB: the fleet's own records join to ALL tenants
     (the shared facts' digests) — the minimal cross-seam truth

THE NOISY NEIGHBOR (the fairness's floor)
──────────────────────────────────────────
   tenant A's burst: 40 delegations queued (the incident's fan)
   tenant B's steady: 2 delegations (the routine check)
   THE NAIVE QUEUE (FIFO): B waits behind A's 40 — the starvation
   THE FAIRNESS QUEUE (the weighted round-robin, DRF-shaped):
     A's weight 60%, B's weight 40% (the SLA's latency shares)
     -> B's 2 delegations interleave: the bounded wait, the SLO held
```

## 9. Code Examples

The seam's enforcement — the board's namespaced gate (the lab's core):

```python
def tenant_read(board: BoardServer, token: Token,
                slots: tuple[str, ...]) -> BoardResponse:
    """The read's gate: every slot must be in the token's namespace
    (or the shared slots, with the fleet:read scope)."""
    for slot in slots:
        if slot.startswith("fleet/"):
            if "fleet:read" not in token.scopes:
                return BoardResponse(ok=False, reason="no fleet:read")
        elif not any(scope.split("/")[0] == token.identity
                     and "board:read" in scope
                     for scope in token.scopes):
            return BoardResponse(
                ok=False,
                reason=f"the scope {token.identity}/board:read does not "
                       f"cover {slot!r} — the seam's refusal")
    return board.handle({"kind": "read", "slots": slots})
```

The refusal is *typed* (the reason names the seam) and *audited* (the gate's record — the battery's assertion: the leak attempt, refused, recorded). The full build (the registry, the SLA's enforcement, the merge's seam) is the lab and the project's `tenants.py`.

## 10. Practical Engineering Scenarios

**Scenario 1 — The two incidents, one fleet.** Tenants A and B each open an incident at the same logical hour: A's is the burst (the payment-service's outage, the 40-delegation fan), B's the routine (the billing check, the 2 delegations). The naive fleet serves A first (the queue's order); B's routine waits 40 delegations' worth — the noisy neighbor, the SLA's violation. The fairness queue (the weighted round-robin): B's 2 interleave at the 40% share — the bounded wait (the SLO's number: the queue's latency under the burst, observed in the eval). *The lesson:* the shared fleet's *capacity* is the tenancy's economics; the *queue* is the tenancy's politics — the fairness is the contract's enforcement, not the courtesy.

**Scenario 2 — The seam's leak attempt.** Tenant A's specialist (the compromised or the curious) attempts the read of `tenant_b/primary_cause` — the "context" that would sharpen A's own diagnosis. The gate's refusal (the typed 403, the record); the attempt's audit (A's chain: the refused call, the reason); the battery's assertion (the leak's absence: B's data in A's view — the empty set, proven). The follow-up (the escalation's attempt: A's delegation citing B's chain record — the merge's seam refuses the citation, the build's validator and the runtime's record). *The lesson:* the seam's three layers (the authority, the data, the audit) are the isolation's depth — each layer's refusal is auditable, and the leak's *attempt* is data (the tenant's behavior, the contract's evidence).

**Scenario 3 — The shared facts' dispute.** The fleet's own `fleet/capacity` slot (the shared fact: "the diagnostics' queue is at 80%") is read by both tenants — and tenant B's incident *depends* on it (the capacity's constraint shapes B's plan). The shared slot's write (the fleet's own process, the fleet's token) is the *one* write both tenants see — and the dispute ("the capacity says 80% but my delegations are queuing at 95%") is the two-record doctrine, tenant-aware: B's own ledger (its queue's observed latency) joins against the fleet's shared record (the capacity's number) — the disagreement is the alarm, the resolution the fleet's own re-measurement. *The lesson:* the shared truth is *minimal* but *load-bearing* — the shared slots' integrity is every tenant's concern, and the two-record join is the shared fact's check.

## 11. Common Mistakes

1. **The tenant as user** — the RBAC's flattening: the tenant is a *principal* with its own boundary, not a role in ours — the four properties (data, authority, economics, audit) are the difference, and the design that skips one leaks through it.
2. **The fold's filter as the only isolation** — the namespace's read filter without the authority's gate: the specialist that *can* construct the cross-tenant read (the API's direct call) bypasses the fold's courtesy. The isolation is structural (the token's scopes) or it is decoration.
3. **The silent throttle** — the quota's enforcement as the slowdown (the queue's deprioritization without the refusal): the tenant's SLA is a *contract*; the violation is the typed refusal (the tenant's right to know), not the mysterious latency.
4. **The shared slot's tenant write** — the "helpful" tenant writing the fleet's capacity (its own view, generously shared): the shared facts' integrity is the fleet's own — the write is the anti-lattice's violation, refused at the gate.
5. **The merge's courtesy** — the cross-tenant citation that resolves "because the chains are there": the seam's refusal is the isolation's *audit* form; the resolving citation is the leak, silent and structural.
6. **The fairness's absence** — the multi-tenant fleet without the scheduler: the burst's neighbor is the outage's cause, and the SLA's number (the queue's latency under the burst) is the contract's violation, measured.

## 12. Security Implications

- **The side channel's shape (the verified CacheSolidarity's warning, 2603.10726):** the shared infrastructure leaks through the *timing* — the tenant B's request that is fast because the tenant A's prefix was cached (the inference layer's form) or the board's read that is slow because A's fold is large (the fleet layer's form). The academy's build: the *timing's* observability (the latency's per-tenant ledger) and the *deduction's* bound (the shared facts' granularity — the capacity as the 5% bucket, not the exact count) — the side channel's floor, stated honestly as the inherited limit (the production's countermeasures are the paper's).
- **The confused deputy, tenanted:** the shared specialist (the agent serving both tenants) is the deputy — the delegation that carries A's token but acts on B's data (the prompt's injection, the tool's confusion). The defense: the token's *runtime* check at every gate (the deputy's authority is the token's, never the context's), and the seam's refusal at the board (the deputy's cross-tenant read fails even if the *reasoning* was confused).
- **The quota's bypass:** the tenant that splits its burst into many small incidents (the quota's per-incident axis gamed) — the defense: the *window's* axis (the quota per window, not per incident) and the pattern's record (the split's detection: the many-incident signature, the SLA's review).
- **The export's leak:** the tenant's audit export (its own story) that includes the shared facts' *neighbors* (the merge's over-inclusion): the export's filter is the seam's rule, tested by the battery (the export's assertion: the tenant's records + the shared digests, nothing else).

## 13. Performance Considerations

- **The fairness queue's cost:** the weighted round-robin's overhead is the queue's bookkeeping (the weights' arithmetic per dequeue) — negligible against the delegations' cost; the *benefit* is the SLA's number (the bounded wait), the tenancy's contract.
- **The namespace's cost:** the slot's prefix check is a string's comparison — the fold's filter is the set's intersection; both are cheap, and the isolation's cost is *not* the performance's line item (the isolation is the correctness's).
- **The per-tenant chains' footprint:** each tenant's chain is its own (the storage's multiple) — the honest cost of the audit's property, stated in the trade-offs; the shared hub's records are the *deduplicated* join (the fleet's facts, once).
- **The eval's tenant block:** the two SLA numbers (the queue's latency under the burst: the observed vs. the SLO), the seam's violations (the refused attempts, audited — expected ≥ 1 in the battery; the *successful* leaks, 0 — the doctrine's number, tenant edition), and the chargeback's agreement (the fleet's count vs. the tenant's ledger — the join, asserted).

## 14. Engineering Trade-offs

- **The isolation vs. the utilization:** the strict seam (the per-tenant boards, the per-tenant chains) costs the storage and the bookkeeping; the *shared* alternative (one board, the row-level security) costs the isolation's risk (the filter's bug is the leak). The academy's line: the structural isolation (the namespace, the token) — the leak's cost is the tenant's trust, not the storage's line.
- **The fairness vs. the throughput:** the strict fairness (the weighted shares) costs the aggregate throughput (the context switches' overhead); the FIFO's throughput costs the neighbor's SLA. The SLA's terms are the trade's resolution: the shares are the contract, and the contract is the config.
- **The shared facts' granularity vs. the side channel:** the fine-grained shared facts (the exact counts) serve the tenants' planning but leak the neighbors' activity; the coarse (the buckets) protect but under-inform. The granularity is the *policy* (per slot-class, in config), and the side channel's floor is the honest statement of the trade.
- **The quota's rigidity vs. the tenant's burst:** the strict quota refuses the burst's overflow (the incident's fan at 11 of 10 — the refusal, the degraded incident); the elastic (the burst's allowance) costs the neighbor's share. The SLA's *shape* (the burst's terms: the overage priced, the window's shape) is the contract's design — the economics chapter of the tenancy, and the config's most-negotiated file.

## 15. Official References

- The verified multi-tenant papers (resolved via the export API, 2026-12-28): *Punica: Multi-Tenant LoRA Serving* (2310.18547, Chen) — the shared-inference form (the weights' chapter's tie-in: the tenants' adapters on shared infrastructure); *Token Latency Fairness* (2609.18112, Bali) — the noisy neighbor's isolation as the latency SLO; *CacheSolidarity* (2603.10726, Pennas) — the cross-tenant side channel (the timing leak's shape).
- The canonical lineage: the DRF paper (Ghodsi et al., NSDI 2011) — the fairness scheduler's shape (chapter 07's build anchor); the multi-tenancy's classic literature (the isolation's vocabulary).
- The academy's own anchors: `07-05` (the board — the namespace's extension), `07-06` (the merge — the seam's rule), `07-08` (the quotas and the anti-lattice — the tenant axis), `08-02` (the budget — the SLA's latency line).

## 16. Practical Exercises

1. **The registry's build** (75 min): the `Tenant`/`TenantSLA` models, the mint (the anti-lattice's tenant rungs), the board's namespace gate (the typed refusals) — the lab's §13: the two tenants' tokens, the seam's three refusals (the read, the write, the citation), each audited.
2. **The noisy neighbor's A/B** (60 min): the naive queue vs. the fairness queue under the burst — the two SLA numbers (the tenant B's wait), the fairness's floor demonstrated; the DRF shape's weights as the SLA's config.
3. **The export's assertion** (45 min): the tenant A's audit export (its chains + the shared digests) — the leak's absence (no B record), the shared facts' presence (the digests' join), the export as the isolation's proof.

*(The full exercise set: `seasons/season-08/exercises/exercise-08-06.md`.)*

## 17. Knowledge Review

1. The tenant's four properties (data, authority, economics, audit): name each and its contract; state why the tenant is a trust boundary rather than a role.
2. The seam's three layers (the authority, the data, the audit): name the enforcement at each and the attack each refuses.
3. The shared slots' rule: who writes, who reads, and why is the tenant's "helpful" write the anti-lattice's violation?
4. The merge's seam: why does the cross-tenant citation refuse, and what is the shared hub's minimal join?
5. The noisy neighbor: the fairness queue's shape (the weighted shares), the SLA's number, and the starvation's absence — the contract's enforcement.

## 18. Chapter Examination

**Question 1 (the design):** The fleet signs two tenants: A (the burst-heavy, the 60% latency share) and B (the steady, the 40%). Design the SLA's config (the quota axes, the shares, the window), the fairness queue's weights, and the two typed refusals (the quota's exhaustion, the seam's violation) — with the audit's records for each.

**Question 2 (the attack):** The tenant A's specialist attempts three moves: (a) the read of B's `primary_cause` ("the context"), (b) the write to the shared `fleet/capacity` ("the helpful update"), (c) the citation of B's chain record in A's delegation ("the corroboration"). Walk each refusal (the layer, the type, the record), and name the one *shared* fact A legitimately reads (and its two-record check).

**Question 3 (the honesty):** The chapter's verified papers give the side channel's shape (the timing leak). State the academy's floor (the observability, the granularity's bound) and the inherited limit (the production's countermeasures), and explain why the side channel is the isolation's *hardest* test — what the battery's tenant branch can and cannot prove about it.

*(The exam's key, the rubric, and the remediation bank: `assessments/season-08/`.)*

*Chapter 08-06 of the MCP & Agentic AI Engineering Academy's Season 08. The honest notes: the tenants are simulated principals (the fixtures' A and B, scripted and seeded); the isolation machinery is real, exercised in the battery's tenant branch; the production's tenants — with contracts and adversaries of their own — remain the inherited limit, named. All third-party material cited remains the property of its respective owners.*
