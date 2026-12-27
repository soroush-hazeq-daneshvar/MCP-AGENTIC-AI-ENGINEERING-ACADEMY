"""infrastructure-agent — the Season 05 project of the MCP & Agentic AI
Engineering Academy.

A from-scratch agent (raw Python + the Ollama chat API + pydantic; **no
frameworks, no ``mcp`` SDK in the agent itself**) that operates the
Season 03/04 fleet servers through the Season 02 raw-JSON-RPC protocol.

The package layout, and the season concept each module implements:

======================  =====================================================
Module                  Season concept
======================  =====================================================
:mod:`.reasoner`        01-14 + 01 project: the model interface — the
                        scripted reasoner (the FakeOllamaClient pattern,
                        promoted) and the real ``POST /api/chat`` client.
:mod:`.bridge`          02-04 + 02-11: the raw-JSON-RPC MCP client —
                        per-request ``_meta``, ``server/discover``,
                        ``tools/list``, ``tools/call``; the STDIO transport.
:mod:`.tools`           02-05 + 01-14: the tool registry (the allowlist)
                        and the fleet tool wrappers over the bridge.
:mod:`.observer`        04-05: provenance marks, bounded results, the
                        structured-output passthrough.
:mod:`.safety`          04-05 + 04-08: the permission lattice, the
                        approval gate, the loop detector, the budget
                        policy, the escalation triggers.
:mod:`.audit`           04-08: the agent-side hash-chained audit trail.
:mod:`.runtime`         01-14 (the loop) + 04-12 (the budget): the
                        reason→act→observe runtime, the transcript, the
                        budget manager and its deflation strategies.
:mod:`.planning`        05-05 (Plan-and-Solve): the structured plan, the
                        planner, the executor, the replanner.
:mod:`.cli`             the operator surface: ``infrastructure-agent``.
======================  =====================================================

Every test is deterministic and offline: the scripted reasoner drives
the loop and an in-process fleet simulator speaks the Season 02 protocol
behind the bridge. The Ollama client is exercised only by the optional
live demo.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = [
    "__version__",
]
