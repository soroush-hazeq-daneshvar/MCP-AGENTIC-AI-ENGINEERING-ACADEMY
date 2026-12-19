# Chapter 01-05: Concurrency, Parallelism, and Asynchronous Execution Models

```
Chapter:      01-05
Title:        Concurrency, Parallelism, and Asynchronous Execution Models
Est. time:    4–6 hours
Prerequisites: 01-01 (Protocols, APIs, and System Boundaries)
Lesson file:  seasons/season-01/lessons/01-05-concurrency-and-async-models.md
Exercises:    seasons/season-01/exercises/exercise-01-05.md
Lab:          labs/season-01/lab-01-05-concurrency-and-async-models.ipynb
Quiz:         assessments/season-01/quizzes/quiz-01-05.md
```

## 1. Chapter Introduction

Every MCP server, every MCP client, and every agent runtime you will build in this academy is an **I/O-bound concurrent program**: it waits on sockets, pipes, model inference, and databases far more than it computes. The execution model you choose — threads, event loops, processes, or a mix — determines your latency, your throughput, your failure modes, and even your security properties.

This chapter builds the complete conceptual model from first principles: what concurrency actually *is*, what the operating system gives you (processes, threads, readiness notifications), what the CPython Global Interpreter Lock really serializes, and why single-threaded event loops dominate I/O-heavy server engineering. We measure everything: you will time the same I/O workload sequentially, threaded, and async, and time the same CPU workload sequentially, threaded, and multi-process.

By the end, "async vs sync" stops being folklore and becomes an engineering decision with numbers behind it.

## 2. Learning Objectives

After completing this chapter you can:

1. Define concurrency and parallelism precisely and distinguish them with examples.
2. Explain processes, threads, and event loops as OS-level and runtime-level execution vehicles, including context-switching costs.
3. State exactly what the CPython GIL serializes, what it does not, and derive the practical consequences.
4. Classify workloads as I/O-bound or CPU-bound and choose the right execution model for each.
5. Explain blocking vs non-blocking I/O and readiness-based I/O (epoll/kqueue) at the conceptual level.
6. Design with backpressure: bounded queues, saturation behavior, and load shedding.
7. Apply timeouts as a universal correctness pattern, not an afterthought.
8. Reason about concurrency-related security failures (TOCTOU, shared mutable state).

## 3. Prerequisites

- Chapter 01-01 (process boundaries, IPC, the latency ladder).
- Comfortable reading Python (functions, classes, decorators).
- No prior threading or asyncio knowledge is assumed.

## 4. Theory: Detailed Explanation

### 4.1 Concurrency is not parallelism

**Concurrency** is about *structure*: a program is concurrent when its tasks can be in progress at the same time in overlapping lifetimes — started, not finished, interleaved. **Parallelism** is about *execution*: work literally happening simultaneously on multiple processing units.

A single-core machine cannot execute parallel work, but it runs concurrent programs perfectly well by interleaving. A help desk with one operator handling five open tickets concurrently (switching while waiting for callbacks) is concurrent; five operators working simultaneously is parallel. Both deliver "five tickets in progress"; only one delivers five tickets *moving at the same instant*.

The distinction matters because the engineering problems differ:

- Concurrency problems: coordination, shared state, ordering, cancellation.
- Parallelism problems: partitioning, aggregation, overhead of distribution.

I/O-bound systems are concurrency problems. That is why a single-threaded event loop — maximum concurrency, zero parallelism — powers most modern I/O servers, including every MCP transport you will build.

### 4.2 The three execution vehicles

**Processes** are OS-isolated execution units: separate virtual memory, separate file descriptor tables, separate security context (credentials, cgroups, namespaces — you already operate these daily). Communication costs a kernel crossing (pipe, socket, shared-memory mapping). Isolation is a security *feature*: a crashed or compromised process cannot corrupt its neighbors. This is why Season 02's MCP STDIO transport puts each server in its own subprocess.

**Threads** are execution units *inside* one process: shared virtual memory (one heap, shared globals, shared file descriptors), separate stacks. Communication is cheap (a shared variable) and dangerous (data races, torn invariants). Context switching between threads is cheaper than between processes (no memory-map switch) but not free: register save/restore, scheduler accounting, cache pollution.

**Event loops** are a *userland* construct inside one thread: a scheduler that runs many logical tasks on a single OS thread by interleaving them at explicit yield points. No preemption, no data races between tasks *by construction* — a task runs until it awaits. The trade: one blocking call stalls *every* task (Section 4.6).

### 4.3 Context switching costs

A context switch is never free:

- Direct cost: kernel entry/exit, register/stack switching — order of 1–10 µs.
- Indirect cost: L1/L2 cache and TLB pollution — often larger than the direct cost for cache-hot workloads.

10,000 thread context switches per second can cost single-digit percentage points of CPU; the same number of event-loop task switches costs nanoseconds each because they are function calls in userland. This is the arithmetic behind "threads don't scale to 10,000 connections" folklore — the folklore is about *switch cost and per-thread stack memory* (each thread reserves megabytes of stack), not about any intrinsic limit.

### 4.4 The CPython GIL, precisely

The Global Interpreter Lock is a mutex protecting CPython's interpreter state (reference counts, memory allocator bookkeeping). Its rules:

1. Only one thread executes Python **bytecode** at any instant.
2. Threads release the GIL around **blocking I/O** (a socket read hands control to the kernel and releases the GIL until data arrives).
3. C extensions may release the GIL for compute (NumPy does for large array math; hashing/compression libraries often do).
4. The interpreter forces periodic GIL handoffs (the `sys.setswitchinterval` default 5 ms) so CPU-bound threads are not starved.

Consequences you can *derive* rather than memorize:

- 100 threads doing 100 concurrent socket reads: fully parallel at the OS level (the GIL is released during each wait). Python threads are a legitimate concurrency tool for I/O.
- 4 threads doing pure-Python number crunching on 4 cores: total CPU utilization ≈ 1 core. The GIL serializes the bytecode execution. Use processes.
- 4 threads doing NumPy matrix math: can genuinely use 4 cores, because NumPy releases the GIL during the heavy sections.

The GIL is why "asyncio vs threads" is really "event loop vs thread pool" for I/O, and "processes, full stop" for pure-Python CPU work.

### 4.5 Blocking vs non-blocking I/O, and readiness

A **blocking** read asks the kernel for data and suspends the calling thread until data arrives. A **non-blocking** read returns immediately: either data, or "nothing yet" (`EWOULDBLOCK`).

To exploit non-blocking I/O you must answer "when should I look again?" The OS provides **readiness notification**: you register interest in many file descriptors, then ask the kernel "which of these are ready?" — `select`/`poll` (O(n) scans, historic), `epoll` (Linux), `kqueue` (BSD/macOS). One thread can supervise tens of thousands of sockets: the kernel maintains the interest sets; the thread wakes with the *ready list* only.

An event loop is exactly: a readiness poll in a `while True`, plus a table of callbacks/coroutines keyed by fd, plus timers. Everything else — asyncio, Node.js, Tokio — is ergonomic packaging of this loop.

### 4.6 Why async helps I/O-bound work and not CPU-bound work

For I/O-bound work, the event loop interleaves waits: 50 in-flight requests with 100 ms latency each complete in ~100 ms wall-clock, because the loop is idle-waiting, not computing — it does useful work (running other tasks) while the kernel holds the outstanding reads.

For CPU-bound work, the loop is the bottleneck: a task computing for 2 seconds occupies the single thread for 2 seconds; every other task — including your heartbeat, your cancellation checks, your protocol keep-alives — stalls behind it. Async adds nothing for compute; it only hides latency, and compute has no latency to hide, only time to spend.

**Rule you will use all academy long:** I/O-bound → event loop (or thread pool). CPU-bound → process pool (or a language without a GIL, or a C extension that releases the GIL). Never CPU work on the event loop.

### 4.7 Backpressure and bounded queues

A producer feeding an unbounded queue never feels resistance — until memory dies. **Backpressure** is resistance propagated upstream: the consumer's inability to keep up must travel *backward* to the source, or the system degrades silently into swap-death.

Mechanics: bound the queue (`asyncio.Queue(maxsize=N)`, `queue.Queue(maxsize=N)`). When full, the producer *blocks* (or awaits, or sheds load by rejecting). The system reaches a visible, measurable saturation point instead of an invisible one.

For an agent runtime fanning out tool calls, backpressure policy *is* capacity policy: bounded concurrency = "at most N tool calls in flight" = at most N target hosts being hammered, N model calls in flight, N rows of memory growth. You will use `asyncio.Semaphore` for exactly this in 01-06.

### 4.8 Timeouts as correctness, not tuning

An operation that can wait forever is a correctness bug wearing a tuning costume. Every cross-boundary call (process, socket, subprocess — and later: every tool call, every model call, every MCP request) needs a deadline. Without one: one stuck upstream converts to thread/task exhaustion, queue saturation, and cascading failure. With one: the failure is contained at its boundary, surfaced, and retried or shed.

This is a security property too: an unauthenticated client that can make you open many slow connections is costing you resources for free (the cheap end of denial-of-service economics). Timeouts and bounded queues are the floor of that defense.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Concurrency | Overlapping task lifetimes; interleaved progress; a structural property |
| Parallelism | Simultaneous execution on multiple processing units; an execution property |
| Process | OS-isolated execution unit (memory, fds, credentials) |
| Thread | Execution unit sharing a process's memory, with its own stack |
| Event loop | Userland scheduler interleaving tasks on one thread at explicit yield points |
| GIL | CPython mutex serializing bytecode execution; released on I/O and by extensions |
| Blocking I/O | Call suspends the thread until completion |
| Non-blocking I/O | Call returns immediately with data or "not yet" |
| Readiness notification | Kernel service reporting which registered fds are ready (epoll/kqueue) |
| Backpressure | Upstream-propagated resistance from a saturated consumer |
| Bounded queue | Queue with a hard capacity; producer blocks/sheds at the limit |
| Timeouts | Deadlines attached to cross-boundary operations |

## 6. Technical Architecture

The three execution architectures this chapter covers, as deployment-level choices for an I/O server (the shape of every MCP server you will build):

```
A. THREAD POOL (thread-per-task, bounded)
   accept loop ──► submit task ──► [Thread 1..N: blocking I/O allowed]
                                    shared state needs locks

B. EVENT LOOP (single-threaded async)
   accept loop ──► register fd ──► [epoll/kqueue ready list]
                    │                   │
                    └── dispatch ───────┴──► tasks run to next await
   one blocking call stalls everything

C. HYBRID (production default)
   event loop ──► I/O tasks
       └── asyncio.to_thread / ProcessPool ──► CPU work offloaded
   (this is what FastAPI/uvicorn and MCP SDK servers effectively do)
```

## 7. Internal Execution Details

**Thread scheduling.** The OS scheduler preempts threads on timer interrupts (~ms granularity) and on blocking syscalls. Preemption can interrupt between any two bytecode instructions — which is why unsynchronized shared state is undefined behavior even for `counter += 1` (read, add, write — three steps, interleavable).

**Event loop scheduling.** The loop owns the thread. A task runs from one `await` to the next with zero preemption. Interleaving happens only at yield points, so task-local invariants hold automatically between awaits — this is why asyncio code needs far fewer locks than threaded code for the same coordination.

**GIL handoff mechanics.** A CPU-bound thread holds the GIL up to `sys.getswitchinterval()` (5 ms default); then a waiting thread can take it. Implication: many CPU-bound threads *slow each other down* versus one thread (handoff overhead + cache churn) — measurable in the lab.

**Readiness loop skeleton.** Conceptually:

```text
while True:
    ready = readiness_poll(registered_fds, timers)   # one syscall
    for event in ready:
        callback = table[event.fd]                    # pre-registered
        callback(event)                               # runs to next await
    run_expired_timers()
```

Every async framework you will use (asyncio, Node, Tokio) is this loop plus ergonomics (coroutines instead of raw callbacks, futures for results, cancellation plumbing).

## 8. Diagrams

```
SEQUENTIAL                      THREADED                        EVENT LOOP
main ───IO₁──IO₂──IO₃──►time    t1 ─IO₁─────────done            loop: [t1 IO₁][t2 IO₂][t3 IO₃]_
                                t2 ──IO₂──────done              idle-waits overlap; one thread
                                t3 ────IO₃─────done            CPU sections still serialize
   waits sum                     waits overlap (GIL released     CPU sections still serialize
                                  on the socket waits)

CPU-BOUND, 4 TASKS, 4 CORES
threads (GIL):    ██░░░░░░██░░░░░░██░░░░░░██      ≈ 1 core used total
processes:        ████████░░████████░░████████    ≈ 4 cores used
```

## 9. Code Examples

### 9.1 The same I/O workload, three ways (run it — numbers in the lab)

```python
"""I/O-bound workload: sequential vs threading vs asyncio."""
from __future__ import annotations

import asyncio
import time
from concurrent.futures import ThreadPoolExecutor

N_TASKS = 20
IO_SECONDS = 0.1


def blocking_io(task_id: int) -> int:
    time.sleep(IO_SECONDS)          # simulates a socket/database/model wait
    return task_id


def run_sequential() -> float:
    start = time.perf_counter()
    for i in range(N_TASKS):
        blocking_io(i)
    return time.perf_counter() - start


def run_threaded() -> float:
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=N_TASKS) as pool:
        list(pool.map(blocking_io, range(N_TASKS)))
    return time.perf_counter() - start


async def async_io(task_id: int) -> int:
    await asyncio.sleep(IO_SECONDS)  # simulates awaiting a real I/O readiness
    return task_id


def run_async() -> float:
    start = time.perf_counter()
    asyncio.run(asyncio.gather(*(async_io(i) for i in range(N_TASKS))))
    return time.perf_counter() - start


if __name__ == "__main__":
    for name, runner in [("sequential", run_sequential),
                         ("threaded", run_threaded),
                         ("async", run_async)]:
        elapsed = runner()
        print(f"{name:>10}: {elapsed:6.2f}s  (lower bound {IO_SECONDS}s)")
```

Sequential ≈ 2.0 s; threaded and async ≈ 0.1 s (plus scheduling noise). The GIL is released during every `time.sleep`, which is why the threaded version wins too.

### 9.2 CPU-bound: threads do not help, processes do

```python
"""CPU-bound workload: sequential vs threads vs processes."""
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def cpu_bound(n: int) -> int:
    total = 0
    for i in range(n):
        total += (i * i) % 7       # pure-Python bytecode: GIL-serialized
    return total


N = 3_000_000
ARGS = [N] * 4


def main() -> None:
    for label, runner in [
        ("sequential", lambda: [cpu_bound(a) for a in ARGS]),
        ("threads   ", lambda: list(ThreadPoolExecutor(max_workers=4).map(cpu_bound, ARGS))),
        ("processes ", lambda: list(ProcessPoolExecutor(max_workers=4).map(cpu_bound, ARGS))),
    ]:
        start = time.perf_counter()
        runner()
        print(f"{label}: {time.perf_counter() - start:6.2f}s")


if __name__ == "__main__":
    main()
```

Threads ≈ sequential (often slightly worse — GIL handoff overhead); processes ≈ sequential/4 on four free cores. This is the canonical demonstration of Section 4.4.

### 9.3 Backpressure with a bounded queue

```python
"""Bounded queue: producer feels the consumer's pace."""
from __future__ import annotations

import queue
import threading
import time


def producer(q: queue.Queue[int], count: int) -> None:
    for i in range(count):
        q.put(i)                    # BLOCKS when full — that is backpressure
        print(f"produced {i}")
    for _ in range(2):              # sentinels to stop consumers
        q.put(-1)


def consumer(q: queue.Queue[int]) -> None:
    while (item := q.get()) != -1:
        time.sleep(0.05)            # consumer is 5x slower than producer bursts
        print(f"consumed {item}")


def main() -> None:
    q: queue.Queue[int] = queue.Queue(maxsize=3)   # the whole point
    threads = [threading.Thread(target=producer, args=(q, 10)),
               threading.Thread(target=consumer, args=(q,))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


if __name__ == "__main__":
    main()
```

Watch the output: production stalls at item 2 until consumption drains item 0. The `maxsize=3` bound converted an unbounded memory failure mode into a visible pacing behavior.

## 10. Practical Engineering Scenarios

**Scenario — agent runtime fan-out.** Your (future) agent must call 12 read-only tools concurrently (hosts, services, metrics). Choose the model: all 12 calls are network/pipe I/O → event loop with bounded concurrency (semaphore of, say, 4 to protect targets and memory); per-call timeout of 10 s; retry with backoff on the transient subset. Threads would also work (GIL released during I/O) but cost ~8 MB stack each and need locks around shared registry state. CPU-bound post-processing (log parsing at scale) → `ProcessPoolExecutor`. This exact decision reappears in Season 05 as `gather` + `Semaphore` and in Season 09 as multi-agent concurrency limits.

**Scenario — health-check sweep.** 500 hosts, 2 s timeout each, sequential worst case 1000 s. Event loop with 50-way bounded concurrency → theoretical floor 2 s × ⌈500/50⌉ ≈ 20 s. Add per-check retry ×2 and the tail still fits in a minute. The lesson: concurrency *design* dominates hardware here.

## 11. Common Mistakes

1. **"Async makes it fast."** Async hides I/O latency; it does not speed compute. Benchmark before believing.
2. **CPU work on the event loop.** One pandas groupby on the loop and every keep-alive pings time out. Offload (01-06).
3. **Unbounded queues everywhere.** Memory exhaustion under load, discovered in production.
4. **Assuming thread-safe shared dicts.** `dict[k] += 1` across threads is a race. Use locks or single-thread ownership.
5. **No timeouts on cross-boundary calls.** The stuck-upstream cascade (Section 4.8).
6. **Ignoring cancellation.** Tasks canceled mid-flight leave resources half-open (season 04 makes this a security issue).
7. **Confusing "concurrent requests" with "parallel execution".** A single-threaded async server serves 1,000 concurrent connections with zero parallelism — fine for I/O, wrong for compute.

## 12. Security Implications

- **TOCTOU (time-of-check-to-time-of-use).** Concurrency widens the window between check and use: thread A verifies `path` is inside the allowed root; thread B (same process, shared memory!) rebinds it; thread A opens the wrong file. Filesystem tools in Seasons 03–04 will re-validate *inside* the open operation and hold a lock — the lesson: **check and use must be atomic** or protected.
- **Shared mutable state = shared attack surface.** Any code path that can mutate process-wide state (a tool registry, a config cache) is a privilege boundary; threads make every mutation racy, async makes mutations atomic between awaits *by interleaving rules* — but a stray `await` inside your critical section reopens the window (01-06 §mistakes).
- **Resource-exhaustion economics.** Bounded concurrency + timeouts are your first denial-of-service floor: unauthenticated expensive work must not be unbounded.
- **Thread confinement of secrets.** Prefer passing credentials explicitly over storing them in module-level state reachable from every concurrent task.

## 13. Performance Considerations

- Measure, then choose: the lab times every model on identical workloads — reproduce on *your* hardware before deciding for *your* services.
- Thread pools: size to target latency, not core count (I/O-bound pools can exceed cores); watch per-thread stack memory under high fan-out.
- Event loops: near-zero per-switch cost, but one CPU task poisons all; keep loops for I/O, offload compute (≥ ~10 ms CPU chunks deserve `to_thread`/process pool).
- Context-switch and cache costs are real at scale: 10k threads × 8 MB stacks = 80 GB of address space pressure — one of the concrete reasons event loops won the high-connection server war.
- Queue depth is a leading saturation indicator — export it (Prometheus gauge) before you need it (Season 04).

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Threads (I/O) | Blocking-style code; GIL released on waits; trivial libraries | Stack memory; locks; race surface; switch overhead at scale |
| Event loop (I/O) | 10k+ connections; task switches ~free; no data races between awaits | "Colored" functions (async viral); one blocking call stalls all; harder stack traces |
| Processes (CPU) | True parallelism; fault isolation; security isolation | Serialization cost for args/results; startup; memory per process |
| Bounded queue vs unbounded | Predictable memory; backpressure visibility | Producer latency; requires sizing decision |
| Timeouts everywhere | Contained failures; DoS floor | False failures under mis-tuned deadlines; retry storms if combined badly (retry budget needed) |

## 15. Official References

- Python `concurrent.futures` (ThreadPoolExecutor/ProcessPoolExecutor): https://docs.python.org/3/library/concurrent.futures.html — stable; verified 2026-12-19.
- Python `threading` and the GIL: https://docs.python.org/3/library/threading.html — stable; verified 2026-12-19.
- Python `queue` (bounded queues): https://docs.python.org/3/library/queue.html — stable; verified 2026-12-19.
- Python `asyncio` (next chapter deep dive): https://docs.python.org/3/library/asyncio.html — stable; verified 2026-12-19.
- `select` module (readiness primitives, incl. epoll/kqueue selectors): https://docs.python.org/3/library/select.html — stable; verified 2026-12-19.
- Real Python's GIL discussion is community material (supplementary only); the authoritative statement is the CPython source and the docs above.
- Linux `epoll(7)` man page: https://man7.org/linux/man-pages/man7/epoll.7.html — for the kernel-side picture; verified 2026-12-19.

## 16. Practical Exercises

Full set in `seasons/season-01/exercises/exercise-01-05.md`:

1. **Measure three models** on 20 simulated I/O tasks (sequential/threaded/async) and record a results table.
2. **CPU-bound proof** — show threads ≤ sequential and processes ≈ sequential/4 on your hardware.
3. **Backpressure** — bound a producer/consumer pipeline and observe the stall points.
4. **Debugging** — a fan-out with a hidden `time.sleep` inside an async function; find and fix it.
5. **Design** — pick execution models for five workloads (health sweep, log parsing, model serving, config reload, metrics aggregation) with justifications.

## 17. Knowledge Review

1. **Q:** Can a single-core machine run concurrent programs? **A:** Yes — concurrency is interleaved structure; parallelism needs multiple execution units.
2. **Q:** Does the GIL prevent 100 threads from making 100 concurrent HTTP requests? **A:** No — blocking I/O releases the GIL; the waits overlap at the OS level.
3. **Q:** Four threads of pure-Python arithmetic on four cores — what CPU utilization and why? **A:** ≈ one core; the GIL serializes bytecode execution (extensions releasing the GIL are the exception).
4. **Q:** What breaks if a tool handler does 3 seconds of CPU work inside an async server? **A:** The single event-loop thread is occupied; every other task — including timeouts and keep-alives — stalls ~3 s.
5. **Q:** Why is an unbounded queue a security issue, not just a reliability one? **A:** Unbounded queues convert cheap client load into unbounded memory/资源 consumption — the resource-exhaustion half of DoS economics.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-01/quizzes/quiz-01-05.md` (100 points, pass ≥ 80). The lab for this chapter is `labs/season-01/lab-01-05-concurrency-and-async-models.ipynb`.
