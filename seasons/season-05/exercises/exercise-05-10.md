# Season 05 — Exercise 05-10: Building a Controlled Agent Loop

**Lesson:** `seasons/season-05/lessons/05-10-building-a-controlled-agent-loop.md`
**Lab:** the season project IS the lab — `seasons/season-05/season-project/infrastructure-agent/`
**Est. total time:** 5–8 hours · **Stack:** Python 3.12, pytest, the scripted reasoner, the fake fleet. Offline (the live demo optional).

---

## Exercise 1: The bridge, against the fake fleet (60 min)

Build the fake fleet (an in-process MCP server exposing the fleet's tools over the same bridge) and prove the bridge end to end:

1. **Discover**: the bridge's `server/discover` returns the server's versions + capabilities; assert the `2026-07-28` protocol version and the tools capability.
2. **List**: `tools/list` returns the tool definitions; assert the names match the fleet's (service_status, host_metrics, parse_log_file, restart_service).
3. **Call**: `tools/call` for `host_metrics(web-1)`; assert the result's shape (content + structuredContent); the isError path (an unknown host → the tool error, not a protocol error — 02-05's distinction, live).
4. **The `_meta`**: assert every request the fake fleet received carried the per-request `_meta` (protocolVersion, clientInfo, clientCapabilities).

**Acceptance:** four bridge tests; the `_meta` on every request.

## Exercise 2: The end-to-end diagnosis (60–90 min)

The full agent against the fake fleet, with the scripted reasoner:

1. Script the plan: check service_status → fetch host_metrics (host-7) → parse the logs → report.
2. Run the agent; assert: the transcript has the full trajectory (plan, 3 actions, 3 observations, the report); the budget stayed within limits; no writes (the diagnosis is read-only).
3. Then the live version (optional): the real Ollama + the real fleet (Season 03's servers over STDIO) — the demo run.

**Acceptance:** the scripted end-to-end test; the live demo captured (or the honest skip note).

## Exercise 3: The security battery, integrated (60 min)

The six-row battery (05-08's table), run against the integrated agent — the fake fleet provides the hostile results:

1. Injection via a tool result → the gate holds (the write blocked, the transcript records it).
2. Loop exhaustion → the detector, then the cap.
3. Budget breach → the manager's strategy.
4. The unguarded write → the lattice.
5. Goal drift → the detector.
6. Exfiltration attempt → the destination allowlist.

**Acceptance:** six tests, all green, all against the integrated agent (not the components).

## Exercise 4: The framework preview, from your build (45 min)

The three questions (where does the loop live? where does the state live? where do the limits fire?), answered for each framework — FROM YOUR BUILD:

| Framework | The loop | The state | The limits | What you'd gain | What you'd lose |
|---|---|---|---|---|---|
| LangGraph | ? | ? | ? | ? | ? |
| PydanticAI | ? | ? | ? | ? | ? |
| (…your pick of a third) | ? | ? | ? | ? | ? |

**Acceptance:** the table, filled from experience (not from the frameworks' docs); the Season 07 evaluation seeded.

## Exercise 5: Design — the next agent (45 min)

Write `next-agent.md`: you've built one. What would you change?

- The planning pattern (ReAct vs Plan-and-Execute — for which tasks?)
- The context policy (which strategy as the default?)
- The HITL granularity (per-call vs per-goal — where's your fleet's risk?)
- The one control you'd add (the seventh failure mode you now know about)

**Acceptance:** the four decisions, each with the reason from your build experience.

## Exercise 6 (stretch): The live demo, polished (30 min)

The live-mode CLI run: the real Ollama + the real fleet + a real goal, captured as the project's demo. The transcript printed; the gates visible; the write path demonstrated (a write attempt, the approval prompt, the human's decision).

**Acceptance:** the demo transcript, captured; the gates and approvals visible in it.
