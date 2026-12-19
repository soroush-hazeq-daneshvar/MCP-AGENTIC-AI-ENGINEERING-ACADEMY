/**
 * Newline-delimited JSON framing ("NDJSON").
 *
 * THE PROBLEM THIS FILE SOLVES
 * TCP, pipes, and sockets move BYTES, not "messages". One `read()` may
 * hand you half a JSON document, or three documents, or a document and a
 * piece of the next one. Before you can `JSON.parse`, you need to know
 * where each message ends. The MCP wire protocol (and this lab) uses the
 * simplest framing there is: every message is one line of JSON, and
 * lines are separated by a single newline byte (`\n`, 0x0A).
 *
 * PYTHON MAPPING: this is the same job `anyio`/`asyncio` StreamReader's
 * `readline()` does for you — and the same framing MCP servers use over
 * stdio. We build it by hand because the byte-vs-message distinction is
 * the lesson.
 *
 * BYTES VS STRINGS (important for the newcomer)
 * Node gives you two worlds:
 *   - `string` — decoded text, what you think in.
 *   - `Buffer` / `Uint8Array` — raw bytes. `Buffer` is a subclass of
 *     `Uint8Array` (a fixed-length byte array), so every function here
 *     accepts and returns `Uint8Array`: the general type. Never assume a
 *     chunk boundary falls on a character or message boundary — it falls
 *     wherever the network happened to cut.
 */

import { Buffer } from "node:buffer";

/**
 * One decoded frame, or one failure to decode.
 *
 * TS NOTE: this is a DISCRIMINATED UNION — a union of object shapes that
 * all carry a literal "tag" property (`type`). Once you check `type`, the
 * compiler knows exactly which shape you hold and which properties exist:
 *
 *     if (frame.type === "message") { frame.value }   // OK
 *     if (frame.type === "error")   { frame.raw }     // OK
 *
 * This is the TypeScript answer to sum types / `Result` enums in other
 * languages, and it is how you should model "success or failure" data.
 */
export type Frame =
  | { type: "message"; value: unknown }
  | { type: "error"; raw: string };

/**
 * Serialize a value into a single framed message: compact JSON plus a
 * trailing newline. Returns bytes, because this is what you would write
 * to a socket.
 *
 * TS NOTE: the return type is `Uint8Array`, and `Buffer` IS a
 * `Uint8Array` (subclass), so returning a Buffer here is fine — callers
 * only see the general type.
 */
export function encodeFrame(value: unknown): Uint8Array {
  const json = JSON.stringify(value);
  if (json === undefined) {
    // JSON.stringify returns undefined for `undefined`, functions, and
    // symbols — none of which have a JSON form. Fail loudly instead of
    // silently emitting the string "undefined", which the decoder on the
    // other side would choke on.
    throw new TypeError("encodeFrame: value is not JSON-serializable");
  }
  const bytes = Buffer.from(`${json}\n`, "utf8");
  // Defense in depth: JSON.stringify escapes newlines inside strings
  // (`\n` becomes the two characters backslash-n), so an interior 0x0A
  // should be impossible. If someone ever swaps in a hand-rolled encoder
  // that breaks that invariant, framing silently corrupts — so we check
  // anyway. The last byte (the frame's own terminator) is excluded.
  for (let i = 0; i < bytes.length - 1; i++) {
    if (bytes[i] === 0x0a) {
      throw new Error("encodeFrame: interior newline would corrupt framing");
    }
  }
  return bytes;
}

/**
 * Stateful decoder that turns an arbitrary byte stream into frames.
 *
 * WHY A CLASS: chunk boundaries carry no meaning, so the decoder must
 * REMEMBER bytes that belong to an unfinished line until the rest
 * arrives. That leftover state lives in an instance field. You create
 * one decoder per connection and call `push()` with every chunk you
 * receive, in order.
 *
 * ROBUSTNESS RULE (mirrors the Python lab): a malformed line must not
 * kill the connection. Real servers meet garbage — a proxy injecting a
 * banner, a truncated write, a version mismatch. So a bad line becomes
 * an `{ type: "error", raw }` frame and decoding continues, instead of
 * throwing and losing every message queued behind the bad one.
 *
 * PYTHON MAPPING: the `FramedProtocol`/`FrameDecoder` class from the
 * Python lab, fed with `transport_received(chunk)`.
 */
export class FrameDecoder {
  /**
   * Bytes received so far that do not yet form a complete line.
   *
   * TS NOTE: `private` is compile-time only — it prevents YOU from
   * touching this field from outside the class, but it does not exist
   * at runtime (unlike Rust, where privacy is enforced in the compiled
   * artifact). It is documentation plus a compiler check, nothing more.
   */
  private pending: Buffer = Buffer.alloc(0);

  /**
   * Feed one chunk; return every COMPLETE frame it completed (possibly
   * zero, possibly many).
   *
   * The method is synchronous on purpose: parsing is pure CPU work, and
   * nothing here waits on I/O. In Node, "async" is for waiting, not for
   * computing — CPU work blocks the event loop (see the README).
   */
  push(chunk: Uint8Array): Frame[] {
    // Append the new bytes to whatever was left over from last time.
    // `Buffer.concat` copies its inputs, so the result is a fresh,
    // self-owned buffer we can safely slice views out of below.
    const buffer =
      this.pending.length === 0 ? Buffer.from(chunk) : Buffer.concat([this.pending, chunk]);
    const frames: Frame[] = [];

    // Loop: one chunk may complete several frames.
    let start = 0;
    for (;;) {
      const newline = buffer.indexOf(0x0a, start); // find next `\n` byte
      if (newline === -1) {
        break; // no complete line left in the buffer
      }
      const lineBytes = buffer.subarray(start, newline);
      start = newline + 1;
      frames.push(parseLine(lineBytes));
    }
    // Keep the unfinished tail for the next `push`. `subarray` returns a
    // VIEW into the same memory (no copy) — cheap, and safe here because
    // the next push copies everything into a new buffer via concat.
    this.pending = buffer.subarray(start);
    return frames;
  }

  /** How many bytes are buffered awaiting a newline (for debugging). */
  get bufferedBytes(): number {
    return this.pending.length;
  }
}

/**
 * Decode one line (bytes between newlines) into a Frame.
 *
 * UTF-8 NOTE: we can safely call `.toString("utf8")` on a line because
 * `\n` (0x0A) can never appear INSIDE a multi-byte UTF-8 sequence — every
 * continuation byte in UTF-8 has its high bit set (>= 0x80). So a line
 * boundary is always a character boundary, and no emoji ever gets sliced
 * in half.
 *
 * CRLF NOTE: JSON.parse tolerates whitespace around the document, so a
 * trailing `\r` (Windows line endings) is absorbed automatically.
 */
function parseLine(bytes: Buffer): Frame {
  const raw = bytes.toString("utf8");
  try {
    const value: unknown = JSON.parse(raw);
    return { type: "message", value };
  } catch {
    // Bad JSON is data, not an exception: report it as an error frame.
    // (An `catch` without a binding is legal when you don't need the
    // error object.)
    return { type: "error", raw };
  }
}
