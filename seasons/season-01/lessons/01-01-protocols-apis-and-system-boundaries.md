# Chapter 01-01: Protocols, APIs, and System Boundaries

```
Chapter:      01-01
Title:        Protocols, APIs, and System Boundaries
Est. time:    4–5 hours
Prerequisites: none (first chapter)
Lesson file:  seasons/season-01/lessons/01-01-protocols-apis-and-system-boundaries.md
Exercises:    seasons/season-01/exercises/exercise-01-01.md
Lab:          no notebook — this chapter's practice is in the exercises
Quiz:         assessments/season-01/quizzes/quiz-01-01.md
```

## 1. Chapter Introduction

Everything in this academy — MCP servers, agent runtimes, multi-agent systems — is a **distributed composition of components talking across boundaries**. Before you can engineer the Model Context Protocol (Season 02), you must be fluent in what a protocol *is*, what a boundary *costs*, and why the industry keeps re-learning that a shared protocol beats N×M bespoke integrations.

You have spent 15 years operating systems that already embody these ideas: systemd units talk to journald over a socket; Prometheus scrapes exporters over HTTP; kubectl speaks to an API server. This chapter formalizes that intuition so the rest of the academy can build on precise vocabulary: protocol vs library, process boundary as security boundary, STDIO as a transport, and the request/notification/streaming message patterns that JSON-RPC (01-03) and MCP (Season 02) inherit.

## 2. Learning Objectives

After completing this chapter you can:

1. Define protocol, library, framework, and service, and choose among them deliberately.
2. Explain the N×M integration problem and how a shared protocol reduces it to N+M.
3. Classify boundaries: same-process calls, IPC (pipes, Unix sockets, shared memory), and network calls — with latency and isolation costs for each.
4. Explain why a process boundary is a security boundary and what that buys (and costs).
5. Describe STDIO as a protocol transport: framing, newline-delimited JSON, stderr's reserved role.
6. Distinguish request/response, notification, and streaming message semantics.
7. Compare API styles: REST (resource-oriented), RPC (action-oriented), and message queues.
8. Treat versioning and backward compatibility as first-class protocol-design concerns.

## 3. Prerequisites

- None technically. Professional experience with Linux, HTTP, and containers is assumed and leveraged throughout.

## 4. Theory: Detailed Explanation

### 4.1 Protocol vs library vs framework vs service

A **library** is code you link into your process: fastest calls (function invocation, nanoseconds), but it shares your memory, your exceptions, your crash domain, and your upgrade cycle. A vulnerability in a library is a vulnerability in *your* process.

A **protocol** is an agreement about *messages*: syntax (how bytes encode meaning), semantics (what messages mean), and sequencing (who speaks when). Protocols decouple implementations: any conforming client talks to any conforming server, across languages, vendors, and decades. HTTP is the proof: a 1998 browser can still fetch from a 2026 server.

A **framework** is an inversion of control: it calls your code. Frameworks encode *policy* (how requests are routed, how errors propagate); they are not interop devices — two applications on the same framework are not thereby interoperable.

A **service** is a running process exposing functionality across a boundary (usually via a protocol). Services buy isolation: separate crash domains, separate security contexts, independent deployment — at the price of serialization and latency.

**MCP's position:** MCP is a *protocol* (message agreement on JSON-RPC 2.0) that you typically consume through *SDKs* (libraries implementing the protocol) to build *servers* (services) that *hosts* (framework-like applications) connect to. Keeping those four layers straight is half of understanding Season 02.

### 4.2 The N×M problem, and why protocols win

Without a shared agreement, every client (N) must integrate with every backend (M): N×M bespoke adapters, each with its own bugs, auth plumbing, and version drift. With a shared protocol, each side implements once: N+M implementations total. For a fast-growing ecosystem (LLM hosts × tool/data providers), the difference is existential — it is *why* MCP exists.

The same arithmetic explains industry precedents you already operate: SQL (databases × clients), HTTP/REST (browsers × servers), Prometheus exposition format (monitors × exporters), OpenMetrics. MCP is this pattern applied to "LLM applications × context/tool providers."

The protocol's job is to make the N+M implementations *actually interoperate*: pin the message formats (JSON Schema-validated JSON), the semantics (a `tools/call` means the same thing everywhere), and the negotiation (capabilities and versions exchanged at connection start — Season 02).

### 4.3 Boundaries and their costs

Every boundary is a crossing, and every crossing has a price ladder you already know operationally:

| Boundary | Mechanism | Typical round-trip | Isolation |
|---|---|---|---|
| Same process (function call) | stack frame | ~1–100 ns | none — shared fate |
| Same process (thread) | shared memory | ns + synchronization | memory shared |
| Same host, IPC pipe | kernel copy | ~5–50 µs | separate process |
| Same host, Unix socket | kernel buffer | ~10–100 µs | separate process |
| Same host, TCP localhost | kernel + IP stack | ~20–200 µs | separate process |
| Container-to-container | veth/bridge | ~0.1–1 ms | separate pod/netns |
| LAN | physical network | ~0.1–10 ms | separate machine |
| WAN/Internet | routed network | 10–300+ ms | separate everything |

Numbers are order-of-magnitude and machine-dependent — you will measure your own ladder in the exercises. The engineering content is the *shape*: each row down is roughly 10–100× the row above, and each row buys stronger isolation. Choosing a boundary is choosing a point on that trade curve — and the security column is often the deciding factor.

**IPC mechanisms.** *Pipes* (`|`, `subprocess.PIPE`): byte streams, one-way, kernel-mediated, no structure — the protocol must supply framing (4.5). *Unix domain sockets*: bidirectional streams on one host, addressable by filesystem path, used by systemd, Docker, and PostgreSQL locally. *Shared memory*: zero-copy, fastest, but you now own synchronization and it is a data-race surface — for structured request/response work, pipes and sockets dominate.

### 4.4 The process boundary is a security boundary

A separate process has: its own memory (no accidental sharing), its own credentials (run the MCP server as a user with *only* the rights it needs), its own namespaces/cgroups (containable), its own failure domain (crash ≠ your crash), and its own lifecycle (restartable, upgradable).

This is why MCP's STDIO transport (Season 02) puts each server in its own subprocess: the host does not trust the server with its memory; the server does not inherit the host's privileges. Least privilege is *architectural* here, not a config flag. The costs are real: serialization, latency (µs ladder row), lifecycle management (spawn, monitor, kill, restart — Season 04's systemd story).

### 4.5 STDIO as a transport

"STDIO transport" means: the client spawns the server as a child process and speaks the protocol over the child's `stdin`/`stdout`, with `stderr` reserved for diagnostics.

Three rules make this a protocol transport rather than a hack:

1. **Framing.** Pipes are unstructured byte streams. A protocol needs message boundaries, so STDIO transports frame messages as **newline-delimited JSON**: one JSON document per line. A write is atomic enough for line-sized messages; a reader buffers and splits on `\n`. (Season 02 shows MCP's exact framing; 01-03 builds the message layer it frames.)
2. **Channel separation.** `stdout` carries *only protocol messages* — one stray debug `print` corrupts the stream and desynchronizes the client. `stderr` carries human diagnostics (logs) and is typically relayed to the host's logs. This division is a contract, and violating it is the classic first bug in every STDIO server.
3. **Lifecycle.** The client owns the process: spawn with explicit environment, monitor exit, close stdin to signal shutdown, reap the child. You have done this forever with shell pipelines; the protocol version adds message semantics on top.

### 4.6 Message semantics: request, notification, stream

- **Request/response:** the caller wants a result; the message carries a correlation identifier (`id` in JSON-RPC) so concurrent in-flight requests can be matched to responses (01-03).
- **Notification:** one-way, fire-and-forget — the sender *must not* expect a reply. Protocol lifecycle events ("connection initialized") are notifications; treating them as requests is a category error that breaks real servers.
- **Streaming:** a single logical operation whose result arrives incrementally (SSE over HTTP, or chunked frames on a pipe). Streaming changes backpressure and error semantics: partial results, mid-stream failure, cancellation (01-04).

MCP uses all three: requests for operations, notifications for lifecycle/progress, and streaming for long operations and (over HTTP) server-push. Recognizing which semantics a message carries is the first skill of protocol debugging.

### 4.7 API styles: REST, RPC, queues

**REST** models *resources* addressed by URLs with uniform verbs (GET/POST/PUT/DELETE), status codes as the error channel, and (in practice) JSON bodies. Strength: cacheability, ubiquity, tooling; weakness: chatty for action-shaped work ("restart this service" is not naturally a resource mutation).

**RPC** models *actions*: named methods with typed parameters and results. Strength: direct fit for command-shaped protocols (JSON-RPC, gRPC); weakness: method proliferation without resource discipline, historically weaker caching/tooling story.

**Message queues** decouple in *time*: producers and consumers need not be simultaneously present; delivery is brokered, retried, and often exactly-once-ish at cost. Strength: durability, load leveling; weakness: eventual everything, operational surface (the broker is now your critical path).

MCP chose **JSON-RPC** — an RPC style — because its domain is action-shaped (list tools, call tool, read resource) and its consumers are programs, not browsers. Season 02 shows how MCP layers resource-*shaped* ideas (URIs) onto RPC messages.

### 4.8 Versioning and backward compatibility as protocol concerns

A protocol is a promise maintained across time. The mechanisms you will meet in Season 02, previewed here:

- **Version negotiation at connection start** (client offers, server selects — a handshake, not an assumption).
- **Capability negotiation** (each side declares what it supports; features are used only when both sides declared them).
- **Additive evolution** (new *optional* fields and methods are safe; changing existing semantics is not).
- **Deprecated-but-present features** (removal announced versions in advance — you will see MCP do exactly this with Sampling/Roots/Logging).

Rule of thumb you can defend in review: *be liberal in what you accept, conservative in what you produce, and explicit about what you promise.*

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Protocol | Agreement on message syntax, semantics, and sequencing across implementations |
| Library / Framework / Service | Linked code / inversion-of-control harness / remote process exposing functionality |
| N×M problem | N clients × M backends bespoke integrations; protocols reduce it to N+M |
| Process boundary | OS-isolated execution unit: memory, credentials, lifecycle, failure domain |
| IPC | Inter-process communication: pipes, Unix sockets, shared memory |
| STDIO transport | Protocol over stdin/stdout with newline-delimited JSON framing; stderr for logs |
| Framing | Delimiting messages inside a byte stream |
| Request / Notification / Stream | Expect-a-reply / one-way / incremental-result message semantics |
| Correlation id | Request identifier echoed in its response (JSON-RPC `id`) |
| Backward compatibility | Old implementations keep working against new ones; additive-only evolution |

## 6. Technical Architecture

The boundary map of an MCP-style system (the architecture you will build in Season 02, drawn with this chapter's vocabulary):

```
┌────────────────────── one user session ──────────────────────┐
│  HOST APPLICATION (the agent/IDE — a framework-like consumer)│
│   ┌──────────────┐   in-process (ns): client library (SDK)    │
│   │ MCP CLIENT   │◄──── JSON-RPC over a transport ────┐      │
│   └──────────────┘                                    │      │
└───────────────────────────────────────────────────────┼──────┘
        process boundary (security boundary, µs)        │
┌───────────────────────────────────────────────────────▼──────┐
│  MCP SERVER (subprocess or remote service)                    │
│   reads stdin ◄── newline-delimited JSON-RPC frames           │
│   writes stdout ──► frames back                               │
│   writes stderr ──► human logs (never protocol!)              │
│   tools / resources / prompts (Season 02)                    │
└──────────────────────────────────────────────────────────────┘
```

## 7. Internal Execution Details

**What a pipe actually is.** A kernel ring buffer (~64 KiB default on Linux) with two file descriptors. Writes beyond the reader's pace block (backpressure at the OS level — the same physics as 01-05's bounded queues). One-way: protocol over STDIO needs two pipes (stdin + stdout) for bidirectional traffic.

**Spawning a server (client's obligations).** `subprocess.Popen` (Python) / `child_process.spawn` (Node): explicit argv (no shell string — 01-07's injection rule), explicit env (inject credentials deliberately, not inherited), pipes wired, stderr drained to logs, exit monitored, `kill()` on shutdown with a grace period. Season 02's SDKs automate this; Season 03 makes you appreciate the automation by doing it once by hand.

**Why newline framing wins on pipes.** Alternatives exist (length-prefix headers — what HTTP/2 and gRPC do; delimiter bytes). Newline-delimited JSON is the sweet spot for human-debuggable, line-oriented tooling (`grep`, `tail`, `jq`), and JSON documents cannot contain raw newlines inside strings (escaped as `\n`), so the frame delimiter is unambiguous *by construction*.

## 8. Diagrams

```
THE N×M PROBLEM → THE PROTOCOL SOLUTION

  Without protocol (N=3 clients, M=4 backends = 12 adapters)   With a protocol (3+4 = 7 implementations)
   C1 ──► B1   C1 ──► B2   C1 ──► B3   C1 ──► B4                C1 ─┐            ┌─► B1
   C2 ──► B1   C2 ──► B2   C2 ──► B3   C2 ──► B4                C2 ─┼─ PROTOCOL ─┼─► B2
   C3 ──► B1   C3 ──► B2   C3 ──► B3   C3 ──► B4                C3 ─┘            ├─► B3
                                                                                   └─► B4

LATENCY LADDER (orders of magnitude — measure your own)
function call ──► pipe/IPC ──► localhost TCP ──► container net ──► LAN ──► WAN
    ~ns              ~µs            ~0.1ms            ~1ms         ~ms      ~10–100ms
   └── no isolation ─┘└──── process isolation ────┘└── host isolation ──┘└─ everything
```

## 9. Code Examples

### 9.1 A protocol-shaped conversation over pipes (no MCP SDK — the concept, by hand)

```python
"""Parent and child speak newline-delimited JSON over pipes.

This is the skeleton of every STDIO transport: framing, channel separation,
correlation ids. Season 02 replaces the toy methods with MCP's; the pipe
mechanics stay identical.
"""
from __future__ import annotations

import json
import subprocess
import sys


def child_main() -> None:
    """The 'server': read framed JSON-RPC-ish requests from stdin, answer on stdout."""
    for line in sys.stdin:                       # line iteration = newline framing
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            print(json.dumps({"error": "parse_error"}), flush=True)
            continue
        method, msg_id = request.get("method"), request.get("id")
        if method == "ping":
            reply = {"id": msg_id, "result": "pong"}
        elif method == "echo":
            reply = {"id": msg_id, "result": request.get("params")}
        else:
            reply = {"id": msg_id, "error": "method_not_found"}
        print(json.dumps(reply), flush=True)     # stdout = protocol ONLY
        print(f"[child] handled {method}", file=sys.stderr)  # stderr = logs


def parent_main() -> None:
    """The 'client': spawn the child, speak the protocol, mind the lifecycle."""
    proc = subprocess.Popen(                      # explicit argv, no shell
        [sys.executable, __file__, "--child"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True,
    )
    try:
        for method, params in [("ping", None), ("echo", {"say": "hi"}), ("nope", None)]:
            request = {"id": method, "method": method, "params": params}
            proc.stdin.write(json.dumps(request) + "\n")   # frame = one line
            proc.stdin.flush()
            response = json.loads(proc.stdout.readline())  # correlated by id
            print(f"parent got: {response}")
    finally:
        proc.stdin.close()                        # shutdown signal
        proc.wait(timeout=5)                       # reap the child
        logs = proc.stderr.read()
        print(f"child stderr (logs): {logs.strip()!r}")


if __name__ == "__main__":
    child_main() if "--child" in sys.argv else parent_main()
```

Run it: `python framed_protocol.py`. Notice what is *not* here yet: validation, versioning, capabilities — Season 02's SDK layers, whose absence is the lesson.

### 9.2 Measuring the latency ladder (excerpt — full version in the exercises)

```python
"""Measure three rungs of the ladder on your machine."""
from __future__ import annotations

import socket
import time


def bench(label: str, fn, n: int = 2000) -> None:
    fn()                                   # warmup
    start = time.perf_counter()
    for _ in range(n):
        fn()
    print(f"{label:>28}: {(time.perf_counter() - start) / n * 1e6:8.2f} µs/op")


def function_call() -> None:
    sum(range(8))


def unix_socket_rtt(pair: tuple[socket.socket, socket.socket]) -> None:
    a, b = pair
    a.sendall(b"x")
    b.recv(1)


def main() -> None:
    bench("function call", function_call)
    r, w = socket.socketpair()             # Unix-socket pair, same host
    bench("unix socket RTT (1 byte)", lambda: unix_socket_rtt((w, r)))


if __name__ == "__main__":
    main()
```

### 9.3 Choosing the boundary (a decision you will defend in the design exercise)

```python
"""Three ways to 'get disk usage' — three boundary choices."""

# 1. LIBRARY: same process, ns calls, shared fate
#    import shutil; shutil.disk_usage("/var")        # crashes us if it crashes

# 2. SUBPROCESS (STDIO transport shape): µs boundary, isolated, own credentials
#    result = subprocess.run(["df", "-P", "/var"], capture_output=True, text=True)

# 3. SERVICE (HTTP/RPC): ms boundary, independently deployed/scaled/secured
#    result = httpx.get("http://metrics.internal/api/v1/hosts/h7/disk").json()
```

Each is correct somewhere: the library for trusted, hot-path code; the subprocess for untrusted or heavyweight tools (the MCP STDIO model); the service for shared, scaled, remotely-secured capability (MCP Streamable HTTP — Season 02).

## 10. Practical Engineering Scenarios

**Scenario — designing the boundary map for an incident-analysis tool.** Requirements: read-only access to `/var/log`; a large Python dependency you do not want inside the host; the host runs as your user; logs contain sensitive data. Decision: separate *subprocess* server (library would import heavy deps into the host and share its memory with sensitive data; a network service is overkill for single-host use), speaking newline-delimited JSON-RPC over STDIO, run with a dedicated low-privilege user, stderr relayed to the host's log aggregation. This is, point for point, the MCP STDIO architecture — derived, not copied.

**Scenario — protocol vs library for a vector-search capability.** Three consumers (Python agent, Node dashboard, Go scraper) need the same search. A library means three ports and three upgrade paths (N×M in miniature); a small service speaking a documented JSON protocol means each consumer writes one client. Choose the service; the µs-to-ms latency is irrelevant against a 50 ms embedding call.

## 11. Common Mistakes

1. **Debug prints on the protocol channel.** One `print()` to stdout in a STDIO server desynchronizes the client. Logs go to stderr — always.
2. **Treating a protocol as "just an API."** Protocols are *promises*: versioning, negotiation, and additive evolution are requirements, not niceties.
3. **Shell-string subprocess calls.** `subprocess.run(f"tool {user_input}", shell=True)` is command injection; argv arrays only (01-07 generalizes).
4. **Assuming localhost is safe.** A local service still needs authz if any other local user or sandboxed process can reach it; the boundary protects, the door still needs a lock (Season 04).
5. **Ignoring lifecycle.** Spawned children leak if you never reap them; stuck pipes fill 64 KiB and deadlock both sides (backpressure is physics).
6. **Confusing notifications with requests.** Waiting for a reply to a notification hangs forever — the sender explicitly waived the reply.

## 12. Security Implications

- **The boundary is the least-privilege unit.** Run each MCP server subprocess as a dedicated user with exactly the rights its tools need (read-only log user; no network for a filesystem server). Season 04 turns this into a deployment standard.
- **Crossing boundaries means validating inputs.** Data from another process is untrusted by default — schema-validate at the boundary (01-02) even for "internal" pipes.
- **Environment and credential inheritance is an attack path.** Children inherit env; inject only required secrets explicitly; never pass the host's full environment to a server subprocess.
- **stderr is an information channel.** Relay it to logs, but remember it can contain sensitive data — treat log pipelines with the same care as the protocol channel.

## 13. Performance Considerations

- Match the boundary to the call frequency: per-token callbacks over a WAN link would be absurd; per-incident reports over pipes are cheap.
- Pipes and Unix sockets avoid the IP stack — meaningful at high message rates (thousands/sec), negligible at human scale.
- Serialization (JSON encode/decode) is often the dominant cost of IPC, not the crossing itself — keep messages small, avoid re-serializing unchanged payloads (Season 03's pagination exists partly for this).
- Backpressure is free and mandatory: bounded pipes/queues protect you; unbounded buffers convert load spikes into memory incidents (01-05).

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Library (in-process) | ns calls; no serialization; easy debugging | Shared fate; shared privileges; dependency coupling |
| Subprocess + STDIO | Isolation; least privilege; language independence | µs latency; lifecycle management; framing discipline |
| Network service (HTTP/RPC) | Scale; remote security; shared by many | ms latency; TLS/auth/ops surface; network failure modes |
| REST vs RPC style | REST: cache + ubiquity / RPC: action fit | REST: chatty actions / RPC: method sprawl |
| Queue (async decoupling) | Durability; load leveling | Eventual consistency; broker operations |

## 15. Official References

- JSON-RPC 2.0 specification (the wire protocol MCP builds on — deep dive in 01-03): https://www.jsonrpc.org/specification — stable; verified 2026-12-19.
- RFC 8259 — The JavaScript Object Notation Data Interchange Format: https://www.rfc-editor.org/rfc/rfc8259 — stable; verified 2026-12-19.
- MCP specification (orientation only — the full treatment is Season 02): https://modelcontextprotocol.io/specification/2026-07-28 — note: verified 2026-12-19 via the official GitHub mirror `github.com/modelcontextprotocol/modelcontextprotocol` (the site was unreachable from the authoring environment).
- Python `subprocess` (spawn/pipe mechanics): https://docs.python.org/3/library/subprocess.html — stable; verified 2026-12-19.
- Python `socket` (Unix socket pairs): https://docs.python.org/3/library/socket.html — stable; verified 2026-12-19.
- RFC 9110 — HTTP Semantics (for the REST/RPC comparison): https://www.rfc-editor.org/rfc/rfc9110 — stable; verified 2026-12-19.

## 16. Practical Exercises

Full set in `seasons/season-01/exercises/exercise-01-01.md`:

1. **Boundary map** — draw the boundary/latency/isolation map of a system you operate today.
2. **Latency ladder** — measure function/pipe/socket/TCP rungs on your machine (starter code included).
3. **Framing discipline** — break a STDIO conversation with a stray print, then fix it.
4. **Debugging** — a deadlocked pipe pair (both sides writing, neither reading) — diagnose and fix.
5. **Design** — protocol vs library vs service for five real capabilities, with justifications.

## 17. Knowledge Review

1. **Q:** Why does a protocol reduce N×M integrations to N+M? **A:** Each client implements the protocol once, each server implements it once; interoperation comes from the shared agreement rather than pairwise adapters.
2. **Q:** What are the three rules that make STDIO a protocol transport? **A:** Newline-delimited JSON framing; stdout = protocol only, stderr = logs; client-owned lifecycle (spawn, monitor, shutdown, reap).
3. **Q:** What does a process boundary buy you that a library cannot? **A:** Memory isolation, separate credentials (least privilege), independent crash domain and lifecycle.
4. **Q:** A notification arrives; may you send a reply? **A:** No — notifications are one-way by definition; the sender must not expect (and the receiver must not send) a response.
5. **Q:** Why is `subprocess.run(cmd_string, shell=True)` with user data a security bug? **A:** The shell interprets the string; user data can inject commands. Use argv arrays (`shell=False`).

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-01/quizzes/quiz-01-01.md` (100 points, pass ≥ 80).
