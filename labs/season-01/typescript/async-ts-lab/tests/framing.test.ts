/**
 * Tests for src/framing.ts — run with `npm test`.
 *
 * These tests are the heart of the framing lesson: they prove the decoder
 * survives the two hostile situations a real transport produces:
 *   1. chunks that cut a message in arbitrary places (reassembly);
 *   2. bytes that were never valid JSON in the first place (robustness).
 * Everything is deterministic — no network, no sockets, just bytes.
 */

import { test } from "node:test";
import assert from "node:assert/strict";
import { Buffer } from "node:buffer";
import { encodeFrame, FrameDecoder, type Frame } from "../src/framing.js";

/** Collect frames from a decoder fed one chunk at a time. */
function feedAll(decoder: FrameDecoder, chunks: Uint8Array[]): Frame[] {
  const frames: Frame[] = [];
  for (const chunk of chunks) {
    frames.push(...decoder.push(chunk));
  }
  return frames;
}

// ---------------------------------------------------------------------------
// encodeFrame
// ---------------------------------------------------------------------------

test("encodeFrame appends exactly one trailing newline byte", () => {
  const bytes = encodeFrame({ hello: "world" });
  assert.ok(bytes instanceof Uint8Array);
  assert.equal(bytes[bytes.length - 1], 0x0a); // \n
  // And no newline anywhere else:
  let interior = 0;
  for (const b of bytes) {
    if (b === 0x0a) interior++;
  }
  assert.equal(interior, 1);
});

test("encodeFrame output is valid JSON when the newline is stripped", () => {
  const bytes = encodeFrame({ a: 1 });
  const text = Buffer.from(bytes).toString("utf8").trimEnd();
  assert.deepEqual(JSON.parse(text), { a: 1 });
});

test("encodeFrame refuses values with no JSON form", () => {
  assert.throws(() => encodeFrame(undefined), TypeError);
  assert.throws(() => encodeFrame(() => 1), TypeError);
});

// ---------------------------------------------------------------------------
// Round trips
// ---------------------------------------------------------------------------

test("one frame in, one message out", () => {
  const decoder = new FrameDecoder();
  const frames = decoder.push(encodeFrame({ method: "ping", id: 1 }));
  assert.equal(frames.length, 1);
  const frame = frames[0];
  if (frame.type !== "message") {
    assert.fail("expected a message frame");
  }
  assert.deepEqual(frame.value, { method: "ping", id: 1 });
});

test("two frames in one chunk yield two messages, in order", () => {
  const payload = Buffer.concat([
    encodeFrame({ seq: 1 }),
    encodeFrame({ seq: 2 }),
  ]);
  const frames = new FrameDecoder().push(payload);
  assert.equal(frames.length, 2);
  assert.deepEqual(
    frames.map((f) => (f.type === "message" ? f.value : null)),
    [{ seq: 1 }, { seq: 2 }],
  );
});

// ---------------------------------------------------------------------------
// Chunked delivery — the network is never polite about boundaries
// ---------------------------------------------------------------------------

test("two-frame payload split into 1-byte chunks reassembles correctly", () => {
  const payload = Buffer.concat([
    encodeFrame({ msg: "first", n: 1 }),
    encodeFrame({ msg: "second", n: 2 }),
  ]);
  // Worst case: every split point falls mid-message.
  const chunks: Uint8Array[] = [];
  for (let i = 0; i < payload.length; i++) {
    chunks.push(payload.subarray(i, i + 1));
  }
  const frames = feedAll(new FrameDecoder(), chunks);
  assert.equal(frames.length, 2);
  assert.ok(frames.every((f) => f.type === "message"));
  assert.deepEqual(
    frames.map((f) => (f.type === "message" ? f.value : null)),
    [
      { msg: "first", n: 1 },
      { msg: "second", n: 2 },
    ],
  );
});

test("two-frame payload split at arbitrary non-aligned offsets reassembles correctly", () => {
  const payload = Buffer.concat([
    encodeFrame({ part: "a" }),
    encodeFrame({ part: "b" }),
  ]);
  // Hand-picked nasty split points: mid-key, mid-value, exactly on the
  // newline, and after the newline.
  const offsets = [1, 7, payload.length - 2, payload.length - 1];
  const chunks: Uint8Array[] = [];
  let prev = 0;
  for (const off of offsets) {
    if (off > prev) {
      chunks.push(payload.subarray(prev, off));
      prev = off;
    }
  }
  chunks.push(payload.subarray(prev)); // the tail
  assert.equal(Buffer.concat(chunks).length, payload.length); // sanity: we rebuilt it all

  const frames = feedAll(new FrameDecoder(), chunks);
  assert.equal(frames.length, 2);
  assert.deepEqual(
    frames.map((f) => (f.type === "message" ? f.value : null)),
    [{ part: "a" }, { part: "b" }],
  );
});

test("a partial line is buffered, not emitted", () => {
  const decoder = new FrameDecoder();
  const payload = encodeFrame({ slow: true });
  // Feed everything EXCEPT the trailing newline: nothing can complete.
  const head = payload.subarray(0, payload.length - 1);
  const frames = decoder.push(head);
  assert.equal(frames.length, 0);
  assert.ok(decoder.bufferedBytes > 0, "decoder should be holding the partial line");

  // Now the final newline arrives and the message completes.
  const rest = decoder.push(Buffer.from("\n", "utf8"));
  assert.equal(rest.length, 1);
  const frame = rest[0];
  if (frame.type !== "message") {
    assert.fail("expected a message frame");
  }
  assert.deepEqual(frame.value, { slow: true });
  assert.equal(decoder.bufferedBytes, 0);
});

test("a chunk containing a partial SECOND message keeps it for later", () => {
  const decoder = new FrameDecoder();
  const first = encodeFrame({ n: 1 });
  const second = encodeFrame({ n: 2 });
  // One chunk = first frame (complete) + half of the second.
  const half = second.subarray(0, 5);
  const frames = decoder.push(Buffer.concat([first, half]));
  assert.equal(frames.length, 1);
  assert.equal(decoder.bufferedBytes, half.length);

  const rest = decoder.push(second.subarray(5));
  assert.equal(rest.length, 1);
  assert.deepEqual(
    [frames[0], rest[0]].map((f) => (f.type === "message" ? f.value : null)),
    [{ n: 1 }, { n: 2 }],
  );
});

// ---------------------------------------------------------------------------
// Robustness — bad JSON is data, not an exception
// ---------------------------------------------------------------------------

test("invalid JSON yields an error frame and does not throw", () => {
  const decoder = new FrameDecoder();
  const frames = decoder.push(Buffer.from("this is not json\n", "utf8"));
  assert.equal(frames.length, 1);
  const frame = frames[0];
  if (frame.type !== "error") {
    assert.fail("expected an error frame");
  }
  assert.equal(frame.raw, "this is not json");
});

test("decoding continues after a bad line (stream survives)", () => {
  const decoder = new FrameDecoder();
  const frames = decoder.push(
    Buffer.concat([
      encodeFrame({ good: 1 }),
      Buffer.from("{oops\n", "utf8"),
      encodeFrame({ good: 2 }),
    ]),
  );
  assert.equal(frames.length, 3);
  assert.equal(frames[0].type, "message");
  assert.equal(frames[1].type, "error");
  assert.equal(frames[2].type, "message");
  // The good messages on either side came through untouched.
  assert.deepEqual(
    frames.filter((f) => f.type === "message").map((f) => (f.type === "message" ? f.value : null)),
    [{ good: 1 }, { good: 2 }],
  );
});

test("empty lines are reported as error frames, not silently dropped", () => {
  const frames = new FrameDecoder().push(Buffer.from("\n\n", "utf8"));
  assert.equal(frames.length, 2);
  assert.ok(frames.every((f) => f.type === "error"));
});

test("CRLF line endings decode fine (JSON.parse tolerates the \\r)", () => {
  const frames = new FrameDecoder().push(Buffer.from('{"crlf":true}\r\n', "utf8"));
  assert.equal(frames.length, 1);
  const frame = frames[0];
  if (frame.type !== "message") {
    assert.fail("expected a message frame");
  }
  assert.deepEqual(frame.value, { crlf: true });
});

test("multi-byte UTF-8 never splits across a line boundary", () => {
  // An emoji is 4 bytes in UTF-8; none of them is 0x0A, so a newline can
  // never cut one in half. This test proves the round trip preserves it.
  const frames = new FrameDecoder().push(encodeFrame({ emoji: "🚀" }));
  const frame = frames[0];
  if (frame.type !== "message") {
    assert.fail("expected a message frame");
  }
  assert.deepEqual(frame.value, { emoji: "🚀" });
});
