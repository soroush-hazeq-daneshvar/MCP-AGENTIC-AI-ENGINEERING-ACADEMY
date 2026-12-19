# Chapter 01-07: TypeScript/Node.js Asynchronous Engineering

```
Chapter:      01-07
Title:        TypeScript/Node.js Asynchronous Engineering
Est. time:    4–6 hours
Prerequisites: 01-05 (execution models), 01-06 (asyncio — for comparison)
Lesson file:  seasons/season-01/lessons/01-07-typescript-nodejs-async.md
Exercises:    seasons/season-01/exercises/exercise-01-07.md
Lab:          labs/season-01/typescript/async-ts-lab/ (standalone Node project)
Quiz:         assessments/season-01/quizzes/quiz-01-07.md
```

## 1. Chapter Introduction

The official MCP TypeScript SDK is one of the three SDKs you will master (Season 03), and it runs on Node.js. To engineer with it rather than merely invoke it, you need Node's execution model in your bones: a single-threaded JavaScript event loop, the libuv thread pool behind the scenes, the Promise/`async-await` concurrency grammar, and `AbortController` as the cancellation primitive.

If you completed 01-05 and 01-06, nothing here is conceptually new — Node is another implementation of the same event-loop architecture, with different ergonomics and one big difference: **there is no GIL**, because there is (by default) no shared-memory multithreading in your JavaScript at all. The trade is starker: the loop is *everything*.

This chapter teaches the Node/TypeScript model against the Python baseline you now own, with typed code throughout, because the TS MCP SDK is a strictly-typed library and your future servers will lean on that type system.

## 2. Learning Objectives

After completing this chapter you can:

1. Describe Node's architecture: JS event loop, libuv thread pool, OS async APIs, and their division of labor.
2. Explain microtask vs macrotask ordering and predict execution order of mixed `setTimeout`/`Promise` code.
3. Use Promises, `async/await`, and the combinators (`all`, `allSettled`, `race`, `any`) correctly, with TypeScript types.
4. Cancel work with `AbortController`/`AbortSignal`, including `AbortSignal.timeout` and combining signals.
5. Use built-in `fetch` with timeouts and streaming responses.
6. Compare Node and Python asyncio precisely (scheduling, cancellation, CPU offloading, typed concurrency).
7. Recognize and avoid the classic Node failure modes (unhandled rejections, sequential awaits, callback mixing).
8. Apply Node-specific security rules (argument-array child processes, JSON prototype-pollution hygiene).

## 3. Prerequisites

- Chapters 01-05 and 01-06 (event-loop theory; asyncio patterns — this chapter maps to them).
- Reading knowledge of JavaScript syntax; TypeScript is taught as used.
- Node 22+ installed (Node 18+ works; the lab is tested on Node 26).

## 4. Theory: Detailed Explanation

### 4.1 Node's architecture: one loop, one pool, one thread

A Node process runs:

1. **The JS event loop** (one thread): executes your JavaScript, including all your async continuations. This is the only place your code runs, by default.
2. **The libuv thread pool** (default 4 threads): file-system operations, DNS lookups (in some cases), crypto, and user-submitted blocking work (`node:worker_threads` is separate — see 4.7). When you `await fs.readFile()`, libuv does the blocking read on a pool thread and hands completion back to the loop.
3. **OS async APIs**: network sockets are readiness-driven (epoll/kqueue) directly by the loop — no thread pool involved. That is why Node scales to huge connection counts: sockets are nearly free; only FS/DNS/crypto consume pool threads.

Contrast with Python: asyncio does the same readiness-driven sockets, but blocking offloads go to `to_thread`'s pool. Node hardwires the split: sockets on the loop, FS/DNS on the libuv pool. The practical consequence is identical to 01-06's cardinal rule: **never block the loop thread with compute** — and Node has no GIL to blame; there is simply no second thread running your JS.

### 4.2 Microtasks vs macrotasks: the queue ordering

The loop processes queues in a strict order:

- **Macrotasks** (tasks): timers (`setTimeout`), I/O callbacks, `setImmediate` — one macrotask per tick, then…
- **Microtasks**: Promise continuations (`.then`/`await` resumes), `queueMicrotask`, `process.nextTick` (Node-specific, runs before other microtasks). **All** pending microtasks drain before the next macrotask.

Predictable consequence:

```js
setTimeout(() => console.log("timer"));        // macrotask
Promise.resolve().then(() => console.log("micro"));
console.log("sync");
// Output: sync → micro → timer
```

Every `await` continuation is a microtask: after each macrotask, *all* ready Promise continuations run before timers or I/O get a turn. This is why a tight `.then` chain can starve timers — the microtask queue drains fully; a synchronous infinite loop starves everything. (Python's asyncio has the analogous "ready queue runs everything scheduled this tick" behavior — same physics, different names.)

### 4.3 Promises and async/await

A `Promise<T>` is a state machine: `pending → fulfilled(value: T)` or `pending → rejected(reason: any)`. `async` functions *always* return Promises; `await` suspends the async function until the awaited Promise settles, then runs the continuation as a microtask. Errors: a rejected awaited Promise throws inside the `try` block — `try/catch` works, but a rejected Promise that is *never* awaited/caught is an **unhandled rejection**, and in modern Node **it crashes the process** (exit code non-zero). This is the #1 Node production killer and the reason `Promise.allSettled` exists for sweeps.

TypeScript's contribution: `Promise<T>` is generic, so `async function getUser(): Promise<User>` gives callers a typed result; `await` narrows to `User`. Async errors are typed as `unknown` in strict mode (any thrown value) — narrow with `instanceof Error` checks.

### 4.4 The combinators, mapped to Python

| Node | Python equivalent | Semantics on failure |
|---|---|---|
| `Promise.all` | `asyncio.gather` (no return_exceptions) | Rejects on first failure; **other promises keep running** (same leak as gather!) |
| `Promise.allSettled` | `gather(return_exceptions=True)` | Never rejects; returns `{status, value/reason}` array |
| `Promise.race` | `asyncio.wait(FIRST_COMPLETED)` / `wait_for` pattern | First settle wins (fulfilled *or* rejected) |
| `Promise.any` | (no direct builtin) | First *fulfilled* wins; rejects only if all fail (`AggregateError`) |

The structural lesson transfers exactly: `Promise.all` has gather's sibling-leak problem; for structured supervision you compose `allSettled` + explicit cancellation, or use libraries built on top — the TS MCP SDK handles this internally for its request multiplexing.

### 4.5 Cancellation: AbortController/AbortSignal

Node's cancellation primitive is cooperative, like asyncio's, but signal-based rather than exception-based: create an `AbortController`, pass its `signal` into async APIs (`fetch`, streams, timers), and call `controller.abort()` to make those APIs reject with an `AbortError`.

```ts
const controller = new AbortController();
const timeout = setTimeout(() => controller.abort(), 2_000);
try {
  const res = await fetch("http://localhost:11434/api/version", { signal: controller.signal });
} catch (err) {
  if (err instanceof Error && err.name === "AbortError") { /* timeout path */ }
} finally {
  clearTimeout(timeout);
}
```

Modern conveniences (Node ≥ 17.3/20 stable): `AbortSignal.timeout(2_000)` builds a self-aborting signal; `AbortSignal.any([a, b])` combines signals (per-request timeout + server shutdown). Map to Python: `abort()` ≈ `task.cancel()`, `AbortError` ≈ `CancelledError` — with the difference that Node cancellation is *opt-in per API* (an API without signal support can't be canceled), while asyncio cancellation reaches every await.

### 4.6 fetch and streams

`fetch` (built-in since Node 18) covers HTTP: `await fetch(url, {signal})` → `Response`; `res.body` is a `ReadableStream` — you consume chunks incrementally (`for await (const chunk of res.body!)`), which is exactly how you will read **newline-delimited JSON streams** from Ollama and **SSE** from MCP Streamable HTTP servers in Season 03. Buffering discipline mirrors 01-04: parse as you stream; never assume a chunk ends on a frame boundary (the TS lab's `FrameDecoder` exists for this).

### 4.7 worker_threads: the CPU escape hatch

Node's answer to process pools is `worker_threads`: real OS threads with isolated JS runtimes that exchange *structured-clone* messages (no shared JS heap — so no data races, and no GIL analog either). For CPU-heavy work in a TS MCP server (parsing giant logs), offload to a worker or a child process; the loop stays responsive. Python mapping: `worker_threads` ≈ `ProcessPoolExecutor` (isolation + message passing), *not* `to_thread` (which shares memory under the GIL).

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Event loop (Node) | Single JS thread draining macrotask + microtask queues |
| libuv thread pool | Fixed pool (default 4) executing blocking FS/DNS/crypto |
| Microtask | Promise continuation / nextTick — drains fully each tick |
| Macrotask | Timer / I/O callback / setImmediate — one per tick |
| Promise<T> | Typed state machine: pending → fulfilled/rejected |
| Unhandled rejection | Rejected promise never observed → process crash |
| AbortController/Signal | Cooperative cancellation primitive (signal-based) |
| ReadableStream | Incremental async byte source (`res.body`) |
| worker_threads | Isolated-runtime threads with message passing |

## 6. Technical Architecture

```
Node process (TS MCP server shape, Season 03)
┌────────────────────────────────────────────────┐
│ JS event loop (1 thread)                        │
│   HTTP server  ──► handlers (async fns)         │
│   JSON-RPC dispatch  ──► tool calls             │
│        │ fetch ────────────────► sockets (OS)   │──► Ollama / upstream APIs
│        │ fs.readFile ──► libuv pool (4 threads)  │──► disk
│        │ worker_threads ──► isolated runtimes    │──► CPU parallelism
└────────────────────────────────────────────────┘
```

## 7. Internal Execution Details

**One tick of the Node loop** (simplified, per the official event-loop guide):

```text
1. expired timers (setTimeout) callbacks
2. pending I/O callbacks
3. idle/prepare
4. poll: wait for I/O, run ready I/O callbacks (accepts new socket events)
5. check (setImmediate callbacks)
6. close callbacks
→ after EVERY macrotask: drain microtasks fully (nextTick first, then promise queue)
```

**Why sockets beat the thread pool.** `fetch` to Ollama never touches libuv threads (epoll-driven); `fs.readFile` always does. A server doing 100 concurrent file reads contends for 4 pool threads (raise with `UV_THREADPOOL_SIZE`, but know why first).

**async/await desugaring.** `await p` ≈ `p.then(onFulfilled, onRejected)` registered as a microtask that resumes the function's frame. TypeScript's checker treats the resumed value as the narrowed `T` — the type system and the scheduler agree.

## 8. Diagrams

```
TICK ORDER (predict it)
sync code ──► [drain ALL microtasks] ──► next macrotask ──► [drain microtasks] ──► ...
   "sync"          "micro"                  "timer"               (continues)

PYTHON ↔ NODE CONCURRENCY MAP
asyncio.gather            ↔ Promise.all            (both leak siblings on failure)
gather(return_exceptions) ↔ Promise.allSettled     (sweep pattern)
asyncio.wait_for          ↔ fetch + AbortSignal.timeout
task.cancel()             ↔ controller.abort()
CancelledError            ↔ AbortError
asyncio.Queue             ↔ streams / async iterators
to_thread                 ↔ libuv pool (implicit) / worker_threads (explicit)
ProcessPoolExecutor       ↔ worker_threads / child_process
loop lag                  ↔ event-loop delay (monitor!)
```

## 9. Code Examples

### 9.1 Typed fan-out with timeout and allSettled (the sweep pattern)

```ts
// fanout.ts — the Node twin of chapter 01-06's health-check sweep
export type SettledResult<R> =
  | { status: "fulfilled"; value: R }
  | { status: "rejected"; reason: string };

export async function fanOut<T, R>(
  items: T[],
  worker: (item: T, signal: AbortSignal) => Promise<R>,
  opts: { concurrency: number; timeoutMs: number },
): Promise<SettledResult<R>[]> {
  const results: SettledResult<R>[] = new Array(items.length);
  let next = 0;

  const runOne = async (index: number): Promise<void> => {
    // per-item timeout: self-aborting signal (Node ≥ 17.3)
    const signal = AbortSignal.timeout(opts.timeoutMs);
    try {
      results[index] = { status: "fulfilled", value: await worker(items[index], signal) };
    } catch (err) {
      const reason = err instanceof Error ? err.message : String(err);
      results[index] = { status: "rejected", reason };
    }
  };

  const lanes = Array.from({ length: opts.concurrency }, async () => {
    while (true) {
      const index = next++;            // shared counter: safe — single thread!
      if (index >= items.length) return;
      await runOne(index);
    }
  });
  await Promise.all(lanes);           // lanes themselves never reject (runOne catches)
  return results;
}
```

Note what the single thread buys you: `next++` needs no lock. In Python asyncio the same code needs no lock either — same reason. In *threads* (either language) it would.

### 9.2 Streaming newline-delimited JSON (the Ollama/MCP shape)

```ts
// stream a newline-delimited JSON endpoint; frames can split across chunks
async function* jsonLines(res: Response): AsyncGenerator<unknown> {
  const decoder = new TextDecoder();
  let buffer = "";
  for await (const chunk of res.body!) {          // ReadableStream chunks: BYTES
    buffer += decoder.decode(chunk, { stream: true });
    let nl: number;
    while ((nl = buffer.indexOf("\n")) !== -1) {
      const line = buffer.slice(0, nl).trim();
      buffer = buffer.slice(nl + 1);
      if (line) yield JSON.parse(line);           // one JSON object per frame
    }
  }
  buffer += decoder.decode();                     // flush decoder
  const tail = buffer.trim();
  if (tail) yield JSON.parse(tail);
}

// usage: stream Ollama /api/generate tokens as they arrive
const res = await fetch("http://localhost:11434/api/generate", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ model: "llama3.2", prompt: "Why is the sky blue?" }),
  signal: AbortSignal.timeout(60_000),
});
for await (const frame of jsonLines(res)) {
  const obj = frame as { response?: string; done?: boolean };
  if (obj.response) process.stdout.write(obj.response);
  if (obj.done) break;
}
```

The `indexOf("\n")` loop is the whole framing discipline from 01-04, in eight lines.

### 9.3 The unhandled-rejection killer, fixed

```ts
// BAD: crashes the process in Node — the rejection is never observed
async function bad(): Promise<void> {
  Promise.reject(new Error("lost"));        // fire-and-forget, no .catch, no await
  await new Promise((r) => setTimeout(r, 100));
}

// GOOD: either await it, or attach a handler
async function good(): Promise<void> {
  const p = risky().catch((err: unknown) => {   // observe, log, degrade
    console.error("background task failed:", err);
    return null;
  });
  // ... p may legitimately outlive this function; it is now *observed*
  await p;
}
async function risky(): Promise<string> { throw new Error("boom"); }
```

## 10. Practical Engineering Scenarios

**Scenario — TS MCP server health page.** A Season 03 server exposes an HTTP `GET /health` that must *itself* fan out checks to three upstreams with 500 ms timeouts. Solution: `fanOut` (9.1) with `allSettled` semantics, one `AbortSignal.timeout(500)` per upstream, respond `200` if all fulfilled else `503` with per-upstream reasons — the exact pattern the lab's `fanout.ts` exercises.

**Scenario — same fan-out, two runtimes.** Port 01-06's 50-host sweep to Node: identical semaphore-lane structure, `AbortSignal.timeout` per call, jittered retry. Measure: Node's startup is faster, Python's per-task overhead is higher, both finish the sweep in the same order of magnitude — the *model* matters, the runtime is a rounding error for I/O work. That empirical result is the point of the comparison.

## 11. Common Mistakes

1. **Unhandled rejections** — process crash in modern Node; every created Promise is awaited, `.catch`ed, or deliberately supervised.
2. **Sequential awaits where parallel was intended** — `for (const u of urls) await fetch(u)` serializes; use the lane pattern (9.1) or `Promise.all` on independent work.
3. **Missing `AbortSignal`** — a hung upstream hangs the handler forever; Node has no implicit request timeout.
4. **`Promise.all` for best-effort sweeps** — first failure rejects the whole thing while siblings keep running unobserved (the gather leak, transplanted).
5. **Blocking the loop with CPU** — JSON.parse of a 200 MB payload, sync crypto: everything stalls; workers exist for this.
6. **Callback-style APIs mixed into Promise code** — wrap once with `util.promisify` or use the promise namespaces (`fs/promises`); never hand-roll nested callbacks.
7. **Assuming `fetch` uses the thread pool** — it does not (sockets are loop-driven); FS/DNS do. Misdiagnosing which pool is saturated wastes an afternoon.

## 12. Security Implications

- **Child processes: arguments, never strings.** `execFile(tool, ["--flag", userValue])` passes arguments as an array; `exec(\`tool ${userValue}\`)` spawns a shell and is command injection by construction. In agent systems that shell out (Seasons 05+), this rule is absolute: **no string-concatenated `exec` with any model- or user-derived data.**
- **JSON and prototype pollution.** `JSON.parse` is safe from pollution *by itself*, but merging parsed objects into others with libraries or `Object.assign` chains can write `__proto__`-style keys into prototypes. Hygiene: treat parsed input as untrusted data; prefer explicit field copying into typed objects; never `Object.assign(target, parsed)` where target has methods.
- **Rejection crashes as a DoS amplifier.** An input that triggers an unobserved rejected Promise takes down the whole process — availability is a security property. Supervision (9.3) is the fix.
- **Loop-blocking as a tarpit.** Endpoints that accept large payloads and parse them synchronously let cheap requests monopolize the single thread — bound payload sizes and stream-parse (Season 04 revisits with limits).

## 13. Performance Considerations

- **Event-loop delay** is Node's loop-lag metric (monitor it; `perf_hooks.monitorEventLoopDelay` exists for exactly this).
- **UV_THREADPOOL_SIZE** (default 4): FS-heavy servers under-concurrency need it raised — after measuring, not before.
- **Streams over buffers**: memory stays flat with chunked processing; `await res.json()` on huge responses spikes memory.
- **JSON.parse cost**: for multi-MB payloads consider streaming line-framing (9.2) — same reason protocols ship newline-delimited JSON.
- **worker startup cost**: workers are milliseconds-to-spin-up; pool them for hot CPU paths rather than spawning per request.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Node for I/O servers | Huge connection counts; one language client+server; fast startup | Single-thread CPU ceiling; callback-era legacy APIs |
| TypeScript strictness | Tool schemas/types checked at compile time (MCP SDK is typed) | Build step; type-definition friction with untyped libs |
| allSettled sweeps | All outcomes collected; no crash | Must inspect every result; no early exit |
| Signal-based cancellation | Composable (`AbortSignal.any`); standard across APIs | Opt-in per API — unsignaled code can't be canceled |
| worker_threads | True parallelism, no shared heap | Message-passing serialization; lifecycle management |

## 15. Official References

- Node.js event loop, timers, and `process.nextTick`: https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nextticks — stable; verified 2026-12-19.
- Node.js asynchronous work overview: https://nodejs.org/en/learn/asynchronous-work — stable; verified 2026-12-19.
- `AbortController`/`AbortSignal` (Node API): https://nodejs.org/api/globals.html#class-abortcontroller — stable; verified 2026-12-19.
- `worker_threads`: https://nodejs.org/api/worker_threads.html — stable; verified 2026-12-19.
- MDN: Using Promises — https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Using_promises — stable; verified 2026-12-19.
- TypeScript Handbook (async types, narrowing, strict mode): https://www.typescriptlang.org/docs/handbook/intro.html — stable; verified 2026-12-19.
- Node `fetch` (undici-based global): https://nodejs.org/api/globals.html#fetch — stable since 18; verified 2026-12-19.

## 16. Practical Exercises

Full set in `seasons/season-01/exercises/exercise-01-07.md`, hands-on in `labs/season-01/typescript/async-ts-lab/`:

1. **Queue-order prediction** — given mixed sync/timer/promise code, write the output before running it.
2. **Fan-out with lanes** — implement `fanOut` with concurrency + timeout; verify the concurrency cap with a counter.
3. **Frame decoder** — split newline-delimited JSON across random chunk boundaries; reassemble.
4. **Debugging** — a sweep that crashes on one rejected promise; convert to supervised `allSettled`.
5. **Design** — port the 01-06 health sweep to Node; write a comparison table of the two implementations.

## 17. Knowledge Review

1. **Q:** Where does `fs.readFile`'s blocking work happen? **A:** On a libuv thread-pool thread (default 4); the loop is freed and the completion is delivered as an I/O callback.
2. **Q:** Output order of `setTimeout(log,0)`, `Promise.resolve().then(log)`, `log`? **A:** sync log → promise microtask → timer macrotask (microtasks drain fully before the next macrotask).
3. **Q:** What happens to siblings when `Promise.all` rejects? **A:** `all` rejects immediately, but the sibling promises **keep running unobserved** — the same leak as `asyncio.gather` without `return_exceptions`.
4. **Q:** Why does `next++` in the lane pattern need no lock? **A:** All lanes' JS runs on the single event-loop thread; increments are never interleaved mid-expression.
5. **Q:** Which is the injection-safe child-process call and why? **A:** `execFile` with an argument array — no shell interprets the arguments; string-built `exec` commands are shell injection.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-01/quizzes/quiz-01-07.md` (100 points, pass ≥ 80). Hands-on lab: `labs/season-01/typescript/async-ts-lab/` (npm install → npm test).
