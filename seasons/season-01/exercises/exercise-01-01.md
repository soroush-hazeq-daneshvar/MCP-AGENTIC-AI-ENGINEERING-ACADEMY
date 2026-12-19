# Season 01 — Exercise 01-01: Protocols, APIs, and System Boundaries

**Lesson:** `seasons/season-01/lessons/01-01-protocols-apis-and-system-boundaries.md`  
**Est. total time:** 2–3 hours

---

## Exercise 1: Boundary map of a system you already operate (25 min)

Pick one system you currently operate (a CI pipeline, a monitoring stack, a deployment workflow). Draw its boundary map:

1. List the components (at least 4).
2. For each component-to-component connection, label: (a) same-process / subprocess / network, (b) the protocol or API style (REST, RPC, message queue, pipe, file), (c) approximate latency class from the ladder (ns/µs/ms).
3. Identify one boundary where crossing processes provides a security benefit, and explain what is being isolated from what.

**Format:** ASCII box diagram (draw.io or plain text — plain text preferred for easy incorporation).

**Acceptance:** ≥ 4 components, ≥ 3 labeled edges, one identified security boundary with a one-sentence justification.

---

## Exercise 2: Latency ladder — measure your machine (25 min)

Use the code from lesson section 9.2 as a starting point. Extend it to measure at least three rungs:
- Function call (no boundary)
- STDIO pipe RTT (write one byte, read one byte across `os.pipe()` or `subprocess` pipe)
- Unix socket RTT (like the code already does)
- TCP localhost RTT (bind, connect, send/recv, close)

Print a table with operation name, mean µs/op, and the ratio to function-call.

**Acceptance:** table with ≥ 3 rows; ratios confirm the order-of-magnitude ladder (roughly: pipe 10–50× function, socket 2–5× pipe, TCP 1.5–3× socket for localhost).

---

## Exercise 3: Framing discipline — break it then fix it (20 min)

Modify the parent/child protocol program (lesson section 9.1) by adding a stray `print("debug: processing")` inside `child_main` after starting to process a request. Observe: (a) how the parent's `json.loads` fails, (b) the error `json.decoder.JSONDecodeError: Extra data` that results. Then refactor: move all diagnostics to stderr. Verify the parent can once again parse responses.

**Acceptance:** the failing trace and the fixed trace; one sentence explaining what was on stdout that didn't belong there.

---

## Exercise 4: Debug — deadlocked pipes (20 min)

```python
import subprocess
import sys

proc = subprocess.Popen(
    [sys.executable, "-c", "import sys; sys.stdout.write('x'*100_000); sys.stdout.flush(); sys.stdin.read()"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
)
# parent writes nothing, reads nothing, waits
stdout, _ = proc.communicate(timeout=5)    # hangs? investigate why.
```

**Task:** Run it. Explain why it hangs (backpressure: child's stdout pipe fills, parent never reads, child blocks on `stdin.read()` which never arrives — deadlock). Fix by draining stdout before waiting.

**Acceptance:** brief explanation of the pipe's kernel buffer + the drain-orders rule for subprocesses; fixed version runs to completion.

---

## Exercise 5: Design exercise (30 min)

Five capabilities. For each, choose: library (in-process), subprocess+STDIO, network service (HTTP/RPC), or message queue. Write one sentence of justification per choice. Then identify which one you would reconsider if the number of consumers grew from 1 to 20, and why.

| Capability | Current context |
|---|---|
| Disk-usage reader for one-path-at-a-time inquiries | Single-user CLI |
| Shared cache for authentication tokens | 3 microservices on one host |
| User-notification dispatch (maybe long latencies) | Dashboard + email + webhooks |
| Log-parser using a heavy Python library you do not fully trust | Agent runtime (runs as different user) |
| Metrics aggregator that processes 10k scrapes/minute | Central observability pipeline |

**Acceptance:** 5 choices with justifications; 1 reconsideration.

---

## Exercise 6 (optional): Compare MCP-like and REST (15 min)

Read the "Why RPC?" note at the top of the JSON-RPC 2.0 specification page (https://www.jsonrpc.org/). In your own words: what about "call this tool" maps better to RPC than to REST, and what would a fully REST-equivalent tool-call API look like? Write one paragraph comparing the two.

**Acceptance:** identification of the action-oriented vs resource-oriented distinction; sketched REST equivalent (e.g., `POST /tools/disk_usage/calls` with a task resource).
