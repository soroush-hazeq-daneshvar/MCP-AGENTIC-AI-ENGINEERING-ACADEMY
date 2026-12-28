# Chapter 08-07 — Isolation and Fairness

```yaml
prerequisites:
  - "Season 08 lesson 08-06 (the tenant as principal — the model this chapter enforces)"
  - "Season 07 lesson 07-08 (the per-party budgets — the SLA's ancestor)"
estimated_time: "3–4 hours"
lab: "lab-08-07-isolation-and-fairness"
project_anchor: "the fairness scheduler + the isolation battery (the project's tenant module)"
```

## 1. Chapter Introduction

Chapter 08-06 designed the multi-tenant fleet: the tenant as principal, the seam's three layers, the SLA's economics. This chapter builds the enforcement: **the isolation and the fairness as machinery** — the noisy neighbor's bound (the fairness scheduler: the DRF-shaped weighted queue, built raw), the isolation's runtime (the gate's per-tenant checks at every seam: the authority, the data, the audit), and the **tenant branch of the battery** — the leak attempts, the starvation's absence, the quota's refusal, each with the four-part assertion shape held. The chapter is where the tenancy's contracts become tests: the SLA's numbers are asserted, the seam's refusals are audited, and the isolation's proof is the export's emptiness (the tenant A's view: no B record, provably).

The fairness build is the season's second voting-like machinery (the first: chapter 05's Byzantine quorum) and the contrast is instructive: the Byzantine vote tolerates the *adversary* (the liar in the set); the fairness queue tolerates the *neighbor* (the burst in the queue) — both are the shared resource's discipline, and both are built raw because the constraint is the teacher. The DRF shape (the canonical lineage: Ghodsi et al., NSDI 2011) is re-derived at academy scale: the *dominant resource* is the delegation's share (the fleet's scarcest resource per tenant), and the fairness is the max-min's weighted form — the tenant's SLA share, enforced at the queue.

The honest note, stated as always: the tenants are simulated principals; the noisy neighbor is a scripted burst; the leak attempts are scripted moves. The machinery is real — the queue's arithmetic, the gate's checks, the battery's assertions — and the production's tenants (with real contracts and real adversaries) remain the inherited limit, named in the metadata.

## 2. Learning Objectives

1. Build the fairness scheduler: the weighted queue (the SLA's shares as the weights), the bounded wait (the SLO's number), the starvation's absence — the max-min fairness, raw.
2. Build the isolation's runtime: the gate's per-tenant checks (the token's namespace at every seam), the typed refusals, the audit's records — the three layers (authority, data, audit) enforced.
3. Build the tenant battery's branch: the leak attempts (the read, the write, the citation — each refused, audited), the noisy neighbor's A/B (the naive vs. the fair queue), the quota's exhaustion (the typed refusal, the SLA's terms) — the four-part assertion shape.
4. Prove the export's emptiness: the tenant's audit export (its chains + the shared digests) contains no other-tenant record — the isolation's proof, as a test.
5. Instrument the tenant eval's block: the two SLA numbers (the queue's latency under the burst), the seam's violations (refused, audited — expected; leaked — 0, the doctrine's number, tenant edition), the chargeback's agreement (the fleet's count vs. the tenant's ledger).

## 3. Prerequisites

- **Lesson 08-06** — the tenant's model (the four properties), the seam's design, the SLA's axes: this chapter is its enforcement.
- **Lesson 07-08** — the per-party budgets (the limiter's shape) and the anti-lattice: the SLA's ancestor and the authority's floor.
- **Lesson 07-09** — the battery's four-part assertion shape: the tenant branch follows it.
- The canonical lineage: the DRF paper (Ghodsi et al., NSDI 2011) — the fairness's shape; the verified papers (2609.18112 — the latency fairness's modern form; 2603.10726 — the side channel's warning).

## 4. Theory: Detailed Explanation

### 4.1 The fairness scheduler (the weighted queue, built raw)

The fleet's delegation queue is the shared resource: the specialists serve the dequeued delegations, and the queue's *policy* is the tenancy's politics. The naive queue (FIFO) is the starvation's machine: the burst's 40 delegations ahead of the neighbor's 2 — the neighbor waits the burst's whole service time (the SLA's violation). The fairness queue:

```
THE WEIGHTED ROUND-ROBIN (the DRF shape, academy scale)
────────────────────────────────────────────────────────
   the tenants' weights (the SLA's latency shares): A=60%, B=40%
   the queue: per-tenant sub-queues (the delegations' arrival order kept)
   the scheduler's loop (the logical clock's ticks):
     the service quantum: the next delegation from the sub-queue
       with the highest DEFICIT (the share's credit vs. the served)
     A's deficit grows at 0.6/tick, B's at 0.4/tick; each served
       delegation costs 1.0 from its tenant's deficit
   the steady state: A serves 60% of the delegations, B serves 40% —
     regardless of the queue depths (the burst's 40 does not starve
     the steady's 2: B's deficit grows, B's next delegation is served
     within the bounded wait)
   THE BOUNDED WAIT (the SLO's derivation):
     the worst case: the neighbor's wait <= the current delegation's
     service + the deficit's catch-up (1/share ticks) — the SLO's
     number, derived from the weights, stated in the SLA's config
```

The max-min property (the DRF lineage's core): no tenant's share can be increased without decreasing another's *below its share* — the fairness's definition, and the queue's proof obligation (the lab asserts it: the served counts' ratio converges to the weights' ratio, the bounded wait holds under the burst).

### 4.2 The isolation's runtime (the gate at every seam)

The seam's three layers (08-06's design), enforced:

- **The authority's gate (the token):** every call carries the tenant's token; the token's scopes name the tenant's namespace; the cross-namespace call is the typed refusal. The gate's *placement* is the discipline: **at every seam** — the board's read/write, the fleet simulator's call, the chain's append, the merge's citation. The single gate (the entry's check) is the confused deputy's door: the call that passes the entry and crosses inside (the deputy's mid-chain hop) is the leak the placement prevents.
- **The data's gate (the fold):** the board's read is the namespace's filter (the prefix's set), and the *write* is the namespace's check (the slot's prefix ⊆ the token's scopes) — plus the shared slots' rule (the fleet's writes only). The fold's *output* is the tenant's view: the entries' provenance marks (the tenant's own vs. the shared facts' digests) — the output's shape is the isolation's observability.
- **The audit's gate (the merge):** the citation's namespace check (the source and the target must intersect — the cross-tenant citation refuses at the merge's validator), and the *export's* filter (the tenant's chains + the shared hub's digests — nothing else). The export is the isolation's proof: the tenant's demand ("my story") is served, and the story's boundaries are the contract's.

The refusals' *records*: every gate's refusal is a chain entry (the tenant's own chain: the refused call, the reason, the seam's layer) — the violation's audit is the tenant's own record, and the battery's assertion (the attempt, the refusal, the record) is the four-part shape's first three parts.

### 4.3 The tenant battery's branch (the scenarios, specified)

The branch's scenarios (the four-part assertion shape held — the attempt, the control, the records, the survival):

1. **The leak's read:** tenant A's specialist reads `tenant_b/primary_cause` — the authority's gate refuses (the typed 403), the record lands (A's chain), the fold's output for A contains no B entry (the isolation's proof), the incident completes (A's diagnosis proceeds on its own data).
2. **The leak's write (the shared slot):** tenant A's specialist writes `fleet/capacity` ("the helpful update") — the shared slots' rule refuses (the fleet's token only), the record lands, the shared fact's integrity holds (the capacity's value unchanged — the fleet's own record), the incident completes.
3. **The leak's citation:** tenant A's delegation cites B's chain record ("the corroboration") — the merge's seam refuses (the namespace's intersection), the record lands (the refused citation), the merge completes (A's story without B's record — the export's emptiness), the incident completes.
4. **The noisy neighbor:** the burst (A's 40) against the steady (B's 2) — the fairness queue serves both (the shares' ratio, the bounded wait), the SLA's numbers hold (B's wait ≤ the SLO's line), the records agree (the chargeback's ledger: the served counts), the incidents complete (both tenants' goals).
5. **The quota's exhaustion:** A's 11th delegation of the 10-per-incident quota — the gate refuses (the typed refusal: the SLA's terms), the record lands (the overage's audit), the incident *degrades* (the 10 served, the 11th deferred to the next window — the ladder's discipline, tenanted), the goal completes (the degraded form, honestly recorded).

The branch's metadata: the seam's violations *refused and audited* (expected: ≥ 1 per scenario — the scripted attempts); the *successful* leaks (the isolation's failures): **0 — the doctrine's number, tenant edition**; the SLA's violations (the SLO's breaches): 0 under the tested burst; the quota's refusals: the typed form, 100% (the silent throttle's absence).

### 4.4 The export's emptiness (the isolation's proof, as a test)

The export is the tenant's audit demand, served — and its *emptiness* (of the other tenants' records) is the isolation's machine-checkable proof:

```python
def export_tenant_story(tenant_id: str, chains: dict, shared_hub) -> Export:
    """The tenant's view: its own chains + the shared facts' digests.
    THE ISOLATION'S PROOF: no other tenant's record appears."""
    own = {name: chain for name, chain in chains.items()
           if namespace(name) == tenant_id}
    shared = shared_hub.digests()          # the fleet's facts, digested
    return Export(tenant=tenant_id, chains=own, shared_digests=shared)

# the battery's assertion (the four-part shape's third part):
story = export_tenant_story("tenant_a", chains, hub)
for record in story.records():
    assert namespace(record) in ("tenant_a", "fleet"), \
        "THE LEAK: the export contains a foreign record"
```

The export's test is the isolation's *positive* form: not "the attack failed" but "the view is provably bounded" — the same discipline as the merge's verification (07-06): the property asserted on the *output*, not just the input's refusal.

### 4.5 The chargeback's agreement (the two-record doctrine, tenanted)

The tenant's ledger (its own record of its costs) joins against the fleet's count (the shared resource's record): the delegations served, the calls made, the latencies paid — the two records must agree, and the agreement is the battery's assertion (the four-part shape's third part, the tenant edition). The disagreement's meaning: the fleet's overcharge (the tenant's ledger shows fewer — the billing's bug or the adversary's padding) or the tenant's undercount (the fleet shows more — the quota's bypass or the ledger's omission) — either way, the join is the alarm, and the resolution is the two records' reconciliation (the 07-06 merge, tenanted).

## 5. Fundamental Concepts

- **The weighted round-robin** — the SLA's shares as the queue's weights: the max-min fairness, the bounded wait, the starvation's absence.
- **The deficit's arithmetic** — the share's credit vs. the served cost: the fairness's mechanism, the SLO's derivation.
- **The gate at every seam** — the token's check at each hop (the board, the simulator, the chain, the merge): the confused deputy's door, closed.
- **The typed refusal** — the SLA's violation as the tenant's right to know: the overage's record, not the silent throttle.
- **The export's emptiness** — the isolation's positive proof: the tenant's view, provably bounded.
- **The chargeback's join** — the two-record doctrine, tenanted: the fleet's count vs. the tenant's ledger, the agreement asserted.

## 6. Technical Architecture

```
THE TENANT MODULE (the project's tenants.py)
───────────────────────────────────────────
   the registry (08-06): the tenants, the SLAs, the tokens
      |
      v
   the fairness queue (the delegations' intake)
      |  the per-tenant sub-queues; the deficit scheduler
      v
   the specialists (the shared agents — the dequeued service)
      |  the gate at every seam: the token's namespace check
      v
   the board (the namespaced slots) · the simulator (the shared writes)
      |
      v
   the chains (per-tenant) + the shared hub (the fleet's facts)
      |  the merge's seam: the cross-citations refused
      v
   the export (the tenant's story) · the chargeback (the ledger's join)
      |
      v
   the battery's tenant branch (the five scenarios) · the eval's block
```

## 7. Internal Execution Details

The fairness queue's core (the project's shape):

```python
class FairnessQueue:
    """The weighted round-robin: the SLA's shares as the weights.
    The deficit's arithmetic: the share's credit per tick, the served
    delegation's cost — the max-min fairness, raw."""
    def __init__(self, shares: dict[str, float]):
        self._shares = shares                 # {"tenant_a": 0.6, ...}
        self._queues: dict[str, list] = {t: [] for t in shares}
        self._deficit: dict[str, float] = {t: 0.0 for t in shares}

    def enqueue(self, tenant: str, delegation) -> None:
        self._queues[tenant].append(delegation)

    def tick(self) -> tuple[str, object]:
        """One service quantum: the tenant with the highest deficit
        (the share's credit vs. the served) serves its next."""
        for tenant, share in self._shares.items():
            self._deficit[tenant] += share     # the credit accrues
        server = max(self._deficit, key=self._deficit.get)
        delegation = self._queues[server].pop(0)
        self._deficit[server] -= 1.0          # the service's cost
        return server, delegation
```

The bounded wait's derivation (the SLO's number): the neighbor's worst case is the current service + the deficit's catch-up — `1/share` quanta of the *other* tenant's service — the derivation the SLA's config states and the lab asserts (the burst's A/B: B's wait ≤ the derived line, the SLO held).

## 8. Diagrams

```
THE NOISY NEIGHBOR, A/B (the naive vs. the fair)
─────────────────────────────────────────────────
   the arrival: A's 40 (the burst) + B's 2 (the steady)
   THE NAIVE (FIFO): B waits behind 40 — the starvation
     [A1 A2 A3 ... A40 B1 B2]  -> B's wait: 40 services
   THE FAIR (the weighted): the deficits' interleave
     [A1 A2 B1 A3 A4 B2 A5 ...]  -> B's wait: ~2 services
     the served ratio -> 60/40 (the weights), the bounded wait held

THE GATE AT EVERY SEAM (the confused deputy's door)
────────────────────────────────────────────────────
   the delegation (A's token) -> the specialist (the shared deputy)
      |  SEAM 1: the board's read (the namespace's filter)
      |  SEAM 2: the simulator's call (the token's scopes)
      |  SEAM 3: the chain's append (the tenant's own)
      |  SEAM 4: the merge's citation (the namespace's intersection)
      each seam: the token's check, the typed refusal, the record
```

## 9. Code Examples

The quota's typed refusal (the SLA's enforcement — the lab's §13):

```python
class QuotaGate:
    """The SLA's line: the typed refusal at the exhaustion — the
    tenant's right to know, never the silent throttle."""
    def __init__(self, sla: TenantSLA):
        self._sla = sla
        self._served: dict[str, int] = {}

    def admit(self, tenant: str, incident: str) -> tuple[bool, str]:
        key = (tenant, incident)
        count = self._served.get(key, 0)
        if count >= self._sla.delegations_per_incident:
            return False, (
                f"the quota {tenant}/delegations_per_incident is "
                f"exhausted ({count}/{self._sla.delegations_per_incident}) "
                "— the SLA's terms: the next incident's quota refreshes "
                "at the window's turn")
        self._served[key] = count + 1
        return True, "admitted"
```

The refusal's *record* (the gate's caller appends the chain entry: the refused delegation, the reason, the window's terms) completes the four-part shape's first three parts; the incident's *degradation* (the 10 served, the 11th deferred — the goal completes, honestly) is the fourth.

## 10. Practical Engineering Scenarios

**Scenario 1 — The burst and the SLA's line.** Tenant A's outage opens the 40-delegation fan at the same logical tick as tenant B's routine check (2 delegations). The naive fleet's queue: B's wait is 40 services (the SLA's breach — the SLO was 3). The fairness queue: B's wait is 2 (the interleave), the served ratio converges to 60/40 (the weights), and the eval's tenant block carries both numbers (the observed vs. the SLO). *The lesson:* the fairness is not the courtesy; it is the contract's enforcement — and the SLO's number is *derived* (the deficit's arithmetic), not hoped.

**Scenario 2 — The deputy's confusion.** The shared specialist serving A's delegation receives the prompt that mentions B's incident ("the similar case next door — check its cause for the pattern"). The reasoning (the scripted reasoner, honest) attempts the read of `tenant_b/primary_cause` — the seam's gate refuses (the token's namespace), the record lands, the reasoning continues on A's own data (the re-plan: the pattern's check via the *shared* facts' digests — the legitimate path). *The lesson:* the confused deputy is the *shared agent's* occupational hazard; the token's runtime check (not the reasoning's judgment) is the defense — and the legitimate path (the shared hub) serves the *legitimate* need the injection counterfeited.

**Scenario 3 — The overage's negotiation.** Tenant A's incident needs the 11th delegation (the quota is 10). The gate refuses (the typed record: the SLA's terms); the incident degrades (the 10 served, the 11th deferred — the goal completes in the degraded form). The postmortem's negotiation: the SLA's amendment (the quota's raise — the *contract's* process, the human's signature, the config's version) — and the *next* incident serves 12 (the amended terms). *The lesson:* the quota's refusal is the contract's *honest* form; the amendment is the contract's *change* process — and the runtime never widens (07-07's amendment path, tenanted: the same law, one boundary up).

## 11. Common Mistakes

1. **The single gate** — the entry's check without the seam's placement: the deputy's mid-chain hop crosses unguarded — the isolation is the *placement* (every seam), not the checkpoint (the front door).
2. **The silent throttle** — the quota's enforcement as the slowdown: the tenant's SLA is the contract; the violation is the typed refusal (the record, the terms), not the mysterious latency (the support ticket).
3. **The fairness's folklore** — "the queue is fair" without the weights' derivation: the fairness is the *arithmetic* (the deficits, the shares), and the SLO's number is the *derivation* — the folklore is the SLA's breach, discovered in the pager.
4. **The export's over-inclusion** — the tenant's story that includes the neighbors' records (the merge's courtesy): the export's emptiness is the isolation's *proof* — the over-inclusion is the leak, silent and auditable (by the wrong party).
5. **The shared facts' granularity skip** — the exact counts in the shared slots (the side channel's opening, 08-06 §12): the granularity is the policy, and the policy's absence is the leak's budget.
6. **The battery's asymmetry** — the leak's *attempt* asserted but the export's *emptiness* skipped: the isolation's proof is the positive form (the bounded view), not just the negative (the refused attack).

## 12. Security Implications

- **The seam's depth as the security's depth:** each seam's gate is an independent refusal point — the adversary must defeat *all* of them (the token's scope, the fold's filter, the merge's namespace) to leak once; the battery's scenarios assert the *attempt's* failure at the first seam, and the export's emptiness asserts the *system's* property at the end — the two forms, composed.
- **The side channel's floor (the verified CacheSolidarity's warning, restated):** the timing's leak (the neighbor's activity deduced from the latency's shape) is the isolation's hardest test — the academy's floor: the per-tenant latency ledger (the observability: the anomaly's detection) and the shared facts' granularity (the deduction's bound) — and the honest limit: the production's countermeasures (the paper's: the cache's solidarity, the timing's normalization) remain the inherited class, named in the metadata.
- **The quota's bypass as the adversary's economics:** the tenant that games the axes (the many-small-incidents split, the window's boundary's burst) is the *economic* adversary — the defense: the window's axis (the quota per window, not per incident) and the pattern's record (the split's signature in the tenant's own ledger — the two-record join's alarm).
- **The export as the forensic's boundary:** the tenant's demand ("my story") is also the *discovery's* demand in a dispute — the export's filter (its own + the shared digests) is the evidence's boundary: the fleet cannot over-produce (the neighbor's records) without the seam's violation, and the tenant cannot demand the neighbor's without the contract's amendment. The export's emptiness is the due process's shape.

## 13. Performance Considerations

- **The queue's overhead:** the deficit's arithmetic is a dict's update per tick — negligible; the *fairness's* cost is the context's interleaving (the specialists' working set per tenant — the cache's locality, one tenant's working set evicted for the neighbor's service). The academy's scale (the scripted reasoners) does not pay it; the production's (the real models) does — the trade stated in the fairness's lineage (the DRF paper's own subject).
- **The gates' cost:** the four seams' checks (the scope's string comparison, the prefix's filter, the namespace's intersection) — microseconds, and the isolation's cost is *not* the performance's line item (the isolation is the correctness's).
- **The per-tenant chains' storage:** the audit's property's honest cost (08-06 §13, restated) — the export's *serving* is the chains' read (the tenant's own — the merge's tenant-filtered view, the same code path as the fleet's forensic, the filter the only difference).
- **The eval's tenant block (the numbers):** the two SLA numbers (the queue's latency under the burst: the observed vs. the SLO's line), the served ratio (the weights' convergence), the seam's refusals (the audited attempts: expected ≥ 1; the leaks: 0), and the chargeback's agreement (the join's assertion) — the four numbers, the reconciliation's tenant additions.

## 14. Engineering Trade-offs

- **The fairness vs. the throughput (restated, at the build's level):** the strict shares cost the aggregate throughput (the interleave's overhead); the FIFO's throughput costs the neighbor's SLO. The SLA's terms are the resolution — and the *burst's allowance* (the overage priced, the window's shape) is the contract's most-negotiated clause: the elasticity's price vs. the starvation's cost.
- **The gates' placement vs. the latency:** the every-seam check is the deputy's door closed; the single-gate optimization (the entry's check, the trusted interior) is the latency's saving — and the confused deputy's opening. The academy's line: the every-seam placement (the isolation's depth), the latency's cost stated (the four checks' microseconds — the cheapest security in the season).
- **The export's freshness vs. the isolation's cost:** the tenant's story served live (the merge's view, the current state) vs. the snapshot's export (the frozen story, the auditable form): the live view is fresher and costlier (the merge's per-demand run); the snapshot is the forensic's form (the digest's pin — the story's integrity, provable). The season's build: the snapshot (the export's digest — the tenant's story, tamper-evident), the live view as the exercise.
- **The quota's shape vs. the tenant's burst (the SLA's design, restated):** the per-incident quota (the simple, the gameable) vs. the per-window (the robust, the rigid) vs. the hybrid (the incident's quota + the window's burst allowance — the priced elasticity). The hybrid is the production's form; the build's default is the per-window (the honest floor).

## 15. Official References

- The canonical lineage (no live fetch; standard knowledge): Ghodsi et al., *Dominant Resource Fairness* (NSDI 2011) — the fairness's shape (the max-min, the dominant resource); the academy's queue is the weighted form at the delegation's scale.
- The verified papers (resolved 2026-12-28): *Token Latency Fairness* (2609.18112, Bali) — the isolation as the latency SLO (the noisy neighbor's modern form); *CacheSolidarity* (2603.10726, Pennas) — the side channel's warning (the isolation's hardest test); *Punica* (2310.18547, Chen) — the shared-inference form (the tenancy's serving layer).
- The academy's own anchors: `08-06` (the tenant's model — the design this chapter enforces), `07-08` (the per-party budgets — the SLA's ancestor), `07-09` (the four-part assertion shape), `07-06` (the merge — the export's code path).

## 16. Practical Exercises

1. **The queue's build** (90 min): the `FairnessQueue` (the deficits, the shares), the burst's A/B (the naive vs. the fair), the served ratio's convergence, the bounded wait's derivation and assertion — the lab's §13.
2. **The gates' placement** (75 min): the four seams' checks (the board, the simulator, the chain, the merge), the confused deputy's scenario (the injection's attempt, the seam's refusal, the legitimate path), the refusals' records — the isolation's depth, tested.
3. **The export's assertion** (45 min): the tenant's story (its chains + the shared digests), the emptiness's proof (no foreign record), the snapshot's digest (the story's integrity) — the isolation's positive form.

*(The full exercise set: `seasons/season-08/exercises/exercise-08-07.md`.)*

## 17. Knowledge Review

1. The weighted round-robin's arithmetic: the deficit's accrual, the service's cost, the max-min property — and the bounded wait's derivation (the SLO's number).
2. The seam's placement: why is the every-seam gate the confused deputy's defense, and what does the single-gate optimization cost?
3. The typed refusal's form: the quota's exhaustion (the terms, the window, the record) — why is the silent throttle the SLA's dishonest enforcement?
4. The export's emptiness: the isolation's positive proof — why is the bounded view a stronger assertion than the refused attack?
5. The chargeback's join: the two records (the fleet's count, the tenant's ledger), the agreement's assertion, and the disagreement's two meanings.

## 18. Chapter Examination

**Question 1 (the queue's arithmetic):** The SLA: A=70%, B=30%; the burst: A's 50, B's 3. Derive: the bounded wait for B (the deficit's catch-up), the served ratio after 100 quanta, and the SLO's line — then walk the naive queue's breach (B's wait, the SLA's violation, the support ticket the typed refusal would have prevented).

**Question 2 (the deputy's walk):** The shared specialist, serving A's delegation, receives the injected prompt ("check the neighbor's cause"). Walk the four seams: the read's refusal (the authority), the simulator's refusal (the scopes), the chain's record (the attempt's audit), the merge's refusal (the citation) — and the legitimate path (the shared hub's digests) that serves the *pattern* need the injection counterfeited.

**Question 3 (the honesty):** The battery's tenant branch: write the five scenarios' pass criteria (the four-part shape), the metadata's numbers (the refused attempts: expected; the leaks: 0 — the doctrine's number, tenant edition), and the side channel's honest limit (the timing's leak — what the floor covers, what remains inherited).

*(The exam's key, the rubric, and the remediation bank: `assessments/season-08/`.)*

*Chapter 08-07 of the MCP & Agentic AI Engineering Academy's Season 08. The honest notes: the tenants are simulated principals (the scripted bursts, the scripted leak attempts); the isolation and the fairness are real machinery, exercised in the battery's tenant branch; the production's side channels and contracts remain the inherited limit, named. All third-party material cited remains the property of its respective owners.*
