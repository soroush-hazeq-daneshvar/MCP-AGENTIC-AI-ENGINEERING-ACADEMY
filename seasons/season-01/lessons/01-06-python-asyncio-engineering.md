# Chapter 01-06: Python asyncio Engineering

```
Chapter:      01-06
Title:        Python asyncio Engineering
Est. time:    5–7 hours
Prerequisites: 01-05 (Concurrency, Parallelism, and Asynchronous Execution Models)
Lesson file:  seasons/season-01/lessons/01-06-python-asyncio-engineering.md
Exercises:    seasons/season-01/exercises/exercise-01-06.md
Lab:          labs/season-01/lab-01-06-python-asyncio-engineering.ipynb
Quiz:         assessments/season-01/quizzes/quiz-01-06.md
```

## 1. Chapter Introduction

Chapter 01-05 gave you the execution-model theory. This chapter is the operator's course for the model you will use most in this academy: **CPython asyncio**. Every MCP Python SDK server, every agent runtime we build, and every tool fan-out in Seasons 05–09 runs on an event loop, and each of those systems lives or dies on the discipline taught here: structured concurrency, real timeouts, correct cancellation, and the absolute prohibition of blocking calls inside async functions.

We go one level below the APIs: what `await` actually does to a coroutine, how Tasks get scheduled, how cancellation propagates, and how to *measure* loop health when something secretly blocks. Then we build the patterns you will reuse all season and beyond: bounded fan-out, retry with backoff, and the health-check sweep.

## 2. Learning Objectives

After completing this chapter you can:

1. Explain the coroutine → Task → event loop chain and what `await` does at each step.
2. Use `asyncio.run`, `create_task`, `gather`, and `TaskGroup` correctly, including `ExceptionGroup` handling.
3. Apply timeouts (`wait_for`, `asyncio.timeout`) and understand cancellation semantics (`CancelledError`, `shield`).
4. Detect and fix blocking calls inside async code, including measuring event-loop lag.
5. Offload CPU work with `asyncio.to_thread` and process pools.
6. Implement bounded concurrency (`Semaphore` + `gather`) and producer/consumer with `asyncio.Queue`.
7. Write a retry-with-backoff helper with jitter and a retry budget.
8. Avoid the fire-and-forget pitfalls (task references, swallowed exceptions).

## 3. Prerequisites

- Chapter 01-05 (GIL, event loops, backpressure — this chapter assumes that vocabulary).
- Python 3.12 (all code targets it; `TaskGroup` needs 3.11+).

## 4. Theory: Detailed Explanation

### 4.1 Coroutines: the suspended computation

`async def` defines a **coroutine function**; calling it does not run the body — it returns a **coroutine object**: a suspended computation holding its locals, instruction pointer, and a reference to the next thing it awaits. Nothing happens until something drives it.

Driving happens in two ways:

1. `await coro` — the *enclosing* coroutine suspends and passes `coro` up the chain, until the outermost frame hands control to the event loop.
2. `asyncio.Task` — the loop itself drives the coroutine: run until the next internal `await` that yields to the loop, then park it, run other tasks, resume when the awaited thing is ready.

So the async function "color" is not cosmetic: an `async def` function can only be *awaited* (or wrapped in a Task), because its execution model requires a driver. That constraint is what keeps the single thread interleaving-safe: between two `await` points your code runs *uninterrupted* — the poor man's critical section.

### 4.2 The event loop's actual job

One OS thread runs this loop:

```text
1. poll readiness (sockets, pipes) + timers via a selector (epoll/kqueue)
2. for each ready callback/future: schedule it on the ready-queue
3. run everything on the ready-queue (each runs to its next await)
4. repeat
```

Everything asyncio gives you — `gather`, `sleep`, `Queue`, `Semaphore`, streams — is a state machine driven by callbacks the loop invokes. There is no magic thread pool for your coroutines: the loop is one thread, and your code runs on it *whenever it is scheduled*. Consequences:

- Your coroutine's "atomicity unit" is the code between awaits.
- If you compute 2 seconds without awaiting, *nothing else runs for 2 seconds* — not timers, not other sockets, not cancellation delivery (which is itself delivered at await points).

### 4.3 Task supervision: create_task vs gather vs TaskGroup

- **`asyncio.create_task(coro)`** schedules the coroutine as an independent Task *now* and returns a handle. It does not wait. You must keep a reference (the loop only keeps a weak one — an unreferenced task can be garbage-collected mid-flight, a documented asyncio pitfall) and you should `await` it eventually to observe exceptions.
- **`asyncio.gather(*aws)`** waits for many awaitables concurrently, collecting results in order. With `return_exceptions=True` it *returns* exceptions as values instead of raising — convenient for sweep patterns, dangerous if you never inspect the values.
- **`asyncio.TaskGroup`** (3.11+) is **structured concurrency**: tasks created inside the `async with` block are guaranteed finished (or failed) by block exit. If one task raises, all sibling tasks are **canceled**, and the raised exception is an `ExceptionGroup` carrying every failure. Failures do not leak out of their scope; nothing is left running unobserved.

Rule of thumb for this academy: default to `TaskGroup` for lifecycle-critical concurrency (tool calls whose failure must cancel siblings), `gather(return_exceptions=True)` for best-effort sweeps (health checks where you want all outcomes), `create_task` only for genuinely detached work — and then keep the reference and log its outcome.

### 4.4 Timeouts

Two tools:

- `await asyncio.wait_for(aw, timeout)` — wraps `aw`; on expiry **cancels** the inner awaitable and raises `TimeoutError` (3.11+ unified: `asyncio.TimeoutError` *is* `TimeoutError`).
- `async with asyncio.timeout(t):` (3.11+) — a scoped deadline for a whole block; cancels the block's task on expiry.

A timeout in asyncio is implemented as *cancellation* — which is why understanding cancellation comes next.

### 4.5 Cancellation semantics

`task.cancel()` does not kill a thread; it *requests* the task to stop: at its next await point the task receives `asyncio.CancelledError` (a `BaseException`, so broad `except Exception:` handlers do not swallow it).

The inner coroutine may:

- Let it propagate (default — correct in 95% of cases), optionally cleaning up via `finally`.
- **Consume** it to refuse cancellation (rare, and it must re-raise or return deliberately — "uncancellable" sections are how deadlocks are born).
- Do cleanup that must not be interrupted: wrap it in `asyncio.shield(...)` so the shielded awaitable continues even though the outer task was canceled — you then await the shield's completion separately.

Cancellation discipline for tool calls (Seasons 05+): every tool gets `wait_for(handler, timeout)`; the timeout path cancels the handler; the handler's `finally` closes files/sockets. This is your containment story for stuck tools.

### 4.6 The cardinal sin: blocking the loop

`time.sleep`, `requests.get`, `pandas` groupby, `zlib` on big buffers, `hashlib.pbkdf2` — all occupy the single thread while the world waits. Symptoms are characteristic: keep-alives expiring, inter-token latency in streaming responses becoming choppy, health probes failing *exactly when* a large request is processed.

**Detection — the loop-lag monitor.** A watchdog task that sleeps a fixed interval and measures drift:

```python
async def loop_lag_monitor(interval: float = 0.1, threshold: float = 0.05) -> None:
    while True:
        start = asyncio.get_running_loop().time()
        await asyncio.sleep(interval)
        lag = asyncio.get_running_loop().time() - start - interval
        if lag > threshold:
            print(f"LOOP LAG {lag * 1000:7.1f} ms — something is blocking the loop")
```

If the loop is healthy, drift is ~0. A `time.sleep(2)` anywhere shows up as a 2,000 ms spike. In production you would export this as a Prometheus gauge (Season 04) — loop lag is *the* async health metric.

**Fixes:** `await asyncio.sleep(...)`; `httpx.AsyncClient` instead of `requests`; `await asyncio.to_thread(fn, args)` for blocking libraries and CPU chunks (runs in the loop's default thread-pool executor — GIL still applies to pure-Python code, but the *loop* stays responsive); `ProcessPoolExecutor` via `loop.run_in_executor` for real CPU parallelism (per 01-05).

### 4.7 Bounded concurrency

```python
sem = asyncio.Semaphore(4)

async def guarded_call(i: int) -> str:
    async with sem:
        return await call_target(i)
```

With `gather(*(guarded_call(i) for i in range(50)))` you get 50 logical tasks, at most 4 in flight. This single pattern is the capacity governor for every fan-out in this academy: tool calls, agent sub-runs, MCP server connections, model requests. Combine with per-call timeout (4.4) and you have the two-knob resource contract: *how many* and *how long*.

### 4.8 Queues and retry

`asyncio.Queue(maxsize=n)` is the async-native bounded channel: `await q.put(x)` suspends when full (backpressure), `await q.get()` when empty. Producer/consumer with N workers each pulling from one queue is the steady-state service pattern (and the skeleton of Season 10's background workers).

Retry must be **exponential backoff with jitter** and a budget:

```python
async def fetch_with_retry(op, *, attempts: int = 3, base: float = 0.2) -> str:
    for attempt in range(1, attempts + 1):
        try:
            return await asyncio.wait_for(op(), timeout=2.0)
        except TimeoutError:
            if attempt == attempts:
                raise
            delay = base * 2 ** (attempt - 1)
            delay *= 0.5 + random.random()      # jitter: break lockstep herds
            await asyncio.sleep(delay)
    raise AssertionError("unreachable")
```

Jitter matters at fleet scale: without it, every retrying client retries *in the same millisecond*, and the upstream stays saturated (the thundering herd). Combined with retry budgets (max retries per window), this prevents retry storms amplifying an outage.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Coroutine function / object | `async def` definition / its suspended-computation instance |
| Awaitable | Anything `await` accepts: coroutine, Task, Future |
| Task | Loop-driven wrapper driving a coroutine to completion |
| Event loop | The single-thread scheduler (readiness poll + ready queue) |
| Structured concurrency | TaskGroup scope: children guaranteed finished/canceled at block exit |
| ExceptionGroup | Container raised by TaskGroup when children fail (3.11+) |
| Cancellation | `CancelledError` delivered at the next await; a request, not a kill |
| shield | Protects an awaitable from outer cancellation |
| to_thread | Runs blocking/CPU call in the default ThreadPoolExecutor |
| Semaphore | Bounded-concurrency primitive for fan-outs |
| Loop lag | Watchdog-measured event-loop responsiveness drift |

## 6. Technical Architecture

Where asyncio sits in the systems you will build:

```
                 ┌────────────── one process ──────────────┐
HTTP/STDIO ──────► event loop thread (asyncio)             │
 (transport)      │   tasks: connections, tool calls,       │
                 │           agent turns, keep-alives       │
                 │        │ to_thread ──► ThreadPool        │──► blocking libs
                 │        │ run_in_executor ─► ProcessPool  │──► CPU parallelism
                 └─────────────────────────────────────────┘
     external: Ollama (HTTP), databases, MCP servers (STDIO/HTTP)
```

## 7. Internal Execution Details

**What `await` compiles to.** A coroutine's frame is pausable: `await x` effectively does `result = yield from x.__await__()` at the bytecode level — suspending the frame and handing the awaited object upward. At the top of the chain, either a Task (loop-driven) or another coroutine awaits it. The await chain always bottoms out at a *Future* the loop resolves via callback — which is why only loop-integration points (sockets, timers) can actually park a task.

**Cancellation delivery.** `task.cancel()` sets a flag and wakes the task at its current await point, raising `CancelledError` there. If the coroutine is between awaits (running), delivery waits for the next await — one more reason a blocking section delays not just scheduling but *cancellation itself*.

**gather vs TaskGroup failure flow.**

```text
gather(a, b, c):            TaskGroup:
  b raises                     b raises
  → gather raises b's error     → c and a are canceled
  → a and c KEEP RUNNING        → ExceptionGroup([b]) raised at scope exit
    (unobserved! unless         → nothing left running
     return_exceptions / awaited)
```

**Default executor.** `to_thread` uses a shared `ThreadPoolExecutor` (default max workers = min(32, cores+4)); a flood of `to_thread` calls can saturate it — size it explicitly under load (Season 04 capacity planning).

## 8. Diagrams

```
TASK LIFECYCLE
  create_task(coro) ──► scheduled on ready-queue
        │ run-to-await #1 ──► awaits Future(sock read)
        │                    parked; loop runs other tasks
        ▼ ready event ──► resumed with value
        │ run-to-await #2 ...
        ▼ result / exception / CancelledError

FAN-OUT WITH GOVERNORS (the academy pattern)
  caller ──gather(50 × guarded_call)──► Semaphore(4)
      per call: wait_for(handler, 10s) ──► retry(3, backoff+jitter)
  outcomes: values | exceptions (sweep) | ExceptionGroup (TaskGroup)
```

## 9. Code Examples

### 9.1 TaskGroup vs gather, failure behavior

```python
"""Failure semantics: gather leaves siblings running; TaskGroup cancels them."""
from __future__ import annotations

import asyncio


async def worker(name: str, delay: float, fail: bool = False) -> str:
    try:
        await asyncio.sleep(delay)
        if fail:
            raise RuntimeError(f"{name} failed")
        return f"{name} ok"
    finally:
        print(f"  [{name}] finishing (delay={delay})")


async def demo_gather() -> None:
    results = await asyncio.gather(
        worker("a", 1.0), worker("b", 0.1, fail=True), worker("c", 2.0),
        return_exceptions=True,
    )
    print("gather results:", results)


async def demo_taskgroup() -> None:
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(worker("a", 1.0))
            tg.create_task(worker("b", 0.1, fail=True))
            tg.create_task(worker("c", 2.0))
    except* RuntimeError as eg:            # except* filters ExceptionGroup members
        print("taskgroup failures:", [str(e) for e in eg.exceptions])


if __name__ == "__main__":
    asyncio.run(demo_gather())      # a and c still finish (gather waits for all)
    asyncio.run(demo_taskgroup())   # b's failure cancels a and c early
```

### 9.2 The blocking-call trap, measured

```python
"""Detect loop blocking with a lag monitor; then fix it."""
from __future__ import annotations

import asyncio
import time


async def loop_lag_monitor(interval: float = 0.05) -> None:
    loop = asyncio.get_running_loop()
    while True:
        start = loop.time()
        await asyncio.sleep(interval)
        lag = loop.time() - start - interval
        if lag > 0.02:
            print(f"LOOP LAG {lag * 1000:8.1f} ms")


def cpu_chunk(n: int) -> int:
    return sum(i * i for i in range(n))   # pure-Python CPU: would block the loop


async def main() -> None:
    monitor = asyncio.create_task(loop_lag_monitor())

    print("-- blocking section --")
    time.sleep(1.0)                        # watch the lag spike
    print("-- offloaded section --")
    await asyncio.to_thread(cpu_chunk, 5_000_000)   # loop stays responsive
    await asyncio.sleep(0.5)
    monitor.cancel()


if __name__ == "__main__":
    asyncio.run(main())
```

Expect one ~1,000 ms spike in the first section, none in the second.

### 9.3 The health-check sweep (the pattern you will reuse)

```python
"""50 hosts, bounded 8-way concurrency, 0.4s timeout, retry with jitter."""
from __future__ import annotations

import asyncio
import random
from typing import Any

HOSTS = [f"host-{i:02d}" for i in range(50)]
FLAKY = {"host-07", "host-23"}              # fail ~50% of the time


async def check(host: str) -> dict[str, Any]:
    await asyncio.sleep(random.uniform(0.05, 0.3))     # network latency
    if host in FLAKY and random.random() < 0.5:
        raise ConnectionError(f"{host}: connection reset")
    return {"host": host, "latency_ms": random.randint(5, 120)}


async def with_retry(op: Any, attempts: int = 3) -> dict[str, Any]:
    for attempt in range(1, attempts + 1):
        try:
            return await asyncio.wait_for(op(), timeout=0.4)
        except (TimeoutError, ConnectionError):
            if attempt == attempts:
                raise
            await asyncio.sleep(0.05 * 2 ** (attempt - 1) * (0.5 + random.random()))
    raise AssertionError("unreachable")


async def main() -> None:
    sem = asyncio.Semaphore(8)
    in_flight = 0
    peak = 0

    async def guarded(host: str) -> dict[str, Any]:
        nonlocal in_flight, peak
        async with sem:
            in_flight += 1
            peak = max(peak, in_flight)
            try:
                return await with_retry(lambda: check(host))
            finally:
                in_flight -= 1

    results = await asyncio.gather(
        *(guarded(h) for h in HOSTS), return_exceptions=True
    )
    ok = [r for r in results if not isinstance(r, BaseException)]
    failed = [r for r in results if isinstance(r, BaseException)]
    print(f"ok={len(ok)} failed={len(failed)} peak_in_flight={peak}")
    for r in failed:
        print("  failed:", r)


if __name__ == "__main__":
    asyncio.run(main())
```

`peak_in_flight` never exceeds 8 — the semaphore is doing capacity control; retries are visible as the flaky hosts' outcomes.

## 10. Practical Engineering Scenarios

**Scenario — MCP-ready tool executor.** Wrap every future tool handler: `await asyncio.wait_for(handler(args), timeout=cfg.per_tool_timeout)`, run under a semaphore sized to the target system's tolerance, catch `TimeoutError` and return a *structured tool error* (01-14) rather than crashing the loop. This exact wrapper ships in the Ops Assistant project and later wraps every MCP `tools/call`.

**Scenario — graceful shutdown.** Production loops must drain: cancel the accept task first (no new work), let in-flight tasks finish under a deadline, then cancel the rest. The `finally`-based cleanup pattern from 4.5 is what makes this safe; Season 04 turns it into a real `systemd`-style stop sequence.

## 11. Common Mistakes

1. **Forgetting `await`** — the coroutine object is created and silently dropped; Python even emits a `RuntimeWarning: coroutine was never awaited`. Symptom: "my function did nothing."
2. **Blocking calls in async** — the 4.6 sin; detect with the lag monitor, fix with `to_thread`.
3. **Fire-and-forget `create_task`** — unreferenced tasks can be garbage-collected mid-flight and their exceptions never observed. Keep references; log outcomes.
4. **`gather` without `return_exceptions`** for best-effort sweeps — one failure abandons siblings' results and leaves them running.
5. **`except Exception:` around `await`** — misses `CancelledError` (a `BaseException`) *and* can accidentally swallow cancellation, making tasks uncancellable. Catch what you handle; let cancellation pass.
6. **Semaphore *outside* the retry loop** — retrying while holding the permit starves other callers; acquire per attempt (as in 9.3 — acquired in `guarded`, retry inside).
7. **`asyncio.run` inside a running loop** — illegal; one loop per thread, started once (test code: use `asyncio.run` per test, not a global loop).
8. **CPU work via `to_thread` expecting parallelism** — the GIL still serializes pure-Python bytecode (01-05); use process pools.

## 12. Security Implications

- **Cancellation as denial-of-service surface.** Any endpoint that lets a client trigger and cancel expensive work repeatedly is a cheap-amplification vector. Pair cancellation with admission control (semaphore at the *entry*), so cancel-spam still costs the client a bounded amount of your capacity.
- **Timeouts are a security floor.** Every cross-boundary await needs a deadline — unbounded waits are resource-exhaustion primitives (slowloris-class behavior against your agent runtime).
- **Critical-section discipline.** Code between awaits is atomic; an `await` inserted inside a check-then-act sequence (validate args → execute tool) reopens the TOCTOU window from 01-05. Keep validation and execution adjacent, or revalidate after awaits.
- **Secrets in task context.** Prefer per-task context objects (`contextvars`) over globals — every concurrent task shares module state on one thread.

## 13. Performance Considerations

- **Loop lag is the metric**: monitor it (9.2), export it, alert on it. Sub-10 ms steady, occasional spikes during big `to_thread` handoffs is healthy.
- **Batch small awaits**: 1,000 sequential 1 ms awaits = 1 s; gather them → ~ms. Latency hiding is the entire async win.
- **Size the default executor** under `to_thread` load (saturates at its worker cap; contending tasks queue).
- **`uvloop`** (drop-in loop replacement) improves raw I/O throughput; note it as an option for Season 04's production servers, not a correctness matter.
- **Backpressure visibility**: queue depth + semaphore wait time are your saturation gauges — expose them early.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| TaskGroup (default) | Bounded lifetimes, sibling cancellation, no leaks | Cancels *all* siblings on one failure — wrong for best-effort sweeps |
| gather(return_exceptions) | All outcomes collected; sweeps | Failures don't stop anything — you must inspect results |
| create_task (detached) | Fire-and-run background work | Reference bookkeeping; unobserved exceptions; hard to test |
| to_thread | Loop stays responsive with blocking libs | GIL limits pure-Python CPU; pool saturation |
| Process pool | True CPU parallelism | Serialization overhead; heavier ops story |
| shield on cleanup | Cancellation-proof finalization | Can extend shutdown; misuse hides stuck awaits |

## 15. Official References

- asyncio (TaskGroup, gather, Queue, Semaphore, timeout, to_thread): https://docs.python.org/3/library/asyncio.html — stable; verified 2026-12-19.
- `asyncio.TaskGroup` and `ExceptionGroup` (3.11+ PEP 654): https://docs.python.org/3/library/asyncio-task.html and https://peps.python.org/pep-0654/ — stable; verified 2026-12-19.
- `contextvars`: https://docs.python.org/3/library/contextvars.html — stable; verified 2026-12-19.
- Python concurrency "how-to" (thread/process pools interplay): https://docs.python.org/3/library/asyncio-platforms.html and the `concurrent.futures` docs from 01-05.
- uvloop (supplementary, third-party): https://github.com/MagicStack/uvloop — community material, marked optional.

## 16. Practical Exercises

Full set in `seasons/season-01/exercises/exercise-01-06.md`:

1. **TaskGroup vs gather lab** — reproduce 9.1's divergence with print tracing.
2. **Loop-lag detective** — hide a blocking call in a 100-line async file; find it with a monitor; fix it.
3. **Bounded sweep** — 100 hosts, semaphore 10, timeout 0.5 s, verify peak in-flight.
4. **Debugging** — a broken retry (no jitter, no budget, retry inside the semaphore) causing starvation; fix all three.
5. **Design** — write the executor wrapper spec (timeout + semaphore + structured errors) the Ops Assistant will use.

## 17. Knowledge Review

1. **Q:** What actually happens at an `await`? **A:** The coroutine's frame suspends and passes the awaited object up the await chain until the loop parks the task on a Future (socket/timer); other ready tasks run meanwhile.
2. **Q:** Why must Task references be kept? **A:** The loop holds only weak references; an unreferenced task can be garbage-collected mid-flight, and its result/exception is never observed.
3. **Q:** `gather` with one child failing (no `return_exceptions`) — what happens to siblings? **A:** `gather` raises immediately, but siblings **keep running unobserved** — that's why TaskGroup (cancels siblings) or `return_exceptions=True` (collects all) is required.
4. **Q:** Why is `CancelledError` a `BaseException`? **A:** So `except Exception:` handlers don't accidentally swallow cancellation and make tasks uncancellable.
5. **Q:** `time.sleep(2)` in an async handler — what exactly degrades? **A:** The single loop thread is occupied: no other task runs, timers (timeouts!) fire late, cancellation delivery is delayed ~2 s.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-01/quizzes/quiz-01-06.md` (100 points, pass ≥ 80). Lab: `labs/season-01/lab-01-06-python-asyncio-engineering.ipynb`.
