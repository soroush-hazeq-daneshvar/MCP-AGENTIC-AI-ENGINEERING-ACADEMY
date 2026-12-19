# Season 01 — Exercise 01-05: Concurrency and Async Models

**Lesson:** `seasons/season-01/lessons/01-05-concurrency-and-async-models.md`  
**Lab:** `labs/season-01/lab-01-05-concurrency-and-async-models.ipynb`  
**Est. total time:** 2–3 hours

---

## Exercise 1: Measure the three models (20 min)

Run the three I/O-bound benchmarks from lesson section 9.1 on your machine. Record wall-clock time for sequential, threaded, and async at N_TASKS = [5, 20, 100]. Draw your own conclusion about when each model wins.

**Starter** — copy the code from the lesson and parameterize N_TASKS.

**Acceptance:** table with 9 values; explain in one sentence why threaded and async match within noise at each N.

---

## Exercise 2: Proof — threads do not help with CPU (20 min)

Run the CPU-bound benchmark from lesson section 9.2 on your hardware. Verify that the threaded path time ≈ sequential time (≠ sequential/4). Then vary the workload size (N = 1M, 5M, 10M) and confirm the shape holds.

**Acceptance:** table with 6 values (threaded and sequential at 3 sizes); one sentence on *why* it holds (GIL mechanics).

**Hint:** if you are on Apple Silicon and the process pool path is slower than expected, that's the serialization costs of ProcessPool (the GIL-to-process trade-off from the lesson).

---

## Exercise 3: Backpressure — build a bounded pipeline (25 min)

Build a producer (100 items, 0.01s/item) and a slow consumer (0.1s/item) connected by a bounded queue (maxsize=5). The producer must block when full. Print each produce/consume event with a timestamp. Do not use print for timestamp precision — use `time.perf_counter()` delta.

**Acceptance:** output visibly slows the producer after item 4; you can see the consumer catching up between production bursts. Vary the consumer delay (0.05s → 0.5s) and describe the change in producer pacing.

---

## Exercise 4: Debug — find the hidden block (30 min)

```python
"""This code is BUGGY. The async version should be as fast as the threaded version,
   but it isn't. Find and fix the bug."""

import asyncio
import time

def simulate_io(task_id: int) -> str:
    time.sleep(0.1)                              # ← bug is here
    return f"task-{task_id}"

async def wrapper(task_id: int) -> str:
    return simulate_io(task_id)

async def main():
    tasks = [wrapper(i) for i in range(20)]
    start = time.perf_counter()
    results = await asyncio.gather(*tasks)
    elapsed = time.perf_counter() - start
    print(f"{elapsed:.2f}s")                      # 2+ seconds → buggy

asyncio.run(main())
```

**Task:** find the two bugs (one blocking call in an async function, one missing await). Fix both and verify elapsed drops to ~0.1s. Explain: *why* did the time.sleep serialise everything?

**Hint:** review lesson section 4.6 (the cardinal sin) and 01-06 section 4.6 (lag monitor).

---

## Exercise 5: Design exercise (30 min)

You are building an agent runtime (Seasons 05+). The runtime will:
- Accept 100+ concurrent HTTP/messaging triggers.
- For each trigger: call 5–15 tools (network I/O to local MCP servers, later Seasons).
- Each tool call is ≤10 KB in, ≤100 KB out.
- Some tools do pure Python log parsing (CPU-bound regex on multi-MB files).
- Idle 95% of the time, bursts traffic 5% of the time.

Assign an execution model for *each* of these workloads with 1–2 sentence justification:
1. Accepting 100+ concurrent connections.
2. Tool fan-out: 5–15 network calls per trigger.
3. Regex-heavy log parsing on large files.
4. In-memory caching layer (shared dict, many reads/rare writes).

**Acceptance:** 4 explicit choices, each justified by the lesson's models (event loop / thread pool / process pool / combination). Identify one workload where the wrong choice would stall the entire runtime and explain the failure mode.

---

## Exercise 6 (optional): Latency ladder benchmark (15 min)

From 01-01's latency-ladder numbers, write a Python script that measures: function call (ns), time.sleep(0)→wakeup (µs), unix socket write/read (µs), localhost TCP write/read (µs), cross-container TCP write/read (ms if you have containers running — skip if not). Print a table like:
```
function call:          xxx ns
sleep-wakeup:           yyy µs
unix socket RTT:        zzz µs
...
```

**Acceptance:** three rows minimum (function call, process yield, socket RTT). Explain which of these is at the core of async's latency-hiding proposition (answer: socket RTT — it is the class of waits the event loop interleaves).
