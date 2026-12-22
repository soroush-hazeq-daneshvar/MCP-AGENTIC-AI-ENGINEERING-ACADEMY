# Season 04 — Exercise 04-08: Audit Trails, Rate Limiting, and Resource Management

**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`
**Est. total time:** 5–7 hours
**Stack:** Python 3.12, `mcp` 2.4.0, pytest + anyio, httpx. Offline;
no external services, no paid APIs; stdlib only for the audit sink and
token bucket (`json`, `hashlib`, `os`, `time`).

Work inside your Season 03 fleet checkout:
`seasons/season-03/season-project/monitoring-mcp/` unless an exercise
says otherwise. Keep the lab rules: pinned versions in `pyproject.toml`,
`README.md` notes for anything you had to look up.

---

## Exercise 1: The audit record and the append-only sink (60–75 min)

**Statement.** Implement the `AuditRecord` dataclass (lesson §9.1) and
the `AuditSink` (append-only, `O_APPEND|O_CREAT|O_WRONLY`), plus the
hash-chain wrapper that makes tampering detectable. Then prove the
tamper detection works by corrupting a record and verifying the chain
breaks at exactly the right position.

**Acceptance criteria:**

1. `src/monitoring_mcp/audit.py` with:
   - `AuditRecord` — the six mandatory fields (`request_id`, `subject`,
     `method`, `args_digest`, `outcome`, `duration_ms`) plus the
     write-path extras (`scopes_present`, `approval_ref`).
   - `AuditRecord.from_request(...)` — computes the SHA-256 digest of
     the canonicalized arguments (`json.dumps(args, sort_keys=True)`).
   - `AuditSink` — `open()`, `write()`, `close()`; the file is opened
     append-only; the sink never reads.
   - `HashChainedWriter` — wraps the sink; each line carries
     `prev_hash` (the SHA-256 of the previous line); the first record's
     `prev_hash` is the SHA-256 of the empty string.
2. Tests:
   - Two records written; the second's `prev_hash` equals the SHA-256
     of the first's JSON line.
   - The digest is deterministic: the same arguments produce the same
     digest across two `from_request` calls; different arguments
     produce different digests.
   - The digest does not contain the raw arguments: serialize a record
     and assert the sensitive argument value appears nowhere in the
     line.
   - A record with `arguments=None` (a 401 that never reached a tool)
     still writes — `args_digest` is the digest of `{}`.
3. **Tamper detection**: write five records, then rewrite the third
   line's `args_digest` in the file. A `verify_chain(path)` function
   returns the index of the first broken record (4 — the one *after*
   the corruption, whose `prev_hash` no longer matches).
4. A test that deletes the third line entirely: `verify_chain` reports
   a gap (sequence numbers are explicit in each record — add a
   `seq` field).
5. README note: why the sink opens with `O_APPEND` rather than a plain
   write-mode open, and what an attacker with the server process's
   privileges can and cannot do to this file.

**Hints.** `os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)`
is the append-only open. For the hash chain, hash the *exact* line
including the trailing newline — pick one convention and test it. The
tamper test needs the file to be re-read as lines; the verification is
a pure function over the file content.

---

## Exercise 2: Debug — the call-driven token bucket (45–60 min)

**Statement.** A teammate implemented the per-identity token bucket.
Capacity and refill rate are configured elsewhere; only `allow()` runs
on the hot path. It has the exact defect the quiz's code question
plants. Find it, write the two failing tests that expose its two
failure modes, and fix it.

**Starter code (buggy):**

```python
import time


class TokenBucket:
    """Per-identity rate limiter. capacity=10, refill=5.0 tokens/sec."""

    def __init__(self, capacity: int, refill_per_sec: float) -> None:
        self.capacity = capacity
        self.tokens = float(capacity)
        self.refill = refill_per_sec
        self.last = time.monotonic()

    def allow(self) -> bool:
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        # Not enough tokens: refill by a fixed step and deny.
        self.tokens = min(self.capacity, self.tokens + self.refill)
        return False
```

**Acceptance criteria:**

1. A written diagnosis (≤5 sentences): the refill is **call-driven,
   not time-driven**. Two failure modes, each with its mechanism:
   - **After idle**: a legitimate client's first request after the
     server sat idle for a minute finds the bucket wherever the last
     caller left it — the ~300 tokens that should have refilled during
     the idle minute are lost (the code only adds `refill` *per denied
     call*, and only up to `capacity`).
   - **Under hammering**: a client that spams rejected requests accrues
     `refill` tokens on every rejection — rejected requests fuel their
     own re-admission, so the sustained limit dissolves.
2. Two failing tests before the fix, passing after:
   - Idle test: drain the bucket, advance time 2.0 seconds (injected
     clock), assert `allow()` returns `True` (10 tokens refilled at
     5/s).
   - Hammering test: drain the bucket, make 20 rejected `allow()`
     calls with the clock *frozen*, assert all 20 return `False`
     (no time passed — no tokens accrue).
3. The fixed `allow()`: refill computed from **elapsed time** since
   the last decision — `self.tokens = min(capacity, tokens +
   elapsed * refill)`; state why `time.monotonic()` is the right
   clock (never jumps backward on NTP sync; unaffected by wall-clock
   changes; exactly what a rate decision needs).
4. Determinism: every test uses the injected clock
   (`TokenBucket(capacity, refill, clock=fake_clock)`) — zero real
   sleeps anywhere in the test file. One sentence in the README on
   why an injected clock beats sleeping in a rate-limit regression
   test (deterministic assertions at exact refill boundaries; fast;
   no scheduler variance).
5. A test for the quiz's arithmetic: capacity 10, refill 5.0/s, 12
   requests at t=0 — exactly the first 10 pass, the next 2 are
   rejected, and after advancing 2.0s the bucket is full again.

**Hints.** The lesson §4.4 has the corrected implementation and the
test pattern. The clock is a callable `() -> float`; a mutable closure
variable or a small class advances it. `time.monotonic()` never goes
backward — that is the property the argument needs; wall-clock time
(`time.time()`) can jump on NTP correction and would hand out free
tokens (or freeze the refill).

---

## Exercise 3: The two-layer rate limiter as ASGI middleware (75–90 min)

**Statement.** Implement the `RateLimitMiddleware` (lesson §9.1) with
both layers — pre-auth per-IP and post-auth per-identity — and drive
it through the real HTTP stack with httpx's `ASGITransport`, asserting
the `429` + `Retry-After` responses.

**Acceptance criteria:**

1. `src/monitoring_mcp/rate_limit.py` with the middleware:
   - Layer 1: per-IP `TokenBucket` (coarse: capacity 300, refill
     100/s — defaults configurable).
   - Layer 2: per-identity `TokenBucket` keyed on
     `f"{token.client_id}:{token.subject}"` (capacity 10, refill
     5/s), consulted only when `get_access_token()` returns a token.
   - Both rejections return `429` with `Retry-After` (seconds);
     nothing is parsed as JSON-RPC.
2. Tests (httpx `ASGITransport` against the app with the middleware
   and the auth middleware, fake-AS tokens from the 04-02/03 labs):
   - 10 rapid authenticated requests from one identity: the first 10
     pass (burst capacity), the 11th gets `429` + `Retry-After`.
   - A second identity's requests are unaffected — isolation is
     per-identity, not global.
   - 301 unauthenticated requests from one IP: the 301st gets `429`
     *before* token validation (the pre-auth layer fires without a
     token in the request).
   - The audit middleware (Exercise 1) records the rejection with
     `outcome="gov_error"` — assert the record exists in the sink.
3. The identity key uses the **verified** token, not the IP: a test
   with two identities behind the same client (httpx reuses the
   transport — same apparent source) shows separate buckets.
4. README note: why per-IP limiting after authentication is the
   named misconception (behind an ingress every tenant shares the
   same few proxy IPs; per-IP-after-auth punishes victims
   collectively), and what the two layers each protect.
5. A memory-bound note: the per-IP dictionary grows without bound;
   add the LRU/TTL eviction (lesson §7) and a test that 10,000
   distinct IPs leave the dictionary bounded.

**Hints.** The middleware reads `request.client.host` for the IP; the
identity comes from `get_access_token()` — the auth middleware must
run first (register the rate limiter after it so Starlette's reverse
registration order puts it inside). For the 301-request pre-auth test,
the httpx client fires unauthenticated POSTs — assert the `429` arrives
without any `WWW-Authenticate` (the auth layer was never reached).

---

## Exercise 4: Per-tenant governor and output caps (60–75 min)

**Statement.** Integrate the `TenantGovernor` (lesson §9.3) and the
`cap_tool_result` wrapper (lesson §9.2) into monitoring-mcp's
`query_metrics` and `deep_scan` tools, and demonstrate the
noisy-neighbor scenario end to end.

**Acceptance criteria:**

1. The governor: `acquire(tenant_id, wait_seconds=0.5)` returns
   `True`/`False`; the handler releases in a `finally` block; a
   denied acquisition returns a tool error (not a 429 — the governor
   is per-request at the tool layer; explain in the README when 429
   is the right signal and when a tool-level error is).
2. A test simulating the noisy neighbor: tenant A fires 8 concurrent
   `deep_scan` calls (each with a tiny sleep); tenant B's call in
   between completes within a bound (asserted < 1s) — B was not
   starved. Tenant A's 9th concurrent call is denied.
3. Output caps: a `query_metrics` call whose result exceeds the cap
   returns the truncated content with the truncation marker
   (`annotations.truncated: true`, `truncated_at_byte`); a test
   asserts the returned text length is exactly the cap and the marker
   is present.
4. The per-request timeout: `deep_scan` with an injected clock or a
   tiny `timeout_seconds` — a test asserts the timeout cancels the
   task, the governor slot is released (a follow-up call succeeds),
   and the audit record's `outcome` is `"gov_error"`.
5. README note: the failure each control prevents — noisy-neighbor
   starvation (governor), runaway tool calls (timeout), model-context
   and cost blowout (output caps) — one sentence each.

**Hints.** `asyncio.Semaphore` per tenant in a `defaultdict`; the
`asyncio.wait_for(sem.acquire(), timeout=...)` pattern gives the
bounded wait. For the timeout test, the tool needs to accept a
`ctx` with a cancellation-aware sleep or an injected slow function —
the Season 01 01-06 governors are the pattern; this exercise upgrades
them to per-tenant.

---

## Exercise 5: Design — the write-path audit contract (60–90 min)

**Statement.** Write the full write-path contract for a new
`restart_service` tool on monitoring-mcp: the scope gate, the
approval gate, and the audit record — as a design document plus a
skeletal implementation whose tests assert the audit record's fields
are present and correct.

**Deliverables:**

1. **Design memo** (`docs/write-path-audit-contract.md`, ≤1 page):
   - The two gates per the read-only-first doctrine: scope
     (`incidents:write`) checked in the handler; approval gate (MRTR
     — the first call returns a confirmation-shaped result and mints
     an approval UUID; the retry with the UUID commits).
   - The audit record's write-path extras: `scopes_present` and
     `approval_ref` — and one paragraph on why the write record
     matters more than the read record (a write is the point where
     the model's decision becomes a change in the world; the record
     is the durable answer to "who authorized this, when, with what
     payload").
   - The write-path rate limit: tighter than the read path
     (capacity 3, refill 1/s) with the reasoning.
   - Write-before-effect ordering: the record (or its intent) must
     be written before or atomically with the effect — an effect
     without a record is an unauditable action.
2. **Implementation** (skeletal handler + tests):
   - A test with a read-scope token → 403 + `insufficient_scope` +
     `scope="incidents:write"` (the fake-AS fixtures; HTTP layer —
     `get_access_token()` is `None` in-process).
   - A test with the write-scope token but no approval → the first
     call returns the confirmation result; no effect; no committed
     audit record with `approval_ref` (the *attempt* is audited with
     outcome `"gov_error"`).
   - A test with scope + approval → the effect runs; the audit
     record has `approval_ref`, `scopes_present` contains
     `incidents:write`, and `args_digest` matches a recomputation
     from the captured request.
3. **A recomputation test**: given the recorded `args_digest` and a
   captured request body, recompute the digest and assert equality —
   the tamper-evidence property (the record corresponds to exactly
   this payload).
4. README note: which gate failure is a client-visible signal
   (403 — the client can step up) and which is an operational signal
   (the audit gap — the on-call investigates).

**Hints.** The approval gate is the multi-round-trip shape from
Seasons 02–03 (`InputRequiredResult` or a handle pattern). The
audit-record assertions read the sink file directly — the tests own
the file, so they can parse every line and match on `request_id`.

---

## Exercise 6 (stretch): The fleet decision — shared store vs per-replica (45 min)

**Statement.** The fleet is scaling from one replica to three. Write
the decision memo: per-replica in-memory buckets vs a shared store
(Redis-style) for the post-auth layer — accuracy, latency, failure
behavior — and the fail-open/fail-closed decision per path.

**Acceptance criteria:**

1. A memo (`docs/rate-limit-fleet-decision.md`, ≤1 page):
   - Per-replica: zero added latency, no new dependency; the
     fleet-wide limit is `N × limit`; an attacker's effective quota
     scales with replica count. Right for the pre-auth flood layer
     and coarse per-replica self-protection.
   - Shared store: exact fleet-wide quotas; one network round trip
     per request on the hot path; a new critical dependency; clock
     and consistency subtleties.
   - The failure decision, per path, with justification: the write
     path fails **closed** (no verified quota ⇒ refuse writes; an
     unenforceable quota on writes means a stolen token hammers
     approvals/DB at full speed); the read path may fail **open**
     (reads are bounded by per-replica governors, timeouts, output
     caps — degraded availability is the better trade).
   - Client composition: every 429 carries `Retry-After`; a
     well-behaved client applies exponential backoff **with jitter**
     — one sentence on why jitter (desynchronized retries prevent
     the thundering herd).
2. A test (offline, in-process) of the fail-closed behavior: a
   `SharedStoreLimiter` stub whose `allow()` raises
   `StoreUnavailable` — the write path returns 503/429, the read
   path falls through to the per-replica bucket.
3. A test of the jittered backoff: a `retry_with_backoff(attempts,
   base=2, jitter=0.5, clock=fake)` helper — the waits are within
   `[base^n, base^n + jitter)` and no two of 100 simulated clients
   share the same wait on the same attempt (allow near-collisions;
   assert the distribution spread).

**Hints.** The quiz's Q9 reference answer is the memo's shape — this
exercise is its applied form. For the backoff test, a seeded
`random.Random` keeps the assertion deterministic; the spread check
is a set-size assertion over the rounded waits.