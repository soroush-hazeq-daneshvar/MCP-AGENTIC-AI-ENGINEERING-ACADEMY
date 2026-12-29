# Season 02 — Lab Environment Guide

This guide sets up everything the Season 02 labs need: Python 3.12,
pydantic v2, httpx, jsonschema, and pytest — **no MCP SDKs, no network
access required**. All labs and tests run fully offline.

> **Prerequisite:** Season 01 complete. You know JSON Schema, JSON-RPC
> 2.0, HTTP fundamentals, Python asyncio, and you wrote a hand-rolled
> tool-calling agent loop in the Ops Assistant project.

---

## 1. Python 3.12

### macOS

```bash
# If you used uv in Season 01 (recommended):
uv python install 3.12

# Homebrew fallback:
brew install python@3.12

# Verify:
python3.12 --version   # 3.12.x
```

### Ubuntu Linux

```bash
# uv (recommended):
curl -LsSf https://astral.sh/uv/install.sh | sh
uv python install 3.12

# deadsnakes PPA fallback:
sudo add-apt-repository ppa:deadsnakes/ppa
sudo apt install python3.12 python3.12-venv
```

---

## 2. The Season 02 lab environment

From this directory (`labs/season-02/`):

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install pydantic httpx jsonschema pytest
```

Fast-path with `uv`:

```bash
uv venv --python 3.12
uv pip install pydantic httpx jsonschema pytest
```

---

## 3. The project quickstart

```bash
cd ../../seasons/season-02/season-project/raw-mcp
make install    # creates .venv and installs raw-mcp + dev deps
make data       # generates the deterministic sample data
make test       # runs the full offline test suite (~50 tests)
```

The test suite exercises every protocol shape and server feature over
in-memory transports — no subprocesses, no network — except the one
stdio smoke test which spawns the server as a local child process.

---

## 4. Labs

All Season 02 lab notebooks are **fully offline**: they import
`raw_mcp`, talk to the server over the in-memory transport, and never
reach the network. You do not need MCP Inspector, an internet
connection, or any LLM to complete them.

| # | Notebook | What it teaches |
|---|----------|-----------------|
| 02-03 | `lab-02-03-mcp-messages.ipynb` | MCP messages and the `_meta` envelope: request/response/notification wire models, `resultType`, the error catalog (`-32022`, `-32021`). |
| 02-04 | `lab-02-04-lifecycle-and-negotiation.ipynb` | Lifecycle and version negotiation: `initialize` handshake, capability negotiation, the era model, dual-era behavior. |
| 02-05 | `lab-02-05-tools.ipynb` | `tools/list` + `tools/call`; `isError` semantics; annotations; `structuredContent`. |
| 02-06 | `lab-02-06-resources-and-templates.ipynb` | Resources: list, read, RFC 6570 templates; subscriptions; prompts and argument completion. |
| 02-07 | `lab-02-07-prompts-and-completions.ipynb` | Prompts: listing, getting with arguments; `completion/complete` reference types. |
| 02-09 | `lab-02-09-mrtr-and-client-features.ipynb` | Multi Round-Trip Requests: `InputRequiredResult`, elicitation, requestState sealing, retry with `inputResponses`; client features. |
| 02-10 | `lab-02-10-progress-cancellation-tasks.ipynb` | `progressToken` → `notifications/progress`; cancellation; the Tasks extension (`tasks/get` polling). |
| 02-11 | `lab-02-11-transports-stdio-and-http.ipynb` | Transports: stdio framing and the Streamable HTTP shape (asyncio server + httpx client, SSE parsing, header validation). |
| 02-12 | `lab-02-12-interoperability-harness.ipynb` | The interoperability test harness: the raw server exercised as a spec-conformance suite. |

> Chapters 02-01, 02-02, and 02-08 have no notebook by design (see the
> season README's chapter table): 02-01 and 02-02 are the protocol's
> conceptual foundation (exercises + the season project carry them),
> and 02-08's logging material (deprecated per SEP-2577) is taught
> with explicit flags inside the other labs.
>
> **Note on lab-02-11:** This lab spawns local subprocesses and binds
> localhost ephemeral ports (no external network). If your environment
> restricts loopback binding, the in-memory transport path covers
> everything the HTTP path does.

---

## 5. Optional: MCP Inspector smoke test

The [MCP Inspector](https://github.com/modelcontextprotocol/inspector)
can connect to the Raw MCP server for visual debugging. It is **not
required** and the labs do not depend on it.

### Via STDIO command

```bash
npx @modelcontextprotocol/inspector stdio -- \
  python3.12 -c "from raw_mcp.cli import server_main; import sys; sys.exit(server_main(['--transport','stdio','--data-dir','sample_data']))"
```

Or point it at the project's server entry point:

```bash
npx @modelcontextprotocol/inspector stdio -- \
  .venv/bin/python -m raw_mcp server --transport stdio --data-dir sample_data
```

### Via HTTP URL

Start the server:

```bash
make run-http    # starts on http://127.0.0.1:8000/mcp
```

Then point the Inspector at `http://127.0.0.1:8000/mcp` as a Streamable
HTTP endpoint. (Some Inspector versions use `npx
@modelcontextprotocol/inspector http --url http://127.0.0.1:8000/mcp`.)

---

## 6. Troubleshooting

| Symptom | Likely cause | Fix |
|---------|-------------|-----|
| `make install` fails with "No module named hatchling" | `pip` version too old | `pip install --upgrade pip build` |
| `make test` hangs | The stdio smoke test spawned a subprocess that deadlocked | The test has a 5-second probe timeout; if your machine is very slow, increase `probe_timeout_seconds` in the client's `connect()` call. |
| `ModuleNotFoundError: raw_mcp` | `.venv` not activated or package not installed editable | `source .venv/bin/activate && pip install -e "."` |
| `pydantic>=2` not found | Virtual environment uses an older Python | Ensure you are using Python 3.12: `python3.12 -m venv .venv` |
| `make data` says `No module named 'raw_mcp'` | The script imports from the raw_mcp package | Run `make install` first |
| Inspector shows "No server connected" | The inspector can't start the subprocess; on Windows, the command quoting is different | Try the HTTP transport instead: `make run-http` then point the Inspector at `http://127.0.0.1:8000/mcp` |
| Tests fail with "port already in use" | Another process is bound to the ephemeral port used in the HTTP test | The test uses port 8899; kill the process or change the port in the conftest |
