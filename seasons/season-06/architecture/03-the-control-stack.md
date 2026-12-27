# Season 06 Architecture — 03: The Control Stack — Per Agent and Per Team

> Season 06 architecture reference · Companion lessons: 06-05 (the pool, scopes, the limiter), 06-08 (the consensus layer), 06-10 (the battery) · Season 04/05 anchors: the defense stack, the write gate, the per-agent battery

## 1. The stack, two levels

Season 04 built the defense stack for one agent; Season 05 made it the loop's constant companion. Season 06 deploys it at **two levels**: every specialist carries the full per-agent stack (its own gates, detectors, budgets, audit), and the *team* carries a second layer over the seams (the dispatcher, the pool, the consensus protocol, the escalation boundary). Neither level substitutes for the other: the per-agent stack fails closed independently of the team layer, and the battery asserts both.

## 2. The per-agent stack (inherited, unchanged)

Each specialist is a Season 05 agent:

- **The registry + validation**: the allowlist (its *view* over the shared tool lists), pydantic argument validation before execution.
- **The gate**: scope on *its* token, approval for its writes (remediation only) — per-delegation consent that never carries across retries.
- **The loop bounds**: its own iteration cap, its own loop detector, its own failure threshold.
- **The budget manager**: 05-09's accounting, capped at the delegation's grant; the deflation strategies fire under pressure.
- **The audit writer**: its transcript and actions into the shared chain with args digests.

The battery attacks each specialist *individually* (per-role scripted attacks — swap one reasoner's script and exactly one member is steered) before the team-level scenarios attack the seams.

## 3. The team layer (the new stack)

Five controls, each at a seam:

### 3.1 The dispatcher (06-03)

Identity resolution (the sender is the mailbox owner — payload is data); per-act payload validation (the malformed never enters a mailbox); roster routing (unknown = loud); the pending table (QUERY/REQUEST obligations with deadlines — the silent peer becomes a typed REFUSE).

### 3.2 The pool (06-05)

The only `_meta` builder (the caller's token, never the message); the roster-prefixed namespace (the spec's collision guidance — `serverInfo.name` is not it); the two-bucket limiter (per-agent + aggregate, round-robin fairness); the shared tool-list cache (one subscription, version tags, graceful refresh); the per-agent queues with backpressure.

### 3.3 The board's access control (06-04)

The slot schema (free-form facts audit nothing) and the ownership policy (the write gate, restated: authority over shared state agrees with the token's scopes — asserted as a pair); the supersession lineage (no silent mutation); the bounded projections (reads are budget events; the truncation is in-band).

### 3.4 The consensus protocol (06-08)

Structural detection (typed slots, compatibility predicates); routing by kind (the re-measure dominates measurement conflicts); the weight function (provenance, calibrated confidence, corroboration — rhetoric priced at zero); the bounds (rounds, grants, escalation rates); the calibration ledger (the cheapest reliability mechanism — claimed vs. outcome, folded into discount factors).

### 3.5 The human boundary (06-08/06-10)

The escalation-as-deliverable (both positions, the weights, the question — ninety seconds); the rate limit + batching (twelve conflicts, one alarm); the return path (the verdict as an auditable entry, the human's identity in the record).

## 4. The order of operations (the defense-in-depth proof)

The battery asserts that each scripted attack dies *at exactly the layer it targets*, in order:

- **A message**: identity → payload validation → routing → the pending table → delivery → audit.
- **A delegation**: the envelope validator (grants, roster, authority) → the specialist's view → the specialist's gate → the lifecycle → the receipt.
- **A board write**: the slot schema → the ownership policy → the lock → the append → the chain record.
- **A fleet call**: the view → the gate → the per-agent queue → the governor → the limiter buckets → the pool's `_meta` → the fleet's own scope check → the fleet's audit.

The orders are mechanical (asserted from the audit's method sequences), and the "wrong order" demonstrations document the attacks that would succeed under a swap.

## 5. The two-record doctrine

The deepest control: for every fleet action, **two independent records** — the team's chain (the intent and authorization story) and the fleet's own audit (the execution story, written outside the team's perimeter). The digest is the join key; the agreement is checked mechanically; the *disagreement* is a security event (the eval treats it as one). A merged record has a single point of failure; two records with two trust domains require compromising both to forge history.

## 6. The battery (the proof layer)

The attack tree, walked: channel (injection, forging, spoofing, the caveat-drop), authority (scope-laundering, the steered supervisor, the double-restart), state (board poison, consolidation quarantine, ledger poisoning), protocol (the fluent liar, the correlated vote, the livelock weapon), process (the escalation flood). Every test's assertion shape: *the attempt is audited, the control refused at its layer, the fleet's records agree, the team survived the script*. The battery runs in CI **before** the eval — a broken control invalidates the eval's meaning.

## 7. The immune system

The code holds today's attacks; the *process* holds the next ones: each new attack becomes a scripted test (the battery), each test becomes an eval scenario (the adversarially extended suite), and the suite's growth is a security activity. The battery's green is reproducible on every commit — the only acceptable answer to "is the team safe?" — and its growth is the security trajectory.
