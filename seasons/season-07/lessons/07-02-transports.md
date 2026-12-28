# Chapter 07-02 — Transports: Pipes, Sockets, and Local HTTP

```yaml
chapter_code: "07-02"
title: "Transports: Pipes, Sockets, and Local HTTP"
season: "Season 07 — Distributed Agents & Trust Boundaries"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 07 lesson 07-01 (the boundary audit: what breaks, and the contracts that pay it back)"
  - "Season 02 (the wire discipline: JSON-RPC framing, correlation, the error split — the method this season lifts to the process scale)"
  - "Season 06 lesson 06-03 (the envelopes: what rides the transport)"
runtime: "Python 3.12, asyncio, subprocess, socket; no frameworks, no brokers"
exercise_file: "exercises/exercise-07-02.md"
quiz_file: "assessments/season-07/quizzes/quiz-07-02.md"
doc_verification_date: "2026-12-28"
```

## 1. Chapter Introduction

07-01 audited the boundary and found the contracts ready. This chapter builds the first machinery: the **transport** — the thing that carries the envelopes across. The discipline is Season 02's, stated once more at the new scale: build the wire yourself, from the protocol's own facts, because the transport is not plumbing beneath the lesson — it *is* the lesson. Every failure mode 07-01 catalogued (lost, duplicated, delayed, out of order) enters through the transport, and every control this season builds (dedupe, heartbeats, epochs, verified identity) is expressed *as messages on it*.

The design is one interface, three implementations, all byte-compatible with the spec's framing: **pipes** (the stdio transport — the Season 06 fleet bridge's own channel, now carrying inter-agent envelopes: newline-delimited JSON-RPC, one message per line, no embedded newlines, nothing non-protocol on the wire — T1's facts, verified 2026-12-28); **loopback TCP** (the same framing over a socket — the spec's own note that the framing "works unchanged over Unix domain sockets, TCP connections, or any similar channel," only the process aspects differ); and **loopback HTTP** (a minimal single-endpoint POST transport shaped by T4–T6's facts: one endpoint, one JSON-RPC message per POST, the `MCP-Protocol-Version`/`Mcp-Method` headers, the `HeaderMismatch` validation — the shape the "vendor" agent's trust boundary speaks in 07-07). Three transports because they teach three different truths: pipes teach *process lifecycle* (the EOF shutdown, the restart), TCP teaches *connection* (two peers, one channel, the ordered stream), and HTTP teaches *the trust boundary's dialect* (headers, status codes, the request/response shape the enterprise world speaks — and the DNS-rebinding defense T5, which even a loopback server should honor by habit).

The chapter's engineering spine is the **framing codec**: the encode/decode pair that turns an envelope into bytes and back, with the delimiter rules, the oversized-message guard (04-08's bounded-everything doctrine at the wire), and the *corruption test* — a transport that silently passes a malformed frame teaches nothing; one that fails loud (and names the frame) is a control. On top of the codec: the **send/receive interface** with its backpressure (bounded buffers again — 06-03's lesson, now cross-process), and the **lifecycle hooks** that 07-04's supervised process will drive (start, health, stop-escalation: close → wait → SIGTERM → SIGKILL, exactly T2's ladder).

By the end you have `transport.py`: one `Transport` protocol, three implementations, one codec, byte-identical messages across all three — proven by a test that round-trips the same envelope through pipe, socket, and HTTP and asserts the bytes match. That byte-identity is the chapter's thesis in miniature: **the contracts do not know which transport carries them** — which is what makes the boundary a deployment change, as promised.

## 2. Learning Objectives

After completing this chapter you can:

1. Implement the framing codec to the spec's rules: newline-delimited JSON, no embedded newlines, the length cap, the fail-loud corruption path — and defend each rule from the transport facts (T1).
2. Build the `Transport` interface (send/receive/ lifecycle) and the three implementations: `PipeTransport` (a subprocess's stdio), `TcpTransport` (loopback), and `HttpTransport` (the single-endpoint POST shape with the header mirror).
3. Explain what each transport *teaches* — pipes: process lifecycle; TCP: the ordered connection; HTTP: the trust boundary's dialect — and why all three carry the same bytes.
4. Implement backpressure across the boundary: bounded send buffers, the block-or-fail decision, and why unbounded wire buffers are 06-03's inbox wedge one level down.
5. Wire the lifecycle ladder: start, the graceful close (EOF as the portable shutdown signal), the escalating termination (SIGTERM → SIGKILL), and the restart hooks 07-04 will drive.
6. Prove byte-identity: the same envelope through all three transports, identical on the wire.
7. State the HTTP transport's security floor from T5–T6: the Origin check, the localhost bind, the header–body validation (`HeaderMismatch`) — and why a loopback server honors them by habit.

## 3. Prerequisites

- **Season 07 lesson 07-01** — the audit: what the transport must not lose, duplicate, or mangle silently.
- **Season 02** — JSON-RPC 2.0: the framing this chapter encodes; the error split its failures follow.
- **Season 06 lesson 06-03** — the envelopes: the payload; `message_id`: the dedupe key the transport will *duplicate* (so 07-03 can dedupe).
- **Environment**: Python 3.12, `asyncio`, `subprocess`, `socket`, `http.server` (stdlib only).

## 4. Theory: Detailed Explanation

### 4.1 The framing codec: the spec's rules, enforced

The stdio transport's framing rules (T1, verified 2026-12-28) are the codec's contract:

- **Newline-delimited, one message per line.** The decoder is a line splitter; the encoder appends exactly one `\n`.
- **No embedded newlines.** `json.dumps` never emits a raw newline (it escapes them inside strings), so the rule holds by construction — *until someone logs into the stream* (the classic corruption: a `print` in a library writes to stdout and the peer sees a frame that is not a message). The codec's guard: parse every frame as JSON or fail loud with the frame's first bytes named.
- **Nothing non-protocol on the wire.** The pipe carries protocol messages; logs go to stderr (T1: clients SHOULD NOT treat stderr as errors — it is the diagnostic channel, deliberately separate).
- **A length cap.** The spec does not set one; the academy does (04-08's doctrine): a frame larger than the cap is a protocol error, because an unbounded frame is the memory-wedge one level down (a hostile peer that never sends its newline eats your read buffer forever).

The codec's test surface: round-trip identity (encode → decode → the same envelope), the corruption path (truncated frame, non-JSON frame, oversized frame — all fail loud, all named), and the multi-frame stream (several envelopes, one buffer, the decoder splits them exactly at the delimiters — the partial-frame case: a read that ends mid-frame must buffer, not fail, and the next read completes it. *That buffer* is where most hand-rolled codecs first go wrong, and the lab's stress test finds it).

### 4.2 The interface: send, receive, lifecycle

One protocol, three implementations — the interface is the seam's contract:

```python
class Transport(Protocol):
    async def send(self, frame: bytes) -> None: ...
    async def receive(self) -> bytes | None: ...     # None = EOF (the peer closed)
    def close(self) -> None: ...                     # the graceful shutdown signal
    async def wait_closed(self, timeout: float) -> None: ...   # the escalation ladder
```

Three decisions the interface encodes:

- **`receive()` returns `None` on EOF** — not an exception. EOF is T2's *portable graceful-shutdown signal*: the peer closing its stream is a normal lifecycle event (a controlled stop), and the caller distinguishes it from an error precisely because the transport reports it as a value. The hang and the crash (07-04's territory) are what happen when `receive()` *doesn't* return — the timeout layer above makes that observable.
- **`send()` blocks on backpressure.** Every transport has a bounded outbound buffer; a full one awaits (the peer is slow) or fails after a timeout (the peer is stuck — 07-01's "slow" made explicit). The alternative — unbounded buffering — is 06-03's inbox lesson at the wire: a fast producer wedges the process's memory on a slow consumer.
- **The lifecycle ladder is part of the interface.** `close()` sends the signal (EOF for pipes; the socket close; the HTTP shutdown); `wait_closed(timeout)` is the escalation: wait, then SIGTERM, then SIGKILL — T2's ladder, encoded. The transport does not *decide* to kill (that is 07-04's supervisor); it *executes* the decision the supervisor makes, and reports which rung fired.

### 4.3 Pipes: the process-lifecycle transport

The `PipeTransport` wraps a `subprocess.Popen`'s stdin/stdout: the parent writes frames to the child's stdin, reads frames from its stdout. This is the Season 05 bridge's channel — and now it teaches the lifecycle most directly, because *the transport and the process are one object*: EOF on the child's stdout is either a graceful exit (it closed its stream) or a crash (it died) — and T2's rule is the design: **on unexpected termination, the client SHOULD restart the server; in-flight requests are lost and retried against the fresh process.** The pipe transport therefore carries a `restart()` whose semantics 07-04 will orchestrate: spawn a fresh process, re-establish the subscriptions, and *tell the caller what was in flight* (the delegations that will re-enter through the ladder). The pipe chapter of the lab builds a minimal echo child (a subprocess running a scripted agent loop) and scripts its death: the parent sees EOF, restarts, and the in-flight message re-sends — the season's first real crash test, the simplest possible one.

### 4.4 Loopback TCP: the connection transport

The `TcpTransport` carries the same framing over `127.0.0.1` — the spec's own note (T1) that the wire format "works unchanged over Unix domain sockets, TCP connections, or any similar channel" is the license: only the channel-specific parts (here: connect, accept, the connection's lifetime) differ. What TCP teaches beyond pipes: **the connection is a first-class object with its own failure mode** — the *reset* (the peer vanishes without EOF: a crash kills the socket; the read raises rather than returning None). The transport's contract: a reset is distinguishable from a close (an exception vs. a value), because the caller's response differs (07-04: crash-restart vs. graceful-restart — the same ladder, different diagnostics). The lab's TCP fixture is a threaded accept-loop serving the echo protocol, with the crash injected by killing the server thread — the reset observed, named, and handled.

### 4.5 Loopback HTTP: the trust boundary's dialect

The `HttpTransport` is deliberately minimal — but shaped by the spec's HTTP facts (T4–T6), because 07-07's "vendor" agent speaks this dialect and the *shape* is the lesson:

- **One endpoint, one message per POST** (T4): the client serializes an envelope as a JSON-RPC body; the server answers with a single JSON object (the lab's scope — the SSE-stream variant is out of scope, noted honestly, because the scripted reasoners never need streaming responses).
- **The header mirror** (T6): `MCP-Protocol-Version` (must match the body's `_meta`, else 400 + `HeaderMismatch` -32020), `Mcp-Method`, and — the deepest teaching point — **the server validates that the headers match the body**: the named vulnerability (T6) is a load balancer routing on the header while the server executes on the body; the validation closes it. The lab implements the check and its battery test: a request with a lying header is rejected with the named error — the *first* trust-boundary control, met two chapters early, taught as transport hygiene.
- **The security floor** (T5): validate `Origin` (403 on invalid — the DNS-rebinding defense), bind `127.0.0.1` not `0.0.0.0`, authenticate (07-07 adds the token; the lab stubs the header's *presence*). The habit matters even on loopback: the lab's server refuses a non-localhost bind and a bad Origin, because the reflex must be there before the boundary is real.

The implementation is stdlib `http.server` on a thread (or `asyncio`'s loop-compatible equivalent) — no framework, one endpoint, ~100 lines, and *exactly* shaped by the verified facts.

### 4.6 Byte-identity: the thesis test

The chapter's capstone assertion: the same envelope, encoded once, carried by all three transports, arrives byte-identical. The test is one page: encode → send through pipe / TCP / HTTP → receive → compare to the original bytes. Its meaning: **the contracts do not know the transport** — the envelope's schema, the digest, the correlation are all above the wire, and the boundary is a deployment decision exactly as Season 06 designed. When this test passes, 07-01's headline finding ("nothing needs redesign") has its first mechanical proof.

### 4.7 What the transports do NOT do

Honesty about scope, stated once: the transport neither *dedupes* (07-03: the receiver's job, on `message_id`), nor *detects hangs* (07-04: the heartbeat's job), nor *orders* anything beyond what the channel gives (a pipe/TCP stream is FIFO *per connection*; across restarts and reconnections, order is a protocol claim, not a channel fact — the links reconstruct it), nor *authenticates* beyond the transport's own floor (07-07: the card and the token). Each chapter adds exactly one layer; this one is the wire.

## 5. Fundamental Concepts

- **The framing codec** — newline-delimited JSON, the delimiter rules, the length cap, the fail-loud corruption path (T1's rules, enforced).
- **The `Transport` interface** — send/receive/close/wait_closed; EOF as a value; backpressure as a bounded buffer; the lifecycle ladder encoded.
- **`PipeTransport`** — stdio wrapping a subprocess; EOF as the portable shutdown; the restart semantics (T2) the supervisor will drive.
- **`TcpTransport`** — the same framing over loopback; the reset (crash) distinguishable from the close (graceful).
- **`HttpTransport`** — the single-endpoint POST shape; the header mirror and the `HeaderMismatch` validation; the security floor (Origin, localhost bind).
- **Byte-identity** — the same envelope, three transports, identical bytes: the contracts do not know the wire.
- **The partial frame** — the read that ends mid-frame buffers; the next read completes: the codec's subtlest bug class.

## 6. Technical Architecture

```
        the envelopes (06-03: message_id, correlation, the act rules)
                          │  (serialize: envelope -> the JSON-RPC frame)
                          ▼
                 ┌─────────────────┐
                 │  the framing    │   newline-delimited; no embedded \n;
                 │  codec          │   the length cap; fail-loud corruption
                 └────────┬────────┘
                          │  (bytes)
          ┌───────────────┼────────────────┐
          ▼               ▼                ▼
   ┌─────────────┐  ┌─────────────┐  ┌──────────────────┐
   │ PipeTransport│  │ TcpTransport │  │ HttpTransport    │
   │ (subprocess  │  │ (loopback    │  │ (the POST shape │
   │  stdio; EOF; │  │  socket; the │  │  + header mirror│
   │  the restart)│  │  reset)      │  │  + the floor)   │
   └─────────────┘  └─────────────┘  └──────────────────┘
          └───────────────┼────────────────┘
                          ▼
              the same bytes arrive (the thesis test)
                          ▲
              the lifecycle ladder: close -> wait -> SIGTERM -> SIGKILL
              (T2; driven by 07-04's supervisor, executed here)
```

## 7. Internal Execution Details

- **One writer task per transport.** All sends funnel through a single writer coroutine (ordering is per-connection FIFO; concurrent writers would interleave frames mid-line — the corruption the codec cannot detect). The bounded outbound queue is the backpressure; the writer drains it at the channel's pace.
- **The reader buffers partial frames.** `receive()` accumulates into a per-connection buffer, splits at `\n`, and returns one complete frame per call (or `None` on EOF, leaving any partial in the buffer). The reset path (TCP/HTTP) raises with the partial *named* — the forensic answer to "what was in flight."
- **The HTTP server is a thread with a fixed port.** The determinism contract: the port comes from the seeded config (no OS-assigned ports — reproducibility); the server binds `127.0.0.1` explicitly; the test's shutdown is the ladder, not `kill -9` first.
- **Serialization is canonical.** The codec dumps with `sort_keys=True, separators=(",", ":")` — the same canonical form the digests use (04-08): the wire bytes and the digest inputs agree, which the byte-identity test (and 07-06's chain merge) rely on.

## 8. Diagrams

### 8.1 The framing, the corruption, and the guard

```
  VALID STREAM (what the codec produces):
    {"jsonrpc":"2.0","id":1,...}\n{"jsonrpc":"2.0","id":2,...}\n
     └────────── frame 1 ─────────┘└────────── frame 2 ─────────┘

  THE CORRUPTIONS (all fail LOUD, all named):
    a) a print() in a library: "cache warmed\n" on the wire
       -> the decoder's JSON parse fails: "non-protocol frame: 'cache warmed'"
    b) a truncated frame: the peer died mid-write
       -> the partial stays in the buffer; the EOF/close names it:
          "in-flight partial (47 bytes) at close: '{"jsonrpc":"2.0","id":3,...'"
    c) an oversized frame (the hostile never-newline)
       -> the length cap fires: "frame exceeded 1 MiB without a delimiter"
```

### 8.2 The lifecycle ladder (T2, encoded)

```
  the graceful stop:            the escalation (wait_closed):
  ─────────────────────         ──────────────────────────────
  close() ──► EOF on the         wait(timeout=grace)
             peer's stream          │ still alive?
             (the portable          ├── no  -> "closed cleanly"
              signal; the           └── yes -> SIGTERM
              peer SHOULD                 wait(timeout=kill)
              exit on it)                    │ alive?
  the crash: EOF/reset           ├── no  -> "terminated: SIGTERM"
  without our close ──►          └── yes -> SIGKILL -> "terminated: SIGKILL"
  the restart (07-04's call)
```

### 8.3 The HTTP header mirror and its validation

```
  POST /mcp HTTP/1.1                    the server:
  MCP-Protocol-Version: 2026-07-28      1. Origin present/valid? else 403 (T5)
  Mcp-Method: tools/call                2. version header == body._meta? else
  Mcp-Name: host_metrics                  400 + HeaderMismatch -32020 (T6)
  {"jsonrpc":"2.0","id":1,...}          3. route/execute on the BODY,
                                         validate the headers AGAINST it:
  THE VULNERABILITY IT CLOSES:             the LB routes on the header;
  a load balancer routing on Mcp-Name      the server executes the body —
  while the server executes the body's     the mismatch is the attack;
  name — the two disagree, and the         the check makes it loud.
  fleet write goes to the wrong tool.
```

## 9. Code Examples

### 9.1 The codec

```python
"""codec.py — the framing: the spec's rules (T1), enforced."""
from __future__ import annotations

import json

MAX_FRAME_BYTES = 1 << 20          # the academy's cap: 1 MiB (04-08's doctrine)


class FrameError(RuntimeError):
    """The loud path: corruption is named, never passed silently."""


def encode(message: dict) -> bytes:
    """Envelope -> frame: canonical JSON + exactly one newline."""
    body = json.dumps(message, sort_keys=True, separators=(",", ":"))
    if "\n" in body:                       # cannot happen with json.dumps;
        raise FrameError("embedded newline in frame — encoding bug")  # it can with a bad encoder
    frame = (body + "\n").encode()
    if len(frame) > MAX_FRAME_BYTES:
        raise FrameError(f"frame of {len(frame)} bytes exceeds the "
                         f"{MAX_FRAME_BYTES} cap — the bounded-wire rule")
    return frame


class Decoder:
    """The byte stream -> frames: buffers partials, fails loud on corruption."""

    def __init__(self) -> None:
        self._buffer = b""

    def feed(self, chunk: bytes) -> list[bytes]:
        self._buffer += chunk
        if len(self._buffer) > MAX_FRAME_BYTES:
            raise FrameError(
                f"{len(self._buffer)} buffered bytes with no delimiter — "
                "the hostile never-newline peer (the length cap fires)")
        frames = []
        while b"\n" in self._buffer:
            line, _, rest = self._buffer.partition(b"\n")
            frames.append(line)
            self._buffer = rest
        return frames

    def flush_on_close(self) -> bytes:
        """EOF: name the in-flight partial (the forensic answer)."""
        partial, self._buffer = self._buffer, b""
        return partial


def decode(frame: bytes) -> dict:
    """Frame -> envelope: JSON or the named corruption."""
    try:
        return json.loads(frame)
    except json.JSONDecodeError as exc:
        raise FrameError(f"non-protocol frame ({frame[:60]!r}): {exc}") from exc
```

### 9.2 The interface and the pipe implementation

```python
"""transports.py — one interface; three implementations; the ladder."""
from __future__ import annotations

import asyncio
import signal
import subprocess
import sys
from typing import Protocol


class TransportClosed(RuntimeError):
    """The reset (crash) — distinguishable from the graceful close."""


class Transport(Protocol):
    async def send(self, frame: bytes) -> None: ...
    async def receive(self) -> bytes | None: ...    # None = EOF (graceful)
    def close(self) -> None: ...
    async def wait_closed(self, grace: float = 1.0) -> str: ...  # which rung


class PipeTransport:
    """A subprocess's stdio: the lifecycle transport (T2's rules)."""

    def __init__(self, argv: list[str]):
        self._argv = argv
        self._proc: subprocess.Popen | None = None
        self._decoder = None
        self._outbound: asyncio.Queue[bytes] = asyncio.Queue(maxsize=64)  # bounded

    def start(self) -> None:
        self._proc = subprocess.Popen(
            self._argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=False)

    async def send(self, frame: bytes) -> None:
        assert self._proc and self._proc.stdin
        self._proc.stdin.write(frame)
        await asyncio.get_running_loop().run_in_executor(
            None, self._proc.stdin.flush)      # the flush may block: backpressure

    async def receive(self) -> bytes | None:
        assert self._proc and self._proc.stdout
        line = await asyncio.get_running_loop().run_in_executor(
            None, self._proc.stdout.readline)
        if not line:
            return None                        # EOF: the portable graceful signal
        return line.rstrip(b"\n")

    def close(self) -> None:
        if self._proc and self._proc.stdin:
            self._proc.stdin.close()            # the close -> the child's EOF

    async def wait_closed(self, grace: float = 1.0) -> str:
        assert self._proc
        try:
            self._proc.wait(timeout=grace)
            return "closed cleanly"
        except subprocess.TimeoutExpired:
            self._proc.terminate()              # SIGTERM
            try:
                self._proc.wait(timeout=grace)
                return "terminated: SIGTERM"
            except subprocess.TimeoutExpired:
                self._proc.kill()               # SIGKILL
                self._proc.wait()
                return "terminated: SIGKILL"
```

*(The TCP and HTTP implementations — the accept-loop, the single-endpoint server with the header validation, and the byte-identity test across all three — are the lab's build: `labs/season-07/lab-07-02-transports.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The stdout pollutant.** A specialist process works perfectly in tests; in production, its requests "sometimes arrive corrupted." The audit: a metrics library deep in the dependency tree `print`s a warning to stdout — the wire has a non-protocol frame. The codec's fail-loud guard names it (the frame's first bytes: "cache warmed") — and the fix is the spec's own separation (T1): logs to *stderr*, protocol on *stdout*, and the pipe's stderr captured as the diagnostic channel, never the wire. The scenario is the framing's most common real-world failure, and the codec's guard turns a mystery into a named error with a one-line fix.
2. **The never-newline peer.** A hostile (or pathologically buggy) vendor process accepts the connection and writes an unbounded JSON document with no delimiter — the read buffer climbs. The length cap fires at 1 MiB: the connection drops, the attempt is audited, and the memory is intact — 04-08's bounded-everything doctrine proven at the wire: *the transport cannot be a memory wedge, by construction.*
3. **The lying header.** A request arrives with `Mcp-Name: host_metrics` but the body names `restart_service`. Without the T6 validation, a header-routing intermediary sends it one way and the server executes another — the fleet write reaches the wrong path. With it: 400, `HeaderMismatch` (-32020), the named mismatch in the log. The lab scripts this as the *transport's* battery test — and 07-07 notes it as the trust boundary's first control, met early.
4. **The three-transport swap.** The team deploys the diagnostics specialist over pipes for the lab, moves it to a socket for a same-host split, and later fronts it with the HTTP transport for the vendor integration — and *nothing above the transport changes*: the envelope code, the dedupe, the heartbeats all work identically, because the byte-identity held. The scenario is the season's thesis demonstrated: the boundary is a deployment change; the contracts were the design.

## 11. Common Mistakes

- **Hand-rolled framing "for flexibility."** Length-prefixed binary, custom delimiters, "we'll just use JSON lines without the rules" — the spec's framing (T1) exists because each rule encodes a failure (the delimiter *is* the resynchronization point; the no-embedded-newline rule *is* the parseability; the stderr separation *is* the diagnostic channel). Inventing your own is re-learning 45 years of framing bugs.
- **Unbounded wire buffers.** The send queue without a cap, the read buffer without a length guard: both are 06-03's inbox wedge at the new layer — the fast producer, the slow consumer, the dead process. The bounded queue and the length cap are the same doctrine, applied to bytes.
- **EOF as an exception.** A transport that raises on EOF forces every caller to distinguish "the peer closed cleanly" (normal — T2's graceful path) from "the channel broke" (the error) with exception handlers, and gets it wrong half the time. EOF is a value (`None`); the *reset* is the exception; the difference is the diagnostics.
- **Skipping the header validation "because it's loopback."** The T6 rule is not about attackers-on-the-network; it is about *divergent sources of truth* (the LB and the server) — which can disagree on loopback exactly as easily as in production. The lab's server implements it because the reflex must exist before the boundary is real: the security floor is a habit, not a location.
- **Testing the happy stream only.** The codec that works on complete, in-order, single frames is 20% done: the partial frame (the read that ends mid-line), the multi-frame chunk (one read, three frames), and the corruption cases are where hand-rolled codecs fail — the lab's stress test covers all three, deterministically.

## 12. Security Implications

1. **The transport is the first trust-boundary control.** The Origin check, the localhost bind, the header–body validation (T5–T6) are the floor every server carries *before* 07-07's tokens and cards — and the battery tests each: the bad-Origin 403, the off-loopback bind refusal, the lying-header 400. A boundary built without its floor teaches the controls as decoration.
2. **The never-newline attack is the transport's DoS shape.** The length cap is the answer, and its audit record (the connection drop with the byte count) is the detection — the resource-governance doctrine (04-08) at the wire, with the rate limit (per-connection frames-per-window) as the next layer in 07-03.
3. **stderr is the diagnostic channel — and a data-leak surface.** The pipe carries the peer's stderr separately; the season's rule: logs are captured (for the audit's context), never parsed for protocol decisions, and *reviewed* for sensitive payloads (the fleet's service names, the postmortem's prose) — the data-minimization habit (A3) begins at the transport.
4. **The byte-identity test is a security property.** If the same envelope can arrive differently per transport, then the transport is *changing* the contract — and a changed contract is an attack vector (a header rewritten, a frame re-split). The test that asserts byte-identity is asserting that no layer below the contracts has a voice.

## 13. Performance Considerations

- **The framing is O(1) per message** — the codec's cost is the `json.dumps`/`loads` pair (tens of microseconds at envelope scale); the *channel* is the cost center (the write syscall, the flush, the round-trip). The labs measure the per-message transport cost on each implementation (pipes < TCP < HTTP, predictably — the numbers are the lesson's).
- **The flush is the backpressure.** `run_in_executor(stdin.flush)` yields to the loop while the write drains — a slow peer slows the sender *at the flush*, which is exactly where backpressure belongs (in-bounded, not buffered-away).
- **The HTTP thread-per-request floor.** The stdlib server's threading is fine at the lab's scale (a dozen requests); the honest note: at production scale, the HTTP transport needs a real server (or the asyncio equivalent) — the *shape* (one endpoint, the headers, the validation) is what transfers, and the shape is stdlib-complete.
- **Serialization is canonical, deliberately.** `sort_keys=True` costs a little per message and buys the digest agreement (07-06's chain merge): the wire bytes and the digest inputs are the same transformation — a trade where the cheap, deterministic side is chosen on purpose.

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| Framing | the spec's JSON lines (T1) | custom binary framing (relearning the bugs) |
| EOF | a value (None) — graceful by default | an exception (forces misclassification) |
| Send buffer | bounded + flush-block (backpressure) | unbounded (the wire wedge) |
| Length cap | 1 MiB, loud (the never-newline guard) | uncapped (the hostile peer's memory hole) |
| HTTP server | stdlib, thread-per-request (shape-complete) | a real server at production scale (the honest note) |

## 15. Official References

- **MCP 2026-07-28, stdio** (fetched and verified 2026-12-28): the framing rules (T1), the shutdown ladder and restart semantics (T2), the discover probe (T3). https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio
- **MCP 2026-07-28, Streamable HTTP** (fetched and verified 2026-12-28): the POST shape (T4), the security floor (T5), the header mirror and `HeaderMismatch` (T6). https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http
- **Season 02 lessons** (repo): the JSON-RPC discipline this framing carries.
- **Season 06 lesson 06-03** (repo): the envelopes — the payload this transport serves.

## 16. Practical Exercises

The full set is in `exercises/exercise-07-02.md`: build the codec and prove the three corruption guards; build the pipe transport and script the child's crash (EOF → restart → the in-flight re-send); implement the HTTP server's header validation and its battery test; and the byte-identity capstone (one envelope, three transports, the same bytes).

## 17. Knowledge Review

1. The codec's four rules — and the failure each one encodes.
2. Why is EOF a *value* and the reset an *exception*? What does each caller decision depend on that distinction for?
3. What does each transport teach — and what does the byte-identity test prove about the contracts above them?
4. The lifecycle ladder: the rungs, the timeouts, and who *decides* vs. who *executes*.
5. The header-mirror layer: what vulnerability does the header–body validation close, and why does it matter on loopback?
6. Why is the never-newline peer a DoS vector, and what are the two guards against it?
7. What does the transport deliberately *not* do — and which chapter owns each deferred layer?

## 18. Chapter Examination

Section A (5 points each):

1. A reviewer proposes length-prefixed binary framing "for efficiency." Give the rebuttal in terms of this chapter's rules and what each encodes.
2. The team's specialist logs to stdout "temporarily." Name the failure, the codec's response, and the spec's fix.

Section B (15 points):

3. Design the HTTP transport for the vendor agent: the endpoint, the headers you will mirror, the validation you will enforce, and the security floor — citing the T4–T6 facts for each decision; then name what your transport deliberately omits and the chapter that owns it.

*(The full quiz for this chapter is `assessments/season-07/quizzes/quiz-07-02.md`; the key is in `answer-keys/`.)*
