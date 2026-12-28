# Season 07 Architecture — 01: The Boundary and the Wire

> Season 07 architecture reference · Companion lessons: 07-01 (the boundary audit), 07-02 (the transports), 07-03 (the delivery) · Season 06 anchor: the contracts the boundary pays out

## 1. What this document fixes

The boundary's two lowest layers: the **audit** (what the boundary takes, what the contracts pay back — the season's foundation, stated once) and the **wire** (the framing, the transports, the delivery semantics — the machinery that carries every layer above). The higher layers (the process supervision, the distributed state, the runtime) are references 02–04; the trust boundary's shapes live in the lessons 07-07/08 with their own summary here.

## 2. The boundary audit (the reference's table)

| Taking | The in-process freebie | The boundary's fact | The payback contract (06-xx) |
|---|---|---|---|
| Delivery | `await put()` completes, once, ordered | lost, duplicated, reordered channel writes | `message_id` (06-03): the dedupe key; the receipts: the result cache |
| Liveness | the stuck coroutine is visible | an opaque process: hang? crash? slow? | the deadline + the obligations table (06-03); the heartbeat (07-04) |
| Time | one loop, one clock, observed order | N clocks, no shared order | the correlation links (06-03): happened-before, reconstructed |
| State | one heap, one asyncio.Lock | the lock cannot cross; two writers exist | the append-only board + the lineage (06-04) → the epochs (07-05) |
| Trust | our code, our token, our audit | their code, their token, their incentives | the opacity discipline (06-03) + the partition (06-05) → 07-07/08 |

**The audit's finding:** nothing needs redesign — some seams already protocol-shaped, the rest need machinery, zero require rethinking a contract. The season's chapters are the machinery, in dependency order.

## 3. The wire's contracts

### 3.1 The framing (T1's rules, enforced)

Newline-delimited JSON, one message per line, no embedded newlines, nothing non-protocol on stdout (stderr is the diagnostics); the length cap (1 MiB: the never-newline guard); the fail-loud corruptions (the named bytes, the named count, the in-flight partial at EOF). The codec is the same canonical serialization the digests use (sort_keys, compact separators): the wire bytes and the digest inputs agree.

### 3.2 The transports (one interface, three implementations)

- **Pipes** (the subprocess stdio): the lifecycle transport — EOF as the graceful signal (T2), the escalating ladder (close → wait → SIGTERM → wait → SIGKILL, each rung reported), the restart semantics ("in-flight requests are lost and retried against the fresh process").
- **Loopback TCP**: the connection transport — the reset (the crash) distinguishable from the close (the graceful): the exception vs. the value.
- **Loopback HTTP**: the trust boundary's dialect — the single POST endpoint (T4), the header mirror + the `HeaderMismatch` validation (T6), the security floor (T5: the Origin check, the localhost bind).

**Byte-identity**: the same envelope through all three arrives identical — the contracts do not know the transport; the boundary is a deployment change (Season 06's design, proven).

### 3.3 The delivery semantics (the two-tables doctrine)

- **At-least-once + idempotence** for effectful messages: the window (ephemeral: retries) + the terminal table (persistent: replays — in the project, the audit chain itself) + the result replay (the duplicate answers from the recorded receipt, `replayed: true`).
- **Exactly-once effect, provable**: the fleet's independent count across N deliveries — the two-record doctrine as the proof.
- **The poison replay** (the valid old frame, past the window): defended by the terminal table's persistence + the causal recency (the closed thread refuses).
- **The write-ahead** (the crash window): the intent record (pre-execution, the tombstone) + the arbiter (the fleet's records) — the recovery's verdict: reconstruct-and-replay or re-execute, audited either way.
- **The message classes**: effectful (at-least-once + the machinery), lossy-tolerant notifications (at-most-once — the stream's redundancy), escalations (dedupe: a duplicate alarm is fatigue), ACKs (symmetric dedupe at the sender).

## 4. The delivery's ledger

The reliability's costs, itemized: the retries (the sender's ladder, bounded by `max_retries` and the seeded backoff), the replays (the receiver's cache hit), the dedupe check (nanoseconds). The eval's `delivery_retries` and `replayed_results` distributions price the at-least-once choice per incident — the budget review sees the cost, not the assumption.

## 5. The reference shapes

```
  the envelopes (06-03) ──canonical serialize──► the frames
                                                   │
                              ┌────────────────────┼────────────────────┐
                              ▼                    ▼                    ▼
                        the pipes            the loopback TCP     the loopback HTTP
                        (EOF; the ladder;    (the reset vs.       (the headers; the
                         the restart)          the close)           HeaderMismatch)
                              └────────────────────┼────────────────────┘
                                                   ▼
                                       the byte-identical arrival
                                                   │
                              the receiver's three layers:
                              the window (retries) → the terminal table
                              (replays, = the chain) → the idempotent
                              handler (the effect keyed on the ID)
                                                   │
                              the fleet's own records: the independent
                              count — the exactly-once effect, provable
```

## 6. What lives where (the chapter map)

The framing and the transports: 07-02. The delivery machinery and the write-ahead: 07-03 (+ 07-04's recovery). The two-record doctrine's proof: 07-03/09's scenarios. Everything above the wire (the supervision, the board, the merge) builds on these shapes — the layers compose through the narrow interfaces this document fixes.
