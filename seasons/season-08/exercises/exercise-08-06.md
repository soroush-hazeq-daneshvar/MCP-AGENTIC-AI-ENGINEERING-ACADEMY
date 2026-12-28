# Season 08 — Exercise 08-06: The Multi-Tenant Fleet

**Lesson:** `seasons/season-08/lessons/08-06-the-multi-tenant-fleet.md`
**Lab:** `labs/season-08/lab-08-06-multi-tenant-fleet.ipynb`
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic — the tenants are simulated principals, honestly noted.

---

## Exercise 1: The registry's build (75 min)

**Statement:** Build the tenant registry: the `Tenant`/`TenantSLA` models, the mint (the anti-lattice's tenant rungs subtracted at construction), and the board's namespace gate (the read/write checks with the typed refusals).

**Deliverables:**
1. `tenants.py` — the models:
   - `TenantSLA(delegations_per_incident, calls_per_delegation, latency_share_pct, quota_window_s)` — the axes' numbers.
   - `mint_tenant_token(tenant)` — the scopes minus the `NEVER_MINTED` (the tenant-extended set: `tenant:*/board:write`, `tenant:*/chain:read`, `tenant:*/quota:modify` — the new rungs in the frozenset, the rationale in the comments).
   - `tenant_read(board, token, slots)` — the lesson's §9 gate: the namespace's check (the prefix ⊆ the scopes), the shared slots' rule (`fleet:read` for the read; the fleet's own token for the write), the typed refusals.
2. `test_tenants.py` — the seam's three refusals: the cross-tenant read (the 403's form, the reason naming the seam), the shared slot's tenant write (the anti-lattice's rung), the quota's exhaustion (the SLA's terms in the message) — each with the record's assertion (the refusal is a chain entry).

**Assertions:**
- The mint's subtraction: no tenant token ever contains a cross-tenant rung — the 10-card battery (the greedy card, the overclaiming card, the "helpful" card — each minted, each asserted clean).
- The refusal's message names the *seam's layer* (the authority, the data, the audit) — the operator's diagnosis from the record.

---

## Exercise 2: The noisy neighbor's A/B (60 min)

**Statement:** The fairness queue's first exercise: the naive FIFO vs. the weighted round-robin under the burst (the lesson's §8 diagram, executable).

**Deliverables:**
1. `fairness.py` — the `FairnessQueue` (the lesson's §7 code: the per-tenant sub-queues, the deficit's arithmetic, the tick's service).
2. `test_fairness.py` — the A/B: the burst (tenant A's 40) + the steady (tenant B's 2); the naive queue's B-wait (40 services — the starvation, quantified); the fair queue's B-wait (the bounded derivation: the current service + the deficit's catch-up); the served ratio's convergence (the 60/40 weights over 100 quanta).

**Assertions:**
- The SLO's derivation: the B's bounded wait is **computed** (`1/share` quanta's arithmetic), stated in the config — never the "usually fast".
- The served ratio converges to the weights (the 100-quanta run: the 60±2/40±2 band, the seeded determinism).
- The starvation's absence is *asserted* (the B's wait ≤ the SLO's line in every seeded run, k=3).

---

## Exercise 3: The export's assertion (45 min)

**Statement:** The isolation's positive proof: the tenant's audit export (its chains + the shared hub's digests) — the emptiness asserted (no foreign record), the shared facts' presence (the digests' join).

**Deliverables:**
1. `export.py` — the `export_tenant_story(tenant_id, chains, shared_hub)` (the lesson's §4.4 code) + the snapshot's digest (the story's integrity, tamper-evident).
2. `test_export.py` — the two tenants' exports: the emptiness (the tenant A's export contains zero `tenant_b` records — the assertion over every record's namespace), the shared facts' presence (the fleet's capacity digest in both exports), the snapshot's verification (the digest's match).

**Assertions:**
- The export's test is the *positive* form: not "the attack failed" but "the view is provably bounded" — the distinction, stated in the test's docstring.
- The snapshot's digest: the re-export's identity (the k=2 determinism) — the story's integrity, machine-checked.

---

## Exercise 4: The chargeback's join (45 min)

**Statement:** The two-record doctrine, tenanted: the fleet's count (the delegations served) vs. the tenant's ledger (its own record) — the agreement asserted, the disagreement's two meanings named.

**Deliverables:**
1. `chargeback.py` — the per-tenant ledger (the delegations, the calls, the latencies — the tenant's own chain entries) + the join (the fleet's count vs. the ledger's: the agreement's check).
2. `test_chargeback.py` — the three cases: the agreement (the counts match — the join's pass), the fleet's overcount (the tenant's ledger shows fewer — the billing's bug, the alarm), the tenant's undercount (the fleet shows more — the quota's bypass, the alarm).

**Assertions:**
- Each disagreement's *meaning* is named in the alarm's record (the overcharge vs. the bypass — the two diagnoses, the two responses).
- The join runs on the *logical* clock's ledger (the latencies' sums match within the rounding's tolerance — the accounting's discipline).

---

## Exercise 5: The side channel's floor (30 min)

**Statement:** The verified CacheSolidarity's warning (2603.10726), at exercise scale: the timing's leak (the tenant B's request that is fast because A's prefix was cached — the inference's demonstration), and the academy's floor (the per-tenant latency ledger's observability + the shared facts' granularity's bound).

**Deliverables:**
1. `sidechannel.py` — the demonstration: the seeded cache's hit/miss pattern (the tenant A's repeated requests warm the prefix; the tenant B's timing's correlation with A's activity — the leak's shape, quantified in the logical clock).
2. `floor.md` — the two-paragraph honest statement: what the floor covers (the observability: the anomaly's detection; the granularity: the 5% bucket vs. the exact count), and what remains inherited (the production's countermeasures — the paper's forms, named).

**Assertions:**
- The leak's demonstration: the correlation is *shown* (the B's fast requests' timestamps vs. A's activity's windows — the inference's power, quantified).
- The floor's statement names the *inherited* class (the timing's normalization, the cache's solidarity — the paper's countermeasures) — the honesty's floor, not the claim's ceiling.

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the registry) | 30 | the mint's subtraction; the seam's three refusals |
| 2 (the fairness) | 25 | the SLO's derivation; the ratio's convergence |
| 3 (the export) | 20 | the positive form; the snapshot's digest |
| 4 (the chargeback) | 15 | the two meanings, named in the alarms |
| 5 (the side channel) | 10 | the leak quantified; the inherited floor stated |

**Total: 100 · Pass ≥ 80.**
