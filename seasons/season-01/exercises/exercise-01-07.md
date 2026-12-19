# Season 01 — Exercise 01-07: TypeScript/Node.js Asynchronous Engineering

**Lesson:** `seasons/season-01/lessons/01-07-typescript-nodejs-async.md`  
**Lab:** `labs/season-01/typescript/async-ts-lab/` (standalone Node project)  
**Est. total time:** 2.5–3.5 hours

---

## Exercise 1: Predict the output — queue ordering (15 min)

Write your predicted output of this code before running it. Then run it (in the lab project, or a scratch `.ts` file compiled with `tsc`):

```ts
console.log("1: sync start");

setTimeout(() => console.log("2: setTimeout"), 0);

Promise.resolve()
  .then(() => console.log("3: promise then"))
  .then(() => console.log("4: promise then chained"));

queueMicrotask(() => console.log("5: microtask"));

console.log("6: sync end");
```

**Acceptance:** your written prediction matches the actual output exactly (1, 6, 5, 3, 4, 2 — verify for yourself, don't trust this hint blindly). Explain the ordering in terms of macrotask vs microtask queues.

---

## Exercise 2: Implement fan-out with lanes (35 min)

In `labs/season-01/typescript/async-ts-lab/`, implement `fanOut` from lesson section 9.1:

```ts
export type SettledResult<R> =
  | { status: "fulfilled"; value: R }
  | { status: "rejected"; reason: string };

export async function fanOut<T, R>(
  items: T[],
  worker: (item: T, signal: AbortSignal) => Promise<R>,
  opts: { concurrency: number; timeoutMs: number },
): Promise<SettledResult<R>[]> {
  // your implementation
}
```

Requirements:
- Shared `next` counter across lanes (no lock needed — single thread).
- Per-item timeout via `AbortSignal.timeout(opts.timeoutMs)`.
- Never rejects itself; catches per-item into `SettledResult`.

**Acceptance:** a test that verifies `peak concurrency ≤ opts.concurrency` (track with a counter), and a test that a slow item (1s) with timeout 100ms rejects with a timeout reason.

---

## Exercise 3: Frame decoder — chunk-boundary reassembly (30 min)

Implement a `FrameDecoder` class that:
- Accepts `push(buffer: Buffer)` calls with arbitrary chunk boundaries.
- Buffers partial lines across chunks.
- Emits complete, parsed JSON frames via a callback or an async iterator.
- Handles invalid JSON on a line by emitting an error frame, not throwing (mirror JSON-RPC robustness from 01-03).

Test: take a 3-frame payload (newline-delimited JSON), split it into 1-byte chunks, feed through the decoder, verify all 3 frames come out intact.

**Acceptance:** passing test for (a) clean split, (b) 1-byte chunks, (c) invalid JSON line produces an error frame without killing the stream.

---

## Exercise 4: Debug — unhandled rejection crash (25 min)

This code crashes the Node process. Find why and fix it two ways:

```ts
async function checkAll(hosts: string[]): Promise<string[]> {
  const results: string[] = [];
  for (const host of hosts) {
    // check(host) rejects for unreachable hosts
    results.push(await check(host));      // ← crashes the process
  }
  return results;
}

async function check(host: string): Promise<string> {
  if (host.startsWith("down")) {
    throw new Error(`unreachable: ${host}`);
  }
  return `ok: ${host}`;
}
```

**Task:** (a) reproduce the crash with `hosts = ["up-1", "down-1", "up-2"]`. (b) Fix version 1: `Promise.allSettled` — collect all outcomes, return `ok` and `error` entries. (c) Fix version 2: attach a `.catch` to the rejected promise to handle it inline. Explain the difference in failure semantics between the two fixes.

**Acceptance:** both fixed versions run to completion, neither crashes. One sentence on which fix is appropriate for a "best-effort sweep" vs a "fail-fast" scenario.

---

## Exercise 5: Design — port the Python sweep to Node (30 min)

Port the 50-host health-check sweep from exercise 01-06 #3 to TypeScript:
- 50 hosts, simulated latency 50–300ms, 10 flaky hosts
- Concurrency 10 (lane pattern)
- Per-attempt timeout 400ms (`AbortSignal.timeout`)
- Retry 3 attempts with backoff + jitter

**Acceptance:** a runnable script that prints `ok=N failed=M peak_in_flight≤10`. Write a short comparison table: what was easier in Node, what was easier in Python, what was identical (structure, semaphore/lanes, timeout, retry-with-jitter). Note one thing Python's asyncio does that Node's model cannot without extra machinery (hint: cancellation of arbitrary in-flight work — Node's AbortSignal is opt-in per API).

---

## Exercise 6 (optional): Streaming SSE consumption (20 min)

Using `fetch` and the streaming pattern from lesson section 9.2, write a TypeScript function that connects to any SSE endpoint (`text/event-stream`), parses `data:` lines, and prints each event as it arrives. Test against the Python asyncio SSE server from lab 01-04 (run them together — Python serves, Node consumes).

**Acceptance:** Node client prints each SSE event as it is emitted by the Python server, demonstrating cross-runtime streaming (this is the exact shape of Season 03's Streamable HTTP transport consumption).
