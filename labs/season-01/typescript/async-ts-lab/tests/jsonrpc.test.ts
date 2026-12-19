/**
 * Tests for src/jsonrpc.ts — run with `npm test`.
 *
 * TEST STACK: node:test and node:assert are BUILT INTO Node (no jest, no
 * mocha, nothing to install). `node --test dist/tests/` discovers every
 * file matching *.test.js in that folder. Each `test()` call registers
 * one case; async test bodies are awaited automatically.
 *
 * PYTHON MAPPING: this is pytest — `test("name", fn)` is `def test_name`,
 * and `assert` (from node:assert/strict) is the assert statement plus
 * pytest.raises, via `assert.throws`.
 *
 * NOTE: imports point at `../src/*.js` — the compiled path — per Node's
 * ESM rules (see src/index.ts for the explanation).
 */

import { test } from "node:test";
import assert from "node:assert/strict";
import {
  PARSE_ERROR,
  INVALID_REQUEST,
  METHOD_NOT_FOUND,
  INVALID_PARAMS,
  INTERNAL_ERROR,
  isNotification,
  makeError,
  encodeRequest,
  decodeResponse,
  type JsonRpcRequest,
} from "../src/jsonrpc.js";

// ---------------------------------------------------------------------------
// Error codes
// ---------------------------------------------------------------------------

test("error code constants match the JSON-RPC 2.0 spec", () => {
  assert.equal(PARSE_ERROR, -32700);
  assert.equal(INVALID_REQUEST, -32600);
  assert.equal(METHOD_NOT_FOUND, -32601);
  assert.equal(INVALID_PARAMS, -32602);
  assert.equal(INTERNAL_ERROR, -32603);
});

test("makeError builds a spec-shaped error object", () => {
  const withoutData = makeError(METHOD_NOT_FOUND, "no such method");
  assert.deepEqual(withoutData, { code: -32601, message: "no such method" });

  const withData = makeError(INVALID_PARAMS, "bad params", { got: 3, want: 2 });
  assert.deepEqual(withData, {
    code: -32602,
    message: "bad params",
    data: { got: 3, want: 2 },
  });
});

// ---------------------------------------------------------------------------
// isNotification type guard
// ---------------------------------------------------------------------------

test("isNotification: absent id means notification", () => {
  const req: JsonRpcRequest = { jsonrpc: "2.0", method: "tools/list" };
  assert.equal(isNotification(req), true);
});

test("isNotification: explicit null id is treated as a notification", () => {
  // Strictly, the spec says a notification has NO id member at all; this
  // lab (like several real servers) also tolerates `id: null`.
  const req: JsonRpcRequest = { jsonrpc: "2.0", method: "ping", id: null };
  assert.equal(isNotification(req), true);
});

test("isNotification: numeric and string ids mean a call expecting a reply", () => {
  const numId: JsonRpcRequest = { jsonrpc: "2.0", method: "ping", id: 7 };
  const strId: JsonRpcRequest = { jsonrpc: "2.0", method: "ping", id: "req-1" };
  assert.equal(isNotification(numId), false);
  assert.equal(isNotification(strId), false);
});

test("isNotification narrows the type for the compiler (type guard demo)", () => {
  const req: JsonRpcRequest = { jsonrpc: "2.0", method: "shutdown" };
  if (isNotification(req)) {
    // Inside this block TypeScript narrows `req` to JsonRpcNotification,
    // whose `id` can only be null | undefined. The line below therefore
    // COMPILES only because of the guard — try changing the guard's
    // return type to plain `boolean` and this becomes a type error.
    const id: null | undefined = req.id;
    assert.ok(id === undefined || id === null);
  } else {
    assert.fail("req without id must be a notification");
  }
});

// ---------------------------------------------------------------------------
// encodeRequest
// ---------------------------------------------------------------------------

test("encodeRequest omits the id key entirely for notifications", () => {
  const encoded = encodeRequest({ jsonrpc: "2.0", method: "initialized" });
  // JSON.stringify drops undefined-valued properties, so a notification
  // serializes with no "id" member — exactly what the spec demands.
  assert.ok(!encoded.includes('"id"'), `unexpected id in: ${encoded}`);
  assert.equal(JSON.parse(encoded).method, "initialized");
});

test("encodeRequest keeps params and id for calls", () => {
  const encoded = encodeRequest({
    jsonrpc: "2.0",
    method: "tools/call",
    params: { name: "add", arguments: { a: 1, b: 2 } },
    id: 42,
  });
  const parsed: unknown = JSON.parse(encoded);
  assert.deepEqual(parsed, {
    jsonrpc: "2.0",
    method: "tools/call",
    params: { name: "add", arguments: { a: 1, b: 2 } },
    id: 42,
  });
});

// ---------------------------------------------------------------------------
// decodeResponse — the happy paths
// ---------------------------------------------------------------------------

test("decodeResponse accepts a success response", () => {
  const resp = decodeResponse('{"jsonrpc":"2.0","result":{"tools":[]},"id":1}');
  assert.equal(resp.jsonrpc, "2.0");
  assert.equal(resp.id, 1);
  assert.deepEqual(resp.result, { tools: [] });
  assert.equal(resp.error, undefined);
});

test('decodeResponse treats "result": null as a present result', () => {
  // Spec: a successful response may legitimately carry a null result.
  // That is why validation checks key PRESENCE ("in"), not truthiness.
  const resp = decodeResponse('{"jsonrpc":"2.0","result":null,"id":"abc"}');
  assert.equal(resp.result, null);
  assert.equal(resp.error, undefined);
});

test("decodeResponse accepts an error response", () => {
  const resp = decodeResponse(
    '{"jsonrpc":"2.0","error":{"code":-32601,"message":"no such method"},"id":9}',
  );
  assert.equal(resp.id, 9);
  assert.deepEqual(resp.error, { code: -32601, message: "no such method" });
  assert.equal(resp.result, undefined);
});

test("decodeResponse accepts id: null (unidentifiable request)", () => {
  const resp = decodeResponse(
    '{"jsonrpc":"2.0","error":{"code":-32700,"message":"parse error"},"id":null}',
  );
  assert.equal(resp.id, null);
});

// ---------------------------------------------------------------------------
// decodeResponse — rejection paths (this is the runtime validation)
// ---------------------------------------------------------------------------

test("decodeResponse rejects text that is not JSON", () => {
  assert.throws(() => decodeResponse("this is not json"), TypeError);
});

test("decodeResponse rejects non-object JSON", () => {
  assert.throws(() => decodeResponse("[1,2,3]"), TypeError);
  assert.throws(() => decodeResponse("42"), TypeError);
  assert.throws(() => decodeResponse("null"), TypeError);
});

test("decodeResponse rejects a wrong jsonrpc version", () => {
  // The compile-time literal type "2.0" protects code WE write; this
  // check protects against data from OUTSIDE, which the compiler never
  // sees. Both layers are needed.
  assert.throws(() => decodeResponse('{"jsonrpc":"1.0","result":1,"id":1}'), TypeError);
  assert.throws(() => decodeResponse('{"jsonrpc":2.0,"result":1,"id":1}'), TypeError);
  assert.throws(() => decodeResponse('{"result":1,"id":1}'), TypeError);
});

test("decodeResponse rejects a missing or mistyped id", () => {
  assert.throws(() => decodeResponse('{"jsonrpc":"2.0","result":1}'), TypeError);
  assert.throws(() => decodeResponse('{"jsonrpc":"2.0","result":1,"id":true}'), TypeError);
  assert.throws(() => decodeResponse('{"jsonrpc":"2.0","result":1,"id":[]}'), TypeError);
});

test("decodeResponse rejects result+error together and neither alone", () => {
  assert.throws(
    () => decodeResponse('{"jsonrpc":"2.0","result":1,"error":{"code":1,"message":"x"},"id":1}'),
    TypeError,
  );
  assert.throws(() => decodeResponse('{"jsonrpc":"2.0","id":1}'), TypeError);
});

test("decodeResponse rejects a malformed error object", () => {
  assert.throws(() => decodeResponse('{"jsonrpc":"2.0","error":"nope","id":1}'), TypeError);
  assert.throws(
    () => decodeResponse('{"jsonrpc":"2.0","error":{"code":"one","message":"x"},"id":1}'),
    TypeError,
  );
  assert.throws(
    () => decodeResponse('{"jsonrpc":"2.0","error":{"code":-1},"id":1}'),
    TypeError,
  );
});
