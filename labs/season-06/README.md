# Season 06 Labs — Setup and Run Instructions

*MCP & Agentic AI Engineering Academy — Season 06: Advanced Agent Architectures*

This is the verified setup for every lab in `labs/season-06/` (student
versions) and `labs/season-06/solutions/` (instructor material).

## 1. Prerequisites

- **Python 3.12+** (check: `python3 --version`). All labs assert this.
- **pydantic v2** (`pip install pydantic`).
- No Ollama required: every Season 06 lab runs on **per-role
  ScriptedReasoners** (the Season 01/05 pattern, one scripted reasoner per
  agent) — fully offline and deterministic. Ollama is needed only for the
  season project's optional live mode.
- No MCP SDK, no A2A SDK, no agent framework: the season hand-rolls every
  protocol shape (the Season 02 method, applied at the inter-agent boundary).

## 2. One-time setup

```bash
cd <repo-root>
source .venv/bin/activate          # the Season 01 venv carries over
pip install pydantic pytest
```

## 3. Running a lab

Each notebook executes top-to-bottom in Jupyter, VS Code, or headless. Every
code cell is deterministic: same scripts, same seeds, same outputs — no
network, no randomness, no wall-clock dependencies (logical time is injected
where the contracts need time). The §14 "Automated Validation" cell at the
end of each lab prints its pass line only when every core assert holds.

## 4. Lab inventory (student versions)

| Lab | Notebook | Companion lesson |
|---|---|---|
| 06-02 | `lab-06-02-the-supervisor-pattern.ipynb` | `seasons/season-06/lessons/06-02-the-supervisor-pattern.md` |
| 06-03 | `lab-06-03-inter-agent-communication.ipynb` | `seasons/season-06/lessons/06-03-inter-agent-communication.md` |
| 06-04 | `lab-06-04-shared-state-and-the-blackboard.ipynb` | `seasons/season-06/lessons/06-04-shared-state-and-the-blackboard.md` |
| 06-05 | `lab-06-05-shared-servers-and-scope-isolation.ipynb` | `seasons/season-06/lessons/06-05-multi-agent-tool-use.md` |
| 06-06 | `lab-06-06-hierarchical-decomposition.ipynb` | `seasons/season-06/lessons/06-06-the-planning-layer-hierarchical-decomposition.md` |
| 06-07 | `lab-06-07-memory-systems.ipynb` | `seasons/season-06/lessons/06-07-memory-systems.md` |
| 06-08 | `lab-06-08-conflict-resolution-and-consensus.ipynb` | `seasons/season-06/lessons/06-08-conflict-resolution-and-consensus.md` |
| 06-09 | `lab-06-09-agent-evaluation.ipynb` | `seasons/season-06/lessons/06-09-agent-evaluation.md` |
| 06-10 | `lab-06-10-multi-agent-security.ipynb` | `seasons/season-06/lessons/06-10-multi-agent-security.md` |
| 06-11 | `lab-06-11-multi-agent-runtime.ipynb` | `seasons/season-06/lessons/06-11-building-the-multi-agent-runtime.md` |

**Chapters 06-01 and 06-12 have no notebook** — their material (the decision
and the doctrine) is exercised through the lesson exercises and the season
project (`seasons/season-06/season-project/fleet-response-team/`).

## 5. Solutions

`labs/season-06/solutions/` is **instructor material**: each solution
notebook is the student notebook with the §13 exercise completed and the §15
knowledge-check answers filled in. Do not read the solutions before
attempting the student version.

## 6. The scripted-reasoner pattern, at team scale

Each agent in a lab gets **its own** `ScriptedReasoner` with its own canned
script (the diagnostics scripts are the metrics/log turns; the remediation
scripts are the approval-and-restart turns). The *system's* behavior is the
product of the per-agent scripts plus the coordination code — deterministic
end to end, so the labs assert exact trees, exact schedules, and exact
retrieval lists.

## 7. Troubleshooting

- **`ModuleNotFoundError: pydantic`** — activate the venv (`source
  .venv/bin/activate`) or `pip install pydantic`.
- **`ScriptExhausted` / "script exhausted"** — you modified a scripted
  scenario; the scripts are fixed transcripts, restore them from git.
- **`Undeliverable: inbox is full`** — expected under the backpressure
  exercise (06-03): a full inbox is the *signal*, not a bug.
- **AssertionError in §14** — your edits broke a core property; the assert
  messages name the invariant. The fix is in your code, never in the assert.
- **Tests flake across runs** — a wall-clock or unseeded source leaked into
  a fixture; all time in Season 06 is injected (`clock_at`), all variation
  is seeded.
