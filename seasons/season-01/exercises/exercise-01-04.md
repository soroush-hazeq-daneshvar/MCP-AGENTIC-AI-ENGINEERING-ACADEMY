# Season 01 — Exercise 01-04: HTTP and Transport Fundamentals

**Lesson:** `seasons/season-01/lessons/01-04-http-and-transport-fundamentals.md`  
**Lab:** `labs/season-01/lab-01-04-http-and-transport-fundamentals.ipynb`  
**Est. total time:** 2.5–3.5 hours

---

## Exercise 1: Extend the raw server (25 min)

Take the raw asyncio server from lesson section 9.1 and add:
1. A `/metrics` endpoint returning JSON: `{"cpu": 0.42, "mem": 0.67, "disk": 0.81}`.
2. A `/redirect` endpoint that responds with a 302 to `/health`.
3. A `/teapot` endpoint returning status 418 with a short body.

Verify all three with `httpx` (or curl). Note: you are writing status lines by hand — this is the point.

**Acceptance:** three endpoints working; a client script that checks each response's status code and body.

---

## Exercise 2: Frame parser under adversarial chunking (30 min)

Implement a reusable `SSEParser` class:

```python
class SSEParser:
    def feed(self, chunk: str) -> list[dict]:
        """Feed a chunk of arbitrary size; return complete frames parsed from it."""
```

Requirements:
- Frames are separated by `\n\n`.
- Each frame's `data:` lines are joined with `\n` and JSON-parsed.
- Partial frames are buffered across `feed()` calls.
- Invalid JSON in a data line produces an error entry `{"error": ...}`, not an exception (protocol robustness from 01-03).

**Test:** take a 3-frame payload, split it into 1-byte chunks, feed all chunks through the parser, verify all 3 frames come out intact. Then split at every possible 2-byte boundary offset — verify again.

**Acceptance:** parser passes both the 1-byte and 2-byte-offset adversarial splits; invalid JSON produces an error entry without killing the stream.

---

## Exercise 3: Timeout matrix (25 min)

Using the `/slow` endpoint (3-second sleep) from the lab server, measure and verify the three timeout classes:

| Test | httpx config | Expected |
|---|---|---|
| Read timeout fires | `timeout=httpx.Timeout(10.0, read=0.5)` | `httpx.ReadTimeout` |
| Connect timeout fires | server not running; `timeout=httpx.Timeout(connect=0.1)` | `httpx.ConnectTimeout` |
| Pool timeout fires | `limits=httpx.Limits(max_connections=1)`, two concurrent requests | `httpx.PoolTimeout` |

**Task:** implement all three tests; catch each exception type; print which fired. Explain in one sentence each: what phase of the request was the timeout bound to?

**Acceptance:** three distinct timeout exception types caught, with explanations.

---

## Exercise 4: Debug — the hanging client (20 min)

This client hangs forever against the lab server:

```python
import httpx

def fetch_health():
    resp = httpx.get("http://127.0.0.1:8000/health")
    return resp.json()

def fetch_slow():
    resp = httpx.get("http://127.0.0.1:8000/slow")   # 3-second sleep
    return resp.text
```

**Task:** (a) Run `fetch_slow()` against the server and time it — how long does it take? (b) Now imagine the server is *stalled* (not slow, but deadlocked — the sleep never ends). What happens to `fetch_slow()`? (c) Fix: add an explicit timeout to every call. (d) What is the default timeout behavior of `httpx.get` (module-level, no client)? Check the docs — is there a default at all?

**Acceptance:** timing measurement; explanation of the infinite hang; fixed version with explicit `timeout=`; a statement of httpx's default timeout policy from the official docs (https://www.python-httpx.org/advanced/timeouts/).

---

## Exercise 5: Design — transport selection (30 min)

Five services. For each, choose: STDIO, HTTP with plain JSON responses, or HTTP with SSE streaming. Justify in 1–2 sentences per choice, using the lesson's trade-off tables (§4.4, §4.6, §14).

| Service | Context |
|---|---|
| A local log-analysis tool for an IDE plugin | Runs on the developer's machine, per-file queries |
| A remote incident-classification service | Takes 2–30 s per call, no intermediate output |
| A remote log-streaming service | Continuous tail of a log file to a dashboard |
| A health-check aggregator | Fast (<100 ms), stateless, called 100×/s |
| A long-running batch-job orchestrator | Jobs run 5–60 minutes, progress matters to the UI |

**Acceptance:** five choices with justifications. Identify which service would benefit most from SSE's progress-notification pattern and why (the orchestrator — this is exactly MCP's Streamable HTTP + progress notifications use case, Season 02).

---

## Exercise 6 (optional): Cross-runtime streaming (20 min)

Run the Python asyncio SSE server (lab 01-04). Then write a Node/TypeScript consumer (using the TS lab's `framing.ts` as a starting point, or plain `fetch` with `res.body` streaming) that connects to the SSE endpoint and prints each event as it arrives.

**Acceptance:** Node client prints each SSE event as Python emits it — a cross-runtime stream. This demonstrates the transport-level interop that Season 03's MCP servers (Python server, TypeScript client, and vice versa) will rely on.
