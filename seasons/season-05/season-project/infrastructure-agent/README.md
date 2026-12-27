# The Infrastructure Agent — the Season 05 Project

A from-scratch agent (**no framework**) that operates the Season 03/04
fleet through a minimal raw-JSON-RPC MCP client, with the full control
stack: the permission lattice, the approval gate, the loop detector,
the budget manager, the audit chain, and the security battery.

## Architecture

```
  GOAL
   │
   ▼
┌─ AgentRuntime (the loop + the state store) ─────────────────────┐
│  ┌── PlanningEngine ──┐  (Plan-and-Execute; replan on drift)    │
│  └────────┬───────────┘                                         │
│           ▼  Reasoner (Ollama or ScriptedReasoner)               │
│           ▼  SafetyStack: LoopDetector + ActionGate (lattice)  │
│           ▼  ToolRegistry (allowlist + pydantic validation)      │
│           │      └── McpBridge (raw JSON-RPC, per-request _meta) │
│           │              └──► FleetSimulator / the real fleet   │
│           ▼  ObservationShaper (provenance + bounding + digest) │
│           ▼  BudgetManager (token accounting + deflation)       │
│           ▼  AuditChain (hash-chained, args-digest only)        │
└──────────────────────────────────────────────────────────────────┘
```

## The doctrine, operative

Every write requires **two independent controls**: the action-matched
scope (`fleet:admin`) **and** a recorded human approval — either blocks
alone. Read tools are scope-gated but approval-free. Every attempt,
approved or refused, lands in the hash-chained audit trail.

## Quickstart

```bash
make install && make test     # 24 tests, offline, deterministic
make demo                     # the control transcript (scripted)
```

## The component map (each module → the season concept)

| Module | The concept | The chapter |
|---|---|---|
| `reasoner.py` | The ScriptedReasoner (the offline substrate) + the OllamaReasoner | 05-02 |
| `tools.py` | The ToolRegistry: the allowlist + pydantic validation + the fleet wrappers | 05-04 |
| `bridge.py` | The raw-JSON-RPC MCP client (Season 02's protocol, hand-rolled) + the FleetSimulator | 05-10 |
| `observer.py` | The ObservationShaper: provenance marks + bounding | 05-02, 04-05 |
| `runtime.py` | The AgentRuntime loop + the BudgetManager + the transcript | 05-03, 05-09 |
| `planning.py` | The Plan-and-Execute pattern (structured plans via `format=<schema>`) | 05-05 |
| `safety.py` | The PermissionLattice + the ActionGate + the LoopDetector + the BudgetPolicy | 05-07, 05-08 |
| `audit.py` | The hash-chained AuditChain (04-08's schema, agent-side) | 05-03, 04-08 |
| `cli.py` | The CLI: `build_runtime` (the wiring) + the demo | 05-10 |

## Lesson ↔ project naming map

The lessons name the concepts; the project names the code. Two
differences to know before cross-reading:

| The lesson (05-03) says | The project (`runtime.py`) says |
|---|---|
| `GOAL_ACHIEVED` (the success terminal) | `GOAL_COMPLETE` |
| four termination conditions (05-03's core set) | seven: the four, plus `LOOP_DETECTED` (05-08), `BUDGET_EXHAUSTED` (05-09), and `ESCALATED` (05-07's abort-on-denied-write policy: when a gated write is refused and the run's policy says abort rather than feed the refusal back) |

The labs' in-notebook enums are per-lab teaching simplifications; the
project is the canonical implementation.

## The test suite

| File | What it proves |
|---|---|
| `test_loop.py` | The termination conditions (goal, cap, detector, human stop); the transcript; the audit chain |
| `test_tools.py` | The registry; the scope gate; the approval gate; the never-action; the repair loop |
| `test_bridge.py` | The raw-JSON-RPC protocol (discover, list, call); the `_meta` on every request; the isError path |
| `test_security.py` | The battery: injection → the gate; loops → the detector; unknown tools → the allowlist; the forensic query |

All tests use the ScriptedReasoner + the FleetSimulator (in-process,
framing-accurate) — deterministic, offline, zero network.

## Known limitations

- The FleetSimulator is the Season 03/04 fleet's *in-process stand-in*;
  the real servers (Season 03's projects) connect via StdioTransport.
- The OllamaReasoner is exercised only by the optional live demo.
- The approval gate's ledger is in-memory (the single-session form).
