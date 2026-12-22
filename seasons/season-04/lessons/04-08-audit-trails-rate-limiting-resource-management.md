# Chapter 04-08 — Audit Trails, Rate Limiting, and Resource Management

```yaml
chapter_code: "04-08"
title: "Audit Trails, Rate Limiting, and Resource Management"
season: "Season 04 — Advanced MCP, Security and Production"
estimated_time: "5–6 hours"
prerequisites:
  - "Season 04 chapters 04-03 (token validation, scopes, the read-only-first doctrine this chapter operationalizes), 04-04 (stdio server security), 04-05 (tool-result integrity and provenance), 04-06 (SSRF defense, transport hardening), 04-07 (sandboxing and access control)"
  - "Seasons 01–03: 01-05 and 01-06 (concurrency governors — timeouts, bounded parallelism, output caps — now per-tenant), 02-11 (Streamable HTTP transport), 03-02 (tool handlers), 03-08 (client engineering)"
  - "Season 03 project: monitoring-mcp and linux-ops-mcp (this chapter's audit + rate-limit + governor instrumentation lands on both)"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; Python 3.12)"
  pydantic: "v2"
  httpx: "client-side retry/backoff under 429"
spec_revision: "2026-07-28 (the statelessness backdrop: 04-03 established it; this chapter acts on it — every write path audited + limited)"
exercise_file: "exercises/exercise-04-08.md"
quiz_file: "assessments/season-04/quizzes/quiz-04-08.md"
doc_verification_date: "2026-12-22 (local corpus: tutorial-security-best-practices.mdx — audit guidance; py-run-deploy.md — statelessness + transport_security; py-run-asgi.md — middleware layer; Season 01 01-06 concurrency governors)"
```

## 1. Chapter Introduction

Chapters 04-03 through 04-07 built the perimeter: token validation, scope gating, sandboxing, SSRF defense, tool-result integrity. Each control answers *"who can reach what, and under what constraints."* None of them answers *"what happened while they were reaching it."* And none of them answers *"how do you stop one legitimate, authenticated tenant from starving every other legitimate, authenticated tenant of server resources?"*

This chapter is the operational-security layer: the audit trail that survives the attacker, the rate limiter that enforces fairness, and the resource-management controls that bound every call's cost. Together they close the loop 04-03 opened: the read-only-first doctrine is a **policy** — an auditable, enforced statement that every write path requires a scope and an approval gate. The server these chapters protect is not a demo; it is the fleet's production surface, and in production the policy must be visible and the limits must be real.

We build three subsystems: an append-only audit middleware that records *who did what, when, with which arguments, and what happened* — with a digest instead of the raw payload; a token-bucket rate limiter that enforces per-identity quotas even behind a shared ingress; and per-tenant concurrency governors, per-request timeouts, and output caps that prevent noisy-neighbor starvation. All three sit at the ASGI middleware layer described in `py-run-asgi.md`, and all three are bound by the `2026-07-28` rule that every request is a self-contained POST: limits are per-request, not per-session.

> **Sources used in this chapter** (local corpus, verified 2026-12-22): `tutorial-security-best-practices.mdx` § Accountability and Audit Trail Issues (the audit mandate), § Scope Minimization (the elevate-and-log pattern); `py-run-deploy.md` (statelessness across workers, transport_security as the go-live gate); `py-run-asgi.md` (middleware, custom routes); `spec-basic_transports_streamable-http.mdx` § Security & Endpoint (Origin validation as pre-auth primitive); Season 01 01-06 (concurrency governors — timeouts, bounded parallelism, output caps).

## 2. Learning Objectives

After completing this chapter you can:

1. **Define the audit record schema** — the six fields every record carries (request id, verified identity, method/tool name, args digest, outcome status, duration) — and explain why each field matters and what the digest replaces.
2. **Implement an append-only audit sink** — JSON-lines to a file or forwarder, with the server process holding no update/delete path — and state the threat model it addresses (compromised server rewriting its own trail).
3. **Build a token-bucket rate limiter** that refills by elapsed time, not per-call; test it deterministically with an injected clock; and explain burst tolerance versus sustained rate.
4. **Design the two-layer rate limiting stack**: pre-auth per-IP/connection to blunt unauthenticated floods; post-auth per-identity buckets that key on the verified token, not the shared proxy IP.
5. **Return `429 Too Many Requests` + `Retry-After`** when a quota is exhausted, and articulate why `200` + JSON-RPC error or `403 insufficient_scope` are the wrong signals.
6. **Deploy per-tenant resource controls**: a concurrency governor (in-flight cap), per-request wall-clock timeout, and output caps with truncation markers — and name the failure each prevents.
7. **Apply the read-only-first doctrine operationally**: every write tool checks a scope AND an approval gate; the audit record documents both; the write-path rate limit is tighter than the read path.
8. **Extend rate limiting across a fleet** — compare per-replica in-memory buckets to shared-store (Redis-style), decide the fail-open/fail-closed posture, and compose `429` + `Retry-After` with jittered client backoff.

## 3. Prerequisites

- **Season 04-03**: the token verifier, `get_access_token()`, the read-only-first doctrine (scope + approval gate), the 401/403 error table.
- **Season 04-07**: the sandbox harness and the `AllowedRoots`/`host_command` containment pattern — audit records and rate limits are the next two entries in the harness.
- **Season 01 01-06**: concurrency governors — timeouts, bounded `Semaphore`-based parallelism, output caps. Those were per-process mechanical protections; this chapter upgrades them to per-tenant service controls.
- **Software**: Python 3.12, `mcp` 2.4.0, `pydantic` v2, `pytest` + `anyio`, `httpx`. The audit sink uses only stdlib (`json`, `hashlib`, `datetime`); the token bucket uses `time.monotonic()` (or an injected clock for tests). No external databases, no paid APIs.

## 4. Theory: Detailed Explanation

### 4.1 The audit record: what every entry must carry

An audit record is the durable answer to *"who did what, when, with what payload, and what happened."* Six fields cover the question for an MCP server, and every one of them is present in the schema this chapter deploys:

| Field | Type | Content |
|---|---|---|
| `request_id` | string (UUID) | The per-request correlation identifier — ties this audit line to the log line, the trace span, and (eventually) the database query. Minted at the edge, before the verifier runs. |
| `subject` | string | The verified identity from the token: `AccessToken.client_id` and `AccessToken.subject`, combined as `"client_id:subject"` so the record attributes the action to a principal. On an authenticated server, this field is never empty. |
| `method` | string | The JSON-RPC method (`tools/call`, `resources/read`, `prompts/get`) or, for tool calls, the full `"tools/call {tool_name}"` — identical to the SDK's span name, so audit ↔ trace joins are exact. |
| `args_digest` | string (hex) | The SHA-256 digest of the canonicalized tool arguments — not the arguments themselves. (See §4.2.) |
| `outcome` | string | `"ok"`, `"error"` (tool-level `is_error=True`), `"auth_error"` (401/403 — the request never reached a tool), `"gov_error"` (governor rejection — 429, timeout, output cap). |
| `duration_ms` | integer | Wall-clock duration from the edge to the response start, in milliseconds. The field that turns the audit trail into a latency heatmap. |

Two additional fields appear on write-path records: `scopes_present` (the scopes on the token) and `approval_ref` (the approval-gate decision identifier — a UUID minted when the human confirmed the action). These are the operationalization of 04-03's read-only-first doctrine; they make the write path auditable at two distinct control points.

The record is a single JSON line, because JSON-lines is append-only by construction, parseable by any log shipper, and human-readable for `grep` in an incident.

```python
# The audit record shape — a typed dataclass that serializes to JSON-lines
from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from typing import Any


@dataclass
class AuditRecord:
    request_id: str
    subject: str
    method: str
    args_digest: str
    outcome: str
    duration_ms: int
    scopes_present: list[str] | None = None
    approval_ref: str | None = None

    @classmethod
    def from_request(
        cls,
        request_id: str,
        subject: str,
        method: str,
        arguments: dict[str, Any] | None,
        outcome: str,
        duration_ms: int,
        scopes: list[str] | None = None,
        approval_ref: str | None = None,
    ) -> AuditRecord:
        """Create an audit record with the canonicalized args digest."""
        return cls(
            request_id=request_id,
            subject=subject,
            method=method,
            args_digest=cls._digest(arguments or {}),
            outcome=outcome,
            duration_ms=duration_ms,
            scopes_present=sorted(scopes) if scopes else None,
            approval_ref=approval_ref,
        )

    @staticmethod
    def _digest(args: dict[str, Any]) -> str:
        """SHA-256 of canonicalized JSON — deterministic across machines."""
        canonical = json.dumps(args, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def to_json_line(self) -> str:
        return json.dumps(
            {
                "request_id": self.request_id,
                "subject": self.subject,
                "method": self.method,
                "args_digest": self.args_digest,
                "outcome": self.outcome,
                "duration_ms": self.duration_ms,
                "scopes_present": self.scopes_present,
                "approval_ref": self.approval_ref,
            },
            sort_keys=True,
        ) + "\n"
```

### 4.2 Args-digest, not raw args

Tool arguments are attacker-influenced and often sensitive. A user pastes an incident token into `query_logs("prod cluster", token="sk-abc123def")`; the model faithfully calls the tool; the raw arguments now contain a credential whose lifetime is the tool call. Storing that credential in the audit log duplicates it into every system that copies logs — shippers, backups, dashboards, `grep` sessions, incident dumps. It becomes the thing the attacker exfiltrates from an S3 bucket.

A digest replaces the raw arguments with a SHA-256 hash of their canonical JSON form, computed before the record leaves the server. The digest preserves two properties the audit trail actually needs:

1. **Tamper-evidence.** Given a captured request (from a replay or a network capture), recompute the digest and verify it matches the record. If it does not, the record describes a different payload than the one received — the trail has been tampered with or the record was not written from the real request.

2. **Correlation.** Join audit records to log lines, trace spans, and (with the same digest) to each other — "find every record whose arg-digest matches the one from this incident's tool call" — without retaining the sensitive payload in every copy of the trail.

The digest does not compress the arguments or make the record faster. It is *what you retain* versus *what you ship to the audit store* — the actual payload is available only in the request body that reached the server, which is transient, and in the record, which is not. Removing the payload from the record limits the blast radius of a leaked audit store.

### 4.3 Append-only and immutability

The threat model for the audit store is the **compromised server itself**. An attacker with code execution in the server process wants to erase the record of how they got in and what they took. If the server can update or delete its own trail, the trail is worthless exactly when it matters.

The property the store must have is **append-only from the server's perspective**. The server process has no UPDATE or DELETE path to the store — only INSERT (append). The store lives elsewhere: a separate file on a volume the server can only write-append, a socket to a forwarder process running as a different user, or an object store whose credentials the server lacks (only the forwarder holds the write token). The forwarder ships records from the server's local append-only sink to the central store, and the central store's permissions deny the server direct access.

Tamper detection then has two layers:

- **Hash chain.** Each record carries the SHA-256 of the previous record's JSON line. Any edit or deletion anywhere in the chain breaks the hash at the following record — the chain fails verification at the first altered entry. A periodic **anchor** (the latest sequence number and chain hash, published to a write-once location the server cannot reach — a separate bucket, a separate table) limits the window an attacker can destroy: only records after the last anchor are disposable.

- **Gap detection.** A compromised replica can *stop writing* — it cannot delete what was already written, but it can go silent. That silence is itself a signal: a scheduled job on the central store counts records per replica per minute; a replica whose count drops to zero for a detection window (longer than its normal idle period) is a replica that has stopped auditing. The alert fires on the gap, not on the content.

Write-ordering matters: the audit record must be written **before** (or atomically with) the tool's effect. An effect without a record is an unauditable action; a record without the effect merely describes a planned action that never occurred — both are integrity violations. For write tools behind the approval gate, the record captures the gate's decision (the `approval_ref`), making it the single durable answer to "who authorized this, when, and with what payload." A read tool's record is informational; a write tool's record is the control that closes the accountability loop from 04-03.

```python
"""Append-only audit sink: a file the server can only append to.

In production, replace this with a socket to a forwarder process.
The forwarder holds the credentials; the server holds none.
"""
from __future__ import annotations

import os
from pathlib import Path


class AuditSink:
    """Append-only JSON-lines audit sink.

    Opens the file `O_APPEND|O_CREAT|O_WRONLY` — no truncation, no seeking.
    The server process never reads from this file.
    """

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._fd: int | None = None

    async def open(self) -> None:
        self._fd = os.open(
            str(self._path),
            os.O_APPEND | os.O_CREAT | os.O_WRONLY,
            0o600,
        )

    async def write(self, record: AuditRecord) -> None:
        assert self._fd is not None
        line = record.to_json_line()
        os.write(self._fd, line.encode("utf-8"))

    async def close(self) -> None:
        if self._fd is not None:
            os.close(self._fd)
            self._fd = None
```

### 4.4 Token buckets: burst and sustained rate

The token bucket is one number: `tokens`. It starts at `capacity`, decrements by 1 per request (consuming a token), and refills at `refill_per_sec` (e.g., 5 tokens/second) — always capped at `capacity`. The two parameters answer different questions:

- **`capacity`** — how large a burst the bucket tolerates before it says no. A full bucket with `capacity=10` admits 10 requests instantly, zero wait. That burst tolerance is what distinguishes a token bucket from a flat rate limiter and what prevents it from punishing legitimate traffic spikes (a client that sends five requests in a tight loop is not abusing the server; it is using the batch pattern the stateless design encourages).

- **`refill_per_sec`** — the sustained rate, the long-term ceiling. Once the bucket is empty, new tokens arrive at 5/second, and requests are admitted only as fast as tokens accrue.

The implementation must refill by **elapsed time**, not by call count. A call-driven refill (add `refill` tokens on each `allow()` call that finds the bucket empty) has two failure modes: after an idle period of one minute, a legitimate client's first request finds the bucket in whatever state the last caller left it — the 300 tokens that should have refilled during the idle minute are lost, and the legitimate client is rejected; and a client that hammers rejected requests triggers a refill on every rejection, accruing tokens from its own failures — a self-replenishing denial of the limit. Time-driven refill with `time.monotonic()` fixes both.

```python
"""Token bucket — time-driven refill, capacity + sustained rate.

Contract: allow() consumes one token if any are available; otherwise
refills from elapsed time and checks again.  For testing, pass clock=
for deterministic refill (injected clock).
"""
from __future__ import annotations

import time
from collections.abc import Callable


class TokenBucket:
    """Per-identity rate limiter. capacity=b, refill=r tokens/sec."""

    def __init__(
        self,
        capacity: int,
        refill_per_sec: float,
        *,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._capacity = float(capacity)
        self._tokens = self._capacity
        self._refill = refill_per_sec
        self._last = (clock or time.monotonic)()

    def allow(self, clock: Callable[[], float] | None = None) -> bool:
        """Consume one token if available; refill from elapsed time first.

        When the test-injected clock is not the env one, pass it explicitly.
        """
        now = (clock or time.monotonic)()
        elapsed = now - self._last
        if elapsed > 0:
            self._tokens = min(self._capacity, self._tokens + elapsed * self._refill)
        self._last = now

        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False
```

In tests, the injected clock makes the bucket deterministic: advance time a fixed delta and the refill is exactly `delta * refill_per_sec` tokens, reproducible on every run. Sleeping in a rate-limit test is non-deterministic by the scheduler; an injected clock with zero real wall-clock delay makes the test fast and the assertions exact:

```python
# Test: injected clock — deterministic refill assertions
def test_burst_and_refill():
    clock_val = 0.0

    def clock() -> float:
        return clock_val

    b = TokenBucket(capacity=10, refill_per_sec=5.0, clock=clock)

    # Burst: all 10 pass at t=0
    for _ in range(10):
        assert b.allow(clock=clock)
    # 11th is rejected
    assert not b.allow(clock=clock)

    # Advance 0.4 seconds — 2 tokens refilled (5.0 * 0.4)
    clock_val += 0.4
    assert b.allow(clock=clock)
    assert b.allow(clock=clock)
    assert not b.allow(clock=clock)

    # Advance to full refill — back to capacity
    clock_val += 10.0
    for _ in range(10):
        assert b.allow(clock=clock)
    assert not b.allow(clock=clock)
```

### 4.5 Where the limit sits: pre-auth vs post-auth keys

Rate limiting has two layers because the server doesn't know who the caller is until token validation completes — and token validation itself costs CPU. The design is:

**Layer 1 — pre-auth, per-IP (or per-connection).** Before the Authorization header is parsed, the only stable key is the source IP. This layer blunts unauthenticated floods — credential-stuffing storms, port scans, an attacker firing 10,000 unauthenticated POSTs in a second. Its limits are coarse: a few hundred requests per second per IP, enough that legitimate traffic never hits it. It runs as a middleware that reads `request.client.host` and returns `429` before the verifier is invoked.

**Layer 2 — post-auth, per-identity.** After the token verifier returns `AccessToken`, the quota key is the verified identity — `f"{token.client_id}:{token.subject}"` — not the source IP. This matters because behind an ingress or load balancer, every tenant shares the same small set of proxy IPs. A per-IP limit applied after authentication punishes all tenants collectively when one misbehaves; a per-identity limit isolates quotas to the principal that holds the token. The identity is stable; the IP is transient and shared.

The spec's transport layer reinforces this split at a different level: the `Origin` header validation in `spec-basic_transports_streamable-http.mdx` § Security & Endpoint already rejects cross-origin requests before they reach the JSON-RPC stack. The pre-auth rate limiter sits beside that check, not replacing it — different gates, same layer.

### 4.6 429 semantics vs protocol errors

When a client exceeds its quota, the correct response is **HTTP `429 Too Many Requests`** with a `Retry-After` header (seconds until the next token is available). The response is returned before the JSON-RPC machinery runs — the body is empty or a plain-text explanation, not a JSON-RPC error.

The alternatives in the quiz traps are deliberate mistakes:

- **HTTP 200 + JSON-RPC `-32603` (Internal Error):** misreports a *refusal to schedule* as a *failed operation*. The model sees a tool error and may immediately retry (the tool "failed", the model re-calls it), hammering the exact limit the 429 was meant to enforce. `-32603` is for errors inside a request the server chose to execute; a rate limit is the server choosing not to execute it.

- **HTTP 403 + `insufficient_scope`:** that is the authorization spec's answer for a valid token missing a needed scope — the client should step up and re-authorize. A rate limit is not a permission problem; a wider scope does not buy more tokens. Cross-wiring 403 and 429 confuses the client's recovery path.

`429` is the transport-layer signal every HTTP client, proxy, and load balancer already knows. It composes with backoff: a well-behaved client reads `Retry-After`, waits that many seconds **plus jitter**, and retries. Jitter desynchronizes clients so they do not all retry on the same tick and stampede the server — the thundering herd. The bucket's burst capacity absorbs the small synchronized residue.

```python
"""ASGI middleware: two-layer rate limiter with 429 responses."""
from __future__ import annotations

from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Receive, Scope, Send

from mcp.server.auth.middleware.auth_context import get_access_token


class RateLimitMiddleware:
    """Pre-auth per-IP limiter; post-auth per-identity limiter — in that order."""

    def __init__(
        self,
        app: ASGIApp,
        pre_auth_capacity: int = 300,
        pre_auth_rate: float = 100.0,
        post_auth_capacity: int = 10,
        post_auth_rate: float = 5.0,
    ) -> None:
        self._app = app
        # Pre-auth: coarse per-IP
        self._pre_capacity = pre_auth_capacity
        self._pre_rate = pre_auth_rate
        self._pre_buckets: dict[str, TokenBucket] = {}
        # Post-auth: per-identity (keyed on client_id:subject)
        self._post_capacity = post_auth_capacity
        self._post_rate = post_auth_rate
        self._post_buckets: dict[str, TokenBucket] = {}

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        request = Request(scope, receive)

        # Layer 1: pre-auth per-IP
        ip = request.client.host if request.client else "unknown"
        pre_bucket = self._pre_buckets.setdefault(
            ip, TokenBucket(self._pre_capacity, self._pre_rate)
        )
        if not pre_bucket.allow():
            await self._send_429(send, retry_after=1)
            return

        # Layer 2: post-auth per-identity (only if auth succeeded)
        # The auth middleware must have already run — get_access_token()
        # returns None if it hasn't, meaning unauthenticated; we let
        # those through the pre-auth layer only and the auth middleware
        # itself returns 401.
        token = get_access_token()
        if token is not None:
            identity = f"{token.client_id}:{token.subject}"
            post_bucket = self._post_buckets.setdefault(
                identity, TokenBucket(self._post_capacity, self._post_rate)
            )
            if not post_bucket.allow():
                await self._send_429(send, retry_after=2)
                return

        await self._app(scope, receive, send)

    @staticmethod
    async def _send_429(send: Send, retry_after: int) -> None:
        response = Response(
            content=b"",
            status_code=429,
            headers={"Retry-After": str(retry_after)},
        )
        await response(scope=None, receive=None, send=send)
```

Note: the per-IP bucket dictionary grows without bound. In a real deployment, an LRU eviction with a TTL on idle entries keeps memory bounded; the pre-auth buckets are for coarse flood protection, not long-term identity tracking.

### 4.7 Retention and the audit pipeline

The audit pipeline has four stages: **write (per replica) → forward (separate process) → central store (append-only) → re-verify (scheduled)**.

Each replica writes records to its local append-only sink (the file or socket from §4.3). A **forwarder** — a separate process, running as a different user, holding credentials the server process lacks — reads from the local sink and ships records to the central store (an object store with WORM semantics, an append-only database table, a write-once filesystem). The server process itself has no update or delete permission on the central store; it can at worst stop writing, which is itself detectable (§4.3).

**Retention** is governed by two clocks:

- **Compliance floor.** The minimum period your organization must be able to prove for incident review, regulatory compliance, or contractual obligation. This is a written policy — not a default, not "whatever the disk holds." For a security service, 90 days is a common floor; for a financial or healthcare service, the floor is higher and the storage medium has legal requirements (WORM compliance).

- **Detection window.** How far back investigations reach. This should cover the longest plausible attacker dwell time — the gap between compromise and detection. A dwell time of 30 days says keep at least 60 days of records, so the full dwell window is searchable.

The retention policy is **split**: the forwarder's local buffer is short (hours — enough to survive a temporary central-store outage); the central store is long (the compliance floor). When a record exceeds the central store's retention, it is deleted according to a scheduled lifecycle policy — and the deletion itself is logged, closing the chain.

### 4.8 Per-tenant governors and output caps

Three controls prevent one tenant from consuming resources that belong to others — or to the model itself. Each control has a named failure mode and a correct engineering response:

**Per-tenant concurrency governor.** Each tenant (keyed on the verified identity) gets a cap on in-flight tool calls — e.g., 8 concurrent. A call beyond the cap is queued briefly (a bounded FIFO of depth equal to the cap, so a tenant can pipeline), then rejected with `429` if no slot opens within a short wait. Prevents **noisy-neighbor starvation**: one tenant's parallel sweep of 50 `query_metrics` calls cannot occupy every worker slot and stall the other two tenants. The governor is an `asyncio.Semaphore` keyed by identity, acquired before the tool handler and released in a `finally` block.

**Per-request timeout.** A wall-clock ceiling on each tool execution — e.g., 30 seconds. On expiry, the call is cancelled (`asyncio.Task.cancel`), the handler's `CancelledError` is caught, and the request returns early with a timeout indication. The governor slot is freed. Prevents a **runaway tool**: a hung database connection, an infinite loop in a helper function, a `subprocess.run` waiting on a stuck child — any of which would pin a governor slot indefinitely and cascade into fleet-wide timeouts if every slot fills with stuck work.

**Output caps with truncation marker.** Each tool result is truncated to a byte or structure budget — e.g., 256 KiB of JSON-serialized output. The truncation is explicit: the result includes a `_truncated: true` marker and a `_truncated_at: 262144` field so the client knows the output is partial. Prevents a **context blowout**: a 50 MB log dump from `query_logs("*")` that fills the model's context window, evicts the conversation state, and costs the caller per-token inference charges proportional to the dump size — the *caller* pays for that excess, and the output cap is the server saying "no, I will not let you pay for 50 MB of log lines in a single tool result."

```python
"""Per-tenant concurrency governor with bounded wait."""
from __future__ import annotations

import asyncio
from collections import defaultdict


class TenantGovernor:
    """Limit in-flight tool calls per tenant."""

    def __init__(self, per_tenant_limit: int = 8, queue_depth: int = 8) -> None:
        self._limit = per_tenant_limit
        self._queue_depth = queue_depth
        self._semaphores: dict[str, asyncio.Semaphore] = defaultdict(
            lambda: asyncio.Semaphore(per_tenant_limit)
        )

    async def acquire(self, tenant_id: str, wait_seconds: float = 0.5) -> bool:
        """Acquire a slot for tenant_id. Returns True if acquired, False if denied."""
        sem = self._semaphores[tenant_id]
        try:
            await asyncio.wait_for(sem.acquire(), timeout=wait_seconds)
            return True
        except asyncio.TimeoutError:
            return False

    def release(self, tenant_id: str) -> None:
        self._semaphores[tenant_id].release()
```

### 4.9 The read-only-first doctrine

Chapters 04-03 and 04-07 established the doctrine; this chapter operationalizes it. The rule: **every mutating tool requires (1) an explicit write scope on the token and (2) an approval gate** — a human decision (or a recorded policy decision) confirmed before the effect commits. Read tools remain scope-gated but approval-free.

The write path in the server now carries three controls at three layers:

1. **The scope check (handler).** `get_access_token().scopes` must contain the tool's write scope. Absent → the tool returns a scope challenge (the handler builds a `WWW-Authenticate` with `insufficient_scope` and `scope="incidents:write"`).

2. **The approval gate (handler, before the effect).** The handler mints an approval request (a UUID), returns an `InputRequiredResult` (MRTR — Seasons 02, 03) asking the user to confirm, and only commits on the retry with the approved UUID. The audit record stores the `approval_ref` — the UUID that ties this commit to the approval decision.

3. **The audit record (after both gates passed).** The record carries `scopes_present` and `approval_ref`. An auditor reconstructing the chain can answer: *was the scope present? was the approval given? what was the payload?*

The write path's rate limit is stricter than the read path — capacity 3, refill 1/second, because writes are the point where the model's decision becomes a change in the world, and the blast radius of a write overrun (approval fatigue, DB spike, incident-trigger cascade) is larger than a read storm. The audit record is the control surface that makes this enforceable: a write without an audit record is a finding.

### 4.10 Rate limiting across a fleet

With `N` replicas, per-identity limits have two implementations, each with a distinct trade-off.

**Per-replica in-memory buckets.** Each replica holds its own `TokenBucket` per identity. The fleet-wide effective limit is `N × limit` — a client whose requests land on different replicas gets `N` times the quota. This is not a design flaw for every use case: it is the right answer for coarse per-replica self-protection (keep any single replica alive under load), for the pre-auth flood layer, and for deployments where the number of replicas is small and the burst tolerance already exceeds the per-replica capacity. It adds zero latency — no network call, no new dependency.

**Shared store (Redis-style).** One bucket per identity in a shared store, with atomic operations (`INCR`-style or a Lua script that implements the token bucket). The fleet-wide limit is exact — one identity, one quota, no matter how many replicas. The cost is one network round trip on the hot path, a new critical dependency, and consistency subtleties (clock drift between the Redis server and the replicas). For the post-auth per-identity layer on an authenticated server with write tools, this is the right answer.

**Fail-open vs. fail-closed.** When the shared store is unreachable, the write path should **fail-closed**: no verified quota → refuse writes with `503` or `429`, and let the pre-auth in-memory layer still serve reads. Writes are the bounded, approval-gated path where an unenforceable quota means an attacker with a stolen token can hammer approvals and DB writes at full speed. Reads are the cheaper, self-limited path; they can fail-open (trust the per-replica governor) because read-only access bounded by per-request timeouts and output caps is the lower-risk fallback. The decision is per-path, not per-server.

**Client backoff.** Every `429` carries `Retry-After`. A well-behaved client applies exponential backoff **with jitter** — a random offset added to the wait time, so clients do not all retry on the same tick and stampede the fleet (the thundering herd exactly).

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Audit record | A JSON-lines entry recording request_id, subject, method, args_digest, outcome, duration_ms — the durable answer to "who did what." |
| Args digest | SHA-256 of canonicalized JSON arguments; retains tamper-evidence and correlation without preserving the sensitive payload. |
| Append-only | The server process holds no UPDATE/DELETE path to the audit store; a separate forwarder ships records. |
| Hash chain | Each record carries the hash of the previous one; any alteration breaks the chain at the next entry. |
| Token bucket | A rate limiter with capacity (burst tolerance) and refill rate (sustained ceiling); refills by elapsed time, not per-call. |
| Pre-auth / post-auth | Two-layer limiting: pre-auth keys on IP (flood protection before token validation costs CPU); post-auth keys on identity (fairness per principal). |
| 429 Too Many Requests | The HTTP transport-layer signal for rate limiting; carries `Retry-After`; not a JSON-RPC error. |
| Per-tenant governor | An `asyncio.Semaphore` keyed by identity, capping concurrent tool calls per tenant. |
| Output cap | A byte/structure budget on each tool result with an explicit truncation marker. |
| Read-only-first | Every write tool requires scope + approval gate; the audit record documents both. |
| FIFO / fail-closed | The write-path rate limit refuses when the shared store is down; reads may fail-open under per-replica limits. |
| Jittered backoff | Exponential backoff with a random offset — desynchronizes clients after a `429` to prevent thundering herds. |

## 6. Technical Architecture

```
Request path through the three subsystems:

Client ──► HTTP POST ──►┌── transport-security layer (04-04, deploy.md) ──┐
                         │  Origin + Host validation                        │
                         └─────────────┬───────────────────────────────────┘
                                       ▼
                         ┌── pre-auth rate limiter §4.5 ──────────────────┐
                         │  per-IP TokenBucket.allow() → 429 on overrun   │
                         └─────────────┬───────────────────────────────────┘
                                       ▼  (token arrives, verifier runs)
                         ┌── auth middleware (04-03) ─────────────────────┐
                         │  JWT verify → AccessToken → get_access_token()  │
                         └─────────────┬───────────────────────────────────┘
                                       ▼
                         ┌── post-auth rate limiter §4.5 ─────────────────┐
                         │  per-identity TokenBucket.allow() → 429         │
                         └─────────────┬───────────────────────────────────┘
                                       ▼
                         ┌── tenant governor §4.8 ────────────────────────┐
                         │  acquire(tenant_id, wait=0.5s) → denied → 429  │
                         └─────────────┬───────────────────────────────────┘
                                       ▼
                         ┌── tool handler ────────────────────────────────┐
                         │  1. scope check (write scope present?)         │
                         │  2. approval gate (write only)                 │
                         │  3. per-request timeout started                │
                         │  4. execute, apply output cap                  │
                         │  5. release governor, write audit record §4.1  │
                         └─────────────────────────────────────────────────┘
```

## 7. Internal Execution Details

**Where the controls sit.** All three — the rate limiter, the concurrency governor, and the audit middleware — are ASGI middleware. They run in order on every request before the JSON-RPC dispatcher. The SDK's `streamable_http_app()` returns a Starlette application; middleware is added with `app.add_middleware(...)`, and Starlette runs them in reverse registration order (last-added runs first). The order above is the intended layering: transport security → pre-auth rate → auth → post-auth rate → governor → handler.

**Audit record lifecycle.** The request id is minted at the earliest middleware (before the verifier, so even a 401 response carries the id in its log). The duration is measured from that point. The record is written after the handler returns (or raises), so `outcome` and `duration_ms` are final. The write is fire-and-forget: the record is appended to the local sink, and the response is flushed; the forwarder picks it up asynchronously.

**Token-bucket memory.** The pre-auth bucket dictionary grows without bound per unique IP. In practice, an LRU cache (`functools.lru_cache` on a helper function that creates buckets, with a `maxsize` large enough for the expected IP range) keeps memory bounded. The post-auth bucket dictionary grows per identity — bounded by the number of distinct tenants, which is itself bounded by the token issuer's client registry. An idle bucket whose tokens have fully refilled is a candidate for eviction; a scheduled cleanup task can prune buckets that haven't been accessed in a configurable TTL.

**The read-only-first enforcement chain.** The handler does not trust the scope check alone. The scope is checked; the approval gate is consulted; the audit record is written. If any step fails, the write does not proceed — and the failure itself is an audit-record entry (outcome `"auth_error"` or `"gov_error"`), so the trail shows not only what was written but what was refused.

## 8. Diagrams

```
TOKEN BUCKET — burst vs sustained

    tokens (capacity=10)
    10 ┤██████████
     9 ┤█████████░  ← request 1, tokens=9
     8 ┤████████░░  ← request 2, tokens=8
      ...              ... 8 more ...
     0 ┤░░░░░░░░░░  ← request 12: REJECTED (empty bucket)
     1 ┤█░░░░░░░░░  ← after 0.2s: 1 token refilled (5/s × 0.2s)
     2 ┤██░░░░░░░░  ← after 0.4s: 2 tokens
      ...
    10 ┤██████████  ← after 2.0s: full again

    capacity controls the instantaneous burst (10).
    refill_per_sec controls the sustained ceiling (5/s).


AUDIT PIPELINE

    ┌─ replica A ─┐        ┌─ forwarder ─┐        ┌─ central store ─┐
    │ append-only  │  ────► │ reads local │  ────► │ object store    │
    │  JSON-lines  │        │ sink, ships  │        │ (WORM, server    │
    │  file/socket │        │ to central   │        │  has no write    │
    │ (server's    │        │ (different   │        │  access)         │
    │   only path) │        │   user, own  │        │                  │
    └──────────────┘        │   credentials│        └──────────────────┘
                             └──────────────┘
    ┌─ replica B ─┐              ▲
    │  (same)      │ ────────────┘
    └──────────────┘

    ┌─ re-verification job ─────────────────────────┐
    │  count records per replica per minute          │
    │  gap → ALERT (replica stopped auditing)        │
    │  hash chain break → ALERT (record altered)     │
    └────────────────────────────────────────────────┘


429 + RETRY-AFTER + JITTER

    t=0: 429, Retry-After: 2
      Client A: wait 2s + jitter(0.3) = 2.3s
      Client B: wait 2s + jitter(0.7) = 2.7s
      Client C: wait 2s + jitter(0.1) = 2.1s

    No synchronized retry; the bucket's burst capacity absorbs
    the small residual synchronization that jitter cannot eliminate.
```

## 9. Code Examples

### 9.1 The audit middleware — request-id minting + record writing

```python
"""ASGI middleware: mint request_id, measure duration, write audit record."""
from __future__ import annotations

import time
import uuid
from collections.abc import Awaitable, Callable

from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Receive, Scope, Send

from mcp.server.auth.middleware.auth_context import get_access_token


AuditWriter = Callable[[AuditRecord], Awaitable[None]]


class AuditMiddleware:
    """Mint a request_id, measure duration, write an AuditRecord after the response."""

    def __init__(self, app: ASGIApp, writer: AuditWriter) -> None:
        self._app = app
        self._writer = writer

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        request_id = str(uuid.uuid4())
        scope["audit.request_id"] = request_id
        start = time.monotonic()

        token = get_access_token()
        subject = (
            f"{token.client_id}:{token.subject}"
            if token
            else "anonymous"
        )

        # Wrap send to capture the status code
        status_code = 0

        async def instrumented_send(message: dict) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        await self._app(scope, receive, instrumented_send)

        duration_ms = int((time.monotonic() - start) * 1000)
        method = scope.get("audit.method", scope.get("path", "unknown"))

        outcome = "ok"
        if status_code == 429:
            outcome = "gov_error"
        elif status_code in (401, 403):
            outcome = "auth_error"

        record = AuditRecord.from_request(
            request_id=request_id,
            subject=subject,
            method=method,
            arguments=scope.get("audit.arguments"),
            outcome=outcome,
            duration_ms=duration_ms,
            scopes=list(token.scopes) if token else None,
            approval_ref=scope.get("audit.approval_ref"),
        )
        await self._writer(record)
```

### 9.2 Output-cap enforcement in a tool wrapper

```python
"""Tool result truncation with an explicit marker — prevents context blowout."""
from __future__ import annotations

import json
from typing import Any


OUTPUT_CAP_BYTES = 256 * 1024  # 256 KiB


def cap_tool_result(result: Any) -> dict[str, Any]:
    """Serialize the tool result and truncate at OUTPUT_CAP_BYTES.

    Returns a dict with the truncated content and a truncation marker.
    """
    serialized = json.dumps(result, default=str)
    if len(serialized) <= OUTPUT_CAP_BYTES:
        return {"content": [{"type": "text", "text": serialized}]}

    truncated = serialized[:OUTPUT_CAP_BYTES]
    return {
        "content": [
            {
                "type": "text",
                "text": truncated,
                "annotations": {
                    "truncated": True,
                    "truncated_at_byte": OUTPUT_CAP_BYTES,
                    "original_size_bytes": len(serialized),
                },
            }
        ]
    }
```

### 9.3 The write-path handler: scope + approval + audit (skeletal)

```python
"""Write-tool handler skeleton: scope check → approval gate → audit record.

This is the pattern every mutating tool in the fleet follows.
"""
from __future__ import annotations

import uuid

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.types import TextContent


async def restart_service(service_name: str, ctx) -> list[TextContent]:
    """Restart a monitored service — WRITE path, approval-gated."""
    token = get_access_token()
    if token is None:
        raise PermissionError("authenticated caller required")

    # Gate 1: scope
    if "incidents:write" not in token.scopes:
        # The handler returns a scope challenge; the framework returns 403
        raise PermissionError(
            "insufficient_scope: incidents:write required"
        )

    # Gate 2: approval — MRTR (the handler returns InputRequiredResult;
    # on retry the approval_ref is in the request context)
    approval_ref = ctx.scope.get("audit.approval_ref")
    if approval_ref is None:
        # First round: ask for approval
        return ctx.require_approval(
            prompt=f"Restart service '{service_name}'?",
            approval_id=str(uuid.uuid4()),
        )

    # Gates passed — execute, then audit (audit middleware picks up
    # audit.approval_ref from scope)
    result = f"Service '{service_name}' restarted (approval {approval_ref})"
    return [TextContent(type="text", text=result)]
```

## 10. Practical Engineering Scenarios

**Scenario — the three-tenant fleet.** secure-monitoring-mcp serves three tenants (platform-engineering, security-operations, developer-experience). Each tenant runs automated queries and occasional writes. Design the resource-management layer: per-tenant concurrency cap of 8 (prevents the security-ops team's weekly full-scan from starving the other two tenants), per-request timeout of 30 seconds (the `deep_scan` tool has a hard ceiling), output cap of 256 KiB (a `query_logs("*")` returns summary + truncation marker, not the raw 50 MB), and post-auth rate limit of 10 req/s per identity (burst capacity 15). Every write tool requires `incidents:write` + approval; the write-path rate limit is 3 capacity, 1/s refill. Audit records for every action, digest-only for write args, retention 90 days.

**Scenario — the forwarding failure.** The forwarder process dies and the local append-only file grows. The server keeps writing — the file is local, the sink is always available — and the gap in the central store is detected by the re-verification job (no records from replica A for 3 minutes). The alert fires; the on-call restarts the forwarder; the forwarder catches up from the local file. No records are lost. The design decision that made this possible: the forwarder is a separate process, so its failure does not take the server down, and the local sink is a file, so the server's writes are never blocked on a remote store.

## 11. Common Mistakes

1. **Call-driven refill instead of time-driven.** The quiz Q10 code is the canonical error: `self.tokens = min(self.capacity, self.tokens + self.refill)` on every `allow()` call. Idle time is lost; rejected requests fuel their own re-admission.

2. **Raw arguments in the audit log.** Storing the full tool arguments (especially the bearer token or user-supplied strings) duplicates sensitive data into every system that copies logs.

3. **Server directly writing to the central store.** If the server process holds the central store's write credentials, the attacker who compromises the server can also write (and potentially overwrite, depending on the store). The forwarder must be a separate credential domain.

4. **Rotation confused with immutability.** `logrotate` compresses and eventually deletes old log files; it does not prevent the server from modifying the current file. Append-only is a permission and architecture property, not a log-management one.

5. **Per-IP limits after authentication.** Behind an ingress, every tenant shares the same proxy IPs. Per-IP post-auth punishes all tenants when one misbehaves; the quota key must be the identity.

6. **`403 insufficient_scope` for rate limiting.** A rate limit is not a permission problem — stepping up to a wider scope does not buy more tokens. Use `429`.

7. **Fail-closed everywhere without read-path consideration.** When the shared rate-limit store is down, reads can degrade gracefully under per-replica governors; writes should fail-closed.

8. **Jitter-free backoff after `429`.** Identical `Retry-After` values without jitter synchronize every client's retry onto the same tick — the thundering herd the `429` was meant to prevent.

## 12. Security Implications

- The **audit trail is itself a security control**: it is the data that makes post-incident forensics possible. Its integrity is a security property — an attacker who can erase the trail can erase the evidence of the attack. The hash chain, the separate forwarder, and the re-verification job are the controls that protect the trail's integrity.

- **Rate limiting is an authorization-adjacent control.** A stolen token with rate limits enforced is a contained token; without limits, it is a denial-of-service vector. The 04-03 token verifier checks *who*; the rate limiter checks *how fast*. Both are per-request, per-identity, and the shared-store fail-closed posture on writes is the defense-in-depth that contains credential exfiltration.

- **The read-only-first doctrine's audit record is what makes it auditable.** A doctrine without records is a statement of intent. The `scopes_present` and `approval_ref` fields on every write record are the *proof* that the doctrine was enforced — and their absence on a write record is a finding.

## 13. Performance Considerations

- **The audit write is fire-and-forget.** The record is appended to the local sink (a file `write` call — microseconds) and the response is flushed. The forwarder's shipping is asynchronous; the server's hot path does not wait for it.

- **The token bucket's `allow()` is O(1):** one subtraction, one multiplication, two comparisons, one assignment. No locks — the ASGI event loop runs single-threaded per worker, so the bucket is `async`-safe by construction.

- **The tenant governor's `acquire()` with a short timeout** (0.5 seconds) adds at most that much latency to a queued request. Denied requests return `429` immediately.

- **Output caps are applied at serialization time**, which is also when the result is built for the client — the cap is an `if len(serialized) > cap` check, effectively free.

- **The rate-limiting middleware runs on every request.** Its per-IP dictionary grows without bound; an LRU eviction with a TTL keeps memory bounded (e.g., `maxsize=10000`, TTL=300s for idle entries).

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Append-only local file + forwarder | Server never blocks on the remote store; forwarder failure doesn't stop the server | Two processes to manage; local file is disk-backed on the replica |
| Shared-store rate limiting | Exact fleet-wide quotas | One network round-trip per request; new critical dependency (Redis) |
| Per-replica in-memory rate limiting | Zero added latency, no dependency | Fleet-wide limit is N × per-replica limit |
| Args digest over raw args | Limits blast radius of leak; retains correlation | Cannot reconstruct original arguments from the trail (by design) |
| Per-tenant concurrency governor | Noisy-neighbor isolation | FIFO queue depth is a tuning parameter; too shallow = rejects; too deep = delays |
| Write-path fail-closed + read-path fail-open | Bounded blast radius on write path; availability on read path | Two code paths with different failure modes |
| Jittered client backoff | Prevents thundering herds after 429 | Adds small, random latency to retries |

## 15. Official References

All MCP citations are the `2026-07-28` revision; SDK behavior is the pinned `mcp` 2.4.0. Spec pages and SDK docs accessed 2026-12-22 via the official GitHub repositories (`modelcontextprotocol/modelcontextprotocol` and `modelcontextprotocol/python-sdk`).

- MCP authorization specification — Error Handling (401/403 table): https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization (repo: `docs/specification/2026-07-28/basic/authorization/index.mdx`)
- MCP Streamable HTTP transport — Security & Endpoint (Origin validation, DNS rebinding): https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http (repo: `docs/specification/2026-07-28/basic/transports/streamable-http.mdx`)
- Python SDK deployment docs — statelessness, transport_security, requestState across workers: https://py.sdk.modelcontextprotocol.io/run/deploy/ (repo: `modelcontextprotocol/python-sdk`, `docs/run/deploy.md`)
- Python SDK ASGI docs — middleware, custom routes: https://py.sdk.modelcontextprotocol.io/run/asgi/ (repo: `docs/run/asgi.md`)
- Security Best Practices tutorial — audit guidance, scope minimization, token passthrough: https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices (repo: `docs/tutorials/security/security-best-practices.mdx`)
- Season 01 chapter 01-06 — concurrency governors (timeouts, bounded parallelism, output caps): `seasons/season-01/lessons/01-06-python-asyncio-engineering.md`
- HTTP Semantics — 429 Too Many Requests, Retry-After: https://datatracker.ietf.org/doc/html/rfc6585#section-4
- OWASP Logging Cheat Sheet — audit record content: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html

## 16. Practical Exercises

Full set in `exercises/exercise-04-08.md`. Highlights:

1. **Implement the audit pipeline** — the `AuditRecord` dataclass, the append-only `AuditSink`, and the hash-chain forwarder — then verify tamper detection: alter one record and watch the chain break.
2. **Fix the call-driven token bucket** — the exact bug from quiz Q10: correct the refill to time-driven, write the deterministic test suite with an injected clock.
3. **Layer the rate limiter** — pre-auth per-IP and post-auth per-identity middleware for monitoring-mcp; test with 429 + Retry-After.
4. **Per-tenant governor + output caps** — integrate the `TenantGovernor` and output-cap wrapper into linux-ops-mcp; demonstrate a noisy-neighbor scenario.
5. **Design: the write-path audit contract** — write the handler for a mutating tool with scope check, approval gate, and audit record; the test asserts the record's fields are present and correct.
6. **Debug: the hash-chain break** — a pre-seeded audit file with one altered record; the re-verification job must detect exactly which record is corrupt.

## 17. Knowledge Review

1. **Q:** What six fields belong in every audit record? **A:** `request_id` (correlation), `subject` (attribution), `method` (what was called), `args_digest` (SHA-256 of canonicalized arguments — evidence without retaining the payload), `outcome` (what happened), `duration_ms` (cost/performance evidence).
2. **Q:** Why store an args digest instead of the raw arguments? **A:** Tool arguments can carry secrets and personal data; a digest preserves tamper-evidence and correlation without duplicating the sensitive payload into every system that copies logs.
3. **Q:** Why must the audit store be append-only from the server's perspective? **A:** The threat model is the compromised server — an attacker who can rewrite the trail erases the evidence of the attack. Append-only, with a separate forwarder holding write credentials, makes erasure detectable (hash chain) or impossible (WORM store).
4. **Q:** What is the difference between token-bucket capacity and refill rate? **A:** Capacity is the instantaneous burst tolerance (how many requests pass in a single instant); refill rate is the sustained ceiling (how many per second over time).
5. **Q:** Why use two layers of rate limiting — pre-auth per-IP and post-auth per-identity? **A:** Pre-auth protects the token verifier from flood attacks before the identity is known; post-auth enforces per-principal fairness using the verified identity, not the shared proxy IP.
6. **Q:** Why `429` and not a JSON-RPC error or `403`? **A:** `429` is the transport-layer signal every HTTP client already understands; `403 insufficient_scope` means "you lack permission" (step up, not slow down); a JSON-RPC error means "the tool failed" (prompting the model to retry immediately).

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-04/quizzes/quiz-04-08.md` (100 points, pass ≥ 80).