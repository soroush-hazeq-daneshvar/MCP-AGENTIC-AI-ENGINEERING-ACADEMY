/**
 * Typed JSON-RPC 2.0 message structures.
 *
 * WHY THIS FILE EXISTS
 * The Model Context Protocol (MCP) rides on JSON-RPC 2.0. Before you can
 * build an async client or server, you need a vocabulary for the messages
 * they exchange. This module is that vocabulary, expressed with
 * TypeScript's type system.
 *
 * THE TYPES YOU WILL MEET HERE (TypeScript newcomer orientation):
 *   - interface    : a named object shape. Purely compile-time; it compiles
 *                    to nothing. Think "pydantic model without validation".
 *   - union types  : a value that is exactly ONE of several shapes, e.g.
 *                    `string | number | null`.
 *   - literal types: a type with a single allowed value, e.g. `"2.0"`.
 *   - type guards  : functions whose return type `x is T` lets the compiler
 *                    narrow a general value down to a specific type.
 *
 * PYTHON MAPPING: these interfaces play the role of pydantic models. The
 * big difference: pydantic validates at RUNTIME (it parses JSON into model
 * instances, rejecting bad data); TypeScript interfaces are erased at
 * compile time. That is why this module also contains hand-written
 * runtime validation (`decodeResponse`) — the compiler cannot help you
 * with data that arrives over the wire.
 */

/**
 * The `id` of a JSON-RPC message. The spec allows a string, a number, or
 * (on responses, when the request could not be identified) null.
 *
 * TS NOTE: this is a TYPE ALIAS for a union of three literal-ish types.
 * It exists purely for readability — `JsonRpcId` reads better than
 * `string | number | null` repeated across three interfaces.
 */
export type JsonRpcId = string | number | null;

/**
 * A JSON-RPC error object (spec section 5.1).
 *
 * TS NOTE: `code` and `message` are required; `data` is OPTIONAL. In
 * TypeScript, `data?: unknown` means the property may be absent (or
 * explicitly undefined). `unknown` is the honest type for "some JSON we
 * do not model further" — it is like `Any` in mypy, but stricter: you
 * cannot USE an `unknown` value without first narrowing it. Prefer it
 * over `any`, which silently disables checking.
 */
export interface JsonRpcError {
  code: number;
  message: string;
  data?: unknown;
}

/**
 * A JSON-RPC 2.0 request object.
 *
 * TS NOTE: `jsonrpc: "2.0"` is a LITERAL TYPE — not the general `string`.
 * Any object you build with `jsonrpc: "1.0"` or `jsonrpc: "2"` simply will
 * not compile. This is a cheap, compile-time version of a spec invariant.
 *
 * `id` is optional AND nullable:
 *   - absent id            -> a "notification": fire-and-forget, no reply.
 *   - id present (non-null) -> a "call": the server MUST reply with the
 *     same id.
 *   - id: null is tolerated by many real servers, but the spec says
 *     clients SHOULD avoid it (see `isNotification` below).
 */
export interface JsonRpcRequest {
  jsonrpc: "2.0";
  method: string;
  params?: unknown;
  id?: JsonRpcId;
}

/**
 * A JSON-RPC 2.0 response object.
 *
 * SPEC RULE the compiler cannot express: a response carries EITHER
 * `result` (success) OR `error` (failure) — never both, never neither.
 * TypeScript has no built-in "exactly one of these two properties"
 * type, so we enforce it at runtime in `decodeResponse` instead.
 * (Modeling XOR types IS possible in TS, but it complicates every use
 * site; for a first lab the runtime check is the honest, simple tool.)
 *
 * `id` here is REQUIRED (unlike on requests): every response echoes an
 * id, and it may be `null` when the request itself was unidentifiable.
 */
export interface JsonRpcResponse {
  jsonrpc: "2.0";
  result?: unknown;
  error?: JsonRpcError;
  id: JsonRpcId;
}

/**
 * A request that expects no reply.
 *
 * TS NOTE: this is a NARROWER interface than JsonRpcRequest: same shape,
 * but `id` may only be absent or null. It exists so `isNotification`
 * below can be a real type guard: after the guard passes, the compiler
 * itself knows `req.id` is `null | undefined` — you could not
 * accidentally use it as a correlation key.
 */
export interface JsonRpcNotification {
  jsonrpc: "2.0";
  method: string;
  params?: unknown;
  id?: null;
}

/**
 * Reserved JSON-RPC 2.0 error codes (spec section 5.1).
 *
 * TS NOTE: plain exported number constants. TypeScript has an `enum`
 * keyword, but the community mostly avoids it: `enum` emits a real
 * runtime object (with surprising reverse mappings) and behaves slightly
 * differently under each module setting. Frozen constants are just data.
 *
 * PYTHON MAPPING: the role of an `IntEnum` (JsonRpcErrorCode) class.
 */
export const PARSE_ERROR = -32700;
export const INVALID_REQUEST = -32600;
export const METHOD_NOT_FOUND = -32601;
export const INVALID_PARAMS = -32602;
export const INTERNAL_ERROR = -32603;

/**
 * Build a JSON-RPC error object — the shape that goes into the `error`
 * member of a failure response.
 *
 * `data` is optional; when omitted the property is left off entirely
 * (rather than being set to `undefined`), which keeps `JSON.stringify`
 * output clean.
 */
export function makeError(code: number, message: string, data?: unknown): JsonRpcError {
  if (data === undefined) {
    return { code, message };
  }
  return { code, message, data };
}

/**
 * Type guard: is this request a notification (no reply expected)?
 *
 * TS NOTE: the return type is a TYPE PREDICATE (`request is
 * JsonRpcNotification`), not plain `boolean`. That tells the compiler:
 * "if this returns true, treat the argument as the narrower type".
 * Inside an `if (isNotification(req)) { ... }` block, `req.id` is
 * narrowed from `string | number | null | undefined` to `null |
 * undefined` — the compiler now refuses code that assumes an id exists.
 *
 * SPEC NUANCE: strictly, the JSON-RPC 2.0 spec defines a notification as
 * a request with NO id member at all. We also treat an explicit
 * `id: null` as a notification, which is what several real-world
 * implementations do. The comment in the test suite shows where the
 * line is drawn.
 */
export function isNotification(request: JsonRpcRequest): request is JsonRpcNotification {
  return request.id === undefined || request.id === null;
}

/**
 * Serialize a request to a JSON-RPC wire string.
 *
 * TS NOTE: the parameter type does most of the work — you cannot pass a
 * structurally invalid request. One runtime subtlety worth knowing:
 * `JSON.stringify` DROPS properties whose value is `undefined`, so a
 * notification (no id) serializes without an `id` key, exactly as the
 * spec requires. It keeps `id: null` though, because null is a real JSON
 * value.
 */
export function encodeRequest(request: JsonRpcRequest): string {
  return JSON.stringify(request);
}

/**
 * Narrow an arbitrary parsed value to a plain object.
 *
 * TS NOTE: this is the classic "is this JSON an object?" guard. In
 * JavaScript, `typeof []` is "object", so we must also exclude arrays
 * (JSON-RPC 2.0 batches are arrays; this lab does not support batching).
 * `Record<string, unknown>` means "an object whose property values we do
 * not model" — it lets us do property access without casts.
 */
function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/**
 * Parse and validate a JSON-RPC response from the wire.
 *
 * This is the runtime-validation counterpart of the compile-time types:
 * `JSON.parse` returns `any`, and data from the network is never
 * trustworthy, so we walk the value manually. Every check throws a
 * `TypeError` with a specific message — in a real server you would catch
 * these and turn them into a JSON-RPC error response instead of letting
 * the exception escape.
 *
 * PYTHON MAPPING: this whole function is what
 * `pydantic.TypeAdapter(JsonRpcResponse).validate_json(text)` gives you
 * in one line. TypeScript gives you the shapes for free, but validation
 * is your job.
 */
export function decodeResponse(text: string): JsonRpcResponse {
  let raw: unknown;
  try {
    raw = JSON.parse(text);
  } catch (err) {
    // `cause` (ES2022) chains the original error — like
    // `raise ... from err` in Python.
    throw new TypeError("response is not valid JSON", { cause: err });
  }
  if (!isRecord(raw)) {
    throw new TypeError("response must be a JSON object");
  }
  if (raw.jsonrpc !== "2.0") {
    throw new TypeError('response member "jsonrpc" must be the string "2.0"');
  }
  if (!("id" in raw)) {
    throw new TypeError('response is missing the required member "id"');
  }
  const id = raw.id;
  if (typeof id !== "string" && typeof id !== "number" && id !== null) {
    throw new TypeError('response member "id" must be a string, number, or null');
  }
  // A response carries exactly one of `result` / `error` (spec 5.1).
  // `in` checks for PRESENCE — remember, `"result": null` is a legal
  // success response, so we must not test truthiness here.
  const hasResult = "result" in raw;
  const hasError = "error" in raw;
  if (hasResult === hasError) {
    throw new TypeError('response must contain exactly one of "result" or "error"');
  }
  let error: JsonRpcError | undefined;
  if (hasError) {
    const errValue = raw.error;
    if (!isRecord(errValue)) {
      throw new TypeError('response member "error" must be an object');
    }
    if (typeof errValue.code !== "number") {
      throw new TypeError('response member "error.code" must be a number');
    }
    if (typeof errValue.message !== "string") {
      throw new TypeError('response member "error.message" must be a string');
    }
    error = { code: errValue.code, message: errValue.message };
    if ("data" in errValue) {
      error.data = errValue.data;
    }
  }
  // Rebuild a clean, typed object rather than casting the raw value:
  // everything we hand back has now been checked.
  const response: JsonRpcResponse = { jsonrpc: "2.0", id };
  if (hasResult) {
    response.result = raw.result;
  }
  if (error !== undefined) {
    response.error = error;
  }
  return response;
}
