# Architecture 02 — The Agent Loop as a State Machine

> Season 05 architecture reference · Companion lessons: 05-03 (builds this machine), 05-07 (the paused state and its gates) · Season 01 anchor: [`../../season-01/architecture/05-tool-call-loop.md`](../../season-01/architecture/05-tool-call-loop.md) (termination conditions)
> Companion labs: `labs/season-05/lab-05-03-the-agent-loop.ipynb` · Implemented by the season project's runtime.

---

## 1. Why a state machine

The Season 01 loop was a `for` loop with a `raise` at the end. That was honest for a read-only assistant with one user watching. An agent that pauses for consent, records an audit chain, and can be stopped mid-run needs its control flow to be *inspectable*: which state is this run in, how did it get here, what is allowed next, and why did it stop. A state machine answers those questions by construction — and, just as important for this season, it makes every transition an **event the observer can record**.

The machine is deliberately small: five states, seven named transitions, four terminal conditions. Every agent framework's execution engine is an opinion about exactly this machine — which states it exposes, which transitions it hides inside callbacks, which terminal conditions it turns into exceptions. Build it once, by hand, and the frameworks become readable.

---

## 2. The states

| State | Meaning | Who may be running |
|---|---|---|
| **running** | the normal cycle: reason → act → observe → repeat | the loop; exactly one cycle in flight |
| **paused** | parked at a designed checkpoint — a HITL consent gate (architecture/03); nothing executes until the human answers | nobody; the run is suspended, not cancelled |
| **interrupted** | an external stop signal (operator abort, `SIGINT`, supervisor cancel) arrived mid-run; the runtime unwinds to a safe point — in-flight tool calls are awaited or cancelled per their own policy, the partial transcript is sealed | the runtime's unwind path only |
| **done** | terminal, success: a validated final answer (or a graceful human-requested stop with a partial report) | — |
| **failed** | terminal, unsuccessful: cap exhausted, unrecoverable failure, or a failed unwind | — |

Two distinctions carry the whole design:

- **Paused ≠ interrupted.** `paused` is a *designed* wait at a checkpoint the runtime itself raised; `interrupted` is an *external* signal at an arbitrary point. Consent flows live in `paused`; aborts live in `interrupted`.
- **Terminal states carry reasons.** `done` and `failed` are never bare — the `RunResult` records which of the four terminal conditions fired (§4). A run that stops without a stated reason is a bug, not an outcome.

---

## 3. The transitions

Seven transitions, each named, each recorded by the observer:

| Transition | From → To | Guard (what must hold) | Effect |
|---|---|---|---|
| **reason** | running → running | budget floor satisfied; window assembled | the reasoner is called; the turn is classified: tool calls, or final answer |
| **act** | running → running | the turn requested actions; each action passes the permission lattice (architecture/03) | the executor runs the action; gated writes raise **pause** instead |
| **observe** | running → running | the observation exists (success or structured failure) | the result — provenance-marked, size-bounded — enters the transcript; reflection may consume it (05-06) |
| **pause** | running → paused | a gated action requires consent | the HITL checkpoint is recorded; the run waits |
| **resume** | paused → running | consent granted (or denied-as-observation) | granted → the action executes; denied → the refusal is recorded as the action's observation and the loop continues |
| **interrupt** | running/paused → interrupted | an external stop signal | the runtime unwinds to a safe point and seals the transcript |
| **terminate** | running/interrupted → done \| failed | one of the four terminal conditions | the `RunResult` is emitted with its terminal reason; the audit chain is closed |

The cycle at rest is `reason → act → observe → reason → …`. Failures inside `act` and `observe` — invalid arguments, tool errors, timeouts — are **not transitions at all**: they are data fed back to the reasoner on the next round, exactly as Season 01 decided (`season-01/architecture/05-tool-call-loop.md`, "error messages are data for the model, not control-flow exceptions in the loop"). Only the four terminal conditions move the machine to a terminal state.

---

## 4. The termination conditions

A loop without explicit termination conditions is an outage generator. Season 01 had four; the agent adds the one Season 01 could not express — the human:

| # | Condition | Terminal state | What the `RunResult` carries |
|---|---|---|---|
| 1 | **goal** — the reasoner produces a final answer that validates against the structured-output schema | `done` | the validated answer, the full transcript reference, rounds used, tokens spent |
| 2 | **cap** — the iteration cap or the context-budget floor is breached | `failed` | the best partial answer *and the reason* (`iteration_cap` / `budget_floor`), never silently |
| 3 | **failure** — unrecoverable: the reasoner transport is dead after bounded retries, or the response violates the protocol contract | `failed` | the diagnosable error, the retry count, the transcript reference |
| 4 | **human stop** — the operator interrupts, or denies consent and demands a stop at a checkpoint | `done` (graceful stop) | the partial report, the stop point, the consent record that triggered it |

Design rules, inherited and extended from Season 01:

- **Caps fail loudly.** A cap breach is a *reported* terminal condition with the partial work attached — not an exception swallowed into a log line, and not a silent truncation of the run's story.
- **Budget exhaustion is a termination condition, not a truncation event.** The budget manager (architecture/04) may evict to fit a round; when even the floor does not fit, the run terminates with reason `budget_floor`. Silent degradation below the floor is the failure mode this rule exists to prevent.
- **Human stop is graceful by default.** The transcript is sealed, the partial report is emitted, the audit chain records who stopped what and where. Only a failed unwind lands in `failed`.
- **Everything else is feedback.** The machine must be *hard* to stop by accident and *easy* to stop on purpose — and both stops must be visible.

---

## 5. The state diagram

```text
                       ┌────────────────────────────────────────────────┐
                       │                    RUNNING                     │
                       │        reason ──▶ act ──▶ observe ──┐          │
                       │             ▲                       │          │
                       │             └───────────────────────┘          │
                       └──┬─────────┬──────────┬───────────┬────────────┘
          gated action    │         │ goal     │ cap /     │ external stop
          needs consent   │         │ reached  │ failure   │ (operator, signal)
                          ▼         │          ▼           ▼
                    ┌──────────┐    │    ┌────────┐   ┌─────────────┐
                    │  PAUSED  │    │    │ FAILED │   │ INTERRUPTED │
                    └─┬─────┬──┘    │    └────────┘   └──┬───────┬──┘
          consent      │     │      │      ▲             │       │
          granted ─────┘     │      │      │ unwind      │       │
          → resume (act)     │      │      │ failed      │       │
                    consent  │      │      │             │       │
                    denied → ├─────┘      │             │       │
                    resume   │            │             │       │
                    (refusal │            │             │       │
                    = data)  │            │             │       │
                    operator │            │             │       │
                    stops ───┼────────────┼─────────────┘       │
                             │            │                     │
                             ▼            ▼                     ▼
                          ┌───────────────────────┐   ┌────────────────────┐
                          │         DONE          │   │       FAILED       │
                          │ goal · graceful stop  │   │ cap · failure ·    │
                          └───────────────────────┘   │ failed unwind      │
                                                      └────────────────────┘
```

```mermaid
stateDiagram-v2
    [*] --> running
    running --> running: reason / act / observe
    running --> paused: pause — gated action needs consent
    paused --> running: resume — consent granted (act) or denied (refusal as data)
    running --> done: goal — validated final answer
    running --> failed: cap — iteration cap or budget floor
    running --> failed: failure — unrecoverable error
    running --> interrupted: interrupt — external stop signal
    paused --> interrupted: interrupt — operator stops at the checkpoint
    interrupted --> done: graceful stop — partial report, transcript sealed
    interrupted --> failed: unwind failed
    done --> [*]
    failed --> [*]
```

---

## 6. The transcript as a first-class artifact

The transcript is the machine's flight recorder: the ordered, append-only record of every state transition, every message as it entered the history, every consent decision, every budget event, every tool outcome, and the terminal reason. It is produced by the observer (architecture/01 §2.4) and it is *not* the same thing as the context the reasoner sees (architecture/04 §3) — the distinction is load-bearing:

- **The transcript is complete; the context is selective.** The transcript holds everything that happened; the window holds what fits. Reflection (05-06) can revisit rounds the context no longer contains *because* the transcript kept them.
- **The transcript is append-only.** Season 04's audit doctrine (04-08) applies inside the agent: the run cannot edit its own history; records are hash-chainable; the terminal reason closes the chain.
- **The transcript is the audit trail's source.** The action-level audit records (who/what/digest/status/duration) are projections of it — the same events, viewed at the action boundary.
- **The transcript is the debugging surface.** "Why did the agent do that?" is answered by replaying transitions, not by guessing about prompts. An observed system is a debuggable agent — Season 04's 04-12 lesson pointed here.
- **The transcript is the resumability substrate.** Season 06's durable execution persists exactly this artifact; nothing in the state machine's design needs to change to support it, which is the test of a good seam.

Practical consequence for the labs: because the scripted reasoner drives the machine deterministically, the transcript is also the *assertion surface* — labs assert on recorded transitions and terminal reasons, not on model behavior.

---

## 7. Where this is reused later

| Season | Reuse |
|---|---|
| **06 — Advanced Agent Architectures** | the machine persists across process restarts (durable execution); `paused` survives restarts as a pending checkpoint; graph-based execution generalizes the transition table |
| **07 — Frameworks** | every framework's engine is compared against this table: which transitions it exposes, which terminal conditions it renames into exceptions |
| **08 — MCP and Agents** | the act transition's executor seam becomes MCP `tools/call`; consent semantics meet the spec's own tool-permission surfaces |
| **09 — Multi-Agent Systems** | one agent's `done`/`failed` is another agent's observation; terminal reasons cross agent boundaries as data |
| **10 — Production** | transitions and terminal reasons become metrics and alerts; `failed: cap` budgets are capacity-planning inputs |

---

*Companion lessons: `lessons/05-03-the-agent-loop.md` (build it), `lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` (the paused state's gates). Sources: [`../references/official-sources.md`](../references/official-sources.md) — Season 01's termination conditions and error-feedback doctrine, Season 04's audit doctrine, and the season project's runtime implementation.*
