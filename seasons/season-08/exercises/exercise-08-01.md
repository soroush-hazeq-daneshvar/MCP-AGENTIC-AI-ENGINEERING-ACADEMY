# Season 08 — Exercise 08-01: The Distance

**Lesson:** `seasons/season-08/lessons/08-01-the-distance.md`
**Lab:** none (the audit chapter — the exercises are the budget's draft)
**Est. total time:** 3–4 hours · **Stack:** Python 3.12, pydantic v2. Offline. No frameworks, no real network — the audit is the deliverable.

---

## Exercise 1: The budget's draft (75 min)

**Statement:** For the Season 07 project's topology (`seasons/season-07/season-project/fleet-team-distributed/`), write the latency budget — the design document the lesson's §4.5 specifies, filled for a three-region deployment:

- **The matrix:** three regions (virginia, frankfurt, singapore — assumed numbers, the assumption stated: `intra: 2/5 ms (median/p99)`, `inter: 88/240 ms`, the vendor's region edge `150/400 ms`).
- **The four call-paths' deadlines, derived:** the delegation (supervisor→specialist), the board read (specialist→board), the fleet write (remediation→simulator), the vendor's cross-check (specialist→vendor).
- **The bands' re-tuning:** the heartbeat's interval (≥3× the pair's median), the probe's deadline (≥2× the pair's p99) — per pair.

**Deliverables:**
1. `budget.yaml` — the matrix, the four paths' derivations (each with the four terms shown), the bands' constants.
2. `budget_check.py` — the validator: every deadline ≥ its arithmetic; every band ≥ its multiple; the refusals named (the `ValueError` messages with the terms).

**Assertions (the self-check):**
- The delegation's deadline: work 200 + RTT 88 + allowance 152 + headroom 138 = **578ms** (± your work-term's assumption, stated).
- A config with the board read's deadline at 500ms is **refused** with the derived number in the error.
- The S07 constants (the 5s ladder, the 1s heartbeat) are *listed* as the loopback's residue — each with the gift it consumed.

---

## Exercise 2: The round-trip census (60 min)

**Statement:** Instrument the Season 07 demo's incident (`fleet-team-distributed demo`): read the project's `cli.py` and count the round-trips per delegation (the synchronous chain: send → receive → execute → reply → ACK; the board's read; the write). Then compute the pure-distance cost at the inter-region RTT:

- The count per delegation (k round-trips), from the code's walk.
- The per-delegation distance cost: `k × 88ms` (the median) and `k × 240ms` (the p99 — the tail's version).
- The incident's total (4 delegations + the fold), at both the median and the tail.

**Deliverables:**
1. `census.md` — the walk (each round-trip named, the code's line cited), the table of costs.
2. The one-paragraph conclusion: the serialization's share of the end-to-end (the distance's term vs. the work's term).

**Assertions:**
- The delegation chain is **≥ 3 round-trips** (the send, the reply, the ACK — more if the board read is in the path; state your count's reasoning).
- The incident's pure-distance cost at the p99 is **> 1 second** (the season's opening number, reproduced from your own walk).

---

## Exercise 3: The tail's demonstration (60 min)

**Statement:** With a seeded jitter matrix (the profiles: `tight` — p99 = 1.2× the median; `moderate` — 2.7×; `fat-tail` — 4×), compute the p50/p99/p999 of the board-read path (one round-trip + the work), and demonstrate the median's flattery:

- For each profile: the path's latency distribution (the seeded draws, N=1000, `random.Random(42)` — the draws deterministic), the three percentiles.
- The median-tuned deadline (the p50 + 10%): the fraction of the traffic it would miss (the false-timeout rate).
- The budget-tuned deadline (the p99-derived): the missed fraction (the tail's survival).

**Deliverables:**
1. `tail_demo.py` — the seeded draws, the percentiles, the two deadlines' misses.
2. The table: three profiles × two deadlines × the miss rates.

**Assertions:**
- The fat-tail profile's median-tuned deadline misses **> 5%** of the traffic (the median's flattery, quantified).
- The budget-tuned deadline misses **< 1%** (the allowance's term, proven).
- No wall-clock sleep anywhere — the draws are the seeded distribution's, the percentiles the arithmetic's.

---

## Exercise 4: The audit's map (45 min)

**Statement:** The lesson's §4.4 table (the four limits, the chapters, the assets) is the season's map. Extend it for *your* context: pick a system you know (a work project, an open-source fleet) and write its four-row table — the limits it has paid (with the machinery), the limits it has not (with the cost of the not-paying, named from a real incident or a plausible one).

**Deliverables:**
1. `my_map.md` — the four-row table + the one-paragraph honesty (which limit is your fleet's next debt, and why).

**Assertions:**
- Each row names *specific* machinery (a config, a test, a record) — not the adjective ("scalable", "robust").
- The unpaid row's cost is concrete (the incident's shape, the failure's mode).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the budget) | 35 | the derivations shown; the refusals named |
| 2 (the census) | 25 | the walk cited from the code; the conclusion honest |
| 3 (the tail) | 25 | the seeded discipline; the two miss rates |
| 4 (the map) | 15 | the concrete machinery; the named cost |

**Total: 100 · Pass ≥ 80.** The solutions are in the academy's answer keys — attempt first, then compare.
