/**
 * Tests for src/fanout.ts — run with `npm test`.
 *
 * These tests verify the three guarantees fanOut makes:
 *   1. the concurrency cap is actually observed;
 *   2. a slow task is marked rejected within the timeout bound;
 *   3. every outcome is reported (successes AND failures), in input order.
 * Plus the cancellation path (outer AbortSignal) and option validation.
 *
 * All timings are chosen with wide margins so the suite stays
 * deterministic on any developer machine: we assert ORDER and BOUNDS,
 * never exact milliseconds.
 */

import { test } from "node:test";
import assert from "node:assert/strict";
import { fanOut, type SettledResult } from "../src/fanout.js";

/**
 * Cancellable sleep — the polite worker's building block.
 *
 * Same helper as the demo (src/index.ts), duplicated here so the test
 * file stands alone. It demonstrates the pattern every real async
 * worker should follow: check the signal, arm a timer, and REJECT when
 * the signal fires instead of running to completion.
 */
function sleep(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) {
      reject(new Error("aborted before start"));
      return;
    }
    const t = setTimeout(() => resolve(), ms);
    signal.addEventListener("abort", () => {
      clearTimeout(t);
      reject(new Error("aborted while sleeping"));
    });
  });
}

// ---------------------------------------------------------------------------
// 1. The concurrency cap
// ---------------------------------------------------------------------------

test("fanOut never exceeds the concurrency cap", async () => {
  const items = [0, 1, 2, 3, 4, 5, 6, 7];
  let inFlight = 0;
  let maxInFlight = 0;

  const results = await fanOut(
    items,
    async (item, signal) => {
      inFlight++;
      maxInFlight = Math.max(maxInFlight, inFlight);
      await sleep(20, signal); // hold the slot for a moment
      inFlight--;
      return item * 10;
    },
    { concurrency: 2, timeoutMs: 1000 },
  );

  // The cap was observed at all times...
  assert.ok(maxInFlight <= 2, `concurrency cap violated: ${maxInFlight}`);
  // ...and the pool was actually saturated (otherwise the cap would be
  // meaningless — a concurrency of 2 that runs 1 at a time is a bug).
  assert.equal(maxInFlight, 2);
  // All items processed, in order.
  assert.deepEqual(
    results.map((r) => (r.status === "fulfilled" ? r.value : r.reason)),
    [0, 10, 20, 30, 40, 50, 60, 70],
  );
});

test("concurrency larger than the item count is clamped harmlessly", async () => {
  const results = await fanOut(
    ["only"],
    async (s) => s.toUpperCase(),
    { concurrency: 16, timeoutMs: 1000 },
  );
  assert.deepEqual(results, [{ status: "fulfilled", value: "ONLY" }]);
});

// ---------------------------------------------------------------------------
// 2. Timeouts
// ---------------------------------------------------------------------------

test("a task that exceeds timeoutMs is rejected, not awaited forever", async () => {
  const startedAt = Date.now();
  const results = await fanOut(
    ["slow"],
    async (_item, signal) => {
      await sleep(5000, signal); // would take 5s if not aborted
      return "unreachable";
    },
    { concurrency: 1, timeoutMs: 25 },
  );
  const elapsed = Date.now() - startedAt;

  assert.equal(results.length, 1);
  const r: SettledResult<string> = results[0];
  assert.equal(r.status, "rejected");
  if (r.status === "rejected") {
    // The reason is the stringified abort error from the worker.
    assert.match(r.reason, /aborted/);
  }
  // The 5s sleep was cut short: we returned in well under a second.
  // (Bound is generous — CI machines can be slow — but far below 5000.)
  assert.ok(elapsed < 1500, `fanOut took ${elapsed}ms; timeout not enforced?`);
});

test("a task that finishes inside timeoutMs fulfills", async () => {
  const results = await fanOut(
    [1, 2, 3],
    async (n, signal) => {
      await sleep(5, signal);
      return n * 2;
    },
    { concurrency: 3, timeoutMs: 500 },
  );
  assert.deepEqual(
    results.map((r) => (r.status === "fulfilled" ? r.value : r.reason)),
    [2, 4, 6],
  );
});

// ---------------------------------------------------------------------------
// 3. Settled outcomes: failures are data, and order is preserved
// ---------------------------------------------------------------------------

test("a throwing worker becomes a rejected entry, not a crash", async () => {
  const results = await fanOut(
    ["ok", "boom", "also-ok"],
    async (item) => {
      if (item === "boom") {
        throw new Error("simulated outage");
      }
      return item;
    },
    { concurrency: 3, timeoutMs: 1000 },
  );
  assert.equal(results[0].status, "fulfilled");
  assert.equal(results[1].status, "rejected");
  assert.equal(results[2].status, "fulfilled");
  const failed = results[1];
  if (failed.status === "rejected") {
    assert.equal(failed.reason, "simulated outage");
  }
});

test("mixed outcomes keep input order regardless of completion order", async () => {
  // Item 0 is slowest, item 3 is fastest — completion order is the
  // reverse of input order. The RESULTS array must still be in input
  // order: that is the whole point of writing by index.
  const results = await fanOut(
    [0, 1, 2, 3],
    async (n, signal) => {
      await sleep(40 - n * 10, signal);
      return n;
    },
    { concurrency: 4, timeoutMs: 1000 },
  );
  assert.deepEqual(
    results.map((r) => (r.status === "fulfilled" ? r.value : r.reason)),
    [0, 1, 2, 3],
  );
});

test("non-Error throwables are stringified into the reason", async () => {
  const results = await fanOut(
    [1],
    async () => {
      throw "just a string"; // a non-Error throwable — legal JavaScript
    },
    { concurrency: 1, timeoutMs: 1000 },
  );
  const r = results[0];
  if (r.status !== "rejected") {
    assert.fail("expected rejection");
  }
  assert.equal(r.reason, "just a string");
});

test("an empty item list returns an empty result list", async () => {
  const results = await fanOut([], async (x: number) => x, {
    concurrency: 4,
    timeoutMs: 1000,
  });
  assert.deepEqual(results, []);
});

// ---------------------------------------------------------------------------
// 4. Outer cancellation (AbortSignal.any path)
// ---------------------------------------------------------------------------

test("aborting the outer signal rejects in-flight work quickly", async () => {
  const controller = new AbortController();
  const startedAt = Date.now();

  const resultsPromise = fanOut(
    ["a", "b", "c", "d"],
    async (item, signal) => {
      await sleep(5000, signal); // all four would take 5s
      return item;
    },
    { concurrency: 4, timeoutMs: 60_000, signal: controller.signal },
  );

  // Cancel the whole batch shortly after it starts.
  setTimeout(() => controller.abort(), 10);

  const results = await resultsPromise;
  const elapsed = Date.now() - startedAt;

  assert.equal(results.length, 4);
  for (const r of results) {
    assert.equal(r.status, "rejected");
  }
  // We did not wait for the 5s sleeps.
  assert.ok(elapsed < 1500, `fanOut took ${elapsed}ms; cancellation not observed?`);
});

// ---------------------------------------------------------------------------
// 5. Option validation
// ---------------------------------------------------------------------------

test("invalid concurrency is rejected up front", async () => {
  await assert.rejects(
    fanOut([1], async (n) => n, { concurrency: 0, timeoutMs: 1000 }),
    RangeError,
  );
  await assert.rejects(
    fanOut([1], async (n) => n, { concurrency: 1.5, timeoutMs: 1000 }),
    RangeError,
  );
});

test("negative timeoutMs is rejected up front", async () => {
  await assert.rejects(
    fanOut([1], async (n) => n, { concurrency: 1, timeoutMs: -1 }),
    RangeError,
  );
});
