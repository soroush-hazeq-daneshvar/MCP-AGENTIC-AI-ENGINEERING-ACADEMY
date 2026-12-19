# Answer Key — Quiz 01-07

**Chapter:** 01-07 TypeScript/Node Asynchronous Programming · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-01/lessons/01-07-typescript-node-async.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** Synchronous code runs to completion first (`sync`). Then the microtask queue is drained — `Promise.resolve().then(...)` callbacks are microtasks — so `microtask` prints next. Only then does the event loop take the next macrotask; `setTimeout` callbacks are macrotasks, so `timeout` prints last even with a 0 ms delay. **Trap:** A is the intuitive-but-wrong "timers fire immediately" answer; D assumes microtasks run before the current synchronous code finishes, which they never do.
**Lesson:** `seasons/season-01/lessons/01-07-typescript-node-async.md` §3 Microtasks vs Macrotasks.

### Q2 — Correct: B

**Why:** A Promise is pending until it settles exactly once as fulfilled or rejected; settlement is final and immutable, and any `then`/`catch`/`finally` registered later receives the settled outcome. This immutability is what makes Promises safe to pass around and cache. **Trap:** A invents a backward transition; C reverses the initial state; D confuses "multiple callbacks" (true — a settled promise can notify any number of callbacks) with "multiple values" (false — exactly one fulfillment value or one rejection reason).
**Lesson:** §2 Promise States.

### Q3 — Correct: A

**Why:** `Promise.allSettled` waits for every input to settle — fulfilled or rejected — and returns an array of `{status, value}` / `{status, reason}` objects, so no failure short-circuits the report. **Trap:** `all` rejects as soon as the *first* input rejects, discarding the rest; `race` settles with the first settled outcome (success or failure); `any` resolves with the first *fulfillment* and only rejects (AggregateError) if all reject — none of these give you "every final outcome."
**Lesson:** §4 Promise Combinators (`all` / `allSettled` / `race` / `any`).

### Q4 — Correct: D

**Why:** `load()` returns a rejected promise; nothing attaches a handler, so `after` prints first (the call itself doesn't throw synchronously), and once the microtask queue is processed the rejection is unhandled. Since Node 15, the default `--unhandled-rejections` mode is `throw`: the process emits an `UnhandledPromiseRejection` and exits with a non-zero code — an unhandled rejection is a crash, not a warning. **Trap:** A is wrong because an async function's throw becomes a rejected promise, never a synchronous throw; B describes pre-Node-15 behavior (warning only); C is invented. The fix is `load().catch(...)` or try/catch around `await load()`.
**Lesson:** §5 async/await Error Handling; §6 Unhandled Rejection Behavior.

### Q5 — Correct: B

**Why:** The standard cancellation primitive is `AbortController`/`AbortSignal`: create a controller, pass `controller.signal` in the fetch options, and call `controller.abort()` (e.g., from `setTimeout`); the pending fetch rejects with an `AbortError` (a `DOMException`). One signal can also be shared across several operations to cancel them together. **Trap:** A and C invent fetch options that do not exist; D invents a process-level global. (A real timeout helper does exist — `AbortSignal.timeout(5000)` — but the mechanism it produces is still a signal passed to fetch, so B remains the correct description of the mechanism.)
**Lesson:** §7 AbortController and AbortSignal.

### Q6 — Correct: C

**Why:** `exec` builds a single command string and runs it through a shell (`/bin/sh -c ...`), so shell metacharacters in the interpolated value are interpreted as shell syntax — `;`, backticks, `$(...)` become command injection. `execFile` (and `spawn` without `shell: true`) invokes the target program directly with an argv array: the user string is one argument, byte-for-byte, and can never restructure the command. **Trap:** A and B invent privileges/validation that do not exist; D is wrong — the difference is a *security* boundary (shell vs no shell), not a performance detail.
**Lesson:** §8 `execFile` vs `exec` (Child Processes and Injection).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The libuv thread pool is a fixed pool of worker threads that the Node event loop uses to offload operations that cannot be performed asynchronously at the OS level. It executes things like filesystem operations (`fs` module), DNS lookups via `getaddrinfo` (`dns.lookup`), and CPU-bound work in some crypto/zlib calls. Its default size is 4 threads, configurable with the `UV_THREADPOOL_SIZE` environment variable (up to 1024). "Node.js is single-threaded" is imprecise because JavaScript *code* executes on one main thread, but the process runs several threads: the libuv pool workers plus internal event-loop machinery — so blocking work can genuinely run in parallel, just never on the main JS thread.

**Grading guide:** 5 pts for what it is (worker threads offloading non-async-native work), 4 pts for correct examples (fs, dns.lookup, crypto/zlib — one suffices), 3 pts for default size 4 + `UV_THREADPOOL_SIZE`, 3 pts for the "single-threaded is imprecise" explanation.
**Common traps:** "all I/O runs on the thread pool" (network I/O uses epoll/kqueue/IOCP on the main loop, not the pool); confusing the pool size with the number of CPU cores.
**Lesson:** §2 Event Loop and libuv Thread Pool.

### Q8 — Reference answer

Each `await` suspends until that call settles, and the three awaits run one after another — request 2 is not even *started* until request 1 returns — so the total is roughly the sum of the latencies: 3 × 300 ms ≈ 900 ms. The minimal fix is to start all three requests first (they are just promise-returning calls) and then await them together:

```typescript
const [a, b, c] = await Promise.all([svc1(), svc2(), svc3()]);
```

All three requests are now in flight simultaneously, so the total is roughly the *slowest* one, ~300 ms. The assumption that must hold: the three calls are genuinely independent — no call needs a value produced by an earlier one, and the target service tolerates concurrent requests (no ordering requirement or rate limit that sequential pacing was implicitly satisfying).

**Grading guide:** 5 pts for why sequential awaits sum latencies (must say later calls don't start until earlier ones finish), 5 pts for the `Promise.all` fix (code or precise description), 5 pts for the independence assumption (data dependency or ordering/rate-limit caveat).
**Common traps:** "async functions always run in parallel" (they don't — the awaits serialize); fixing with `Promise.all` when call 2 needs call 1's result.
**Lesson:** §9 Sequential vs Parallel Awaits.

### Q9 — Reference answer

In CPython, the GIL serializes the execution of Python *bytecode*: only one thread runs Python code at a time, though the lock is released around blocking I/O. Node has no GIL analog because it doesn't need one — JavaScript code runs on exactly one main thread by design, so there is nothing to serialize; that single-threadedness is the runtime model, not a lock. The identical rule in both: **never block the event loop** — a long synchronous operation (a huge JSON parse, a CPU-heavy loop, a blocking syscall) freezes every concurrent task in the process, because neither runtime can preempt running code. For CPU-heavy work, Node's escape hatch is `worker_threads` (or moving the work to a native addon / the libuv pool); Python's is a process pool (`ProcessPoolExecutor` / `multiprocessing`) — or a C extension that releases the GIL.

**Grading guide:** 5 pts for what the GIL serializes (bytecode, released around I/O), 4 pts for Node's corresponding constraint (single main thread by design, no lock needed), 3 pts for the shared "don't block the loop" rule, 3 pts for both escape hatches (worker_threads; process pool / nogil extension).
**Common traps:** "Node has a GIL too" (it has no lock at all — the constraint is architectural); proposing Python threads as the CPU-work escape hatch (the GIL defeats them for pure-Python work).
**Lesson:** §10 Comparing with Python asyncio.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The output is:

```
D
A
E
M
B: fast
C: fast+slow
```

**(b)** `console.log("D")` runs first, then `main()` is called. `main()` is an async function: it executes synchronously until the first `await` — so `A` prints, then the two `delay(...)` calls start their timers and the `.then` microtask is queued, and at `await Promise.race(...)` `main` suspends and returns control to the script, which prints `E`. The script (the current macrotask) then finishes; the microtask queue is drained *completely before the event loop proceeds to the next macrotask* — so `M` prints next. `B: fast` requires the 20 ms timer to fire, and timers are macrotasks: they only run after the microtask queue is empty, hence `M` before `B: fast`. The queues involved: the synchronous call stack first, then the microtask queue (promise callbacks), then the timer phase of the event loop (macrotasks).

**(c)** Total duration: unchanged at ~30 ms. The two `delay(...)` calls already start their timers *before* any await, so the 20 ms and 30 ms clocks run concurrently regardless of how the results are consumed; awaiting `p1` then `p2` just means `main` resumes at ~20 ms, then again at ~30 ms when `p2` settles. What *does* change: the semantics of the code — the race's "first result wins" behavior is gone (you now wait for both, in order), and the `B:` line would print only after `p1` (still at ~20 ms) — but the wall-clock completion time of `main` is the same, because it was always bounded by the slowest timer, not by the number of awaits. (A learner who notes that the printed values would change — e.g., `B:` would print `fast` only after awaiting `p1` explicitly — is correct; the key point is the concurrency of the timers is established at call time, not await time.)

**Grading guide:** 10 pts for (a) — exact order, all six lines (the `D`-before-`A` detail is the main discriminator; award 7 if only that is swapped); 8 pts for (b) — must name microtask queue vs timer/macrotask phase and the drain rule (microtasks fully drained after the current task, before the next macrotask); 7 pts for (c) — must state the duration is unchanged (~30 ms) *because the timers were already running concurrently*, and identify a real semantic change (loss of race semantics / different resume points).
**Common traps:** for (a), printing `A` before `D` (forgetting `main()` is called after the `D` log) or placing `B: fast` before `M` (treating the timer as higher priority than microtasks); for (c), claiming the sequential awaits make the program take 50 ms — the awaits consume already-running promises, they do not restart the clocks.
**Lesson:** §3 Microtasks vs Macrotasks; §9 Sequential vs Parallel Awaits; §4 Promise Combinators (`race`, `all`).
