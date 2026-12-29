# Season 03 — Lab Environment Guide

This guide sets up everything the Season 03 labs need: **Python 3.12 with
the official MCP SDK pinned to `mcp` 2.4.0**, Node 22+ for the
TypeScript lab, and rustup for the Rust lab. All Python labs and tests
run **fully offline** — every server is driven by an in-process
`Client(server)`, no subprocess, no port, no network, no Ollama, no paid
APIs.

> **Prerequisite:** Seasons 01–02 complete. You know JSON Schema,
> JSON-RPC 2.0, HTTP, asyncio — and you wrote the MCP wire protocol by
> hand in the Season 02 project (`raw-mcp`). Season 03's constant refrain:
> *every SDK abstraction is a wire message you already sent by hand.*
> If a decorator does something magical, ask "which of my Season 02
> handlers did this compile?"

---

## 1. Prerequisites

### Python 3.12 + the MCP SDK

```bash
# uv (recommended; same tool as Season 01/02):
uv python install 3.12

# Homebrew fallback:
brew install python@3.12

python3.12 --version   # 3.12.x
```

Install the SDK **pinned** — the whole season is verified against
`mcp` 2.4.0 (PyPI, 2026-12-21; requires Python ≥ 3.11):

```bash
uv add "mcp[cli]"          # or: pip install "mcp[cli]"
uv run mcp version         # prints 2.4.0
```

The `[cli]` extra adds the `mcp` command (`mcp dev`, `mcp run`,
`mcp install`) — you want it for every lab that opens the Inspector.

### Node 22+ (TypeScript lab only)

```bash
brew install node@22       # or use nvm: nvm install 22
node --version             # v22+
npx --version              # also needed for the MCP Inspector
```

### rustup (Rust lab only)

```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
rustc --version            # stable
cargo --version
```

Minimum hardware is the same as Seasons 01–02: any laptop that runs
Python 3.12 comfortably. The labs use sqlite and in-process connections
precisely so nothing heavier is required.

---

## 2. The Season 03 lab environment

From this directory (`labs/season-03/`):

```bash
uv venv --python 3.12
uv pip install "mcp[cli]==2.4.0" pydantic pytest
```

The labs import the season project's servers as editable packages when
they need fleet-scale examples; install them once:

```bash
uv pip install -e ../../seasons/season-03/season-project/linux-ops-mcp \
                  -e ../../seasons/season-03/season-project/monitoring-mcp \
                  -e ../../seasons/season-03/season-project/fleet-client
```

---

## 3. The labs

All Python lab notebooks are **fully offline**: they build
`MCPServer` objects in-process, drive them with `Client(server)`, and
never reach the network. The only lab that needs anything extra is the
Inspector walkthrough (`npx` for the Inspector UI).

| Lab | Topic | Needs | Offline |
|---|---|---|---|
| `lab-03-01-python-sdk-first-server.ipynb` | Python SDK v2 architecture, first server | Python + `mcp[cli]` 2.4.0 | ✅ in-process |
| `lab-03-02-typed-tools-and-context.ipynb` | Tool engineering: pydantic args, Context | same | ✅ in-process |
| `lab-03-03-resources-templates-subscriptions.ipynb` | Resources, URI templates, subscriptions | same | ✅ in-process |
| `lab-03-04-prompts-and-completions.ipynb` | Prompts and completions | same | ✅ in-process |
| `lab-03-05-structured-outputs.ipynb` | Structured tool outputs | same | ✅ in-process |
| `../../seasons/season-03/season-project/k8s-status-mcp/` | TypeScript SDK v2 (Zod, Standard Schema) | Node 22+ | ✅ local |
| `../../seasons/season-03/season-project/logsearch-mcp/` | Rust SDK (`rmcp`) | rustup | ✅ local |
| `lab-03-08-client-engineering.ipynb` | Client engineering, lifecycle modes | Python + `mcp[cli]` 2.4.0 | ✅ in-process |
| `lab-03-09-errors-timeouts-retries.ipynb` | Errors, timeouts, cancellation | same | ✅ in-process |
| `lab-03-10-database-backed-tools.ipynb` | DB-backed tools, lifespan state | same (+ sqlite) | ✅ sqlite |
| `lab-03-11-testing-and-inspector.ipynb` | Testing, debugging, Inspector | same (+ `npx`) | ✅ (Inspector is localhost UI) |
| `lab-03-12-multi-server-composition.ipynb` | Multi-server composition: namespacing, selection, budgets | same | ✅ in-process |
| Season project | Multi-server patterns, SDK comparison | the three Python packages | ✅ in-process demo |

Lab notebooks 06–07 are the TypeScript and Rust fleet servers (below) —
they live in the season project, where they double as full fleet
members (the SDK comparison chapter 12 pulls all of them together).

### TypeScript lab / fleet server

[`k8s-status-mcp/`](../../seasons/season-03/season-project/k8s-status-mcp/) — the
TypeScript SDK v2 (`@modelcontextprotocol/server` 2.6.0): tools with
Zod schemas through Standard Schema, the same fleet data story. Its
README is the entry point; `npm install && npm test` runs its suite.

### Rust lab / fleet server

[`logsearch-mcp/`](../../seasons/season-03/season-project/logsearch-mcp/) — the Rust SDK
(`rmcp` 3.16.0): `#[tool_router]`/`#[tool]` macros, schemars-generated
JSON Schema 2020-12, the logsearch half of the fleet. Its README is
the entry point; `cargo test` runs its suite.

---

## 4. The project quickstart

The season project is the fleet: two Python servers + the multi-server
client. Per package (each has its own venv):

```bash
cd ../../seasons/season-03/season-project/linux-ops-mcp
make install && make data && make test     # 22 tests

cd ../monitoring-mcp
make install && make data && make test     # 17 tests

cd ../fleet-client                         # installs both servers editable
make install && make test                  # 28 tests
make demo                                  # the multi-server transcript
```

Everything above runs offline. The demo transcript connects to both
servers in-process, routes queries between them, streams progress, and
walks the scan-handle pattern — see the
[project README](../../seasons/season-03/season-project/README.md) for
the full architecture, the HTTP mode, and the Inspector smoke checklist.

---

## 5. MCP Inspector

The Inspector is the official click-through MCP client, and `mcp dev` is
the official way to open your server in it:

```bash
cd ../../seasons/season-03/season-project/linux-ops-mcp
uv run mcp dev src/linux_ops_mcp/server.py --with-editable .

cd ../monitoring-mcp
uv run mcp dev src/monitoring_mcp/server.py --with-editable .
```

* `mcp dev` launches your server as a subprocess over **stdio** (the
  Inspector is doing exactly what a host does), opens the Inspector UI
  URL it prints, and lets you list tools, call them with
  auto-generated forms, read resources, render prompts.
* `--with-editable .` installs your package into the environment the
  Inspector builds, so imports resolve. `--with pandas` adds other deps.
* Alternative without `mcp dev`: `make inspect` in each server package
  (needs the `[cli]` extra and `npx` on PATH).
* The Inspector needs Node.js (`npx`) — it is a Node app.

The full click-through checklist (per tool, per resource, per expected
result) lives in the
[project README](../../seasons/season-03/season-project/README.md#mcp-inspector-smoke-checklist).

---

## 6. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'linux_ops_mcp'` in a lab | the project packages aren't installed in the lab venv | `uv pip install -e ../../seasons/season-03/season-project/linux-ops-mcp` (same for the other two) |
| `mcp: command not found` (or `Error: typer is required`) | SDK installed without the `[cli]` extra | `uv pip install "mcp[cli]==2.4.0"` |
| Inspector prints an error about `npx` | Node.js missing or not on PATH | `brew install node@22`; re-open the terminal so PATH updates |
| `RuntimeError: ... sample data missing ... make data` at server startup | the lifespan validates data at startup | `cd linux-ops-mcp && make data` (or `python scripts/make_sample_data.py`) |
| `RuntimeError: ... metrics DB not found ... make data` | same, monitoring side | `cd monitoring-mcp && make data` |
| `python3.12: command not found` | Python 3.12 not installed | `uv python install 3.12` (or brew/deadsnakes, see §1) |
| `pip install` resolves `mcp` 1.x / different version | unpinned resolve | pin it: `uv pip install "mcp[cli]==2.4.0"` — the labs teach against 2.4.0 |
| Tool call returns `isError=True` with a readable message | that is the SDK's **tool error** path working as designed | read the message — it usually names the fix ("call list_hosts first") |
| `RequestTimeoutError: Request 'tools/call' timed out` | per-server/per-call timeout fired | intended behavior (lab-03-09): the client stays usable; raise the policy or pass a larger per-call timeout |
| `Attempted to exit a cancel scope that isn't the current task's current cancel scope` | you closed per-server clients in FIFO order (anyio scopes must unwind LIFO) | exit clients in reverse order of opening — `FleetClient.close()` already does; see its docstring |
| `AttributeError: 'ListResourceTemplatesResult' object has no attribute 'templates'` | result field is `resource_templates`, not `templates` | use `result.resource_templates` (check `mcp.types` when unsure — field names are snake_case now) |
| Resource read fails with `-32602 Unknown resource: logs://../etc/passwd` | the SDK's URI-template path-safety layer — working as designed | nothing to fix; it is the lab-03-03 demonstration |
| Tests fail with `MCPDeprecationWarning` as an error | the pyproject sets `filterwarnings = ["error::mcp.MCPDeprecationWarning"]` | exactly the point: you called a deprecated API (e.g. `ctx.info()`); use stdlib `logging` instead |
| sqlite `database is locked` | two writers on one file (shouldn't happen in these labs — connections are read-mostly) | re-run; report if reproducible |
| `uv pip install` fails to reach PyPI | offline / proxy | the venvs need network once for the SDK; wheels are cached by uv afterwards |

---

## 7. What you should be able to do before Season 04

* Build an `MCPServer` with typed tools, resources + templates, prompts,
  structured outputs — and know which Season 02 wire message each one
  compiles to.
* Test it offline with `Client(server)` in pytest, asserting on
  `structured_content`, `is_error`, and the server's own log via caplog.
* Open any server in the Inspector with `uv run mcp dev` and verify it
  the way a host would.
* Connect to several servers from one client, namespace their tools,
  route between them, and enforce per-server policies.
* Explain why stateless 2026-07-28 serving changes "work that outlives a
  call" from sessions to server-minted handles.

Season 04 (Advanced MCP, Security and Production) takes this fleet and
puts auth, tracing, and scale in front of it.
