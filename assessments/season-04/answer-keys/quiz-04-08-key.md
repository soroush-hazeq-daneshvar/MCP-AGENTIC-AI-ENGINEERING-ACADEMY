# Answer Key — Quiz 04-08

**Chapter:** 04-08 Audit Trails, Rate Limiting, and Resource Management · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`
**Sources:** Season 04 production facts (audit schema from this chapter's design); MCP `2026-07-28` authorization error semantics (`spec_auth_index.mdx`: 401/403 usage) for the contrast in Q6; academy charter read-only-first doctrine.

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The chapter's audit schema requires, per record: a unique request identifier (correlates log ↔ trace ↔ audit), the **verified identity** from the token (who, not "someone"), the method or tool name (what), an **args digest** (what payload, without retaining it), the outcome status (did it work), and the duration (cost/performance evidence). Identity is never optional on an authenticated server — the whole point is attributing actions to principals. **Traps:** A drops identity and the payload evidence; C stores raw args and the bearer token — the exact anti-pattern (the token in the log is a credential leak; raw args leak secrets/PII); D substitutes deployment facts for request facts, which belong in logs/metrics, not the audit trail.
**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md` §4.1 The audit record: what every entry must carry.

### Q2 — Correct: D

**Why:** Tool arguments are attacker-influenced and often sensitive: tokens pasted into incident text, paths, keys, personal data. Storing a digest (e.g., SHA-256 of the canonicalized arguments) keeps the two properties an audit trail actually needs — **tamper-evidence** (recompute the digest from a captured request and prove the record matches) and **correlation** (join audit records to logs and traces) — while not duplicating the sensitive payload into every system that copies logs: shippers, backups, dashboards, grep history. **Traps:** A and C invent performance/space motivations (the digest is about *what is retained*, not how fast); B is false — no RFC mandates audit schemas for MCP; the digest is this chapter's engineering decision.
**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md` §4.2 Args-digest, not raw args.

### Q3 — Correct: A

**Why:** The threat model for the audit store is the **compromised server itself**: an attacker with code execution in the server process wants to erase the record of how they got in and what they took. If the server can update or delete its own trail, the trail is worthless exactly when it matters. Append-only from the server's perspective — a forwarder with write access the server lacks, restrictive permissions, or hash-chained records whose chain breaks on any edit — makes erasure detectable or impossible. **Traps:** B conflates confidentiality with integrity — encryption stops *readers*, not the writer who encrypted it; C — rotation governs age, not mutability, and logrotate runs as root on the same host the attacker may reach; D co-locates the trail with the blast radius (a disk-wiping tool takes the evidence with it).
**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md` §4.3 Append-only and immutability.

### Q4 — Correct: C

**Why:** A token bucket holds up to `capacity` tokens and refills at `refill_per_sec`; a request consumes one token if any remain. A full bucket admits a burst of exactly `capacity` (10) instantly — that burst tolerance is the feature that distinguishes it from a flat rate — then admits new requests only as tokens accrue (5/second). Requests 11 and 12 at t=0 find an empty bucket and are rejected/deferred; with no later arrivals the bucket refills to 10 and waits. **Traps:** A invents same-second borrowing; B denies the bucket's defining burst property; D confuses the refill rate (a *sustained* rate over time) with the instantaneous limit (the capacity).
**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md` §4.4 Token buckets: burst and sustained rate.

### Q5 — Correct: B

**Why:** Two limits at two layers. Pre-auth, you do not yet know the identity, and the cheap, stable key is the source IP (or connection) — its job is blinding unauthenticated floods and credential-stuffing storms before token validation spends resources. Post-auth, the quota key must be the **verified identity**: behind an ingress, every tenant shares the same few proxy IPs, so per-IP-after-auth punishes victims collectively and lets one noisy tenant exhaust everyone, while a client that can influence the apparent IP (e.g., a trusted `X-Forwarded-For`) rotates its quota. **Traps:** A is the named misconception — IP-after-auth keys quotas to the proxy, not the principal; C abandons fairness and per-tenant isolation; D leaves the pre-auth surface unthrottled — token *validation* itself costs CPU and can be flooded.
**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md` §4.5 Where the limit sits: pre-auth vs post-auth keys.

### Q6 — Correct: A

**Why:** Rate limiting is resource protection at the transport layer, and HTTP already has the signal: `429 Too Many Requests` with `Retry-After`, returned before the request is parsed as JSON-RPC. Every HTTP client, proxy, and load balancer understands it, and it composes with backoff. Returning `200` + JSON-RPC `-32603` (B) misreports a *refusal to schedule* as a *failed operation* — the model may read it as a tool bug and immediately retry, hammering the exact limit; `-32603` is for internal errors inside a request the server chose to execute. **Traps:** C — 403 + `insufficient_scope` is the spec's **scope** answer (the caller lacks permission, and re-authorizing might fix it); a quota is not a permission. D invents a fault where the server made a deliberate decision.
**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md` §4.6 429 semantics vs protocol errors.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

Each replica writes structured audit records (id, identity, method, args digest, status, duration) to its local append-only sink — file or socket — and a **forwarder** with credentials the server does not hold ships them to the central store (e.g., an append-only object store or a WORM bucket); the server process itself has no update/delete permission on the central store, so a compromised replica can at worst *stop writing* (detectable: gap in the hash chain / missing sequence numbers) but cannot rewrite history. Tamper detection: each record carries the hash of the previous one (hash chain), and a periodic anchor (sequence + digest) is published or stored where the server cannot reach; any edit or deletion breaks the chain at a verifiable point. Write order: the audit record must be written **before** (or atomically with) the tool's effect — an effect without a record is an unauditable action, and the record without the effect is merely a failed attempt; for the approval-gated write tools the record includes the approval decision. Retention is governed by two clocks: the **compliance/legal** floor (what your organization must be able to prove, e.g., for incident review) and the **detection** window (how far back investigations reach — long enough to cover dwell time), balanced against the storage cost of keeping sensitive digests; the period is a written policy, not a default. An attacker controlling one replica can suppress *that replica's* future records — which is itself a strong signal (a replica that stops auditing is an alert) — but cannot edit old ones or the other replicas' output.

**Grading guide:** 4 pts per-replica write + separate forwarder with non-server credentials; 3 pts hash chain/anchor tamper detection; 3 pts write-before-commit ordering; 3 pts retention drivers; 2 pts what a compromised replica can/cannot do.
**Common traps:** the server writing directly to the central store "because it's simpler"; rotation confused with immutability; retention picked as "whatever the disk holds."
**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md` §4.3 Append-only and immutability; §4.7 Retention and the audit pipeline.

### Q8 — Reference answer

**Per-tenant concurrency governor:** each tenant gets a cap on in-flight tool calls (e.g., 8 concurrent); a call beyond the cap waits briefly then is rejected with 429. Prevents noisy-neighbor starvation — one tenant's parallel sweep cannot occupy every worker slot and stall the other two tenants. **Per-request timeout:** a wall-clock ceiling on each tool execution; on expiry the call is cancelled/abandoned and reported. Prevents a runaway tool (hung DB connection, infinite loop in a helper) from pinning governor slots indefinitely and cascading into fleet-wide timeouts. **Output caps:** each tool result is truncated to a byte/structure budget with an explicit truncation marker. Prevents a 50 MB log dump from blowing up the model's context window, the client's memory, and per-token inference cost — the resource the *caller* pays for. **Read-only-first doctrine:** every mutating tool requires (1) an explicit write **scope** on the token (`incidents:write`), checked at action time, and (2) an **approval gate** — the operation is confirmed by a human (or a recorded policy decision) before the effect commits. Read tools stay scope-gated but approval-free. The audit record matters more for writes because a write is the point where the model's decision becomes a change in the world: the record is the only durable answer to "who authorized this, when, and with what payload" — and its args digest is what you recompute when someone asks whether the recorded action matches the action taken.

**Grading guide:** 3 pts per control with its named failure; 3 pts the doctrine (scope + approval, both required); 3 pts why write audit records matter more (attribution of world-changing effects).
**Common traps:** approval gate without the scope check (or vice versa); output caps framed as "just for cost" (context integrity too); treating the governor as a replacement for per-request timeouts.
**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md` §4.8 Per-tenant governors and output caps; §4.9 The read-only-first doctrine.

### Q9 — Reference answer

**Per-replica in-memory buckets:** zero added latency, no new dependency, but the *fleet-wide* limit is `N × limit` (each replica keeps its own bucket), and consecutive requests from one identity land on different replicas — an attacker's effective quota scales with replica count and luck. Good for coarse per-replica self-protection (keep any single replica alive) and as the layer that enforces the pre-auth flood limit. **Shared store (Redis):** one bucket per identity, accurate fleet-wide, at the cost of one network round trip on the hot path, a new critical dependency, and clock/consistency subtleties (atomic `INCR`-style or Lua token bucket). **Failure mode:** for this server — authenticated, with write tools behind approval gates — the store being down should **fail-closed** on the *write* path (no verified quota ⇒ refuse writes with 503/429 and let the pre-auth/in-memory layer still serve reads) and may fail-open on the *read* path (reads are cheaper, bounded by per-replica governors and output caps). Rationale: an unenforceable quota on writes means an attacker with a stolen token can hammer approvals/DB writes at full speed; degraded availability of writes is the correct trade for an authorization-adjacent control. **Composition with clients:** every 429 carries `Retry-After`, and a well-behaved client applies exponential backoff **with jitter** — jitter desynchronizes clients so they do not all retry on the same tick and stampede the fleet in lockstep (the thundering herd); the bucket's burst capacity absorbs the small synchronized residue.

**Grading guide:** 4 pts per-replica trade-off (accuracy scales with N, zero latency); 4 pts shared-store trade-off (accuracy, latency, dependency); 4 pts the fail-open/fail-closed decision *with justification per path*; 3 pts 429 + Retry-After + jittered backoff.
**Common traps:** "fail-closed everywhere" without weighing read availability; "fail-open everywhere" on writes; jitter-free backoff after a 429.
**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md` §4.10 Rate limiting across a fleet.

### Q10 — Reference answer

**(a) The two failure modes of call-driven refill:**

1. **After idle, the bucket is empty — the returning client is starved.** Refill executes only inside the deny branch, so an idle minute performs zero refills: the legitimate client's first call back finds `tokens < 1.0` and is **rejected**, then must keep calling to earn tokens one `refill` step at a time. The bucket *should* be full (60 s × 5 tokens/s ≫ capacity 10); instead the client pays a rejection tax on return, and every 429 costs the server work while granting a fraction of a token. The mechanism: refill is coupled to call frequency, not elapsed time, so *time passing* — the thing the rate is denominated in — does nothing.
2. **Under hammering, the attacker earns quota.** Every rejected call executes `self.tokens += self.refill`: at 1,000 rejected calls/second the bucket accrues ~5,000 tokens/s (capped at capacity 10), refilling **~1,000× faster than the configured 5/s sustained rate** — and each newly accrued token admits one request. The limiter converts request volume into refill credits: the more an attacker hammers, the more they get through. The deny branch *is* the attacker's refill pump.

**(b) The corrected `allow()` — time-driven refill from elapsed monotonic time:**

```python
import time
from typing import Callable


class TokenBucket:
    """Per-identity rate limiter: capacity burst, refill sustained rate."""

    def __init__(self, capacity: int, refill_per_sec: float,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.capacity = capacity
        self.tokens = float(capacity)
        self.refill = refill_per_sec
        self._clock = clock
        self.last = clock()

    def allow(self) -> bool:
        now = self._clock()
        elapsed = now - self.last              # monotonic: >= 0, no NTP jumps
        self.last = now
        self.tokens = min(self.capacity,
                          self.tokens + elapsed * self.refill)
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False                            # deny WITHOUT refill side effects
```

`time.monotonic()` is the right clock because the refill's correctness depends on elapsed never being negative or inflated: `time.time()` can jump backward (NTP correction — elapsed < 0, tokens *removed*) or forward (a jump grants a windfall), while the monotonic clock never goes backward, so refill is pure arithmetic on real elapsed time (§4.8's rule).

**(c) Determinism via the injected clock:** the constructor takes `clock: Callable[[], float]`, so a test drives it with a fake and produces "60 seconds later" by **advancing the fake's value**, never by sleeping. A sleeping regression is slow (minutes of refill cost minutes of CI) and flaky under scheduler jitter ("after 1.0 s ≥ 4 tokens" fails on a loaded runner). The injected clock turns time into an *input*: the test asserts arithmetic — advance 60 s ⇒ tokens == capacity; the next `capacity` calls allowed; the next denied — instant, order-independent, reproducible. The same doctrine as the scripted reasoner and the seeded fixtures: nothing wall-clock-dependent in anything that must be deterministic (§9.1 is this exact fix).

**Grading guide:** (a) 5 pts per mode with mechanism (idle ⇒ empty-bucket starvation + rejection tax; hammering ⇒ refill ∝ call rate, the attacker earns quota); (b) 8 pts the time-driven implementation (elapsed × refill, `min(capacity, …)`, no deny-branch refill) + 2 pts the monotonic argument; (c) 7 pts the injected-clock design + the slow/flaky-vs-arithmetic argument.
**Common traps:** refilling inside the deny branch "as a fix" (still call-driven); `time.time()` "because it is simpler"; a test that sleeps and asserts approximate counts; forgetting `self.last = now` (elapsed grows without bound).
**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md` §4.6 Rate limiting; §4.8 (the monotonic + injected-clock rules); §9.1 The correct token bucket.
