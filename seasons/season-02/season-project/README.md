# Season 02 — Raw MCP Project

A from-scratch MCP server + client pair targeting revision **2026-07-28**
with legacy `initialize` interop. **Zero MCP SDKs** — every protocol
shape is defined as pydantic v2 models verified against the canonical
TypeScript schema.

```bash
make install   # create .venv, install raw-mcp editable
make data      # generate deterministic sample data (app.log, services.json, metrics.db)
make test      # run the full offline test suite
```

## Architecture

```
src/raw_mcp/
├── __init__.py          package marker; version + core re-exports
├── __main__.py          python -m raw_mcp [server|client] ...
├── protocol.py          wire models: JSON-RPC envelopes, _meta, results, errors, tasks
├── transport.py         Transport ABC + InMemoryTransport + StdioTransport
├── http_transport.py    Streamable HTTP (asyncio server + httpx client)
├── server.py            RawMCPServer: dual-era dispatch, 6 tools, MRTR, tasks
├── client.py            RawMCPClient: pending table, _meta injection, MRTR callback
├── schemas.py           pydantic models for tool args/results
└── cli.py               raw-mcp-server / raw-mcp-client entry points

scripts/
└── make_sample_data.py  deterministic sample data generator (identical to Season 01)

tests/
├── conftest.py          shared fixtures (sample_data, clock, make_server, make_pair)
├── test_protocol.py     envelope validation, _meta, resultType, -32022, error taxonomy
├── test_server_modern.py  discover, version matrix, tools, resources, prompts,
│                          progress, cancellation, MRTR, tasks
├── test_server_legacy.py  initialize handshake, dual-mode, notifications/initialized
└── test_client.py         pending-table correlation, _meta injection, MRTR callback,
                           era detection, stdio subprocess smoke test
```

## Dual-era design

The server selects its era from how the client opens
(basic/versioning.mdx § Backward Compatibility):

| Client mode | First message | Server era | Behaviour |
|------------|--------------|------------|-----------|
| Modern | any request with `params._meta` | modern | Per-request `_meta`, `resultType` on every result |
| Legacy | `initialize` | legacy (per-connection) | 2025-11-25 shapes, no `resultType` |

## Tools

All six tools are read-only over the deterministic sample data:

1. **parse_log_file** — parse and filter the application log.
2. **service_status** — lifecycle status of all platform services.
3. **host_metrics** — metric readings for one host.
4. **incident_scan** — slow, cancellable log scan with progress.
5. **confirm_incident** — MRTR demo: elicitation form → operator confirmation.
6. **investigate** — tasks extension demo: task handle → poll → input → report.

## Test matrix (~50 tests)

| File | Tests | Coverage |
|------|-------|----------|
| `test_protocol.py` | 17 | _meta validation, resultType, -32022 shape, error taxonomy, envelope classification |
| `test_server_modern.py` | 18 | discover, version matrix, tool calls (happy + isError + unknown), resources (list/read/template/subscription), prompts (list/get/error), log level, progress tokens, cancellation, MRTR round trip + capability check + tampered state, tasks polling to terminal |
| `test_server_legacy.py` | 5 | initialize shape, notifications/initialized, legacy tool call without _meta, version negotiation, dual-mode |
| `test_client.py` | 8 | out-of-order responses, unknown-id ignored, _meta injection (modern + legacy), MRTR callback + retry, input_required without callback raises, era detection (discover / legacy fallback / -32022 retry), stdio subprocess smoke test |

## Quick start demo

```bash
make install && make data
make run-http    # start the server in another terminal
make demo        # run the scripted client demo
```

The demo walks through discover → tools/list → three tool calls →
progress streaming → MRTR round trip → tasks polling → resources →
prompts — printing the transcript.
