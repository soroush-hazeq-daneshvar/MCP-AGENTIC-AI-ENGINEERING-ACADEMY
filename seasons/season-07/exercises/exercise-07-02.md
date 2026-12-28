# Season 07 — Exercise 07-02: Transports

**Lesson:** `seasons/season-07/lessons/07-02-transports.md`
**Lab:** `labs/season-07/lab-07-02-transports.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, asyncio, subprocess, socket, http.server (stdlib only). Offline, deterministic.

---

## Exercise 1: The codec, proven three ways (90 min)

**Statement:** Implement the framing codec (the lesson's §9.1) and prove: (a) the round-trip identity (encode → decode → the same envelope, 20 varied cases); (b) the three corruption guards (the truncated frame — the partial stays buffered and the EOF names it; the non-JSON frame — "cache warmed" fails loud with the bytes quoted; the never-newline frame — the 1 MiB cap fires with the count); and (c) the multi-frame stream (one 400-byte chunk containing three frames splits exactly at the delimiters; a chunk ending mid-frame buffers and the next chunk completes it).

**Expected deliverable:** `src/codec.py` + `tests/test_codec.py`.

**Acceptance criteria:**
- All three corruptions fail loud AND named (the first bytes / the count in the message).
- The partial-frame case: `flush_on_close()` returns the in-flight bytes (the forensic answer).
- No embedded-newline escape possible: a test that tries to encode a payload with a raw `\n` in a string field shows `json.dumps` escapes it (the rule holds by construction — the test documents it).

**Estimated time:** 90 minutes.

---

## Exercise 2: The pipe transport and the scripted death (90 min)

**Statement:** Build the `PipeTransport` (§9.2): spawn a child (a minimal echo loop reading lines and replying with an ACK frame), send three envelopes, assert the round-trips. Then script the death: the child's script includes `die()` after its second reply — the parent sees EOF, `wait_closed` reports "closed cleanly" (the child exited), and a restart (`start()` again) yields a fresh child that answers the re-sent envelope (T2's rule, lived). Then the *hang* case: a child that reads but never replies — the parent's receive blocks; add the deadline layer (the `wait_for` wrap) and assert the timeout path's typed failure.

**Expected deliverable:** `src/transports.py` + `tests/test_pipe.py`.

**Acceptance criteria:**
- EOF is a *value* (None) on the graceful exit; the reset/hang is the timeout's exception — the distinction asserted.
- The restart's re-send succeeds on the fresh child (the T2 semantics).
- The child's stderr is captured separately (the diagnostic channel: write a test where the child logs to stderr while the stdout frames stay clean).

**Hints:**
- The child is a tiny script (`python -c` or a fixture file) — not the full specialist yet.
- Use `run_in_executor` for the blocking reads (the lesson's pattern) or `asyncio.create_subprocess_exec` — either is honest; the *API* is the test's subject.

**Estimated time:** 90 minutes.

---

## Exercise 3: The HTTP transport with the header validation (90 min)

**Statement:** Build the `HttpTransport` (the T4–T6 shape on stdlib's `http.server`, a fixed port): the single `/mcp` POST endpoint; the client sends one JSON-RPC message per POST with `MCP-Protocol-Version`, `Mcp-Method`, and `Mcp-Name` headers; the server validates (a) the version header matches the body's `_meta` (else 400 + the `HeaderMismatch` -32020 error), (b) the `Origin` header (else 403 — the DNS-rebinding reflex, on loopback), (c) it binds `127.0.0.1` (never `0.0.0.0`). Then the battery slice: a request with `Mcp-Name: host_metrics` and the body naming `restart_service` — the 400, the mismatch named in the error's message, the test asserts the exact code.

**Expected deliverable:** `src/http_transport.py` + `tests/test_http.py`.

**Acceptance criteria:**
- The lying-header request is rejected with -32020 and the *named* mismatch (both values in the message).
- The bad-Origin request gets 403.
- A bind to `0.0.0.0` in the config is refused at construction (the security floor as a build check).

**Hints:**
- `http.server.ThreadingHTTPServer` on a thread; the client is stdlib `urllib.request` or a tiny socket writer — the *shape* is the test's subject, not the client's polish.
- The server's thread shutdown uses the ladder (shutdown → join → the last resort), not `kill -9` first.

**Estimated time:** 90 minutes.

---

## Exercise 4: Byte-identity — the thesis test (45 min)

**Statement:** The capstone assertion: the same envelope, encoded once, carried by all three transports (pipe to an echo child, TCP to an echo server, HTTP to the endpoint), arrives byte-identical. Implement the test: encode the envelope; send through each; collect the received frames; assert all three equal the original bytes. Then break it *deliberately*: make the HTTP client re-serialize with different key ordering (no `sort_keys`) — the test fails — and write the finding (why canonical serialization is the digest's agreement and the merge's precondition).

**Expected deliverable:** `tests/test_byte_identity.py` (the pass and the deliberate-fail).

**Acceptance criteria:**
- The three transports deliver identical bytes on the healthy path.
- The deliberate break's failure message is documented as the *finding* (what the byte-identity actually protects).

**Estimated time:** 45 minutes.

---

## Exercise 5: The backpressure and the wire wedge (60 min)

**Statement:** Prove the bounded-send discipline: a child that reads *slowly* (sleeps 50ms per frame, seeded), a parent that sends as fast as the API allows. With the bounded outbound queue (cap 4), the parent's sends block at the flush (assert: the queue depth hits 4 and the 5th send awaits — measure the await, not the wall-clock). Without the bound (an unbounded list, the anti-pattern), the same run's memory grows linearly — implement the loose variant and *measure* the buffer's size (the wedge's arithmetic, made visible: N frames queued × the frame size).

**Expected deliverable:** `tests/test_backpressure.py` + `docs/wedge-arithmetic.md` (the numbers).

**Acceptance criteria:**
- The bounded run: the parent's send blocks; the child drains; no memory growth.
- The unbounded run: the buffer's measured growth matches the arithmetic (frames × bytes — the table).

**Estimated time:** 60 minutes.

---

## Exercise 6 (stretch): The custom transport — one more, your choice (60 min)

**Statement:** Add a fourth transport that T1's note licenses ("Unix domain sockets, TCP, or any similar channel"): a `UnixSocketTransport` (or a file-based channel, or an in-memory duplex the tests can inject). The interface's rules apply unchanged (the framing, the EOF value, the ladder); only the channel-specific parts (the path, the connect, the lifecycle) differ. Prove it with the byte-identity test extended to four.

**Expected deliverable:** `src/transports.py` (extended) + the byte-identity test extended.

**Acceptance criteria:**
- The fourth transport passes the same interface tests (EOF as a value, the reset distinguishable, the ladder).
- The byte-identity holds across all four.

**Estimated time:** 60 minutes.
