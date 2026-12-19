# Season 01 Project — Ops Assistant

A local, **read-only** CLI operations assistant driven by a local LLM
([Ollama](https://ollama.com), default model `llama3.2`). It is written
with **no agent frameworks and no MCP SDKs** — pydantic v2 for schemas,
httpx for transport, and a hand-rolled tool-calling loop. Everything a
framework would do for you later is written out here once, by hand, so
that in Season 02+ you can recognize exactly what the frameworks and the
MCP SDK are doing for you.

This is a first LLM application for an engineer who knows infrastructure
well: the domain (logs, services, host metrics) will feel familiar; the
new part is the loop that turns a model into a tool-using system.

---

## What it does

You ask a question ("investigate the incident on host-7"). The assistant:

1. asks the local model what to do next, advertising three read-only tools;
2. executes the tool calls the model requests (log parsing, service
   status, host metrics) and feeds the JSON results back;
3. repeats (bounded by a hard iteration cap), then forces one final
   **structured output** round constrained to the `IncidentReport` JSON
   Schema;
4. validates that answer with pydantic and prints the report.

## Quick start

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/) (or plain
pip), and 8-16 GB RAM. Ollama is only needed for live runs — the test
suite and the offline demo do not use the network.

```bash
make install && make data && make test
```

`make test` is fully offline: the tests drive the agent through a
scripted `FakeOllamaClient` with the exact same interface as the real
client (see "Design rules" below).

### Offline demo (no Ollama required)

```bash
OPS_ASSISTANT_FAKE=1 make run
```

The fake replaces the **model**, not the tools: the scripted tool calls
still execute the real read-only tools against the generated sample
data, so you see the whole loop run end to end.

### Live run

```bash
ollama serve            # in another terminal, or start the desktop app
ollama pull llama3.2    # ~2 GB, one-time download
make run                # then: investigate the incident on host-7
```

`llama3.2` (3B parameters) is the default model and runs comfortably on
8-16 GB RAM (it is CPU-OK on Apple Silicon; a GPU just makes it faster).

## Architecture

```
                ┌────────────────────────────────────────────────┐
                │                     CLI                        │
                │  cli.py (argparse REPL, --message one-shot)    │
                │  stdout: report JSON · stderr: trace/banner    │
                └───────────────┬────────────────────────────────┘
                                │ Config.from_env()  (env-overridable)
                                ▼
                ┌────────────────────────────────────────────────┐
                │               OpsAssistantAgent                │
                │  agent.py — the tool-calling loop              │
                │  1. messages = [system, user]                  │
                │  2. chat(payload + tools)                      │
                │  3. tool_calls? → validate args → execute      │
                │     → append {"role":"tool", "tool_name": ...} │
                │     → loop (≤ max_iterations)                  │
                │  4. no tool_calls? → one more chat with        │
                │     format=IncidentReport JSON Schema, no tools│
                │  5. validate → IncidentReport                   │
                └──────┬───────────────────────────┬─────────────┘
                       │ OllamaClientProtocol      │ ToolRegistry
                       ▼                           ▼
        ┌──────────────────────────┐   ┌────────────────────────────────┐
        │ OllamaClient (httpx)     │   │ ToolRegistry → [Tool, ...]     │
        │ POST /api/chat           │   │  parse_log_file   (app.log)    │
        │ FakeOllamaClient (tests, │   │  get_service_status (services. │
        │  OPS_ASSISTANT_FAKE=1)   │   │                    json)      │
        └────────────┬─────────────┘   │  host_metrics     (metrics.db,│
                     │                 │                    SQLite ro) │
                     ▼                 └───────────────┬────────────────┘
        ┌──────────────────────────┐                   ▼
        │ Ollama                   │   ┌────────────────────────────────┐
        │ http://localhost:11434   │   │ sample_data/                   │
        │ model: llama3.2 (3B)     │   │  app.log · services.json (git) │
        └──────────────────────────┘   │  metrics.db (generated, ro)    │
                                       └────────────────────────────────┘
```

### The loop as a sequence

```mermaid
sequenceDiagram
    participant U as User (CLI)
    participant A as OpsAssistantAgent
    participant C as OllamaClient / FakeOllamaClient
    participant O as Ollama POST /api/chat
    participant T as ToolRegistry → tools → sample data

    U->>A: run("investigate host-7")
    A->>C: chat(messages, tools, stream=false)
    C->>O: POST /api/chat
    O-->>C: message.tool_calls = [get_service_status]
    A->>T: validate args (pydantic) + execute (timeout)
    T-->>A: JSON result
    A->>C: chat(messages + {"role":"tool", content, tool_name})
    Note over A: repeat, at most max_iterations
    O-->>C: message without tool_calls (plain answer)
    A->>C: chat(messages, format=IncidentReport schema, no tools)
    O-->>C: IncidentReport JSON
    A-->>U: pydantic-validated IncidentReport
```

Each arrow to `C` is a recorded request when `C` is the fake — that is
how the tests assert the exact wire behavior without a server.

## The Ollama API shapes used (verified)

Base URL: `http://localhost:11434` (override with
`OPS_ASSISTANT_OLLAMA_URL`). Default model: `llama3.2`.

**Chat with tools** — `POST /api/chat`:

```json
{
  "model": "llama3.2",
  "messages": [
    {"role": "system", "content": "..."},
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "", "tool_calls": [
      {"function": {"name": "host_metrics", "arguments": {"host": "host-7"}}}
    ]},
    {"role": "tool", "content": "{\"metrics\": [...]}", "tool_name": "host_metrics"}
  ],
  "tools": [
    {"type": "function",
     "function": {"name": "host_metrics", "description": "...",
                  "parameters": {"type": "object", "properties": {...}}}}
  ],
  "stream": false,
  "options": {"temperature": 0.2, "num_ctx": 4096}
}
```

Response: `{"message": {"role": "assistant", "content": "...",
"tool_calls": [...]}, "done": true, ...}`.

**Structured final answer** — the same endpoint with `"format"` set to a
JSON Schema object and **no** `"tools"` key; the model's reply then
conforms to that schema, which we validate as `IncidentReport`.

**Health check** — `GET /api/version` → `{"version": "..."}`.

## The three tools

| Tool | Arguments (pydantic) | Reads | Returns |
| --- | --- | --- | --- |
| `parse_log_file` | `path`, `level?`, `tail?` | `sample_data/app.log` | `{"entries": [...], "count": n}` |
| `get_service_status` | *(none)* | `sample_data/services.json` | `{"services": [...]}` |
| `host_metrics` | `host`, `metric?` | `sample_data/metrics.db` (SQLite, `mode=ro`) | `{"metrics": [...]}` |

All argument schemas are *derived* from the pydantic models
(`Tool.from_model`), so the schema the model sees and the validation the
code performs can never drift apart.

## Configuration

| Setting | Env var | Default |
| --- | --- | --- |
| Ollama base URL | `OPS_ASSISTANT_OLLAMA_URL` | `http://localhost:11434` |
| Model | `OPS_ASSISTANT_MODEL` | `llama3.2` |
| Max loop iterations | `OPS_ASSISTANT_MAX_ITERATIONS` | `8` |
| Per-tool timeout (s) | `OPS_ASSISTANT_TOOL_TIMEOUT_S` | `10.0` |
| Temperature | `OPS_ASSISTANT_TEMPERATURE` | `0.2` |
| Context window | `OPS_ASSISTANT_NUM_CTX` | `4096` |
| Sample data dir | `OPS_ASSISTANT_DATA_DIR` | `<project>/sample_data` |
| Offline demo mode | `OPS_ASSISTANT_FAKE=1` | off |

## Design rules (the point of the season)

- **Read-only by construction.** No tool writes, deletes, or executes.
  The registry *refuses* to register a tool that does not declare itself
  read-only; files are opened read-only; SQLite is opened with `mode=ro`
  (proven by a test that chmods the database to `0444`). Write
  operations arrive in a later season, behind explicit permission gates.
- **Path containment.** `parse_log_file` resolves the requested path
  inside the injected data directory and rejects anything that escapes
  it (`../etc/passwd`, absolute paths, symlink tricks) before opening.
- **Validate at the boundary.** Tool arguments are validated against
  pydantic models *before* handlers run; failures are reported to the
  model as `invalid_arguments` tool results it can correct. Tool output
  is also validated through the schemas in `schemas.py`.
- **Bounded loop.** A hard `max_iterations` cap plus a per-tool
  `asyncio.wait_for` timeout; exceeding the cap raises `AgentLoopError`
  rather than looping forever.
- **Errors as data.** Unknown tools, invalid arguments, and handler
  failures are all appended as `{"role": "tool", "tool_name": ...}`
  messages with a structured `ToolError` JSON body — the model gets
  feedback, not silence.
- **Deterministic tests.** `FakeOllamaClient` implements the same
  `OllamaClientProtocol` interface, records every payload it receives,
  and pops scripted responses. No network, no flakiness, exact wire
  assertions.

## File map

```
ops-assistant/
├── Makefile                        # install / data / test / run / lint / clean
├── pyproject.toml                  # hatchling; deps: pydantic, httpx; dev: pytest
├── scripts/
│   └── make_sample_data.py         # deterministic app.log, services.json, metrics.db
├── sample_data/                    # generated by `make data` (app.log + services.json are committed)
├── src/ops_assistant/
│   ├── __init__.py                 # public API re-exports, __version__
│   ├── config.py                   # frozen Config dataclass, from_env()
│   ├── schemas.py                  # LogEntry, ServiceStatus, HostMetric, IncidentReport, ToolError
│   ├── ollama_client.py            # OllamaClientProtocol, OllamaClient, FakeOllamaClient
│   ├── agent.py                    # OpsAssistantAgent: the tool-calling loop (Season 05 seed)
│   ├── cli.py                      # argparse REPL, reachability check, trace → stderr
│   └── tools/
│       ├── __init__.py             # tool package exports
│       ├── registry.py             # Tool, ToolRegistry, read-only enforcement
│       └── builtin.py              # the three read-only tools + data-dir resolution
└── tests/
    ├── __init__.py                 # hermetic sample-data builders
    ├── test_schemas.py             # model validation + JSON Schema shapes
    ├── test_tools.py               # registry wire shape, parsing, traversal, SQLite ro
    ├── test_agent_loop.py          # full loop with FakeOllamaClient, all failure modes
    └── test_ollama_client.py       # fake recording, URL building via httpx.MockTransport
```

## How this maps to the later seasons

- **Season 02:** this exact tool set is re-exposed as an MCP *server*;
  the `Tool`/`ToolRegistry` shape here is the dry run for MCP tool
  definitions.
- **Season 05:** the hand-rolled loop in `agent.py` becomes a full agent
  runtime (planning, memory, retries) — this loop is explicitly its seed.
- **Season 08:** the tools move *behind* MCP servers; the
  `OllamaClientProtocol` seam is where a different transport will slot
  in.

## Known limitations

- **Fake vs real client:** the fake cannot reproduce model behavior —
  only the loop mechanics. Real `llama3.2` output quality varies run to
  run (temperature is set low, 0.2, to reduce it), and small models
  sometimes emit invalid tool arguments; the loop is built to feed those
  back as `invalid_arguments` results and recover.
- **Model quality variance:** on CPU-only machines a full investigation
  (2-3 tool rounds + structured answer) can take tens of seconds.
- **`$defs`-free schemas:** the schemas intentionally avoid JSON Schema
  `$ref` indirection for Ollama compatibility; very complex schemas
  would need a different approach.
- **Single user, single request:** no concurrency, no conversation
  memory across REPL lines — each question is a fresh investigation.
