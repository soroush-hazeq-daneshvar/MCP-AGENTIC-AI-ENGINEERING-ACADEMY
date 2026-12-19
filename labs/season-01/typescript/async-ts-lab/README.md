# async-ts-lab — Node's async model, typed and tested

Standalone lab for **Season 01, Chapter 01-07** (TypeScript/Node.js async).
You are a senior infra engineer who already knows the *concepts* from the
Python labs (fan-out with timeout, JSON-RPC message types, newline
framing). This lab rebuilds the same machinery in TypeScript so you can
see how Node's event loop and type system shape the same ideas.

Everything is offline and deterministic: no network calls, no servers,
no dependencies except the TypeScript compiler itself.

## What this lab teaches

- **The Node event loop.** One thread, cooperative scheduling. You start
  work, you get out of the way, a callback resumes you. There is no
  preemption anywhere in this lab — and none in Node either.
- **Promises and `async/await`.** How `await` is sugar for "register the
  rest of this function as a callback", and how errors propagate through
  the sugar.
- **`AbortController` / `AbortSignal`.** Node's cancellation story — the
  moral equivalent of `asyncio.CancelledError`, but opt-in: a signal only
  stops code that *checks* it.
- **Generics.** `fanOut<T, R>` works for any input and output type,
  exactly like the Python lab's `fan_out` with TypeVars.
- **Type guards and discriminated unions.** How TypeScript models "one
  of several shapes" (`SettledResult`, `Frame`) and how a function with
  an `x is T` return type teaches the compiler to narrow types.
- **Bytes vs strings.** Why transport code moves `Uint8Array`/`Buffer`
  and decodes to text only when a *message boundary* is known — the
  difference between `readline()` convenience and real framing.
- **Runtime validation.** TypeScript's types vanish at compile time, so
  data from the outside world still needs hand-written checks
  (`decodeResponse`) — the layer pydantic gives Python for free.

## Project layout

```
async-ts-lab/
├── package.json          # npm scripts and dev dependencies
├── tsconfig.json         # compiler options (commented, read it!)
├── src/
│   ├── jsonrpc.ts        # typed JSON-RPC 2.0 messages + runtime validation
│   ├── fanout.ts         # generic fan-out: concurrency cap + timeout + settle
│   ├── framing.ts        # newline-delimited JSON encoder/decoder
│   └── index.ts          # demo runner (npm run demo)
└── tests/
    ├── jsonrpc.test.ts   # type guard, encoding, validation
    ├── framing.test.ts   # chunk reassembly, buffering, bad-JSON robustness
    └── fanout.test.ts    # concurrency cap, timeouts, settled outcomes
```

## Requirements

- **Node 20.3 or newer** (developed and tested on Node 26). The lab uses
  only Node built-ins (`node:test`, `node:assert`, `fetch` is available
  but unused here). Node 18 runs most of it, but `AbortSignal.any` in
  `src/fanout.ts` needs Node 20.3+.
- **npm** (bundled with Node). No other package manager needed.
- Internet access only for the initial `npm install` (TypeScript +
  `@types/node`); everything after that is offline.

## Setup and run

```bash
cd labs/season-01/typescript/async-ts-lab
npm install          # installs typescript + @types/node (devDependencies)
npm test             # compile, then run the test suite
npm run demo         # compile, then run the demo
```

`npm test` first compiles with `tsc` (output lands in `dist/src/` and
`dist/tests/`), then runs `node --test dist/tests/`, which discovers
every `*.test.js` file in that folder. Expected tail of the output:

```
✔ error code constants match the JSON-RPC 2.0 spec
✔ isNotification: absent id means notification
✔ fanOut never exceeds the concurrency cap
✔ a task that exceeds timeoutMs is rejected, not awaited forever
✔ aborting the outer signal rejects in-flight work quickly
... (all 43 tests green)
# pass 43  fail 0
```

(Exact formatting varies slightly across Node versions; what matters is
**fail 0**.)

### Expected demo output (`npm run demo`)

```
=== Part 1: fan-out health checks ===

6 targets, concurrency 2, per-check timeout 80ms
watch the start/finish interleaving (single thread, one loop):

  -> start auth (in flight: 1)
  -> start billing (in flight: 2)
  <- done  auth
  -> start search (in flight: 2)
  <- done  billing
  -> start edge-cache (in flight: 2)
  <- done  search
  -> start legacy-db (in flight: 2)
  <- done  edge-cache
  -> start notifications (in flight: 2)
  <- done  notifications
  <- done  legacy-db

results:
  FAIL  connection refused (simulated outage)
  OK    billing         60ms
  OK    search          70ms
  FAIL  aborted: The operation was aborted due to timeout
  FAIL  aborted: The operation was aborted due to timeout
  OK    notifications   30ms

3/6 checks passed (3 were expected to fail: one outage + two timeouts)

=== Part 2: JSON-RPC over newline framing ===

framed request (72 bytes, \n at the end):
  {"jsonrpc":"2.0","id":1,"method":"tools/list","params":{"cursor":null}}

replayed in 5-byte chunks; frames decoded: 1
bytes still buffered awaiting a newline: 0

round-trip: tools/list (id 1) — matches the original

robustness: 3 lines in, one malformed -> 3 frames, stream survived
  message: ping
  error:   "this is not json"
  message: ping
```

Interleaving is deterministic here but depends on timer granularity;
the byte count of the framed request and the exact abort-reason text
may differ slightly across Node versions.

## Python ↔ Node concept map

| Python (Season 01 Python labs) | Node / TypeScript (this lab) |
| --- | --- |
| `asyncio.gather(*aws)` | `Promise.all(promises)` — same fail-fast semantics |
| `asyncio.gather(..., return_exceptions=True)` | `Promise.allSettled` / this lab's `fanOut` (settles every task, reports failures as data) |
| `asyncio.TaskGroup` | no built-in equivalent — a manual worker pool (`fanOut`) or `allSettled` gets you the same guarantees |
| `asyncio.Semaphore(n)` around each task | the `fanOut` worker pool: the cap is the *number of pullers*, not a lock |
| `asyncio.wait_for(task, timeout)` | `AbortSignal.timeout(ms)` handed to the task (Node aborts; it does not force-kill) |
| `asyncio.sleep(ms)` | `await new Promise(r => setTimeout(r, ms))`, or `import { setTimeout } from "node:timers/promises"` |
| `asyncio.CancelledError` | `AbortSignal` firing + the worker rejecting; cancellation is cooperative, never forced |
| `httpx.AsyncClient` | global `fetch` (built in since Node 18) |
| pydantic models (runtime validation) | TS interfaces (compile time) **plus** hand-written validation like `decodeResponse` |
| `asyncio.Task.result()` / exceptions | `SettledResult<R>` discriminated union |
| `bytes` / `memoryview` | `Uint8Array` / `Buffer` (Buffer is a Uint8Array subclass) |

## What to notice while you work through the code

1. **One thread, no races.** The `next++` cursor in `fanOut.ts` would
   need a lock in Go or Rust. In Node it is safe because synchronous
   code is never preempted. The flip side: *anything* that runs long
   blocks *everything* — try inserting a `while (true) {}` in a worker
   and watch the whole process freeze.
2. **Microtask ordering.** `await` continuations run as microtasks,
   which drain completely before the next timer or I/O callback. That is
   why all pool workers claim a task before any timer fires, and why
   the tests can assert `maxInFlight === 2` deterministically.
3. **CPU work blocks the loop.** `FrameDecoder.push` is deliberately
   synchronous: parsing is CPU work, and wrapping it in `async` would
   buy nothing (it would still run on the same thread).
4. **Cancellation is a request, not a command.** `AbortSignal.timeout`
   only helps workers that *check* the signal — see the `sleep` helper
   in `src/index.ts` and `tests/fanout.test.ts`. A worker that ignores
   its signal keeps running (until its slot is "leaked" from the
   caller's perspective).
5. **Types vanish; validation doesn't.** `jsonrpc: "2.0"` as a literal
   type catches *your* mistakes at compile time, but `decodeResponse`
   still has to check everything, because the network is not the
   compiler.
6. **Order is a choice.** Tasks complete out of order; `fanOut` writes
   results by index, so output order matches input order. The demo in
   Part 2 of the Rust lab shows the opposite choice (print on arrival).

## Troubleshooting

- **`tsc: command not found` / wrong compiler version.** The compiler
  is installed locally by `npm install`; npm scripts put `node_modules/
  .bin` on PATH automatically. Check the version with
  `npx tsc --version` (expect 5.5+). Do not install TypeScript globally.
- **`Cannot find module '../src/fanout.js'`.** ESM requires the explicit
  `.js` extension on relative imports, even though the source file is
  `.ts`. Also make sure you ran `npm run build` — the tests execute from
  `dist/`, not from `src/`.
- **`node --test` finds nothing.** The runner only picks up files
  matching its test-name patterns (`*.test.js`); `dist/tests/` contains
  exactly those after a successful build. If `tsc` failed, `dist/tests`
  may be empty or stale — read the compiler errors, they are precise.
- **Type errors on `AbortSignal.any`.** It needs Node 20.3+ *and*
  `@types/node` 20.3+ (this lab pins `^22`). On old Node you get a
  runtime `TypeError: AbortSignal.any is not a function`.
- **`npm test` hangs.** Every timer in the tests is either cleared or
  fires quickly; `AbortSignal.timeout` timers are internally `unref`'d
  by Node, so they do not keep the process alive. A hang almost always
  means a promise that never settles — check that your worker rejects
  on abort.
- **Edited a `.ts` file but behavior didn't change?** You are running
  old output in `dist/`. `npm test` and `npm run demo` both rebuild
  first; if you run `node dist/...` directly, rebuild manually with
  `npm run build`.
