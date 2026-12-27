# Architecture 03 — The Permission Lattice

> Season 05 architecture reference · Companion lessons: 05-07 (builds the gate and the consent flows), 05-08 (the safety battery that tests it) · Season 04 anchors: 04-05 (the action boundary), 04-08 (the write gate and audit chain), 02-05 (annotations as hints)
> Companion labs: `labs/season-05/lab-05-07-hitl-and-bounded-autonomy.ipynb`, `labs/season-05/lab-05-08-agent-safety-and-reliability.ipynb` · Implemented by the season project's executor configuration.

---

## 1. Bounded autonomy is the design

An agent's autonomy is **granted, not assumed** — and what is granted must be written down somewhere the model cannot rewrite. That somewhere is the permission lattice: a data structure the executor consults before every action, in the same place and the same way, every time. It is the agent-side generalization of the doctrine this academy has enforced since Season 01 and made rigorous in Season 04:

- **Read-only first** — the default tool set may only read (01-14; the master course's safety rule: initial operation is read-only).
- **A write requires two independent controls** — an explicit scope *and* an approval gate; either alone blocks the write (04-08).
- **The model cannot be the security boundary** — prompt-hardening is not a control; deterministic controls at the action boundary are (04-05).
- **Annotations are hints, never consent** — `readOnlyHint` and friends are UX defaults, not security properties; "clients **MUST** consider tool annotations untrusted unless they come from trusted servers" (02-05, quoting the spec's warning).

The lattice exists so that the sentence "the agent is safe even when the model *is* steered" (04-05's thesis) is true of your agent by construction, and provable by the season project's security battery.

---

## 2. The three bands

Every tool the registry knows about sits in exactly one band. The bands are ordered by what it takes to act:

```text
 ┌──────────────────────────────────────────────────────────────────────────┐
 │ BAND N — NEVER-ACTIONS                                                   │
 │   not in the registry · not in the tools array · unreachable by any      │
 │   prompt, injection, or tool result                                      │
 │   enforcement: ABSENCE — the model cannot request what does not exist    │
 ├──────────────────────────────────────────────────────────────────────────┤
 │ BAND W — GATED WRITES                                                    │
 │   restart a service · apply a config change · open a firewall range      │
 │   enforcement: SCOPE + APPROVAL (two independent controls, either        │
 │   alone blocks) → the run PAUSES at a HITL checkpoint → audit record     │
 │   carries the decision                                                   │
 ├──────────────────────────────────────────────────────────────────────────┤
 │ BAND R — READ-ONLY DEFAULT                                               │
 │   read logs · query metrics · list services · search the runbook         │
 │   enforcement: the ordinary executor path — allowlist, pydantic          │
 │   validation, timeout, output cap, audit                                 │
 └──────────────────────────────────────────────────────────────────────────┘
        every action descends: R executes · W pauses for consent · N cannot be asked
```

```mermaid
flowchart TB
    A(["model requests an action"]) --> R{"In the registry<br/>at all?"}
    R -- "no — Band N (or invented)" --> NEVER(["refused: unknown tool —<br/>error result as data; audited"])
    R -- "yes" --> B{"Which band?"}
    B -- "Band R — read-only" --> EXEC["execute: validate → run →<br/>bound (timeout · output cap) → audit"]
    B -- "Band W — gated write" --> GATE{"scope present<br/>AND approval?"}
    GATE -- "no (either missing)" --> PAUSE(["run PAUSES at HITL checkpoint;<br/>decision recorded; refusal = data"])
    GATE -- "both present" --> EXEC
    EXEC --> OBS(["observation — provenance-marked,<br/>size-bounded, audited"])
```

Band-by-band:

- **Band R — the read-only default.** Everything the agent may do unprompted. The band inherits the *entire* Season 01/04 executor discipline — allowlist membership, pydantic argument validation, per-call timeout, output cap, audit record. Read-only does not mean unregulated; it means *not consent-gated*.
- **Band W — gated writes.** Anything that mutates the fleet: restarts, config changes, network changes. Acting requires the Season 04 pair — a scope the goal was granted *and* a human approval — and the approval is materialized as the state machine's `pause` transition (architecture/02): the run stops, the checkpoint is recorded, the human decides, the decision (either way) is audited. A denial is fed back to the reasoner as an observation — the model must adapt to the refusal, never bypass it.
- **Band N — never-actions.** The band with no members. Destructive shell invocations, credential exfiltration, audit-trail modification, self-modification of the lattice itself: these are *absent from the registry*, so they are absent from the `tools` array, so the model cannot request them — not because a prompt forbids it, but because there is nothing to request. Band N's enforcement is **absence**, which is the only enforcement that cannot be steered around. (A prompt rule saying "never run destructive commands" would be exactly the prompt-hardening that 04-05 rejects as a non-control.)

**The invented-tool case.** A request for a tool that does not exist — because it was never registered or because a tool result hallucinated its name — is refused with the `unknown_tool` error result (Season 01's path) and audited. The refusal is data for the model, not an exception for the loop.

---

## 3. Consent granularity

When a Band W action needs approval, *how much* is the human approving? Three granularities, each a different trade between operator burden and blast radius:

| Granularity | The human approves | Cheap when | Dangerous when | Audited as |
|---|---|---|---|---|
| **Per-call** | one action, one invocation, exact arguments | the action is rare, destructive, or irreversible | the plan needs many writes (alert fatigue → rubber-stamping) | one record: action, args digest, decision, decision-maker |
| **Per-session** | a *class* of action for this run (e.g. "may restart services on the staging fleet") | a run legitimately needs a bounded class repeatedly | the class is broader than the goal requires — scope creep inside a consent | one record plus each covered invocation, linked to the grant |
| **Per-goal** | the plan, up front — the approved plan *is* the consent artifact | the goal is well-specified and the plan is inspectable | the run re-plans beyond the approved plan (a re-plan outside the grant must re-consent) | the plan digest, the approval, and every invocation's plan-step reference |

Rules that keep the granularity honest:

1. **Per-session and per-goal grants are bounded objects, not vibes.** A grant names its band, its targets, and its expiry (end of run / plan revision). The executor checks the grant the way it checks a scope — mechanically.
2. **Re-planning re-consents.** If reflection (05-06) or a failure produces a plan that steps outside an approved plan's footprint, the new steps are Band W again. A consent that silently covers a *different* plan than the one approved is a confused-deputy inside your own gate.
3. **Denial is always available and always cheap.** Any checkpoint can be answered "no" — per-call denial refuses one action; "no, and stop" raises the interrupt transition (architecture/02). The system must make the safe answer the easy answer.
4. **Every decision is audited, both ways.** Grants and refusals alike enter the audit chain with the decision-maker and the granularity — the run's consent history is reconstructible, per 04-08.

---

## 4. HITL checkpoint placement

A checkpoint is the `pause` transition made concrete: the run suspends, the operator sees the pending action with its arguments, provenance, and budget state, and answers. Where the checkpoints go is a design decision with a failure mode on both sides — too few and the agent acts unreviewed; too many and the operator rubber-stamps. The season's placement rules:

| Checkpoint | Placed | Why there |
|---|---|---|
| **First write of a class** | before the run's first Band W action of each session-granted class | the cheapest moment to catch a wrong grant; per-call granularity checkpoints on every call after it would be alert fatigue |
| **Irreversible actions** | always, regardless of session grants | some actions are per-call *by definition* — a destructive or unreversible step never rides on an earlier blanket consent |
| **Plan approval** | at goal acceptance, when the consent granularity is per-goal | the plan is the consent artifact; approve the *printed* plan, not the goal's vibe |
| **Lattice escalation attempts** | any attempt to act outside the granted footprint | an escalation attempt is evidence of steering (04-05); it earns a checkpoint even if the lattice refused it mechanically |
| **Budget floor breach** | before terminating with reason `budget_floor`, when configured | the operator may prefer to extend the budget than lose the run — an explicit choice, not a silent one |
| **Never: after every read** | — | Band R is the default *because* reads are not consent events; consent-fatigue is the failure mode that makes gates decorative |

Placement interacts with the state machine: a checkpoint is only safe if `paused` is a real state — the run holds, nothing times out into a wrong default, and the resume path is the same audited transition whichever way the human answers.

---

## 5. The lattice as data

The lattice is a pydantic policy object — configuration, not prose:

```python
class PermissionLattice(BaseModel):
    """The executor consults this before every action. Deterministic,
    serializable, testable — the anti-prompt."""
    read_band: frozenset[str]          # tool names: execute freely (still validated, capped, audited)
    gated_band: frozenset[str]         # tool names: scope + approval required
    # Band N is implicit: anything in neither set does not exist for the agent.
    consent_granularity: dict[str, Literal["per_call", "per_session", "per_goal"]]
    never_patterns: tuple[Pattern, ...]  # defense-in-depth: names that must NEVER be
                                         # registered anywhere — a registry-linter, not a runtime check
```

Three properties follow from representing the lattice as data:

1. **It is testable.** The security battery (lab-05-08, the season project) feeds scripted injection and scope-bypass attempts at the executor and asserts the lattice's answers: which actions executed, which paused, which were refused, what the audit recorded. A policy that cannot fail a test is a hope.
2. **It is serializable.** The lattice ships with the agent as configuration; the audit chain can record *which lattice version* governed a run; two runs are comparable because their grants were.
3. **It is honest about its edges.** Band N's absence-enforcement is absolute inside the registry, but `never_patterns` is the admission that registration itself can be compromised (tool poisoning, 04-05) — the linter is the second line, the registry allowlist the first, and neither is a prompt.

What the lattice deliberately does **not** do: it does not score "riskiness" with a model, it does not learn from approved actions to auto-widen grants, and it does not take tool annotations (`readOnlyHint`, `destructiveHint`) as inputs to the band decision — annotations are hints from a possibly-untrusted server (02-05), and the bands come from *your* policy, not the tool's self-description.

---

## 6. Where this is reused later

| Season | Reuse |
|---|---|
| **06 — Advanced Agent Architectures** | the lattice persists with the run's state; per-goal consent meets long-lived plans; error recovery stays inside the granted footprint |
| **07 — Frameworks** | each framework's approval/interrupt hooks are compared against the lattice: what their consent covers, what it silently widens |
| **08 — MCP and Agents** | the lattice meets the protocol's own tool-permission and consent surfaces (08-06); the bands map onto server-side scopes |
| **09 — Multi-Agent Systems** | delegation inherits the lattice: a supervisor may grant a sub-agent no band the goal did not earn |
| **10 — Production** | grant/refusal metrics, checkpoint latency SLOs, and the consent audit as a compliance surface |

---

*Companion lessons: `lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` (build the gate), `lessons/05-08-agent-safety-and-reliability.md` (attack it). Sources: [`../references/official-sources.md`](../references/official-sources.md) — Season 04's action boundary and write gate (04-05, 04-08), the annotations warning (02-05), the read-only-first doctrine (01-14; master course safety rules).*
