/**
 * fanOut: run async work over a list with a concurrency cap and a
 * per-task timeout, and never let one failure kill the others.
 *
 * THE PATTERN (mirrors the Python lab's `gather` + `Semaphore` example)
 *   - You have N items and an async job per item.
 *   - You want at most `concurrency` jobs in flight at once (a pool).
 *   - Each job gets `timeoutMs` to finish, or it is aborted.
 *   - You want ALL results — successes AND failures — in input order.
 *
 * PYTHON MAPPING (side-by-side table in the README):
 *   asyncio.gather(return_exceptions=True)  <-> Promise.allSettled / fanOut
 *   asyncio.Semaphore(concurrency)          <-> the worker pool below
 *   asyncio.wait_for(task, timeout)          <-> AbortSignal.timeout(ms)
 *   asyncio.CancelledError                   <-> AbortSignal / AbortController
 *
 * THE NODE EVENT LOOP IN ONE PARAGRAPH
 * Node runs your JavaScript on a single thread. Nothing ever runs in
 * parallel with you; instead, waiting (timers, sockets, files) is
 * registered with the event loop, and when the wait finishes, a callback
 * is queued. `await` is syntax sugar for "register the rest of this
 * function as the callback". Concurrency in Node is therefore about
 * STARTING work and getting out of the way — never about threads. The
 * `next++` counter below would be a data race in a threaded language;
 * here it is safe precisely because only one thread ever runs it.
 */

/**
 * The outcome of one task: either it fulfilled, or it rejected with a
 * string reason.
 *
 * TS NOTE: another discriminated union. Compare with
 * `Promise.allSettled`, whose results use `{status: "fulfilled", value}`
 * or `{status: "rejected", reason}` — we use the same shape, but pin
 * `reason` to `string` so callers can print it without null-checking.
 * (We stringify whatever the worker threw in `runOne` below.)
 *
 * PYTHON MAPPING: the union of `Success[T]` / `Failure` from the Python
 * lab, or a typed version of what `asyncio.gather(return_exceptions=
 * True)` returns.
 */
export type SettledResult<R> =
  | { status: "fulfilled"; value: R }
  | { status: "rejected"; reason: string };

/**
 * Options for fanOut.
 *
 * `signal` is optional: pass an AbortController's signal to cancel the
 * whole batch from the outside (e.g. the user hit Ctrl-C, or the HTTP
 * request driving this work was closed).
 */
export interface FanOutOptions {
  /** Maximum tasks in flight at once. Must be an integer >= 1. */
  concurrency: number;
  /** Per-task timeout in milliseconds. Must be >= 0. */
  timeoutMs: number;
  /** Optional outer cancellation signal, combined with each timeout. */
  signal?: AbortSignal;
}

/**
 * Run `worker(item)` for every item, with a concurrency cap and timeout.
 *
 * GENERIC SIGNATURE, READ ALOUD (the newcomer's guide):
 *   fanOut<T, R>(...)
 *     T = the input item type          (e.g. a service name)
 *     R = the output value type       (e.g. a health-check result)
 *   worker: (item: T, signal: AbortSignal) => Promise<R>
 *     The signal is how fanOut tells your worker "stop now". A polite
 *     worker checks it (see `sleep` in the demo/tests) — Node will not
 *     force-stop your code for you.
 *
 * HOW IT WORKS
 *   1. Validate options (fail fast on nonsense).
 *   2. Spawn exactly min(concurrency, items.length) "puller" workers.
 *   3. Each puller loops: grab the next unclaimed index (`next++`),
 *      run it, repeat until the list is exhausted. This is the pool:
 *      the cap is enforced by the NUMBER of pullers, not by a lock —
 *      a neat consequence of single-threaded execution.
 *   4. Every task is wrapped in try/catch, so one rejection is just
 *      data (a "rejected" entry), never a crash of the batch.
 *   5. Results are written into a pre-sized array BY INDEX, so the
 *      output order matches the input order even though tasks finish
 *      in whatever order they finish.
 */
export async function fanOut<T, R>(
  items: T[],
  worker: (item: T, signal: AbortSignal) => Promise<R>,
  opts: FanOutOptions,
): Promise<SettledResult<R>[]> {
  // --- 1. Validate options -------------------------------------------------
  if (!Number.isInteger(opts.concurrency) || opts.concurrency < 1) {
    throw new RangeError(`concurrency must be an integer >= 1, got ${opts.concurrency}`);
  }
  if (!Number.isFinite(opts.timeoutMs) || opts.timeoutMs < 0) {
    throw new RangeError(`timeoutMs must be a finite number >= 0, got ${opts.timeoutMs}`);
  }

  // Pre-sized output array. `new Array(n)` creates holes; every index is
  // filled by exactly one task before we return (see the note in step 4).
  const results: SettledResult<R>[] = new Array(items.length);

  // --- 2. Shared cursor ----------------------------------------------------
  // The index of the next unclaimed item. Pullers race for it — but not
  // really a race: `next++` is synchronous, and Node never preempts
  // synchronous code, so exactly one puller sees each value.
  let next = 0;

  /**
   * Run the item at `index`, storing its outcome. Never throws.
   *
   * TS NOTE: an async arrow function assigned to a const is the common
   * style for local helpers (vs. a named function declaration) — it
   * reads like a lambda in Python, and it closes over `results`,
   * `next`, `worker`, and `opts` for free.
   */
  const runOne = async (index: number): Promise<void> => {
    try {
      // AbortSignal.timeout(ms) is a signal that aborts itself after ms
      // — Node's built-in equivalent of `asyncio.wait_for`'s timer.
      //
      // We create it HERE, when the task actually starts, not when
      // fanOut is called: queued tasks should not burn their timeout
      // while waiting for a pool slot.
      const timeoutSignal = AbortSignal.timeout(opts.timeoutMs);
      // AbortSignal.any([a, b]) returns a signal that fires when EITHER
      // input fires. It needs Node 20+ (we require Node 18+ for the lab
      // overall, but the tests and demo rely on it — Node 26 in the
      // course environment; see README troubleshooting if you are on an
      // older Node).
      const signal = opts.signal
        ? AbortSignal.any([opts.signal, timeoutSignal])
        : timeoutSignal;
      // If the outer signal already fired, don't even start the worker.
      if (signal.aborted) {
        throw new Error("cancelled before start");
      }
      const value = await worker(items[index], signal);
      results[index] = { status: "fulfilled", value };
    } catch (err) {
      // Whatever the worker threw (or the abort path above) becomes
      // data. We stringify: `Error.message` if it's an Error, else
      // `String(err)` — the same thing `assert.throws` will show you.
      // (In production you might reject with the Error object itself;
      // for this lab a plain string keeps the type simple and printable.)
      const reason = err instanceof Error ? err.message : String(err);
      results[index] = { status: "rejected", reason };
    }
  };

  // --- 3. The pool ---------------------------------------------------------
  // Each puller is an immediately-invoked async function. It runs up to
  // its first `await` synchronously when created — so all pullers claim
  // their first task before any timer or I/O callback gets a turn.
  const pullerCount = Math.min(opts.concurrency, items.length);
  const pullers: Promise<void>[] = [];
  for (let p = 0; p < pullerCount; p++) {
    pullers.push(
      (async () => {
        for (;;) {
          const index = next++;
          if (index >= items.length) {
            return; // list exhausted; this puller goes home
          }
          await runOne(index);
        }
      })(),
    );
  }

  // --- 4. Wait for every puller to drain the list ---------------------------
  // `runOne` never throws, so this Promise.all never rejects — it is a
  // barrier, not a fail-fast. (Compare `Promise.all`, which DOES reject
  // on the first failure: the difference between it and allSettled is
  // exactly the difference between "fail fast" and "collect
  // everything", the same tradeoff as asyncio.gather with and without
  // return_exceptions.)
  await Promise.all(pullers);

  return results;
}
