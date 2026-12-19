# Technical Prerequisites and Environment Setup

**Verified:** 2026-12-19 · **Target:** minimum-capable machines (8–16 GB RAM, CPU-only) with documented scale-up paths

---

## 1. What you are assumed to already know

This academy builds on 15 years of infrastructure engineering. The following are **assumed and never re-taught**:

- Linux administration (shell, systemd, permissions, processes)
- Containers (Docker/Podman) and Kubernetes fundamentals
- Python: functions, classes, dicts/lists, pip/venv, basic typing
- HTTP basics (what a request/response is, curl)
- Git and GitLab CI/CD concepts
- SQL (PostgreSQL) basics
- Monitoring concepts (metrics, logs, dashboards — Prometheus/Grafana)
- Ollama basics (installing, pulling, running models)

## 2. What the academy teaches from first principles

Formal protocol engineering (wire formats, negotiation, versioning) · asyncio internals · TypeScript · Rust · neural networks and transformers · tokenization · embeddings and vector search · inference engineering · function calling and tool loops · agent architecture · multi-agent systems · AI security · production AI operations.

**If any Section 3 self-check item fails, fix it before starting Season 01.**

## 3. Self-check (20 points — you should score 20/20)

1. Explain the difference between a process and a thread.
2. What does `chmod 640 file` do, precisely?
3. Write a Python function that reads a file line by line without loading it fully into memory.
4. What HTTP status classes exist (1xx–5xx) and what does 418 mean as a class member?
5. What is the difference between `GET` and `POST` semantics?
6. Use `curl` to POST a JSON body with a `Content-Type` header.
7. What is a Unix pipe? Give an example with `grep`.
8. Create a virtual environment and install a package in it.
9. What is a DNS record type you would use to point a hostname at an IPv4 address?
10. Explain what a Kubernetes Deployment manages.
11. Write a SQL query joining two tables with a GROUP BY.
12. What is the difference between a metric and a log line?
13. Start Ollama, pull a model, and run a one-off prompt from the CLI.
14. What does `git rebase` do, at a conceptual level?
15. What is an environment variable and how do you set one for a single command?
16. Convert the CIDR block `/26` to a number of usable addresses.
17. What is TLS protecting, and between which two points?
18. Explain idempotency and why `DELETE` is usually designed idempotent.
19. What is the difference between stdout and stderr, and why does it matter when piping?
20. What is a schema, in any context you have used one (SQL, JSON, config validation)?

**Scoring:** 20/20 → start Season 01. ≤ 18 → review the specific gaps (they are all standard infra knowledge). The academy never re-covers these.

## 4. Required toolchain

| Tool | Version floor | Install (macOS) | Install (Ubuntu 24.04) |
|---|---|---|---|
| Python | 3.12 | `brew install python@3.12` (or via `uv`) | `apt install python3.12 python3.12-venv` |
| uv (Python manager) | any recent | `brew install uv` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Node.js | 22 LTS (tested on 26) | `brew install node@22` | nodesource setup or `nvm install 22` |
| npm | bundled with Node | — | — |
| Rust | stable ≥ 1.85 (edition 2024) | `curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \| sh` | same |
| Ollama | any recent | official installer from ollama.com | `curl -fsSL https://ollama.com/install.sh \| sh` |
| Jupyter | JupyterLab | `uv pip install jupyterlab` | same |
| Git | any recent | `brew install git` | `apt install git` |
| Podman or Docker | any recent | `brew install podman` | `apt install podman podman-compose` |

**Python packages (Season 01):** `pydantic` (v2), `httpx`, `jsonschema`, `pytest`, `numpy` — install per-lab via `uv pip install ...` or the lab README instructions.

## 5. Local models (minimum hardware)

| Model | Purpose | Approx. size | Verified |
|---|---|---|---|
| `llama3.2` (3B, Q4_K_M) | chat, tool calling, structured outputs | ≈ 2 GB | Official Ollama docs examples (2026-12-19) |
| `all-minilm` | embeddings | small | Official Ollama docs examples (2026-12-19) |

```bash
ollama serve            # or start the desktop app
ollama pull llama3.2
ollama pull all-minilm
ollama list              # verify
curl -s localhost:11434/api/version   # server reachable
```

**Scale-up path (32–64 GB RAM / GPU):** larger instruction models improve tool-calling reliability and reasoning; every lab marks which experiments benefit. Model names beyond the two defaults are re-verified against `ollama.com/library` at the point of use — the academy never hardcodes unverified model names.

**CPU-only expectation:** a 3B Q4 model on a modern laptop CPU typically yields a few tokens to ~20 tokens/sec depending on hardware; labs are designed around this reality (short prompts, small contexts, `num_ctx` kept modest).

## 6. Repository conventions

- Chapters: `NN-NN-slug.md` (season-chapter). Notebooks: `lab-NN-NN-slug.ipynb`. Quizzes: `quiz-NN-NN.md`.
- Answer keys: `assessments/<season>/answer-keys/` — instructor material.
- Notebooks must run headlessly; Ollama-dependent sections degrade to skip/fixture paths.
- All code: Python 3.12+, full type annotations; TS strict mode; Rust edition 2024.

## 7. What you do NOT need

- No paid API keys for any core objective (external providers are optional extensions only).
- No GPU.
- No cluster access until Season 04 (local `kind`/`minikube` suffices).
- No prior TypeScript or Rust experience.
- No prior machine-learning background.
