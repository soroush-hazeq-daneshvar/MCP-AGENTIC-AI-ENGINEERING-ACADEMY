# Season 04 — Exercise 04-08: Audit Trails, Rate Limiting, Resource Management

**Lesson:** `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`
**Lab:** `labs/season-04/lab-04-08-audit-and-rate-limiting.ipynb`
**Est. total time:** 5–7 hours
**Stack:** Python 3.12, `mcp[cli]` 2.4.0, pytest. Offline — deterministic
clocks throughout (no real sleeps in rate-limit tests). No paid APIs.

Work against the secure-monitoring-mcp shape from the season project
(or a small stand-in server). Deterministic assertions on controls.

---

## Exercise 1: The Q10 bucket — debugged, fixed, and proven (60 min)

Take the quiz's buggy `TokenBucket` (call-driven refill) and build the
proof kit around it:

1. **The idle-legitimate failure**: with the buggy bucket, simulate 60
   seconds of *no calls* (injected clock), then a legitimate request —
   demonstrate the bucket is empty (refill never ran: no calls happened).
2. **The self-refilling hammer**: fire 50 rejections against the buggy
   bucket and show the token count *rising* with each rejection.
3. **The fix**: time-driven refill on `time.monotonic()` (§9.1). Re-run
   both scenarios — the idle client has a full bucket (60s × 5/s
   refilled to capacity); the hammer's rejections change nothing.
4. **The deterministic test harness**: a `fake_now` list you mutate
   (`now[0] += 60.0`), never `time.sleep`. Write the rate-limit
   regression suite: burst semantics (12 at t=0 → 10 pass), sustained
   rate (1/sec over 10s against refill 5/s → all pass), idle refill,
   hammer invariance.

**Acceptance:** the two failure modes demonstrated against the buggy
version; the fixed version passing all four regression cases with the
injected clock; zero `time.sleep` calls in the suite (grep your own
test file).

---

## Exercise 2: The chain, attacked (75–90 min)

Build the audit chain from §9.2 (records, `args_digest`, hash chain,
`verify()`) and attack it three ways:

1. **Record edit**: mutate one field of a middle record (status:
   `failed` → `succeeded`) — assert `verify()` returns the tampered
   index.
2. **Record deletion**: remove a record — assert the gap detection
   (prev_hash mismatch at the successor).
3. **Full-chain rewrite**: recompute a consistent fake chain for all
   records after the first — `verify()` alone passes it (the honest
   limitation) — then add the **external anchor**: a periodic digest
   of `(sequence, hash)` published "where the server cannot reach"
   (in the exercise: a separate `anchors` list the attacker function
   is not allowed to touch). Assert the rewrite no longer matches the
   anchor.

4. **The forwarder separation**: implement the two-role model — the
   "server" role can only call `chain.append(...)`; the "forwarder"
   role reads the chain and writes to the central store; write an
   attacker function that has the server's role and prove it cannot
   update or delete (by construction — the API doesn't exist for it).

**Acceptance:** all three attacks detected (the third only with
anchors — write one sentence on why detection-without-anchors is the
honest limit); the role separation as code, not prose.

---

## Exercise 3: The layered limiter under three attacks (90 min)

Build the `LayeredLimiter` from §9.3 with the injected clock, and run
the three attack scenarios:

1. **The flood** (pre-auth): 1000 requests from one IP in the first
   second — the pre-auth per-IP bucket admits the burst capacity (50),
   rejects the rest with `QuotaRefused` → assert the rejection count
   and that token validation (a counting stub) ran only 50 times.
2. **The hammer with a valid token** (post-auth): 100 requests from
   one subject across 1 second — 10 + 5 pass (burst + 1s of refill),
   the rest refused; a *second* subject's request passes throughout
   (isolation).
3. **The noisy tenant** (governor): tenant C issues 20 concurrent
   tool calls (asyncio tasks with a controllable duration stub) —
   assert at most 8 run concurrently (track in-flight peaks), the rest
   raise `QuotaRefused`, and a per-request timeout (wrap the tool call
   in `asyncio.wait_for(timeout=...)`) frees a slot when a call hangs
   (a stub that sleeps 10 fake-seconds — with a short timeout, the
   slot returns to 0).

**Acceptance:** a pytest per scenario with the peak/counter assertions;
the timeout test proving a hung call does not pin its governor slot.

---

## Exercise 4: Debug — the audit trail that arrives late (45 min)

```python
async def run_tool_audited(server, tool_name, args, subject):
    """Execute a tool and record the audit entry."""
    result = await server.call_tool(tool_name, args)      # effect FIRST
    audit.append(request_id=new_id(), subject=subject, method=tool_name,
                 args_digest=args_digest(args), status="succeeded",
                 duration_ms=elapsed())
    return result
```

**Task:** (a) Name the ordering defect and the crash window (an
exception between call and append leaves a live, unauditable effect —
worse: a *write* with no accountability record). (b) Demonstrate it:
make `call_tool` succeed on a write-path fake, then make `append`
raise — assert the effect happened and no record exists. (c) Fix with
the two-record pattern: a `pending` record *before* the call, a
completion record after (both in the chain — §7's write-before-commit);
assert a crash between them leaves a `pending` record (safe noise),
never an unrecorded effect.

**Acceptance:** the crash demonstrated on the buggy version; the fixed
version leaves the `pending` record; one comment naming the rule.

---

## Exercise 5: Design — the fleet's audit pipeline (60 min)

Write `audit-pipeline.md` for the three-replica secure-monitoring-mcp —
one page:

| Field | Your decision |
|---|---|
| Record schema | (the six fields; any fleet-specific additions, justified) |
| Local sink | (file path or socket; rotation policy — and why rotation ≠ immutability) |
| Forwarder | (process, credentials, shipping interval — what the *server* cannot do) |
| Central store | (WORM/object; the server's IAM policy in one sentence) |
| Chain + anchors | (chaining per replica or global; the anchor publication point; verification cadence) |
| Write ordering | (pending/completion records; which writes transact with their effect) |
| Retention | (the compliance floor and detection window — as a *policy*, with your justification) |
| The compromised-replica analysis | (what it can do: stop writing = an alert; what it cannot: rewrite history — cite your anchor mechanism) |

**Acceptance:** every row with a named component and a one-sentence
justification; the compromised-replica analysis precise about both
directions.

---

## Exercise 6 (stretch): Fail-open vs fail-closed, executed (45 min)

Two versions of the write-path gate, sharing a "Redis-down" fixture:

1. **Fail-open**: the write gate skips the shared-bucket check when
   the store errors — demonstrate the attack: the store "goes down"
   (a stub raising `ConnectionError`), the hammer runs 100 writes in
   1 fake-second, all execute (the unenforceable quota).
2. **Fail-closed on writes, fail-open on reads**: the write path
   returns `QuotaRefused` (→ 429) when the store is down; the read
   path falls back to the per-replica bucket. Assert: zero writes
   during the outage; reads continue at per-replica rates.
3. **The thundering herd, simulated**: 100 client tasks receive
   `Retry-After: 1` at the same fake-instant; half retry with fixed
   backoff (all at t+1.0 — assert the synchronized spike), half with
   jittered backoff (assert the spread across a window). One sentence
   on why the bucket's burst capacity absorbs the jittered residue.

**Acceptance:** the write counts under outage (100 vs 0); the read
counts (nonzero); the retry-time histogram assertion (fixed: one
spike; jittered: spread).
