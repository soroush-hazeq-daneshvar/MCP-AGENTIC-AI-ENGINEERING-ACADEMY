# Chapter 04-08 — Audit Trails, Rate Limiting, Resource Management

```yaml
chapter_code: "04-08"
title: "Audit Trails, Rate Limiting, Resource Management"
season: "Season 04 — Advanced MCP, Security and Production"
estimated_time: "6 hours"
prerequisites:
  - "Season 04 chapters 04-01..04-06 (the controls this chapter makes visible and bounded)"
  - "Season 03 lesson 03-09 (timeouts, retries, cancellation — the per-request discipline this chapter scales)"
  - "Season 01 lesson 01-06 (bounded concurrency — the governor pattern)"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; Python 3.12)"
spec_revision: "2026-07-28 (spec citations where applicable)"
exercise_file: "exercises/exercise-04-08.md"
quiz_file: "assessments/season-04/quizzes/quiz-04-08.md"
doc_verification_date: "2026-12-22 (local corpus: spec security considerations; season 01/03 lessons for the governor/timeout patterns)"
```

## 1. Chapter Introduction

Season 04 has built controls: identity, scopes, gates, guards, filters. This chapter makes them *operative* — three capabilities without which the rest is decoration:

**Audit trails** answer the only question that matters after an incident: *who did what, when, with what payload, and did it work?* The design problem is not recording — it is recording in a way that survives the attack you are recording. The threat model for the audit store is the **compromised server itself**: an attacker with code execution wants to erase how they got in.

**Rate limiting** is resource protection at the transport layer: the `429` + `Retry-After` signal that composes with every HTTP client, keyed to the identity that actually spends the quota. **Resource management** generalizes it: per-tenant governors, per-request timeouts, output caps — the controls that make a shared, model-adjacent service survivable when one tenant, one tool, or one response turns hostile.

The chapter ends where the season has been heading: the read-only-first doctrine stated as *operative* policy — every write gated by scope **and** approval, with an audit record that carries the approval decision — and the operational rules (429 semantics, fail-open vs fail-closed, jittered backoff) that make the fleet behave under abuse.

## 2. Learning Objectives

After completing this chapter you can:

1. Define the audit-record schema (id, verified identity, method, args digest, status, duration) and defend each field.
2. Justify the args-digest over raw args: tamper-evidence and correlation without payload retention.
3. Design an append-only, tamper-evident audit pipeline: hash chains, forwarder separation, write-before-commit ordering.
4. Implement a correct token bucket (time-driven refill, `time.monotonic()`, injected clock for deterministic tests) and state its burst/sustained-rate semantics.
5. Place limits at the right layers: pre-auth per-IP (flood blinding) vs post-auth per-identity (quota fairness behind an ingress).
6. Reject quota violations with `429 Too Many Requests` + `Retry-After` — and explain why `200` + `-32603` or `403 insufficient_scope` are the wrong signals.
7. Design per-tenant concurrency governors, per-request timeouts, and output caps, each mapped to its named failure.
8. Decide fail-open vs fail-closed for a shared rate-limit store, per path, on an authenticated write-capable server.
9. State the read-only-first doctrine as operative policy and explain why write-tool audit records matter more than read records.

## 3. Prerequisites

- Chapters 04-01..04-06 (identity, scopes, approval gates, injection/SSRF defenses — the events this chapter records and bounds).
- Season 03 lesson 03-09 (timeouts/retries/cancellation); Season 01 lesson 01-06 (semaphore-bounded concurrency).

## 4. Theory: Detailed Explanation

### 4.1 The audit record: what every entry must carry

Every audit record the secure-monitoring-mcp server writes carries six fields — and the reasoning behind each is the field's defense:

| Field | Why it must be there |
|---|---|
| **Unique request identifier** | Correlates audit ↔ logs ↔ traces ↔ client reports — the join key that makes one incident reconstructible from four systems |
| **Verified identity** (from the token) | *Who* — not "someone." On an authenticated server, `subject` from `get_access_token()` is never optional: the entire point is attributing actions to principals. |
| **Method / tool name** | *What* was invoked — the action's name, stable across schema changes |
| **Args digest** | *What payload* — without retaining it (§4.2) |
| **Outcome status** | Did it work: success, tool error, protocol error, cancelled, quota-refused |
| **Duration** | Cost/performance evidence — the number that answers "was this the slow request" in a postmortem |

The traps the schema avoids by design: deployment facts (version, host, region) belong to logs and metrics — the audit trail is request facts; and the bearer token is a *credential*, never a field (04-06's log-exposure path, in a record designed to outlive everything else).

### 4.2 Args-digest, not raw args

Tool arguments are attacker-influenced and often sensitive: tokens pasted into incident text, filesystem paths, personal data, keys. Storing them raw duplicates that payload into every system that copies audit trails — shippers, backups, dashboards, grep history — the exact exposure 04-06 closed at the tool boundary, reopened at the audit boundary.

Storing a **digest** (SHA-256 of the canonicalized arguments) keeps the two properties the trail actually needs:

- **Tamper-evidence**: recompute the digest from a captured request (a wire log, a trace) and prove the record matches the action that actually ran.
- **Correlation**: join audit records to logs and traces without carrying their contents.

The digest is an engineering decision of this chapter, not a protocol mandate — no RFC specifies MCP audit schemas. The properties it buys are the requirement; SHA-256-over-canonical-JSON is the implementation.

### 4.3 Append-only and imutability — and the threat that drives them

The threat model for the audit store is not a curious reader (encryption stops readers) and not old age (rotation governs age). It is **the compromised server process itself**: an attacker with code execution wants to erase the record of how they got in and what they took. If the server can update or delete its own trail, the trail is worthless exactly when it matters.

The design consequences:

- **Append-only from the server's perspective.** The server holds *write-only* access: it can append, never update or delete. Implementations: a forwarder with credentials the server lacks (the server writes locally; a separate process ships to the central store); an object store / WORM bucket with restrictive permissions; or hash-chained records whose chain breaks on any edit.
- **Hash chaining.** Each record carries the hash of the previous one; a periodic anchor (sequence number + digest) is published or stored where the server cannot reach. Any edit or deletion breaks the chain at a *verifiable* point — tampering becomes detectable, which is the achievable property (prevention is impossible when the writer is the adversary).
- **Separation from the blast radius.** The trail must not live on the disk a disk-wiping tool can reach — co-locating evidence with the blast radius destroys both together.

### 4.4 Token buckets: burst and sustained rate

The token bucket is the rate limiter this chapter standardizes, because its semantics match quota reality. A bucket holds up to `capacity` tokens and refills at `refill_per_sec`; each request consumes one token if any remain. Two numbers, two meanings:

- **Capacity is the burst allowance** — a full bucket admits exactly `capacity` requests instantly. This burst tolerance is the *feature* that distinguishes the bucket from a flat rate: legitimate clients are bursty (a dashboard's page load fires five calls), and a flat 5/sec limiter rejects the burst the bucket absorbs.
- **Refill rate is the sustained rate** — after the burst, new requests are admitted only as tokens accrue (5/second). Requests that find an empty bucket are rejected (§4.6) — not queued, not silently delayed.

The quiz's arithmetic: capacity 10, refill 5/sec, full at t=0; twelve requests in a burst → **10 admitted, 2 rejected** (the bucket is empty at t=0; no time has elapsed, so no refill has occurred); the bucket then refills to 10 and waits. Confusing the refill rate with an instantaneous limit (or inventing same-second borrowing) are the canonical errors.

The implementation discipline that makes it correct — and testable:

- **Refill is time-driven, not call-driven.** Compute the refill from *elapsed time* since the last decision (`now - last`), not a fixed step per rejected call. Call-driven refill has two failure modes: a legitimate client after a minute of server idleness faces a nearly-empty bucket (no calls happened to trigger refill), and a hammering client *refills its own bucket with every rejection* — denial-of-service attempts earn quota.
- **`time.monotonic()` is the right clock** — wall-clock time (`time.time()`) can jump backward (NTP adjustments), making elapsed time negative and the bucket behavior undefined; the monotonic clock never goes backward.
- **An injected clock makes tests deterministic** — a rate-limit regression that sleeps real seconds is slow and flaky; a clock you control (`bucket._now = fake_now`) tests "60 seconds later, the bucket is full" as arithmetic, instantly. (The quiz's Q10 is exactly this: the buggy call-driven bucket, the time-driven fix, and the injected clock.)

### 4.5 Where the limit sits: pre-auth vs post-auth keys

Two limits at two layers, keyed differently on purpose:

- **Pre-auth (per-IP or per-connection):** before token validation you do not know the identity, and the cheap, stable key is the source IP. Its job is blinding unauthenticated floods and credential-stuffing storms *before validation spends CPU*. Token validation is not free — an unthrottled pre-auth layer is a DoS surface in itself.
- **Post-auth (per-identity):** the quota key must be the **verified identity** from the token — because behind an ingress, *every tenant shares the same few proxy IPs*: per-IP-after-auth keys the quota to the proxy, punishing victims collectively while one noisy tenant exhausts everyone; and any client-influenceable header (`X-Forwarded-For`) becomes a quota-rotation knob.

The layering is not optional: pre-auth alone is unfair (NAT/proxy victims); post-auth alone leaves the validation step itself unthrottled.

### 4.6 429 semantics vs protocol errors

A quota violation is a *refusal to schedule*, and HTTP already has the signal: **`429 Too Many Requests` with `Retry-After`**, returned *before* the request is parsed as JSON-RPC. Every HTTP client, proxy, and load balancer understands it; it composes with backoff.

The wrong answers, and precisely why:

- **`200` + JSON-RPC `-32603`** misreports a refusal-to-schedule as a failed operation — the model may read it as a tool bug and *immediately retry*, hammering the exact limit. `-32603` is for internal errors inside a request the server chose to execute.
- **`403` + `insufficient_scope`** is the spec's *scope* answer: the caller lacks permission, and re-authorizing might fix it. A quota is not a permission — no re-authorization will refill the bucket.
- **`503`** invents a fault where the server made a deliberate decision (reserved for genuine unavailability — e.g., the fail-closed store of §4.7's fleet design).

`Retry-After` is the client-facing half of the contract: a well-behaved client applies exponential backoff **with jitter** — jitter desynchronizes clients so they do not all retry on the same tick and stampede in lockstep (the thundering herd); the bucket's burst capacity absorbs the small synchronized residue.

### 4.7 Retention and the audit pipeline

**The pipeline for a three-replica deployment** (the quiz's Q7, made general):

- Each replica writes structured records to its **local append-only sink** (file or socket). A **forwarder** — a process with credentials the *server does not hold* — ships them to the central store (an append-only object store, a WORM bucket). The server has no update/delete permission there, so a compromised replica can at worst **stop writing**: a gap in the hash chain or missing sequence numbers — detectable, and itself a strong signal (a replica that stops auditing is an alert).
- **Tamper detection** is the hash chain + the external anchor: any edit breaks the chain at a verifiable point; an attacker controlling one replica can suppress *that replica's future* records but cannot edit old ones or other replicas' output.
- **Write ordering**: the audit record must be written **before the tool's effect is committed** (or as part of the same transaction). An effect without a record is an unauditable action; a record without an effect is merely a failed attempt. For approval-gated writes, the record includes the approval decision — the durable answer to "who authorized this."
- **Retention is governed by two clocks**: the compliance/legal floor (what your organization must be able to prove) and the detection window (how far back investigations must reach — long enough to cover typical dwell time), balanced against the cost of storing sensitive digests. The period is a written policy, not "whatever the disk holds."

### 4.8 Per-tenant governors and output caps

The resource-management layer for a shared server, each control mapped to its named failure:

- **Per-tenant concurrency governor** — each tenant gets a cap on in-flight tool calls (e.g., 8); beyond the cap, a brief wait then `429`. Prevents **noisy-neighbor starvation**: one tenant's parallel sweep cannot occupy every worker slot and stall the others. (The Season 01-06 semaphore pattern, keyed by tenant.)
- **Per-request timeout** — a wall-clock ceiling on each tool execution; on expiry, cancel/abandon and report. Prevents **runaway tools** (hung DB connections, infinite loops) from pinning governor slots indefinitely and cascading into fleet-wide timeouts. The governor is not a replacement for timeouts — a governor slot held forever is the same failure moved.
- **Output caps** — each tool result truncated to a byte/structure budget with an explicit truncation marker. Prevents a 50 MB log dump from blowing up the **model's context window** (04-05's bounding control, restated), the client's memory, and per-token inference cost — the resource the *caller* pays for. Output caps are context integrity, not just cost.

### 4.9 The read-only-first doctrine, operative

The doctrine stated as this season's working policy: **every mutating tool requires (1) an explicit write scope on the token** (`incidents:write`), checked at action time (04-06), **and (2) an approval gate** — a human confirmation (or a recorded policy decision) before the effect commits. Read tools stay scope-gated but approval-free. Two independent controls; either blocks alone; the agent is safe even when the model is steered (04-05's closing argument, now with the enforcement point named).

**Why the write record matters more:** a write is the point where the model's decision becomes a change in the world. The audit record is the only durable answer to "who authorized this, when, and with what payload" — and its args digest is what you recompute when someone asks whether the recorded action matches the action taken. Read records answer curiosity; write records answer *accountability*.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Audit record | id + verified identity + method + args digest + status + duration — the request facts, never deployment facts |
| Args digest | SHA-256 of canonicalized arguments: tamper-evidence + correlation without payload retention |
| Append-only (server's perspective) | The server can append, never update/delete — the compromised-server threat model |
| Hash chain + anchor | Each record hashes the previous; external anchors make edits verifiably detectable |
| Write-before-commit | The record precedes (or transacts with) the tool's effect — no unauditable actions |
| Token bucket | Capacity = burst allowance; refill rate = sustained rate; empty bucket = rejection |
| Time-driven refill | Refill computed from elapsed time since the last decision — never per-call |
| `time.monotonic()` | The never-backward clock; wall-clock jumps make elapsed time undefined |
| Injected clock | Deterministic rate-limit tests: control time instead of sleeping |
| Pre-auth / post-auth keys | Per-IP before validation (flood blinding); per-identity after (quota fairness behind proxies) |
| `429` + `Retry-After` | The refusal-to-schedule signal; composes with jittered client backoff |
| Noisy-neighbor starvation | One tenant's concurrency starving the others — the governor's named failure |
| Output cap | Byte/structure budget with a truncation marker: context integrity + cost |
| Fail-closed (write path) | Shared limiter down ⇒ refuse writes; unenforceable quota on writes is unacceptable |
| Read-only-first, operative | Writes: action-time scope check + approval gate + an audit record carrying both |

## 6. Technical Architecture

```
THE AUDIT PIPELINE (three replicas, one trail)

 replica 1 ──append──► local sink ──┐
 replica 2 ──append──► local sink ──┼──► FORWARDER (credentials the
 replica 3 ──append──► local sink ──┘      servers do NOT hold)
                                            │ ships, appends
                                            ▼
                                   CENTRAL APPEND-ONLY STORE
                                   (WORM/object; hash-chained;
                                    external anchors)
 a compromised replica can: stop writing (a GAP — an alert)
 a compromised replica cannot: rewrite history (chain breaks
   at a verifiable point; no update/delete permission)

THE LIMIT LAYERS

 client ──► [pre-auth: per-IP bucket] ──► token validation
                                              │ (CPU — protected)
                                              ▼
           [post-auth: per-IDENTITY bucket] ──► governor (per-tenant
                                                in-flight cap)
                                                 │
                                                 ▼
                                   [per-request timeout] ──► tool
                                                 │
                                                 ▼
                                   [output cap + truncation mark]
```

## 7. Internal Execution Details

**Why the record precedes the effect.** Two orderings, two defects: effect-then-record leaves a window where the action is live but unrecorded (a crash there = an unauditable action — precisely the incident class the trail exists for); record-then-effect with no transaction leaves records of effects that never happened (noise, but safe noise). The correct implementations: write-first with a completion update (status: pending → succeeded/failed, both records in the chain), or the same transaction where the effect itself is transactional (the DB commit includes the audit row).

**How the hash chain verifies.** Replay: recompute each record's `prev_hash` field against the prior record's `hash(record)`; any mismatch or sequence gap localizes the tamper to a specific record. The external anchor (a periodic digest published where the server cannot write) defeats the full-chain rewrite: an attacker can recompute a consistent fake chain, but cannot make it match the anchored digest.

**Why the forwarder, mechanically.** The server process's file/network permissions exclude the central store's update/delete paths (object-store IAM: the server's role gets `PutObject` only; the bucket has no delete policy; the forwarder's role is separate). "The server cannot delete what it cannot address" — permissions as the append-only property.

**Token-bucket arithmetic on the hot path.** `allow()` is five operations: read now, compute elapsed, `tokens = min(capacity, tokens + elapsed * refill)`, test, consume — nanoseconds, no allocation, safe to run per request *and* per tool call (the write-path governor).

## 8. Diagrams

```
TOKEN BUCKET SEMANTICS (capacity 10, refill 5/s, full at t=0)

 t=0.0  |||||||||| (10 tokens)   12 requests ──► 10 PASS, 2 REJECTED
 t=0.2  |||        (0 + 0.2*5=1)  1 more      ──► PASS
 t=1.0  ||||||     (5 tokens)     burst of 5  ──► PASS
 idle 60s           refilled to 10 (TIME-driven — no calls needed)
 hammering          rejections do NOT refill (only ELAPSED TIME does)

429 CONTRACT
  server: 429 Too Many Requests + Retry-After: 1
  client: backoff = base * 2^attempt * jitter(0.5..1.0)
          └─ jitter desynchronizes ──► no thundering herd
```

## 9. Code Examples

### 9.1 The correct token bucket (time-driven, monotonic, injectable clock)

```python
"""The rate limiter this chapter standardizes — the quiz Q10 fix, complete."""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Callable


class TokenBucket:
    """Per-identity limiter. capacity = burst; refill/sec = sustained rate."""

    def __init__(self, capacity: int, refill_per_sec: float,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.capacity = capacity
        self.refill = refill_per_sec
        self.tokens = float(capacity)
        self.last = clock()
        self._clock = clock            # injected: deterministic tests

    def allow(self) -> bool:
        """Time-driven refill: elapsed time, never per-call steps."""
        now = self._clock()
        elapsed = now - self.last                       # monotonic: >= 0
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill)
        self.last = now
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False


# Deterministic test: the clock is arithmetic, not sleep
def make_test_bucket(capacity: int = 10, refill: float = 5.0
                     ) -> tuple[TokenBucket, list[float]]:
    fake_now = [100.0]
    bucket = TokenBucket(capacity, refill, clock=lambda: fake_now[0])
    return bucket, fake_now


bucket, now = make_test_bucket()
results = [bucket.allow() for _ in range(12)]
print(f"burst of 12: {sum(results)} allowed, {12 - sum(results)} rejected")
now[0] += 60.0                                   # an idle minute — instantly
print(f"after 60s idle: allow() = {bucket.allow()} (refilled by TIME)")
```

### 9.2 The audit record + append-only chain

```python
"""The audit schema, the digest, and the hash chain — §4.1–§4.3 as code."""
import hashlib
import json
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class AuditRecord:
    request_id: str            # correlation key: logs/traces/audit join
    subject: str               # VERIFIED identity (token.subject) — never absent
    method: str                # tool or method name
    args_digest: str           # SHA-256 of canonicalized args — not the args
    status: str                # success | tool_error | quota_refused | ...
    duration_ms: float         # cost/performance evidence
    prev_hash: str             # the chain
    ts: float = field(default_factory=time.time)

    def canonical(self) -> str:
        return json.dumps(self.__dict__, sort_keys=True, separators=(",", ":"))

    @property
    def hash(self) -> str:
        return hashlib.sha256(self.canonical().encode()).hexdigest()


def args_digest(arguments: dict) -> str:
    """§4.2: tamper-evidence + correlation, without payload retention."""
    canonical = json.dumps(arguments, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


class AuditChain:
    """Append-only from the writer's perspective: append; no update/delete."""

    def __init__(self) -> None:
        self.records: list[AuditRecord] = []
        self._prev = "GENESIS"

    def append(self, **kwargs) -> AuditRecord:
        record = AuditRecord(prev_hash=self._prev, **kwargs)
        self.records.append(record)
        self._prev = record.hash
        return record

    def verify(self) -> int | None:
        """Replay the chain; return the index of the first break, or None."""
        prev = "GENESIS"
        for i, record in enumerate(self.records):
            if record.prev_hash != prev:
                return i
            prev = record.hash
        return None


# write-before-commit: record first, effect second (both statuses land)
chain = AuditChain()
rec = chain.append(request_id="req-17", subject="user-a", method="file_ticket",
                   args_digest=args_digest({"assignee": "ops@internal"}),
                   status="pending", duration_ms=0.0)
# ... the effect runs; then the completion record:
chain.append(request_id="req-17", subject="user-a", method="file_ticket",
             args_digest=rec.args_digest, status="succeeded", duration_ms=41.2)
print("chain intact:", chain.verify() is None)
```

### 9.3 The layered limiter (pre-auth IP, post-auth identity, governor)

```python
"""§4.5 + §4.8: where each limit sits and what each control prevents."""
import asyncio


class LayeredLimiter:
    def __init__(self) -> None:
        self.pre_auth = {}      # ip -> bucket (flood blinding)
        self.post_auth = {}     # subject -> bucket (quota fairness)
        self.inflight = {}      # tenant -> count (noisy-neighbor governor)
        self.tenant_cap = 8

    def pre_auth_allow(self, ip: str) -> bool:
        return self._bucket(self.pre_auth, ip, capacity=50, refill=25.0).allow()

    def post_auth_allow(self, subject: str) -> bool:
        return self._bucket(self.post_auth, subject, capacity=10, refill=5.0).allow()

    def _bucket(self, store: dict, key: str, *, capacity: int, refill: float
                ) -> TokenBucket:
        if key not in store:
            store[key] = TokenBucket(capacity, refill)
        return store[key]

    async def governed(self, tenant: str, tool_call) -> object:
        """Per-tenant in-flight cap; the request timeout is the caller's
        asyncio.wait_for (03-09) — a slot held forever is the same failure."""
        current = self.inflight.get(tenant, 0)
        if current >= self.tenant_cap:
            raise QuotaRefused(f"{tenant} concurrency cap")  # -> 429
        self.inflight[tenant] = current + 1
        try:
            return await asyncio.wait_for(tool_call(), timeout=10.0)
        finally:
            self.inflight[tenant] -= 1


class QuotaRefused(Exception):
    """Surfaces as HTTP 429 + Retry-After — never -32603, never 403."""
```

## 10. Practical Engineering Scenarios

**Scenario — the fleet under a stolen token.** An attacker with one valid token hammers the write path of a three-replica fleet. The design holds: pre-auth per-IP blunts the flood (all replicas share the ingress IPs — the pre-auth layer keys *those*), post-auth per-identity buckets bound the stolen principal fleet-wide (shared store; §4.7's fleet decision: fail-closed on writes when the store is down — degraded write availability is the correct trade for an authorization-adjacent control), the governor caps in-flight per tenant, the approval gate means each write attempt needs a human, and every attempt — approved or refused — lands in the hash-chained trail with the principal's name on it. The postmortem reads: 4,214 attempts, 3 approved (all legitimate), zero unattributed.

**Scenario — the noisy tenant.** Tenant C's agent runs a 50-way parallel metrics sweep on the shared monitoring-mcp. The governor admits 8, refuses the rest with `429` + `Retry-After: 1`; the tenant's client backs off with jitter; tenants A and B see no latency change. The sweep's results are output-capped (truncation markers on the three large payloads) — the model's context survives its own success.

## 11. Common Mistakes

1. **Raw args in audit records** — the payload replicated into every system that copies the trail; the digest carries the properties without the contents.
2. **The token as an audit field** — a credential in the record designed to outlive everything else.
3. **Server-writable audit store** — the compromised server erases the evidence; append-only + forwarder + chain is the property.
4. **Rotation confused with immutability** — rotation governs age; logrotate runs as root on the host the attacker may reach.
5. **Call-driven token-bucket refill** — the idle-legitimate-client and self-refilling-hammer failure modes (Q10).
6. **Wall-clock time for elapsed** — NTP backward jumps make elapsed negative and behavior undefined; `monotonic()`.
7. **Per-IP quotas after authentication** — behind the ingress, that keys the quota to the proxy; the identity is the key.
8. **`-32603` for quota refusals** — the model reads a tool bug and retries into the limit; `429` + `Retry-After`.
9. **Governor without per-request timeouts** — a slot held forever is the same failure moved.
10. **Backoff without jitter** — synchronized retries stampede the fleet in lockstep.
11. **Audit after the effect** — the crash window leaves live, unauditable actions; write-before-commit.

## 12. Security Implications

- The audit trail's threat model is **insider-post-compromise** — the design goal is *detectable* tampering (hash chain + external anchors), not prevention, when the writer is the adversary.
- **Rate limiting is a security control**, not a convenience: unenforceable quotas on authenticated write paths are authorization-adjacent failures — hence fail-closed on the write path.
- **429 composition is abuse-resistance**: `Retry-After` + jittered client backoff is what keeps a throttled fleet from amplifying its own load.
- **The write record is the accountability artifact** — scope, approval, digest, and outcome in one tamper-evident line: the durable answer to "who authorized this."

## 13. Performance Considerations

- `allow()` is five arithmetic operations — safe at every layer (per request *and* per tool call); the shared-store variant adds one network round trip (the accuracy/latency trade of §4.7).
- The audit write is on the request path by design (write-before-commit); the local sink is an append (microseconds); the forwarder moves the cost off-path.
- The args digest is one SHA-256 over a small canonical JSON — negligible against the tool call it records.
- Hash-chain verification is a replay over the store — an *offline* integrity job, not a per-request cost; anchors make it spot-checkable (verify the anchor digest, not the whole chain).

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Args digest over raw args | No payload replication; tamper-evidence; correlation | The payload itself needs a *separate*, access-controlled store if forensic replay is required |
| Forwarder + central WORM store | Server cannot erase; replicas isolated | One more component; shipping latency (seconds) between event and central visibility |
| Hash chain + external anchors | Verifiable tamper detection | Verification is a job, not free; anchors need a publication point |
| Per-replica in-memory buckets | Zero hot-path latency; no dependency | Fleet limit = N × limit; attacker quota scales with replica count |
| Shared-store buckets | Accurate fleet-wide | Round-trip latency; a critical dependency — hence the fail-open/closed decision |
| Fail-closed (writes) when store down | Quota enforcement never silently absent | Write availability depends on the store (reads can fail-open) |
| 429 + Retry-After | Universal client/proxy comprehension; backoff composition | Requires well-behaved clients (jitter is client-side too) |

## 15. Official References

All MCP citations are the `2026-07-28` revision; sources verified 2026-12-22 via the official GitHub repository, per the academy's site-vs-repo convention.

- MCP authorization — security considerations (the 401/403/400 error layering that 429 sits alongside; token storage/lifetime requirements): https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations
- MCP security best practices (audit guidance; the security-monitoring concerns 04-12 extends): https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices
- Season 03 lesson 03-09 (timeouts/retries/cancellation — the per-request discipline this chapter scales): `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md`
- Season 01 lesson 01-06 (semaphore-bounded concurrency — the governor pattern): `seasons/season-01/lessons/01-06-python-asyncio-engineering.md`
- Season 04 lesson 04-06 (action-time checks — the events this chapter records): `seasons/season-04/lessons/04-06-ssrf-credential-exposure-confused-deputy.md`
- RFC 9110 §15.5.14 (429 Too Many Requests semantics): https://www.rfc-editor.org/rfc/rfc9110#section-15.5.14
- NIST SP 800-92 (log management — the retention/pipeline framing; supplementary, standards-tier): https://csrc.nist.gov/pubs/sp/800/92/final

## 16. Practical Exercises

Full set in `exercises/exercise-04-08.md`. Highlights:

1. **The Q10 bucket, debugged and tested** — call-driven vs time-driven, with the injected clock.
2. **The chain, attacked** — hash chain + anchors vs three tampering attempts.
3. **The layered limiter** — pre-auth/post-auth/governor/timeout against flood, hammer, and noisy-tenant fixtures.
4. **Design: the fleet's audit pipeline** — replicas, forwarder, store, retention policy.

## 17. Knowledge Review

1. **Q:** Why is the audit store's threat model the compromised server itself? **A:** The attacker with code execution wants to erase how they got in — a trail the server can update or delete is worthless exactly when it matters; append-only + chain + forwarder makes erasure detectable or impossible.
2. **Q:** Capacity 10, refill 5/sec, full bucket, 12-request burst at t=0 — outcome? **A:** 10 admitted (the burst — the bucket's defining feature), 2 rejected (empty at t=0; no elapsed time, no refill); the bucket refills and waits.
3. **Q:** Why must post-auth quota keys be the verified identity, not the IP? **A:** Behind an ingress all tenants share proxy IPs — per-IP-after-auth keys the quota to the proxy, collectively punishing victims while one noisy tenant exhausts everyone.
4. **Q:** Why is `200` + `-32603` the wrong quota signal? **A:** It reports a refusal-to-schedule as a failed operation — the model may read a tool bug and immediately retry into the limit; `429` + `Retry-After` is the transport-layer signal every client composes with.
5. **Q:** Why does the record precede the effect? **A:** Effect-then-record leaves a crash window with live, unauditable actions — the exact incident class the trail exists for; write-before-commit (or one transaction) closes it.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-04/quizzes/quiz-04-08.md` (100 points, pass ≥ 80). Lab: `labs/season-04/lab-04-08-audit-and-rate-limiting.ipynb`.
