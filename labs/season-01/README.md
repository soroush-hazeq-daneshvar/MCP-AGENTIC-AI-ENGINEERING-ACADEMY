# Season 01 — Lab Environment Guide

This guide sets up everything the Season 01 notebooks and labs need:
Python 3.12 (via `uv`), JupyterLab, and a local Ollama with the two
models used in the season. Set it up once at the start of the season.

> **Minimum hardware:** everything in Season 01 runs comfortably on
> **8 GB RAM** (llama3.2 is a 3B model; it also runs on CPU). With
> **32 GB** you can keep Ollama, JupyterLab, and an IDE open without
> thinking about it and try larger context windows. With **64 GB** you
> can run bigger models (8B+) alongside everything else — useful later
> in the academy, not required here.

---

## 1. Python 3.12 via uv

`uv` is a fast, single-binary Python toolchain manager. Install it first,
then let it provide Python 3.12 (it can download and pin interpreters per
project, which keeps the whole academy reproducible).

### macOS

```bash
# Option A: Homebrew
brew install uv

# Option B: official installer
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Ubuntu Linux

```bash
# Option A: official installer
curl -LsSf https://astral.sh/uv/install.sh | sh

# Option B: pipx (if you already use it)
pipx install uv
```

### Verify

```bash
uv --version
uv python install 3.12   # optional: pre-fetch a managed 3.12 interpreter
```

## 2. The Season 01 lab environment

From the `labs/season-01/` directory (or any working directory you
prefer — the notebooks are self-contained):

```bash
uv venv --python 3.12
uv pip install pydantic httpx jsonschema pytest numpy
```

Plain pip equivalent, if you prefer not to use `uv`:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install pydantic httpx jsonschema pytest numpy
```

## 3. JupyterLab

```bash
uv pip install jupyterlab
uv run jupyter lab
```

The JupyterLab UI opens in your browser; the notebooks live in this
directory. (With plain pip: `pip install jupyterlab` then
`python -m jupyter lab` or `jupyter lab` with the venv activated.)

## 4. Ollama (local models)

### Install

- **macOS:** download the official installer from
  <https://ollama.com/download> (Apple Silicon and Intel builds), drag
  to Applications, and start the app once. The desktop app runs the
  server in the background on port 11434.
- **Linux (Ubuntu):** run the official install script:

  ```bash
  curl -fsSL https://ollama.com/install.sh | sh
  ```

  The script installs the `ollama` CLI and (on servers) registers a
  systemd service so Ollama runs in the background.

### Start

- **macOS:** the desktop app, or manually in a terminal: `ollama serve`
- **Linux:** the systemd service usually starts automatically; otherwise
  run `ollama serve` in a terminal.

### Pull the two models used in Season 01

```bash
ollama pull llama3.2     # chat / tools / structured outputs — ~2 GB
ollama pull all-minilm   # embeddings — small (~50 MB)
```

Sizes are approximate; the exact number is shown at pull time. Both
names are the official Ollama model tags used throughout this season.

### Verify

```bash
curl http://localhost:11434/api/version   # {"version":"..."}
curl http://localhost:11434/api/tags     # lists the models you have locally
```

## 5. Which notebooks need Ollama?

| Notebook | Ollama? |
| --- | --- |
| 01-02 … 01-06 | fully offline |
| 01-09 … 01-11 | fully offline |
| 01-12 | partially — the offline parts work without it |
| 01-13 | **requires Ollama** |
| 01-14 | **requires Ollama** |

If a notebook is not listed here, check its own header cell — each
notebook declares its requirements at the top. Everything else in
Season 01 (the season project, the test suite, the offline demo) runs
without Ollama.

## 5b. The notebooks (11 of 14 chapters)

| Notebook | What it teaches |
| --- | --- |
| `lab-01-02-json-and-json-schema.ipynb` | JSON/JSON Schema: types, constraints, validation |
| `lab-01-03-json-rpc-2-0.ipynb` | JSON-RPC 2.0: requests, responses, errors, batching |
| `lab-01-04-http-and-transport-fundamentals.ipynb` | HTTP/1.1 semantics, chunking, framing |
| `lab-01-05-concurrency-and-async-models.ipynb` | Threads vs processes vs asyncio; the spawn-safe worker module |
| `lab-01-06-python-asyncio-engineering.ipynb` | Event loops, tasks, cancellation, timeouts |
| `lab-01-09-ml-deep-learning-foundations.ipynb` | Tensors, quantization math, model sizing (numpy) |
| `lab-01-10-neural-networks-transformers-attention.ipynb` | Forward pass, softmax, attention shapes (numpy) |
| `lab-01-11-tokens-tokenization-context-windows.ipynb` | BPE tokenization, KV-cache budgets |
| `lab-01-12-embeddings-vector-search-rag.ipynb` | Embeddings, cosine similarity, chunking (numpy) |
| `lab-01-13-llm-inference-engineering-ollama.ipynb` | The Ollama API contract (requires local Ollama) |
| `lab-01-14-function-calling-structured-outputs-tools.ipynb` | The tool-calling loop (requires local Ollama) |

Chapters 01-01, 01-07, and 01-08 have no notebook by design (the
season README's chapter table routes them to exercises and the
TypeScript/Rust labs below). Each notebook's solution lives in
`solutions/<name>-solution.ipynb`.

## 6. TypeScript lab

The async TypeScript lab lives at
[`labs/season-01/typescript/async-ts-lab/README.md`](typescript/async-ts-lab/README.md)
and requires **Node ≥ 18** and npm. Follow the instructions in that
README.

## 7. Rust lab

The async Rust lab lives at
[`labs/season-01/rust/async-rust-lab/README.md`](rust/async-rust-lab/README.md)
and requires **rustup** (the standard Rust toolchain installer). Follow
the instructions in that README.

## 8. Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `httpx.ConnectError: connection refused` (or curl fails) | Ollama is not running | Start it: `ollama serve` in a terminal, or launch the desktop app. |
| `model "llama3.2" not found, try pulling it first` | Model not pulled yet | `ollama pull llama3.2`. Check what is local with `curl http://localhost:11434/api/tags` or `ollama list`. |
| `bind: address already in use` on port 11434 | Ollama is already running (often the desktop app) | Use the running instance; or stop it first (quit the app / `pkill ollama`) and run `ollama serve` yourself. |
| Everything is slow | CPU-only inference | Normal for 3B models on CPU; keep `num_ctx` modest (4096). Apple Silicon uses the GPU/Metal automatically. |
| Apple Silicon: model feels slower than advertised | First run after pull | The first request compiles/warms the model; subsequent requests are faster. |
| Apple Silicon: Ollama uses lots of memory | Default keeps the model resident | That is intentional for latency; `ollama stop <model>` frees it if you need the RAM. |
| `uv: command not found` after install | Shell PATH not reloaded | Open a new terminal or `source` your shell rc file; or run the installer again. |
| `python3.12: command not found` | No system 3.12 | Use `uv venv --python 3.12` (uv downloads the interpreter), or install Python 3.12 from python.org / your package manager. |

## 9. Where to go next

- The season project: [`seasons/season-01/season-project/README.md`](../../seasons/season-01/season-project/README.md) — `make install && make data && make test`, then a live run against Ollama.
- The offline demo of the project needs no Ollama at all: `OPS_ASSISTANT_FAKE=1 make run`.
