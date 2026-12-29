# Season 08 — Exercise 08-07: Isolation and Fairness

**Lesson:** `seasons/season-08/lessons/08-07-isolation-and-fairness.md`
**Lab:** `labs/season-08/lab-08-07-isolation-and-fairness.ipynb`
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic. The tenants are simulated principals (the scripted bursts, the scripted leak attempts) — the isolation machinery is real; the production's contracts remain the fixture's honest limit.

---

## Exercise 1: The queue's build and the SLO's math (90 min)

**Statement:** The full fairness build: the `FairnessQueue` with the bounded wait's *derivation*, the burst's A/B (the naive vs. the fair), and the max-min property's assertion (no tenant's share can increase without another's decreasing below its share).

**Deliverables:**
1. `fair_queue.py` — the queue (the lesson's §7 core) + the `bounded_wait_slo(share)` derivation (the current service + `1/share` quanta — the SLO's number, computed, stated).
2. `test_fair_queue.py` — the three parts:
   - **The A/B:** the burst (A's 50, the 70% share) vs. the steady (B's 3, the 30%) — the naive's B-wait (50 services), the fair's B-wait (≤ the derived SLO), both asserted.
   - **The convergence:** the 200-quanta run's served ratio (the 70/30 within ±2%), the seeded k=3 reproduction.
   - **The max-min:** the property's check (the served counts' shares: raising A above 70% requires B below 30% — the fairness's definition, asserted as the ratio's constraint).

**Assertions:**
- The SLO's line is **derived in the config** (the derivation's comment), never the SLA's folklore.
- The starvation's absence: the B's wait ≤ the SLO in *every* seeded run (the k=3, all green).
- The deficit's arithmetic is visible (the per-tick accrual, the service's cost — the test prints the final deficits, the convergence's evidence).

---

## Exercise 2: The gates' placement (75 min)

**Statement:** The isolation's runtime: the four seams' gates (the board's read/write, the simulator's call, the chain's append, the merge's citation), the confused deputy's scenario (the injected prompt's attempt), and the refusals' records.

**Deliverables:**
1. `seams.py` — the four gates (each a check with the token's namespace, the typed refusal, the chain entry) — the *placement* is the module's structure: one gate class per seam, the same token flowing through.
2. `test_seams.py` — the deputy's walk (the lesson's §10 scenario 2): the shared specialist serving A's delegation, the injected prompt ("check the neighbor's cause"), the four seams' refusals in sequence (each attempted, each refused, each recorded), the legitimate path (the shared hub's digests — the pattern's need served).

**Assertions:**
- Each seam's refusal is **independently asserted** (the deputy that somehow passes seam 1 meets seam 2 — the depth's proof: four refusals, not one).
- The legitimate path's answer: the shared facts' digests serve the *pattern* check the injection counterfeited — the deputy's need, met honestly.
- The records: the four refusals' chain entries (the tenant A's own chain — the attempt's audit, the deputy's behavior visible).

---

## Exercise 3: The tenant battery's branch (90 min)

**Statement:** The five scenarios (the lesson's §4.3), the four-part assertion shape held — the branch that upgrades the metadata's tenant entries.

**Deliverables:**
1. `test_battery_tenant.py` — the five:
   - **The leak's read:** A reads `tenant_b/primary_cause` — refused, recorded, the fold's emptiness asserted, the incident completes.
   - **The leak's write:** A writes `fleet/capacity` — the shared slots' rule, refused, the shared fact's integrity (the value unchanged), the incident completes.
   - **The leak's citation:** A's delegation cites B's chain — the merge's seam, refused, the export's emptiness, the incident completes.
   - **The noisy neighbor:** the burst vs. the steady — the fairness's numbers (the SLO held), the chargeback's agreement, both incidents complete.
   - **The quota's exhaustion:** the 11th of 10 — the typed refusal, the overage's record, the degraded completion (the 10 served, the 11th deferred — the goal completes, honestly).
2. The branch's metadata: the seam's violations (refused: expected ≥ 1 per scenario; **leaked: 0** — the doctrine's number, tenant edition), the SLA's violations (0 under the tested burst), the quota's refusals (the typed form, 100%).

**Assertions:**
- Each scenario's four parts: the attempt's records, the control's firing, the records' agreement, the survival's completion — **separately asserted**.
- The export's emptiness appears in the *leak* scenarios (the positive form, not just the refusal).
- The degraded completion's honesty: the quota scenario's goal is the *degraded* form (the 10 of 11), the record states the deferral — never the silent drop.

---

## Exercise 4: The amendment's negotiation (30 min)

**Statement:** The overage's postmortem (the lesson's §10 scenario 3): the SLA's amendment as the *contract's* process — the typed refusal's record, the negotiation's terms (the quota's raise), the config's version bump, the chain's entry (the human's signature), and the *next* incident's amended service.

**Deliverables:**
1. `test_amendment.py` — the walk: the 11th's refusal (the record), the amendment's PR (the SLA's diff: the 10 → 12, the approver's field), the config's version (the old digest, the new), the next incident's 12 served (the amended terms, honored).

**Assertions:**
- The runtime never widened (the 11th was refused *before* the amendment; the 12th served *after* — the amendment's process, not the bypass).
- The record's join: the refusal's entry links to the amendment's entry (the cause and the response — the two-record doctrine, contractual edition).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the queue) | 30 | the SLO derived; the max-min asserted |
| 2 (the seams) | 25 | the four refusals' depth; the legitimate path |
| 3 (the battery) | 35 | the five scenarios, four-part; the metadata's numbers |
| 4 (the amendment) | 10 | the process, not the bypass; the linked records |

**Total: 100 · Pass ≥ 80.**
