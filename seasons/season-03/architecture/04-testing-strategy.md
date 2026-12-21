# Architecture 04 — The Testing Strategy

> Season 03 architecture reference · SDK versions: Python `mcp` **2.4.0**, TypeScript `@modelcontextprotocol/server` **2.6.0**, Rust `rmcp` **3.16.0** (docs verified 2026-12-21)
> Companion lessons: 03-11 (primary), 03-01, 03-06, 03-07, 03-08, 03-09. This document defines what "tested" means for the season and the fleet project.

---

## 1. Why a pyramid, not a pile

Season 02 tested raw protocol code with **scripted conversations**: hand-written JSON-RPC message sequences driven through real transports, asserting on exact wire bytes. That was the right tool for a protocol implementation — the wire *was* the product.

Season 03's product is an SDK-built server, and the SDK changes the economics: it gives you an **in-process client** for free, which makes most tests unit-speed and wire-faithful at the same time. But it does not remove the need for the higher levels — an in-process test cannot catch a Host-allowlist misconfiguration, a subprocess-launch bug, or a cross-SDK era mismatch.

The pyramid for MCP servers, from cheap to expensive:

```text
                    ▲
                   ╱ ╲
                  ╱   ╲            4. CONFORMANCE
                 ╱     ╲           schema validation · era matrix ·
                ╱───────╲          deprecation warnings as failures
               ╱         ╲
              ╱           ╲       3. INSPECTOR SMOKE
             ╱             ╲      independent implementation, real UI
            ╱───────────────╲
           ╱                 ╲
          ╱                   ╲    2. SCRIPTED CONVERSATIONS
         ╱                     ╲   real transports, subprocesses, ports
        ╱───────────────────────╲
       ╱                         ╲
      ╱                           ╲  1. IN-PROCESS CLIENT
     ╱─────────────────────────────╲ Client(mcp) · InMemoryTransport · transport-worker
```

```mermaid
flowchart TB
    subgraph L1["1 · In-process client"]
        IP["Client(mcp) / InMemoryTransport.createLinkedPair() / rmcp in-process transport"]
    end
    subgraph L2["2 · Scripted conversations"]
        SC["real stdio subprocess / HTTP server + port, exact message sequences"]
    end
    subgraph L3["3 · Inspector smoke"]
        INS["MCP Inspector: mcp dev / npx @modelcontextprotocol/inspector"]
    end
    subgraph L4["4 · Conformance"]
        CONF["schema.ts / schema.json validation · era matrix · deprecation-as-error"]
    end
    L1 --> L2 --> L3 --> L4
```

Each level answers a different question. Use all four; lean on the bottom.

---

## 2. Level 1 — the in-process client (your workhorse)

### 2.1 The pattern, per SDK

**Python** — the same `Client` that connects to a URL also connects **in memory**:

```python
from mcp import Client
from server import mcp

async with Client(mcp, raise_exceptions=True) as client:
    result = await client.call_tool("add", {"a": 1, "b": 2})
    assert result.structured_content == {"result": 3}
```

No subprocess, no port, no bytes on a wire — but the call still goes through the real protocol layer: the tool is listed, validated, and invoked exactly as it would be over HTTP. The v2 dispatcher engine dispatches in-process without JSON-RPC framing, which is why it is fast enough to run per test.

**TypeScript** — `InMemoryTransport.createLinkedPair()`:

```typescript
// From the SDK's testing guide: link a Client and an McpServer in one process
const [clientTransport, serverTransport] = InMemoryTransport.createLinkedPair();
await server.connect(serverTransport);
await client.connect(clientTransport);
```

The import path is in the SDK's testing documentation; the pattern is the same as Python's — no network, no child process, real protocol layer.

**Rust** — the `transport-worker` feature is documented as "for embedding or testing without real I/O"; the repository's examples use it for in-process client/server pairs.

### 2.2 `raise_exceptions=True` (Python) — and what it does *not* do

Two different things can go wrong, and this flag only touches one:

- An exception inside **your tool** is not a protocol failure — with or without the flag, `call_tool` returns the same `is_error=True` result. Assert on the result.
- A failure **outside** a tool body is sanitized to `"Internal server error"` on the in-process connection by default. `raise_exceptions=True` surfaces the real message in tests. It has no meaning in production code.

### 2.3 Era pinning in tests

The in-process connection is **era-neutral by default** (Python: probes and picks). Pin `mode="legacy"` when the test exercises legacy-specific semantics (push elicitation, `message_handler`), and drop `raise_exceptions=True` there — on a legacy connection the flag re-raises inside the server task; the real exception is in the server's log.

### 2.4 What in-process tests are blind to

- **Transport framing.** No bytes, no SSE, no headers. The Host allowlist, `Mcp-Protocol-Version` routing, and redirect behavior are invisible here.
- **Process lifecycle.** stdio spawn/teardown, environment allow-listing, stderr forwarding.
- **Progress callback timing.** Only the in-process connection runs progress callbacks inline and guarantees ordering; over a real transport, callbacks can overlap and outlive `call_tool`. If ordering matters, test it at Level 2.

---

## 3. Level 2 — scripted conversations (the Season 02 pattern, evolved)

Season 02's scripted-conversation tests — pytest driving a real stdio subprocess or a real HTTP server, asserting on message sequences — remain the right tool for everything the in-process connection cannot see:

- **Transport conformance:** era probes over real stdio; `Mcp-Protocol-Version` routing; SSE response streams; `Origin`/Host validation; `421 Misdirected Request` behavior.
- **Failure injection:** killed subprocesses, refused ports, truncated SSE streams, oversized events (the Python client caps SSE events at 1 MiB by default).
- **Cancellation across a real wire:** stream-close cancellation on HTTP; `notifications/cancelled` on stdio.
- **Cross-SDK pairs:** the fleet project's Rust server driven by the Python client, the TypeScript server driven by the Python client, and so on. This is where era-default mismatches (Section 6 of [`01-sdk-mapping-table.md`](01-sdk-mapping-table.md)) actually bite.

The evolution from Season 02 is that the *client* side is now an SDK `Client` instead of your hand-built one — the scripts assert on the same wire behavior, but you stop maintaining your own dispatcher to run them.

---

## 4. Level 3 — the Inspector (an independent implementation)

The **MCP Inspector** is an open-source, browser-based client maintained alongside the protocol. It is the cheapest independent implementation you can point at your server: if your server and your tests agree but the Inspector disagrees, one of the two is wrong, and both bugs are educational.

Per-SDK invocation:

| SDK | Command | Notes |
|---|---|---|
| Python | `uv run mcp dev server.py` | the `cli` extra; opens the Inspector UI against your server |
| TypeScript | `npx @modelcontextprotocol/inspector npx tsx src/index.ts` | launches the command you give it and connects over stdio |
| Rust | `npx @modelcontextprotocol/inspector --cli ./target/debug/examples/servers_counter_stdio --method tools/list` | the `--cli` form runs a non-interactive smoke (e.g. list tools) |

The Inspector is a **smoke test**, not a test suite: it proves the server is discoverable, its tools render as forms built from the real schemas, and a human (or a scripted click-through) can complete a lifecycle. The season project's Inspector checklist is specified in [`05-fleet-architecture.md`](05-fleet-architecture.md) §8.

---

## 5. Level 4 — conformance checks

The top of the pyramid asserts the server's *outputs* against the protocol itself, not against your expectations:

1. **Schema validation.** Every `tools/list` entry's `inputSchema`/`outputSchema` validates against JSON Schema 2020-12 and satisfies the spec's tool requirements (e.g. `inputSchema` must be `{"type": "object", ...}`). Season 02's `schema.json` (155 definitions, generated from `schema.ts`) is the reference; validate list results and call results against it.
2. **Era matrix.** The same server exercised by a modern client, a legacy client, and (Python) both at once. Assert `protocol_version` on each connection and that era-specific behavior (change-notification delivery paths, MRTR vs push elicitation) matches the negotiated era.
3. **Error-code taxonomy.** Tool errors are `is_error=True` results; protocol errors are JSON-RPC errors with codes from the spec's partition (`-32602` for invalid params, `-32022` for version recovery, and so on). A conformance test asserts that no tool failure ever leaks as a protocol error and vice versa.
4. **Deprecation warnings as failures (Python).** Add `"error::mcp.MCPDeprecationWarning"` to pytest's `filterwarnings`: a deprecated call (`ctx.info(...)`, `client.send_ping()`, ...) then *raises* instead of warning, and cannot sneak back into the codebase. One line of configuration; a permanent regression fence.

---

## 6. The pyramid as a table

| Level | Tool | Speed | What it proves | Blind spots |
|---|---|---|---|---|
| **1 · In-process** | `Client(mcp)` / `InMemoryTransport` / rmcp in-process | milliseconds | handler logic, schemas, validation, error channels, MRTR loop, subscriptions logic | transport framing, process lifecycle, callback timing over wire |
| **2 · Scripted conversations** | pytest + real subprocess/HTTP | seconds | era routing, headers, SSE, cancellation, cross-SDK interop, failure injection | nothing structural — but slow and harder to maintain |
| **3 · Inspector** | `mcp dev` / `npx @modelcontextprotocol/inspector` | manual / scripted smoke | an independent client can discover and drive the server | not repeatable in CI without scripting; shallow assertions |
| **4 · Conformance** | schema.json validation, era matrix, deprecation-as-error | seconds | outputs conform to the protocol; era behavior correct; no deprecated calls | does not test *your* business logic |

---

## 7. Season 01 and 02 patterns, evolved

| Season 01/02 pattern | Season 03 evolution |
|---|---|
| Season 01 **fake model** (a scripted stand-in for the LLM in the tool-calling loop) | Still useful at the *host* level: a fake model that picks tools from `list_tools()` output exercises the full loop without an API. The SDKs changed nothing here — `listTools()` output maps one-to-one onto any tool-calling LLM API. |
| Season 02 **FakeTransport** (hand-built in-memory transport for testing the raw client) | **Retired as hand-built infrastructure.** Every SDK now ships the in-memory connection you once wrote: `Client(mcp)`, `InMemoryTransport.createLinkedPair()`, rmcp's worker transport. Keep your Season 02 FakeTransport only if you are testing a *custom* transport. |
| Season 02 **scripted conversations** | Kept, with the client side replaced by an SDK `Client`. Still the only level that sees real transports. |

---

## 8. What "tested" means for the fleet

For the season project, a server is **tested** when:

1. Its Level-1 suite passes offline (no network, no subprocess).
2. Its Level-2 scripted conversation passes against its real transport (stdio subprocess or HTTP port).
3. The Inspector smoke checklist passes (Level 3).
4. Its `tools/list` output validates against the schema, and the era matrix passes (Level 4).

The fleet-client is tested at Levels 1–2 against all four servers, plus the cross-SDK pairs. See [`05-fleet-architecture.md`](05-fleet-architecture.md).

---

*Season 03 architecture reference of the MCP & Agentic AI Engineering Academy. SDK facts: official SDK documentation, versions pinned above, verified 2026-12-21. Season 02 patterns carried forward from the Raw MCP project's validation strategy.*
