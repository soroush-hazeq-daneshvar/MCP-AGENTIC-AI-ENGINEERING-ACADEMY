# Season 07 Labs — Setup and Run Instructions

*MCP & Agentic AI Engineering Academy — Season 07: Distributed Agents & Trust Boundaries*

This is the verified setup for every lab in `labs/season-07/` (student
versions) and `labs/season-07/solutions/` (instructor material).

## 1. Prerequisites

- **Python 3.12+** (check: `python3 --version`). All labs assert this.
- **pydantic v2** (`pip install pydantic`).
- Nothing else: the transports are **stdlib only** (subprocess pipes,
  loopback TCP/HTTP on fixed ports) — no broker, no cloud, no SDK, no
  Ollama (the per-process ScriptedReasoners carry every scenario).
- The labs spawn real subprocesses: your OS must allow local process
  creation and loopback sockets (any dev machine does).

## 2. One-time setup

```bash
cd <repo-root>
source .venv/bin/activate          # the Season 01 venv carries over
pip install pydantic pytest
```

## 3. Running a lab

Each notebook executes top-to-bottom in Jupyter, VS Code, or headless.
Every multi-process scenario is **seeded and causally asserted**: the
tests assert what the links order (the records' story), never what the
clock says. The §14 validation cell prints its pass line only when every
core assert holds.

**The honest note:** the "vendor" agent in the trust-boundary labs is
**our own process playing another owner** — the machinery (the card, the
token, the pricing, the elevation) is real; the adversary is controlled
and scripted. Every lab that touches it says so.

## 4. Lab inventory (student versions)

| Lab | Notebook | Companion lesson |
|---|---|---|
| 07-02 | `lab-07-02-transports.ipynb` | `seasons/season-07/lessons/07-02-transports.md` |
| 07-03 | `lab-07-03-delivery-semantics.ipynb` | `seasons/season-07/lessons/07-03-delivery-semantics.md` |
| 07-04 | `lab-07-04-partial-failure.ipynb` | `seasons/season-07/lessons/07-04-partial-failure.md` |
| 07-05 | `lab-07-05-distributed-state.ipynb` | `seasons/season-07/lessons/07-05-distributed-state.md` |
| 07-06 | `lab-07-06-multi-process-runtime.ipynb` | `seasons/season-07/lessons/07-06-the-multi-process-runtime.md` |
| 07-07 | `lab-07-07-trust-boundaries.ipynb` | `seasons/season-07/lessons/07-07-trust-boundaries.md` |
| 07-08 | `lab-07-08-cross-trust-authorization.ipynb` | `seasons/season-07/lessons/07-08-cross-trust-authorization.md` |
| 07-09 | `lab-07-09-adversarial-peer-battery.ipynb` | `seasons/season-07/lessons/07-09-the-adversarial-peer-battery.md` |
| 07-10 | `lab-07-10-audited-learning.ipynb` | `seasons/season-07/lessons/07-10-audited-learning.md` |
| 07-11 | `lab-07-11-distributed-team.ipynb` | `seasons/season-07/lessons/07-11-the-distributed-team-end-to-end.md` |

**Chapters 07-01 and 07-12 have no notebook** — the boundary audit and
the doctrine are exercised through the lesson exercises and the season
project (`seasons/season-07/season-project/fleet-team-distributed/`).

## 5. Solutions

`labs/season-07/solutions/` is **instructor material**: each solution
notebook completes the §13 exercise and carries the §15 answers. Do not
read the solutions before attempting the student version.

## 6. Troubleshooting

- **`ModuleNotFoundError: pydantic`** — activate the venv or install.
- **Port conflicts** ("address already in use") — a previous lab's
  loopback server did not shut down: `lsof -ti :7301 | xargs kill` (the
  ports are fixed by the determinism contract; the cleanup is the one
  manual step).
- **A child process lingering** — the ladder's last resort (SIGKILL) is
  exercised in 07-04; a lingering fixture child is safe to kill.
- **AssertionError in §14** — your edits broke a core property; the
  assert messages name the invariant. The fix is in your code, never in
  the assert.
- **Flaky-looking reruns** — a seeded dependency is missing: check that
  the lab's seed cell ran (the season's scenarios are causal-asserted;
  flakiness is a fixture bug, not weather).
