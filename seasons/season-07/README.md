# Season 07 — Distributed Agents & Trust Boundaries

*MCP & Agentic AI Engineering Academy — the distribution season*

**Status: complete** — produced, validated, reviewed, approved (2026-12-28).

Season 06 built the multi-agent system in-process
with every contract deliberately *protocol-shaped* — so the process boundary
would be a deployment change, not a redesign. Season 07 proves that claim:
the same envelopes, the same board, the same pool — across real process
boundaries and a (simulated, honestly stated) trust boundary. What the
boundary adds is the season: at-least-once delivery and dedupe, partial
failure and supervised processes, distributed state, opaque agents from
other owners, cross-trust authorization, the adversarial peer — and, in
policy space, audited learning. Same rule as every season: **no frameworks,
no brokers** — raw Python + pydantic + stdlib, offline and deterministic.

## The chapter arc

| Code | Chapter | Lesson file | Lab | Est. hours | Quiz |
|---|---|---|---|---|---|
| 07-01 | The Process Boundary: What Actually Breaks | `lessons/07-01-the-process-boundary.md` | — (exercises + project) | 5 | `quiz-07-01.md` |
| 07-02 | Transports: Pipes, Sockets, and Local HTTP | `lessons/07-02-transports.md` | `labs/season-07/lab-07-02-transports.ipynb` | 6 | `quiz-07-02.md` |
| 07-03 | Delivery Semantics: At-Least-Once + Dedupe | `lessons/07-03-delivery-semantics.md` | `labs/season-07/lab-07-03-delivery-semantics.ipynb` | 5 | `quiz-07-03.md` |
| 07-04 | Partial Failure and the Supervised Process | `lessons/07-04-partial-failure.md` | `labs/season-07/lab-07-04-partial-failure.ipynb` | 6 | `quiz-07-04.md` |
| 07-05 | Distributed State: The Board Across the Boundary | `lessons/07-05-distributed-state.md` | `labs/season-07/lab-07-05-distributed-state.ipynb` | 6 | `quiz-07-05.md` |
| 07-06 | The Multi-Process Runtime | `lessons/07-06-the-multi-process-runtime.md` | `labs/season-07/lab-07-06-multi-process-runtime.ipynb` | 6 | `quiz-07-06.md` |
| 07-07 | Trust Boundaries: Opaque Agents from Other Owners | `lessons/07-07-trust-boundaries.md` | `labs/season-07/lab-07-07-trust-boundaries.ipynb` | 6 | `quiz-07-07.md` |
| 07-08 | Cross-Trust Authorization | `lessons/07-08-cross-trust-authorization.md` | `labs/season-07/lab-07-08-cross-trust-authorization.ipynb` | 5 | `quiz-07-08.md` |
| 07-09 | The Adversarial Peer Battery | `lessons/07-09-the-adversarial-peer-battery.md` | `labs/season-07/lab-07-09-adversarial-peer-battery.ipynb` | 6 | `quiz-07-09.md` |
| 07-10 | Audited Learning: Trajectories into Better Agents | `lessons/07-10-audited-learning.md` | `labs/season-07/lab-07-10-audited-learning.ipynb` | 5 | `quiz-07-10.md` |
| 07-11 | The Distributed Team, End to End | `lessons/07-11-the-distributed-team-end-to-end.md` | `labs/season-07/lab-07-11-distributed-team.ipynb` | 7 | `quiz-07-11.md` |
| 07-12 | The Second Manifesto: Systems That Cross Boundaries | `lessons/07-12-the-second-manifesto.md` | — (exercises + project) | 4 | `quiz-07-12.md` |

Lesson files are relative to `seasons/season-07/`; labs are relative to the repository root. All quizzes live in `assessments/season-07/quizzes/`. **Chapters 07-01 and 07-12 have no notebook** — their material is exercised through the lesson exercises and the season project.

## The through-line

**The boundary is the lesson.** Season 06's contracts were built
protocol-shaped from day one (IDs, correlation, digests, no heap-sharing) —
this season pays out that design: every seam crosses a process, and the
seams *hold*. What the boundary teaches: idempotence is a design, not a
feature (at-least-once + dedupe); crash is a normal input (the supervised
process lifecycle); trust is a protocol, not a feeling (verified cards,
per-party scopes, proof-carrying claims); and learning is a *versioned,
eval-gated, auditable* change — in policy space, with the doctrine stated:
**un-audited training is unauditable decision-making**.

The verified sources: the MCP 2026-07-28 transports (stdio framing, the
Streamable HTTP shape, the header-mirror layer, the DNS-rebinding defense —
all fetched 2026-12-28), the A2A enterprise auth model (credentials in
headers, never payloads; skill-based scopes; least privilege), the trust/
attestation papers (proof-carrying messages, delegation ancestry, context
lineage — resolved via the arXiv API 2026-12-28), the trajectory-learning
lineage (AgentBank, FireAct, curation, and the no-fine-tuning strategies
paper that licenses the season's scope), and the canonical classics
(Lamport 1978, the Byzantine Generals 1982) as lineage citations. Framework
docs are never authority; the wrong-ID catches continue in
`references/official-sources.md`.

## The season project

**The Fleet Incident Response Team v2 — Distributed**
(`season-project/fleet-team-distributed/`): the Season 06 team redeployed
— supervisor, diagnostics, remediation, reporting each in its own process
(pipes), plus one *external* diagnostics agent ("vendor-diagnostics", a
different owner — our own process playing the role honestly, with its own
token, Agent Card, and reduced scopes) reached over loopback HTTP across a
simulated trust boundary. The carried-over control stack, extended:
idempotent handlers + dedupe, the heartbeat/restart lifecycle, the
epoch-based cross-process board, merged-and-verified audit chains, and the
adversarial battery (the replay attack, the poison replay, the lying remote
agent, the overclaiming card, the split-brain fleet). The eval harness v2
adds the distribution metrics (delivery retries, dedupe hits, heartbeat
gaps, chain-merge disagreements = 0). All offline, deterministic, local.

## Environment setup (summary)

Season 01's Python 3.12 environment carries over; **nothing new to
install**. The transports are stdlib (subprocess pipes, loopback TCP/HTTP);
no broker, no cloud, no SDK. Labs default to the per-process scripted
reasoners; every multi-process test is seeded and reproducible.

**Full, verified setup instructions: [`labs/season-07/README.md`](../../labs/season-07/README.md).** Set the environment up before starting 07-01.

## Season completion criteria

1. **All 12 lessons read** — including the labs' prerequisite reading.
2. **All 10 labs executed** — every notebook run top-to-bottom with real outputs.
3. **Season project built**: the distributed team runs its scenarios end-to-end across processes and the trust boundary; the adversarial battery (replay, poison replay, the lying peer, the overclaiming card, split-brain) passes offline and deterministically; the eval's verdict on the baseline is SHIP or TUNE.
4. **Quizzes: ≥ 80% average** across `quiz-07-01.md` … `quiz-07-12.md`.
5. **Season exam: ≥ 80%.**

Progression to Season 08 is gated on these criteria.

## Assessment policy

Assessments live in [`assessments/season-07/`](../../assessments/season-07/): per-chapter quizzes, the season exam, practicals, and rubrics. Answer keys are instructor material in `answer-keys/` and never ship in student files.
