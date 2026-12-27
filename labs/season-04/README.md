# Season 04 Labs — Setup and Run Instructions

*MCP & Agentic AI Engineering Academy — Season 04: Security, Identity, and Production Hardening*

This is the verified setup for every lab in `labs/season-04/` (student
versions) and `labs/season-04/solutions/` (instructor material).

## 1. Prerequisites

- **Python 3.12+** with the Season 03 environment (the MCP SDK
  `mcp` 2.4.0, `httpx`, `pydantic` v2, `pytest`).
- **Node 22+** (only for the cross-SDK checks in lesson 04-05's
  comparison exercises; all Python labs run without it).
- No Ollama required for the labs: the security batteries are driven
  by in-process clients and scripted fixtures — fully offline and
  deterministic. Ollama is needed only for the season project's
  optional live checks.

## 2. One-time setup

```bash
cd <repo-root>
source .venv/bin/activate          # the Season 01 venv carries over
pip install "mcp[cli]" pydantic httpx pytest
```

Season 04 adds **no framework** to the stack: the defense stack
(04-05's action boundary, 04-08's write gate, audit chain, and
governors) is raw Python around the Season 03 SDK servers.

## 3. Running a lab

Each notebook executes top-to-bottom in Jupyter, VS Code, or headless.
Every code cell is deterministic: in-process clients, scripted tokens,
no network, no randomness. The final "Automated Validation" cell in
each lab prints its pass line only when every core assert holds.

**Chapters 04-04, 04-09, and 04-11 have no notebook** — their material
(TLS edge, packaging, CI) is exercised through the lessons' exercises
and the season project.

## 4. Lab inventory (student versions)

| Lab | Notebook | Companion lesson |
|---|---|---|
| 04-01 | `lab-04-01-threat-modeling.ipynb` | `seasons/season-04/lessons/04-01-threat-modeling-for-mcp-services.md` |
| 04-02 | `lab-04-02-protected-resource-metadata-and-discovery.ipynb` | `seasons/season-04/lessons/04-02-oauth-21-and-protected-resource-metadata.md` |
| 04-03 | `lab-04-03-token-validation-and-scopes.ipynb` | `seasons/season-04/lessons/04-03-token-validation-scopes-identity-propagation.md` |
| 04-05 | `lab-04-05-injection-attack-and-defense.ipynb` | `seasons/season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md` |
| 04-06 | `lab-04-06-ssrf-and-confused-deputy.ipynb` | `seasons/season-04/lessons/04-06-ssrf-credential-exposure-confused-deputy.md` |
| 04-07 | `lab-04-07-sandboxed-tool-execution.ipynb` | `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md` |
| 04-08 | `lab-04-08-audit-and-rate-limiting.ipynb` | `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md` |
| 04-10 | `lab-04-10-kubernetes-deployment.ipynb` | `seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md` |
| 04-12 | `lab-04-12-observability.ipynb` | `seasons/season-04/lessons/04-12-observability.md` |

## 5. Solutions

`labs/season-04/solutions/` is **instructor material**: each solution
notebook is the student notebook with the exercise completed and the
knowledge-check answers filled in. Do not read the solutions before
attempting the student version.

## 6. Troubleshooting

- **`ModuleNotFoundError: mcp`** — activate the venv and
  `pip install "mcp[cli]"` (pinned `mcp` 2.4.0).
- **`ModuleNotFoundError: pydantic`/`httpx`** — `pip install pydantic httpx`.
- **AssertionError in the validation cell** — your edits broke a core
  property; the assert messages name the invariant that failed.
- **The OTel/MCP version clash** — if OpenTelemetry or MCP imports
  behave oddly after switching projects, run each notebook in a fresh
  kernel (the validator's subprocess-per-notebook isolation exists
  for exactly this reason).
