# Answer Key — Quiz 01-06

**Chapter:** 01-06 Python asyncio · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-01/lessons/01-06-python-asyncio.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: D

**Why:** Calling an async function produces a coroutine object — inert until awaited or scheduled. Wrapping it in `create_task` (or a TaskGroup) registers it with the event loop, which drives it to completion concurrently with everything else on the loop. A coroutine that is never awaited or scheduled does nothing at all (and triggers a "never awaited" warning). **Trap:** B reverses the two; C imports thread semantics — Tasks are not OS threads.
**Lesson:** `seasons/season-01/lessons/01-06-python-asyncio.md` §2 Coroutine / Task / Event Loop Mechanics.

### Q2 — Correct: B

**Why:** `asyncio.run` is the intended single entry point: it creates a fresh event loop, executes the coroutine until completion, cancels leftover tasks, shuts down async generators, and closes the loop. It must not be called while another loop is running in the same thread. **Trap:** A describes a thread-based runner that does not exist; C invents a shared global loop (asyncio explicitly avoids one); D is not how scheduling works — `run` blocks until `main()` finishes.
**Lesson:** §2.3 `asyncio.run` and the Event Loop.

### Q3 — Correct: C

**Why:** `gather` and `TaskGroup` both run awaitables concurrently, but their failure semantics differ: `gather` (default `return_exceptions=False`) propagates the first exception while *other tasks keep running* (they are not cancelled); `TaskGroup` implements structured concurrency — one failure cancels all remaining tasks in the group, and the group raises an `ExceptionGroup` (possibly containing several failures) when it exits. **Trap:** A erases a real semantic difference; B is false — both run concurrently; D is false — `TaskGroup.create_task` is precisely how you add work.
**Lesson:** §3 `create_task` vs `gather` vs `TaskGroup`; §4 `ExceptionGroup`.

### Q4 — Correct: B

**Why:** `wait_for` wraps the awaitable in a Task; on timeout it cancels that task, which raises `CancelledError` inside the wrapped coroutine at its current await point (giving cleanup code a chance to run via `finally`), and only then raises `TimeoutError` to the caller. The wrapped work does not linger. **Trap:** A describes what happens with a *fire-and-forget* task you abandon, not `wait_for`; C invents a pause/resume mechanism; D is nonsense — there is one loop per `asyncio.run`.
**Lesson:** §5 `wait_for` and `asyncio.timeout` (cancellation semantics).

### Q5 — Correct: D

**Why:** `shield` protects the *inner* operation from cancellation: if the awaiting task is cancelled, the `await shield(...)` raises `CancelledError` immediately, but the shielded task keeps running to completion in the background. This is for operations that must not be torn down mid-flight (e.g., a commit that must finish). **Trap:** A inverts the protection direction — the *outer* task is not protected, it still gets the `CancelledError`; B is wrong — `shield` does not suppress exceptions, they still propagate when the task completes/fails; C is invented.
**Lesson:** §6 Cancellation, `CancelledError`, and `shield`.

### Q6 — Correct: A

**Why:** `gather` starts both coroutines concurrently; `b` finishes first (0.05 s) and prints, then `a` (0.1 s) prints. `gather` returns results **in argument order** regardless of completion order, so the list is `['a', 'b']`. This question tests the two facts learners most often conflate: completion order (b first) vs. result order (argument order). **Trap:** C/D assume the result list follows completion order — it does not.
**Lesson:** §3 `create_task` vs `gather` vs `TaskGroup` (result ordering).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

A bare `asyncio.create_task(coro())` whose Task reference is dropped is dangerous for two reasons: (1) the event loop only holds a *weak* reference to tasks, so an unreferenced Task can be **garbage-collected mid-flight** — the coroutine silently vanishes before finishing; (2) if the task raises and nobody awaits or retrieves it, the exception surfaces only as a "Task exception was never retrieved" warning at GC time — the failure is invisible. The correct pattern is to keep a strong reference and arrange for results/errors to be observed:

```python
background_tasks: set[asyncio.Task] = set()

def spawn(coro):
    task = asyncio.create_task(coro)
    background_tasks.add(task)
    task.add_done_callback(background_tasks.discard)   # release when done
    return task
```

plus, for error visibility, a done callback (or awaiting the tasks before shutdown) that logs `task.exception()`.

**Grading guide:** 5 pts for the GC/weak-reference danger, 5 pts for the invisible-exception danger, 5 pts for code that keeps a strong reference AND arranges error observation. Code must be plausible Python 3.12; the set + done-callback idiom or an equivalent is required for full credit.
**Common traps:** "the task is kept alive by the loop" (only weakly — this is the pitfall); code that stores the reference but never checks for exceptions.
**Lesson:** §8 Fire-and-Forget Task Pitfalls.

### Q8 — Reference answer

A `Semaphore(10)` bounds how many of the 1,000 requests are *in flight simultaneously*: each task does `async with sem:` around its request, so at most 10 hold the semaphore; the other 990 wait their turn. This prevents resource exhaustion at the target (rate limiting, connection caps) and at the client (thousands of simultaneous sockets, file descriptors, memory for buffers). Submitting all 1,000 at once lets the event loop open every connection immediately — the requests are all "in flight," hammering the target and risking fd/memory exhaustion and mass 429s. One drawback: the semaphore adds a queue of waiting tasks and a global throughput cap — if the target could safely handle more, or if requests have varying latency, the fixed limit can underutilize capacity (and the limit is static, not adaptive like a proper rate limiter).

**Grading guide:** 6 pts for the bounded-fan-out mechanism, 5 pts for the failure mode prevented (target/client resource exhaustion — name one concretely), 4 pts for a real drawback (underutilization / static limit / added latency head-of-line effects).
**Common traps:** "the semaphore makes requests faster" (it deliberately makes the fan-out slower for stability); "asyncio itself limits concurrency" (it does not — all tasks run).
**Lesson:** §7 `Semaphore` and Bounded Fan-Out; §9 Backpressure (from 01-05) applied to async.

### Q9 — Reference answer

Loop lag measures the delay between when a callback/timer was *scheduled* to run and when it *actually runs* — e.g., you schedule a heartbeat every 100 ms and measure the actual interval between executions; a healthy loop shows ~100 ms, a lagging one shows 100 ms + lag. It is the direct health metric for the event loop's single thread: high lag means the loop is not returning to its scheduling queue on time, so *everything* on the server (every connection, every timer, every task) is delayed — latency spikes for clients even when the network is fine. Two distinct root causes: (1) a **blocking call** in some coroutine — `time.sleep`, `requests.get`, a heavy synchronous DB driver — freezes the thread; (2) a **long CPU-bound stretch** inside a coroutine — parsing a 500 MB JSON document, a heavy computation in pure Python — starves the loop for its whole duration. (Also acceptable: a single oversized `for` loop over a big dataset, synchronous file I/O, or a blocking C extension.)

**Grading guide:** 5 pts for the definition (scheduled vs actual run time), 4 pts for what it implies (single-thread starvation, all tasks delayed), 6 pts for two distinct causes (one blocking-call class + one CPU-bound class). Two flavors of the same cause (e.g., `time.sleep` and `requests.get`) count as one.
**Common traps:** "lag measures network latency" (it is purely intra-process); causes that are actually I/O *waiting* on the loop (that's normal — the loop is idle, not lagging).
**Lesson:** §10 Measuring Loop Lag.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The program prints:

```
fetch 1 start
fetch 1 done
got result-1
```

and the elapsed wall-clock time is approximately **0.6 seconds**, not 0.5. The `TimeoutError` is never raised — the timeout is completely bypassed.

**(b)** The root cause is line (A): `time.sleep(0.6)` is a **blocking** call — it suspends the entire OS thread, and the event loop *is* that thread. `wait_for` schedules a timer callback to cancel the wrapped task at 0.5 s, but a timer callback can only run when the loop regains control — and the loop is frozen inside `time.sleep`. So the timeout **never fires**. The blocking call returns at 0.6 s, the task completes with a result, control returns to the loop, and `wait_for` sees a successfully finished task and returns its result (the scheduled timer is cancelled before it ever executes). The timeout was not merely delayed — it was defeated entirely, and the "0.5 s guarantee" the developer thought they had does not exist.

**(c)** The fix is to make the delay awaitable so the loop stays in control:

```python
await asyncio.sleep(0.6)          # replaces time.sleep(0.6)
```

With that, the loop is free at all times; at 0.5 s the timer fires, the task is cancelled at its await point, `CancelledError` propagates into `fetch` (nothing after the sleep prints), and `TimeoutError` is raised to `main` — output is `fetch 1 start` then `TIMEOUT`, at ~0.5 s. The general rule violated: **never call blocking (synchronous) functions inside a coroutine** — the event loop cannot preempt a running thread, so every blocking call freezes all concurrency on the loop.

**Grading guide:** 9 pts for (a) — all three lines in order plus ~0.6 s elapsed (the elapsed time is the discriminating detail; award 6 if output is right but time is wrong); 9 pts for (b) — must explain that the timer callback cannot run while the thread is blocked, so cancellation is deferred until the loop resumes (partial credit for "time.sleep blocks the loop" without the timer mechanism); 7 pts for (c) — `await asyncio.sleep(0.6)` plus the stated rule (never block the loop / use awaitable or `to_thread`).
**Common traps:** for (a), predicting `TIMEOUT` at 0.5 s with `fetch 1 done` never printing — learners assume preemption that does not exist; for (b), "wait_for is broken" (it is not — the loop was never given a chance); for (c), proposing `asyncio.to_thread(time.sleep, 0.6)` — technically valid for the sleep, but the better and expected answer is the awaitable form; accept `to_thread` only if the rule is also stated.
**Lesson:** §5 `wait_for` and `asyncio.timeout`; §6.2 The Blocking-Call Trap (`time.sleep` / `requests` in async code).
