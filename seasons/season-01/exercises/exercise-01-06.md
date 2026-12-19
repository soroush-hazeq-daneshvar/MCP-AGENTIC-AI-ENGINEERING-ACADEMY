# Season 01 — Exercise 01-06: Python asyncio Engineering

**Lesson:** `seasons/season-01/lessons/01-06-python-asyncio-engineering.md`  
**Lab:** `labs/season-01/lab-01-06-python-asyncio-engineering.ipynb`  
**Est. total time:** 2.5–3.5 hours

---

## Exercise 1: TaskGroup vs gather divergence (25 min)

Reproduce the failure-semantics divergence from lesson section 9.1: three workers (a: 1.0s, b: 0.1s + raise, c: 2.0s). Show, with timing, that `gather(return_exceptions=True)` waits for c to finish, while `TaskGroup` cancels a and c when b fails. Print the exact sequence of `finishing` messages with timestamps for both versions.

**Acceptance:** two timestamped traces showing the divergence; elapsed time for gather ≈ 2.0s, for TaskGroup ≈ 0.1s.

---

## Exercise 2: Loop-lag detective (30 min)

The following code reports a 2-second loop lag. You have two jobs: (a) build a lag monitor that *detects* it, (b) find and fix the underlying blocking call.

```python
import asyncio

async def process_request(item: dict) -> dict:
    # simulate parsing a moderately large JSON payload
    import json
    big = json.dumps(item) * 200_000
    parsed = json.loads(big)          # ← suspect
    return {"count": len(parsed)}

async def handler(item: dict) -> dict:
    # ... other awaits ...
    return await process_request(item)

async def main():
    results = await asyncio.gather(handler({"id": 1}), handler({"id": 2}))
    print(results)
```

**Task:** (a) run the lag monitor from lesson section 9.2 alongside `main()` and report the measured lag. (b) Move the CPU-bound `json.loads` off the loop with `asyncio.to_thread` and re-measure. (c) Explain why the second `handler` also slowed down (they run sequentially on the same thread, interleaved at await points, not truly concurrent).

**Acceptance:** lag measurement before (~2000ms) and after (<50ms) with the monitor output included; one-paragraph explanation.

---

## Exercise 3: Bounded fan-out — 100 hosts (30 min)

Implement the full pattern from lesson section 9.3 with these parameters:
- 100 hosts (host-00..host-99)
- Simulated I/O latency 50–300ms, at least 10 flaky hosts that fail 50% of the time
- Semaphore of 10
- Per-attempt timeout 0.4s
- Retry up to 3 attempts with exponential backoff + jitter (base 0.05s)
- Track and print `peak_in_flight`

**Acceptance:** peak_in_flight ≤ 10 always; successful retries counted separately from permanent failures; one run with the semaphore removed showing unbounded fan-out (peak ≈ 100) for contrast.

**Hint:** the retry function must be called *inside* the semaphore, one retry attempt at a time, not hold the permit across all attempts (see Common Mistakes #6).

---

## Exercise 4: Debug — broken retry (30 min)

This retry implementation has three bugs: (1) no jitter, (2) no timeout, (3) the semaphore is held across the entire retry sequence (starving other callers). Find and fix all three.

```python
import asyncio

async def fetch_with_retry(op, attempts=3):
    sem = asyncio.Semaphore(4)
    async with sem:                       # ← bug 3
        for attempt in range(1, attempts + 1):
            try:
                return await op()          # ← bug 2: no timeout
            except ConnectionError:
                if attempt == attempts:
                    raise
                await asyncio.sleep(0.5)   # ← bug 1: no backoff, no jitter
```

**Acceptance:** a fixed version that (a) acquires the semaphore per attempt, (b) wraps each attempt in `asyncio.wait_for(op(), 0.5)`, (c) sleeps `0.05 * 2**(attempt-1) * (0.5 + random.random())`. Verify by timing: total time for 3 attempts of a failing op ≈ 0.05 + 0.1 + ~0.2 = ~0.35s, not 1.5s.

---

## Exercise 5: Design — tool executor specification (25 min)

The Season 01 project (ops-assistant) needs a tool executor. Write the specification as a Python type stub (no implementation):

```python
from typing import Any, Protocol

class ToolExecutor(Protocol):
    async def execute(self, tool_name: str, args: dict[str, Any]) -> ToolResult: ...
```

Where `ToolResult` is a tagged union: `ToolSuccess(value)` or `ToolError(code, message)`. The spec must define:
- Per-tool timeout (config-driven)
- Bounded concurrency (semaphore)
- Retry policy: only retry transient errors, not validation errors
- Cancellation: what happens when the caller is cancelled mid-tool
- Behavior on tool not found vs tool raised vs tool timed out

**Acceptance:** a Protocol + TypedDict/dataclass definition, plus 5–8 lines of prose per behavioral rule (what is retried, what is not, and why). This design gets reused in 01-14 and the season project.

---

## Exercise 6 (optional): Producer/consumer with asyncio.Queue (20 min)

Adapt exercise 01-05 #3 to asyncio: bounded `asyncio.Queue(maxsize=3)`, 1 producer, 2 consumers, each pulling with `await q.get()`. Senders use `await q.put()` and block on full. Demonstrate backpressure via timing.

**Acceptance:** same visible stall behavior as the threaded version, but implemented with async/await. One sentence on the difference in cancellation behavior (asyncio consumers can be cancelled at their `q.get()` await point).
