# Answer Key — Quiz 07-02

**Chapter:** 07-02 Transports · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-07/lessons/07-02-transports.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** T1's rules are each a failure's encoding: the newline delimiter is the *resynchronization point* (a corrupted stream recovers at the next delimiter), the no-embedded-newline rule is the *parseability* (a message is one line, always), the nothing-non-protocol rule is the *channel separation* (stdout is the wire; stderr is the diagnostics — a log line on the wire is a corruption). **Trap:** D is the common reinvention — length-prefixed binary works but relearns the framing bugs the rules encode.
**Lesson:** §4.1.

### Q2 — Correct: B

**Why:** EOF (T2) is the *portable graceful shutdown signal* — the peer closing its stream is a normal lifecycle event, reported as a value so the caller distinguishes it from the reset (the crash kills the socket; the read raises) without exception-handling for the common case. The distinction is the diagnostics: graceful vs. crashed drives different restart paths. **Lesson:** §4.2.

### Q3 — Correct: B

**Why:** T2's escalation: the close (EOF — the graceful ask), the wait (the grace), SIGTERM (the polite demand), the wait, SIGKILL (the last resort — untrappable). Each rung is *reported* ("closed cleanly" / "terminated: SIGTERM" / "terminated: SIGKILL") — and the transport executes while the supervisor decides: the policy/mechanism split. **Lesson:** §4.2, §9.2.

### Q4 — Correct: B

**Why:** T6's named vulnerability: the load balancer routes on the header (`Mcp-Name`), the server executes on the body — the two disagree, and the fleet write goes to the wrong path. The validation (the header must match the body, else 400 + `HeaderMismatch` -32020 with both values named) closes the divergence — and it matters on loopback exactly as in production, because divergent sources of truth do not need an attacker. **Lesson:** §4.5, §8.3.

### Q5 — Correct: B

**Why:** T5's floor: the `Origin` validation (403 on invalid — the DNS-rebinding attack reaches local servers from remote websites), the `127.0.0.1` bind (never all interfaces), and authentication. The habit is the point: the lab's loopback server honors the floor because the reflex must exist before the boundary is real. **Lesson:** §4.5.

### Q6 — Correct: B

**Why:** The byte-identity test is the thesis in miniature: the same envelope through pipe, TCP, and HTTP arrives identical — the contracts above the transports are transport-blind, and the boundary is the deployment change Season 06 designed. Its security corollary: if the bytes can differ per transport, a layer below the contracts has a *voice* — a rewritten header, a re-split frame — and the changed byte is the changed contract. **Lesson:** §4.6.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The four rules and their failures:** (1) newline-delimited — the resynchronization point (a corrupted stream recovers at the next delimiter); (2) one message per line — the parseability (each frame is a complete parse unit, no partial-JSON states); (3) no embedded newlines — the wire's integrity (a message *is* its frame; `json.dumps` escapes strings, and the rule holds by construction unless a print pollutes); (4) the length cap — the memory wedge's guard (an unbounded frame is the hostile peer eating the read buffer). **The partial-frame class:** a `read` can end mid-frame (the peer wrote 47 of 120 bytes) — the decoder must *buffer* the partial and complete it on the next feed; the naive decoder that parses per-chunk or clears on failure drops the partial silently, and the receiving agent sees a message that never was. **The forensic answer at EOF:** `flush_on_close()` returns the in-flight bytes (named, with the count) — "what was in flight when the peer died" answers from the buffer, the difference between a mystery and a diagnosis.

**Grading guide:** 15 pts — the four rules with their failures (8); the partial-buffer class (4); the EOF flush as the forensic answer (3).
**Lesson:** §4.1, §9.1.

### Q8 — Reference answer

**Pipes teach process lifecycle:** the transport and the process are one object — EOF is either graceful (the peer closed) or a crash (the peer died), and T2's restart rule ("in-flight requests are lost and retried against the fresh process") is lived directly. **TCP teaches the connection:** the reset (the peer vanishes without EOF — a crash kills the socket; the read *raises*) is distinguishable from the close — the caller's crash-restart vs. graceful-restart paths diverge on the exception-vs-value. **HTTP teaches the trust boundary's dialect:** the single-endpoint POST shape, the header mirror, the status-code answers (401/403/400), and the security floor — the enterprise world's form, which the vendor agent speaks. **Why three:** each failure mode (the EOF/restart, the reset, the header games) is *teachable* only on the transport that has it — the byte-identity proves the contracts are blind to the choice, and the three lessons are why the choice is still made deliberately. **The vendor's shape:** the single MCP endpoint, POST per message, the `MCP-Protocol-Version`/`Mcp-Method`/`Mcp-Name` headers, the `HeaderMismatch` validation — T4–T6's form.

**Grading guide:** 15 pts — the three lessons (9); the why-three argument (3); the HTTP shape named (3).
**Lesson:** §4.3–4.5.

### Q9 — Reference answer

**The lesson one level down:** 06-03's inbox rule was that an unbounded queue lets a fast producer wedge a slow consumer's memory — "a memory leak with a queue's name." The wire's version: the transport's outbound buffer without a bound lets the sender queue frames for a slow (or hung, or dead-but-not-EOF) peer — the same producer/consumer rate mismatch, now in bytes. **The wedge's arithmetic:** frames queued × frame size = the buffer's growth — a 1 KB envelope per message at 100 msg/s against a peer that drains at 10 msg/s grows the buffer at ~90 KB/s, unbounded until the process dies. **The two guards:** the *bounded outbound queue* (the send blocks at the flush when full — the backpressure is the signal of the rate mismatch, arriving early) and the *length cap* on the inbound side (the hostile never-newline peer cannot eat the read buffer — the 1 MiB cap fires loud).

**Grading guide:** 15 pts — the 06-03 mapping (5); the arithmetic (5); the two guards (5).
**Lesson:** §4.2, §11, §12.2.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 8 pts:** The cap must check the *accumulated* buffer because the hostile frame is *split across chunks*: the peer sends 999 KB (no delimiter), then another 999 KB — each chunk individually is under the cap; the accumulation is the attack. A per-chunk check passes the hostile stream; the buffer-level check fires at the first crossing of `MAX_FRAME_BYTES`, dropping the connection with the count named — the wedge prevented at the exact place it grows.

**(b) — 9 pts:** Clearing the buffer per feed breaks the *partial-frame completion*: a legitimate message split by the OS's write boundaries (the 47-of-120-byte case) would lose its first half on every feed that ends mid-frame — the receiving agent sees a truncated, corrupt message (the non-JSON frame the codec's loud path catches), or worse, a *valid-looking* but wrong message (the dangerous case: the dropped bytes shift the framing so a later frame parses as a different message's content). The failure's name in the receiving agent: the messages "sometimes arrive corrupted" — the season's stdout-pollutant scenario, except self-inflicted, intermittent, and OS-jitter-dependent (the worst bug class: a flake with a data-corruption consequence).

**(c) — 8 pts:** The named failure class is the operator's triage: the *hostile* peer requires a security response (the connection's audit, the peer's rate limits, possibly the vendor's contract review — the never-newline is a DoS probe); the *buggy* peer requires a support ticket (their codec is broken — send them the error's bytes). An error message that says only "buffer exceeded" leaves the operator guessing at the response; the named class ("the hostile never-newline peer") routes the response to the right team — and in the academy's battery, the named classes are the test's assertions (the scenario's name *is* the error's name).

**Grading guide:** (a) 8 — the split-across-chunks attack. (b) 9 — the partial completion broken + the intermittent corruption. (c) 8 — the triage's divergence (the security vs. the support response).
**Lesson:** §9.1, §10.1, §12.2.
