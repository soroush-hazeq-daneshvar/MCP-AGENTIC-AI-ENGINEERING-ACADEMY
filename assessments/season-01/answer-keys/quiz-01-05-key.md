# Answer Key — Quiz 01-05

**Chapter:** 01-05 Concurrency Models · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-01/lessons/01-05-concurrency-models.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: A

**Why:** Concurrency is the interleaving/overlap of tasks in time (e.g., a single-core event loop switching rapidly); parallelism is simultaneous execution (multiple cores at one instant). This is the fundamental distinction, and all concurrency models (threads, asyncio, processes) manage concurrency; parallelism requires hardware. **Trap:** B reverses them; C erases the distinction; D swaps model and property.
**Lesson:** `seasons/season-01/lessons/01-05-concurrency-models.md` §2 Concurrency vs Parallelism.

### Q2 — Correct: B

**Why:** The GIL is a single mutex that protects the CPython interpreter state — only one thread may execute Python bytecode at a time. However, blocking I/O calls (like `read`, `select`, `sleep`) release the GIL before entering the kernel, so *other threads can run Python while one thread waits in a system call*. This is also why threads work at all for I/O-bound Python. **Trap:** A is wrong because I/O syscalls are exactly where the GIL is *released*; C confuses the GIL with the kernel's VM subsystem; D is just false — you can create many threads.
**Lesson:** §3 The GIL Facts.

### Q3 — Correct: D

**Why:** The dominant time is spent waiting on network completions — the CPU is idle most of the time while sockets are readable. JSON parsing of 500 KB is trivially fast compared to a network round trip. This is the classic I/O-bound profile that threads or asyncio handle well. **Trap:** A inverts the bottleneck — parsing ~25 MB total for 20 services is a sub-second affair; B calculates wrong — 20 × 500 KB = 10 MB in memory at a time is negligible; C invents a thread minimum.
**Lesson:** §5 I/O-Bound vs CPU-Bound.

### Q4 — Correct: B

**Why:** Backpressure is the signal from a consumer to a producer that says "I'm full, pause or slow down." Without it, an unbounded queue between stages grows indefinitely, exhausting memory. Backpressure schemes — bounded queues, flow-control tokens, `Semaphore` limits — are how concurrent pipelines maintain stability under overload. **Trap:** A describes CPU contention, not backpressure; C is a Go-specific point; D describes TCP congestion control (network-layer, not application-layer backpressure).
**Lesson:** §7 Backpressure and Bounded Queues.

### Q5 — Correct: C

**Why:** With 40 Python threads on 8 cores, the GIL means at most one thread runs Python at a time, and with CPU-bound work the GIL is never released — so 40 threads contend for one lock, gaining nothing and paying context-switch overhead. Spreading the CPU work across child processes (e.g., `concurrent.futures.ProcessPoolExecutor`) gives each process its own interpreter and GIL, so 8 processes can truly run in parallel on 8 cores. **Trap:** A doubles threads but still has one GIL — worse, from context overhead; B is not a practical solution (Jython/IronPython are niche, under-maintained, and don't address the fundamental single-interpreter constraint); D is wrong because asyncio still runs in one thread — it doesn't help with CPU-bound work (which needs parallelism, not just concurrency).
**Lesson:** §3 The GIL Facts and §6 When Threads Beat Asyncio / Process Pools for CPU Work.

### Q6 — Correct: A

**Why:** TOCTOU is a classic race condition: a thread checks `if os.path.exists(p)` (True at time T1), then at T1+1 another process deletes the file, and at T1+2 the first thread tries `open(p)` and gets an error. The check and the use are not atomic — state can change between them. It is a concurrency concern because it only surfaces in the presence of another actor that can mutate shared state between the two steps. **Trap:** B describes a lock-holding problem (not TOCTOU); C is deadlock; D is starvation — none of them name TOCTOU.
**Lesson:** §8 TOCTOU.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

At the OS level, non-blocking I/O means system calls like `read()` and `recv()` return immediately with a status (e.g., `EAGAIN`/`EWOULDBLOCK`) instead of putting the calling thread to sleep until data is available. An event loop uses this to wait on many file descriptors at once (`epoll`/`kqueue`/`IOCP`): when a descriptor is ready, the loop resumes the coroutine waiting on it. This is essential because an event loop must keep running: a single blocking call anywhere in the loop's thread stops all concurrent tasks, because the loop itself cannot advance. In concrete Python: `asyncio.sleep(1)` registers a timer and immediately yields control back to the event loop (which can run other coroutines); `time.sleep(1)` blocks the OS thread — the loop is frozen for one full second, and **no other coroutine runs until the sleep completes**.

**Grading guide:** 6 pts for the OS non-blocking definition (returns immediately, readiness notifications, event-loop polling); 5 pts for why blocking breaks the loop (single thread frozen, zero progress for all tasks); 4 pts for the `asyncio.sleep` vs `time.sleep` contrast.
**Common traps:** "non-blocking means it runs in the background" (it means no wait, not background work); describing threads as non-blocking.
**Lesson:** §4 Blocking vs Non-Blocking I/O.

### Q8 — Reference answer

The claim is **half-right**. Correct side: for **CPU-bound** work — heavy numpy, image processing, cryptographic ops — the GIL serializes Python bytecode, so threads do not gain parallelism (they contend for one lock) and a process pool, or a C extension that releases the GIL, is what actually reaches parallelism. Threads can still be useful here **if** the computation is in a C library that releases the GIL (e.g., numpy's C layer, or a Cython function with `nogil`). Incorrect side: for **I/O-bound** work where tasks are *many* and mostly sleeping (thousands of open WebSocket connections, an MCP server handling hundreds of idle SSE streams), threads have a per-connection context-switch and memory cost (~8 MB stack per thread on Linux) that does not scale; asyncio runs thousands of concurrent connections in a single thread with near-zero per-connection overhead, and the scheduler is cooperative (no context-switch thrash). For the many-connections/small-work profile, asyncio is the better engineering choice.

**Grading guide:** 6 pts for a correct threading-wins situation (CPU-heavy with GIL-releasing C, or moderate-I/O bounded by thread count under a few hundred), 9 pts for a correct asyncio-wins situation (many connections, low per-task work, thread scaling cost). A learner should not claim threads always lose — that would mirror the original error.
**Common traps:** "threads always win for I/O" (the scaling argument — at some connection count, per-thread overhead dominates); "asyncio beats threads for CPU work" (it does not — it adds scheduling overhead to sequential work).
**Lesson:** §6 When Threads Beat Asyncio in Python.

### Q9 — Reference answer

Stage A (lightweight filtering, message-queue reading) should use **asyncio**: the tasks are many, I/O-bound (network/queue reads), each per-message work is trivial, and the stage needs high concurrency with low per-task overhead. Stage B (heavy numpy computation) should use a **process pool** (`concurrent.futures.ProcessPoolExecutor`): the computation is CPU-bound, numpy's C layer may release the GIL for core work, but even if it does, the volume and duration of CPU-intensive work mean that a single-process event loop is the wrong matching of concurrency model — the event loop would be blocked for as long as one computation runs, and stages A and B would not truly run concurrently. A process pool gives true parallelism across cores, the boundary between stages is a queue (with flow control), and each process can link against numpy independently.

**Grading guide:** 7 pts for Stage A reasoning (I/O-bound, many small tasks, asyncio fit); 8 pts for Stage B reasoning (CPU-bound, parallelism from processes, event-loop-blocking concern). Accept thread-pool for Stage A as a valid alternative if scalability limits are acknowledged. Accept a thread pool for Stage B only if the learner explicitly states numpy releases GIL — and then notes it is still limited to one core for pure Python parts, which is the nuance.
**Common traps:** asyncio for both stages (Stage B blocks the loop); thread pool for Stage B without the GIL-release argument; no mention of process boundaries.
**Lesson:** §6 When Threads Beat Asyncio / Process Pools for CPU Work; §7 Backpressure and Bounded Queues (pipeline design).

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The work is I/O-bound: each call spends ~50 ms waiting on a network response, and the CPU is essentially idle. Threads can overlap I/O waits — the GIL is released when a thread enters the `recv` system call, so another thread can run in Python (e.g., `requests.get` in flight). With 20 workers, 20 requests are in flight in parallel, and 100 / 20 = 5 "waves" × 50 ms ≈ 250 ms ≈ 0.25 s. Implementation A does them sequentially: 100 × 50 ms = 5 s. The concurrency model exploits the I/O-bound profile — threads wait in parallel during network latency.

**(b)** `max_workers=200` risks overwhelming the server: 200 concurrent connections to a single remote API can trigger rate limiting, connection exhaustion, or outright denial-of-service. Locally, each thread consumes memory (~8 MB stack each by default on Linux), so 200 threads ≈ 1.6 GB just for stacks. `max_workers=1` removes all concurrency — it is functionally equivalent to sequential A and negates the whole point of the thread pool.

**(c)** Inside `asyncio.run()`, the entire event loop runs in one OS thread. `requests.get` blocks that thread (the `recv` syscall does not return until data arrives or the timeout fires), so the event loop freezes — no other coroutine advances, no timers fire, no other connection responds. The loop is dead for the entirety of the blocking call. `asyncio.to_thread` offloads the blocking call to a *separate* OS thread (a worker in the executor), but the request itself — `requests.get` — is still a blocking call. The point of the question is that `asyncio.to_thread` is the *correct* escape when you must use `requests` inside an async program — the student should connect that directly calling `requests.get` in an async function is the catastrophic error (it blocks the event loop), while `await asyncio.to_thread(requests.get, url)` is acceptable because the blocking happens in a side thread, not the loop thread.

**Grading guide:** 9 pts for (a) — must name I/O-bound profile, GIL release at I/O syscall, and the overlapping-waits mechanism that produces the ~20× speedup; 8 pts for (b) — must cover both the server-side risk (rate limiting / overload) and the local resource risk (memory) for `200`, and explain 1-worker degeneracy; 8 pts for (c) — must explain that `requests.get` blocks the event-loop thread, why that is fatal for asyncio's single-thread model, and that `to_thread` is the escape hatch (blocking in a side thread).
**Common traps:** for (a), attributing the speedup to "threads run on multiple cores" (not true — these are all network waits, not CPU parallelism); for (c), claiming `requests.get` is safe in asyncio because it "uses callbacks" — `requests` has zero awareness of asyncio; saying `to_thread` is also wrong — it is the correct thing to use, not wrong.
**Lesson:** §3 The GIL Facts, §4 Blocking vs Non-Blocking I/O, §5 I/O-Bound vs CPU-Bound, and §7 Backpressure.
