# Season 05 Labs — Setup and Run Instructions

*MCP & Agentic AI Engineering Academy — Season 05: Agentic AI Fundamentals and Principles*

This is the verified setup for every lab in `labs/season-05/` (student
versions) and `labs/season-05/solutions/` (instructor material).

## 1. Prerequisites

- **Python 3.12+** (check: `python3 --version`). All labs assert this.
- **pydantic v2** (`pip install pydantic`).
- No Ollama required: every Season 05 lab runs on the **ScriptedReasoner**
  (the `FakeOllamaClient` pattern from Season 01) — fully offline and
  deterministic. Ollama is only needed for the optional live experiments
  in the season project.

## 2. One-time setup

```bash
cd <repo-root>
python3 -m venv .venv && source .venv/bin/activate
pip install pydantic pytest
```

There is **no SDK and no framework** in any Season 05 lab: no `mcp`
package, no LangChain, LangGraph, CrewAI, or OpenAI SDK. The fleet
bridge in the season project is raw JSON-RPC per Season 02.

## 3. Running a lab

Each notebook executes top-to-bottom in Jupyter, VS Code, or headless:

```bash
# in Jupyter
jupyter lab labs/season-05/lab-05-02-anatomy-of-an-agent.ipynb

# headless (the same execution the validation harness uses)
python -m json.tool labs/season-05/lab-05-02-anatomy-of-an-agent.ipynb > /dev/null  # sanity
```

Every code cell is deterministic: same inputs, same outputs, no network,
no randomness. The §14 "Automated Validation" cell at the end of each lab
prints its pass line only when every core assert holds.

## 4. Lab inventory (student versions)

| Lab | Notebook | Companion lesson |
|---|---|---|
| 05-02 | `lab-05-02-anatomy-of-an-agent.ipynb` | `seasons/season-05/lessons/05-02-anatomy-of-an-agent.md` |
| 05-03 | `lab-05-03-the-agent-loop.ipynb` | `seasons/season-05/lessons/05-03-the-agent-loop.md` |
| 05-04 | `lab-05-04-tool-selection-and-fan-out.ipynb` | `seasons/season-05/lessons/05-04-tool-selection-and-task-decomposition.md` |
| 05-05 | `lab-05-05-planning-react-and-plan-execute.ipynb` | `seasons/season-05/lessons/05-05-planning-react-and-plan-and-execute.md` |
| 05-06 | `lab-05-06-reflection-and-repair.ipynb` | `seasons/season-05/lessons/05-06-reflection-and-self-correction.md` |
| 05-07 | `lab-05-07-hitl-and-bounded-autonomy.ipynb` | `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` |
| 05-08 | `lab-05-08-agent-safety-and-reliability.ipynb` | `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md` |
| 05-09 | `lab-05-09-context-engineering.ipynb` | `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md` |

Chapters 05-01 and 05-10 have no dedicated notebook: they are covered
through the lesson exercises and the season project
(`seasons/season-05/season-project/infrastructure-agent/`).

## 5. Solutions

`labs/season-05/solutions/` is **instructor material**: each solution
notebook is the student notebook with the §13 exercise completed and
the §15 knowledge-check answers filled in. Do not read the solutions
before attempting the student version.

## 6. Troubleshooting

- **`ModuleNotFoundError: pydantic`** — activate the venv (`source
  .venv/bin/activate`) or `pip install pydantic`.
- **`ScriptExhausted` / `script exhausted`** — you modified a scripted
  scenario; the script is a fixed transcript, restore it from git.
- **AssertionError in §14** — your edits broke a core property; the
  assert messages name the invariant that failed. The fix is always in
  your code, never in the assert.
