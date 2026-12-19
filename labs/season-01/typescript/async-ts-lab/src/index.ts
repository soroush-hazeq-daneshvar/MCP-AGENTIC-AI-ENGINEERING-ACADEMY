/**
 * Demo runner — NOT a test. Execute with: npm run demo
 *
 * This script shows all three modules working together:
 *   1. fanOut  — a fan-out of 6 fake health checks with a concurrency
 *                cap and per-check timeout.
 *   2. framing — encode a JSON-RPC request as a newline-framed byte
 *                stream, feed it to the decoder in awkward-sized
 *                chunks, and get the message back.
 *
 * Everything here is simulated with timers — no network, fully
 * deterministic output modulo timing.
 *
 * TS NOTE: imports use `.js` extensions even though the source files are
 * `.ts`. That is Node's ESM rule: the import names the FILE THAT WILL
 * EXIST after compilation, and TypeScript's NodeNext resolution follows
 * it. Writing `.ts` here is the #1 newcomer error — the compiled output
 * would import files that do not exist.
 */

import { Buffer } from "node:buffer";
import { fanOut, type SettledResult } from "./fanout.js";
import { encodeFrame, FrameDecoder } from "./framing.js";
import { encodeRequest, type JsonRpcRequest } from "./jsonrpc.js";

/**
 * A "health check": wait some milliseconds, then succeed or fail.
 *
 * This is the promise-based `sleep` you will write a thousand times:
 *   new Promise(resolve => setTimeout(resolve, ms))
 * — `setTimeout` registers a callback with the event loop, the promise
 * resolves when it fires, and `await` suspends the function until then.
 * PYTHON MAPPING: `await asyncio.sleep(ms)` (and behind it, `loop.
 * call_later`).
 *
 * This worker also demonstrates the POLITE way to handle an AbortSignal:
 * setTimeout accepts an optional signal that cancels the timer. A worker
 * that ignores its signal still works — but it can't be cancelled
 * cleanly, and a timed-out task would keep running (burning a pool slot
 * we told the caller was free). Real MCP code always threads signals
 * through.
 */
function sleep(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) {
      // Already aborted when we started: fail immediately rather than
      // starting work that is doomed.
      reject(new Error(`aborted before start: ${sleepReason(signal)}`));
      return;
    }
    // Classic pattern: arm a timer, and wire the abort signal to cancel
    // it. (Node also ships a promise-based sleep that takes a signal
    // directly: `import { setTimeout } from "node:timers/promises"` and
    // `await setTimeout(ms, undefined, { signal })`. We hand-roll it
    // once so you can see the machinery.)
    const t = setTimeout(() => resolve(), ms);
    // On abort, stop waiting and surface a rejection. If we didn't do
    // this, the promise would hang until the timer fired anyway.
    signal.addEventListener("abort", () => {
      clearTimeout(t);
      reject(new Error(`aborted: ${sleepReason(signal)}`));
    });
  });
}

/**
 * Human-readable abort reason: why did this signal fire?
 *
 * `signal.reason` holds whatever the aborter chose — `TimeoutError` DOMException
 * for AbortSignal.timeout, a generic DOMException for AbortController.abort().
 * PYTHON MAPPING: this is the CancelledError message in the Python lab.
 */
function sleepReason(signal: AbortSignal): string {
  return signal.reason instanceof Error ? signal.reason.message : String(signal.reason);
}

/** The "service" being checked, and its simulated behavior. */
interface HealthTarget {
  name: string;
  /** Simulated response latency in milliseconds. */
  latencyMs: number;
  /** Simulated outage: this check fails with this message. */
  failsWith?: string;
}

/** What a successful check produces. */
interface HealthResult {
  name: string;
  latencyMs: number;
}

async function demoFanOut(): Promise<void> {
  console.log("=== Part 1: fan-out health checks ===\n");
  const targets: HealthTarget[] = [
    { name: "auth", latencyMs: 40, failsWith: "connection refused (simulated outage)" },
    { name: "billing", latencyMs: 60 },
    { name: "search", latencyMs: 70 },
    { name: "edge-cache", latencyMs: 120 }, // slower than the 80ms timeout below
    { name: "legacy-db", latencyMs: 200 }, // slower than the 80ms timeout below
    { name: "notifications", latencyMs: 30 },
  ];

  console.log("6 targets, concurrency 2, per-check timeout 80ms");
  console.log("watch the start/finish interleaving (single thread, one loop):\n");

  // A shared pool cap so each worker can announce itself. In a threaded
  // language this counter would need a lock; in Node the callback that
  // increments it runs atomically on the one thread we have.
  let inFlight = 0;
  const results = await fanOut(
    targets,
    async (target, signal): Promise<HealthResult> => {
      const before = inFlight++;
      if (before + 1 > 2) {
        // Unreachable when fanOut is correct — but this is exactly how
        // the TEST suite verifies the cap, so you can see the idea here.
        console.log(`  !! concurrency cap violated for ${target.name}`);
      }
      console.log(`  -> start ${target.name} (in flight: ${before + 1})`);
      try {
        await sleep(target.latencyMs, signal);
        if (target.failsWith !== undefined) {
          throw new Error(target.failsWith);
        }
        return { name: target.name, latencyMs: target.latencyMs };
      } finally {
        // `finally` runs on both success and failure — the classic
        // place for cleanup, like Python's try/finally.
        inFlight--;
        console.log(`  <- done  ${target.name}`);
      }
    },
    { concurrency: 2, timeoutMs: 80 },
  );

  // Print a results table — the SettledResult union is discriminated by
  // `status`, so the compiler makes sure we handle BOTH variants.
  console.log("\nresults:");
  for (const r of results) {
    if (r.status === "fulfilled") {
      console.log(`  OK    ${r.value.name.padEnd(15)} ${r.value.latencyMs}ms`);
    } else {
      console.log(`  FAIL  ${r.reason}`);
    }
  }
  const ok = results.filter((r) => r.status === "fulfilled").length;
  console.log(
    `\n${ok}/${results.length} checks passed (3 were expected to fail: one outage + two timeouts)`,
  );
}

async function demoFraming(): Promise<void> {
  console.log("\n=== Part 2: JSON-RPC over newline framing ===\n");

  // Build a spec-shaped request. The literal type of `jsonrpc` is
  // `"2.0"`: the compiler will refuse any other version string here.
  const request: JsonRpcRequest = {
    jsonrpc: "2.0",
    id: 1,
    method: "tools/list",
    params: { cursor: null },
  };

  const wireBytes = encodeFrame(encodeRequest(request));
  console.log(`framed request (${wireBytes.length} bytes, \\n at the end):`);
  console.log(`  ${JSON.stringify(request)}`);

  // Cut the byte stream into 5-byte chunks to simulate the network being
  // unhelpful about boundaries, then push each through the decoder.
  // Most pushes return zero frames — the decoder buffers partial lines
  // until it sees a newline byte.
  const decoder = new FrameDecoder();
  let frames = 0;
  for (let i = 0; i < wireBytes.length; i += 5) {
    frames += decoder.push(wireBytes.subarray(i, i + 5)).length;
  }
  console.log(`\nreplayed in 5-byte chunks; frames decoded: ${frames}`);
  console.log(`bytes still buffered awaiting a newline: ${decoder.bufferedBytes}`);

  // Re-decode cleanly for the round-trip printout.
  const roundTrip = new FrameDecoder().push(wireBytes);
  const first = roundTrip[0];
  if (first.type === "message") {
    const back = first.value as JsonRpcRequest;
    console.log(`\nround-trip: ${back.method} (id ${JSON.stringify(back.id)}) — matches the original`);
  } else {
    console.log(`\nround-trip FAILED: ${first.raw}`);
  }

  // One malformed line must not kill the stream:
  const messy = new FrameDecoder();
  const junk = Buffer.concat([
    encodeFrame(encodeRequest({ jsonrpc: "2.0", method: "ping", id: "n-2" })),
    Buffer.from("this is not json\n", "utf8"),
    encodeFrame(encodeRequest({ jsonrpc: "2.0", method: "ping", id: "n-3" })),
  ]);
  const mixed = messy.push(junk);
  console.log(`\nrobustness: 3 lines in, one malformed -> ${mixed.length} frames, stream survived`);
  for (const f of mixed) {
    if (f.type === "message") {
      console.log(`  message: ${(f.value as JsonRpcRequest).method}`);
    } else {
      console.log(`  error:   "${f.raw}"`);
    }
  }
}

// Top-level await is available because package.json says "type":
// "module" and the output is ES2022. This is the module's entry point
// when run as `node dist/src/index.js`.
await demoFanOut();
await demoFraming();
