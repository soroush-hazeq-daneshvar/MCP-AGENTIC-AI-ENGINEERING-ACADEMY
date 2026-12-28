# Season 07 — Official Sources

> Season 07 reference · Verification date: **2026-12-28** · Protocols verified directly: the **MCP 2026-07-28 transports** (stdio, Streamable HTTP) and the **A2A v1.0 enterprise page** · Papers verified on **arXiv, 2026-12-28** (via the official export API — identifiers, titles, authorships, and abstracts confirmed) · SDK pin: **none** — the season uses no SDK, no broker, no framework · The honest note: the season's "vendor" is our own process playing another owner — the machinery is real; the adversary is controlled

## 1. Verification protocol

- **The transports were fetched and read in full on 2026-12-28**: the stdio page (the framing, the lifecycle, the discover probe) and the Streamable HTTP page (the POST shape, the security floor, the header-mirror layer). Every transport claim in Season 07 traces to a row in §2.
- **The A2A enterprise page was fetched and read in full on 2026-12-28**: the TLS mandate, the header-carried credentials, the card's `security` field, the per-skill scopes, the gatekeeper duty. Every trust claim traces to §2.
- **The papers were verified via the arXiv export API on 2026-12-28**, with abstracts read for the core set. During verification, six candidate IDs were **rejected** (§4) — the papers at those IDs did not match the expected titles. **Never cite an arXiv identifier without resolving it.**
- **"Verified" markers**: **(spec)** — fetched from modelcontextprotocol.io, 2026-12-28; **(a2a)** — fetched from a2a-protocol.org, 2026-12-28; **(arxiv)** — resolved via the export API, 2026-12-28; **(canonical)** — a classic cited for lineage only (no live fetch; standard bibliographic knowledge).
- The season's code verifies against nothing outside this sheet and the Season 01–06 anchors. **No framework's documentation is ever cited as authority.**

## 2. The protocols

| Source | URL | What Season 07 uses it for | Verified |
|---|---|---|---|
| MCP spec 2026-07-28 — stdio | https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio | **T1** the framing (newline-delimited, no embedded newlines, stderr as diagnostics); **T2** the shutdown ladder (EOF → wait → SIGTERM → SIGKILL), the restart rule ("in-flight lost, retried against the fresh process"), the subscription re-establishment; **T3** the discover probe (the readiness/health model) | 2026-12-28 (spec) |
| MCP spec 2026-07-28 — Streamable HTTP | https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http | **T4** the single-endpoint POST shape (one message per POST; the SSE-scoped response; the stream-close-as-cancellation); **T5** the security floor (the Origin check, the localhost bind, authentication); **T6** the header mirror (`MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`, `Mcp-Param-{Name}`, the Base64 sentinel) and the **`HeaderMismatch` (-32020) validation** (the headers must match the body — the divergent-sources-of-truth vulnerability, closed) | 2026-12-28 (spec) |
| A2A v1.0 — Enterprise Features | https://a2a-protocol.org/latest/topics/enterprise-ready/ | **A1** the auth model (credentials in HTTP headers, never payloads; the card's `security` field; out-of-band acquisition; 401/403); **A2** per-skill scopes, the gatekeeper duty, least privilege as a MUST, the in-task secondary credentials; **A3** the opacity principle as the security frame (remote agents as standard HTTP enterprise applications), the TLS mandate (the production note the loopback simulates) | 2026-12-28 (a2a) |
| Carry-over: A2A core concepts; MCP tools/Tasks | per the Season 06 anchor sheet | The card/task/message objects (06-03's study); the delegation primitive's lifecycle (06-02's study) | S06 sheet |

## 3. The papers (all verified via the export API, 2026-12-28)

### 3.1 The trust and attestation set (07-07/08/09)

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| PCM: A Proof-Carrying Message Protocol for Verifiable Multi-Agent Communication | 2610.39109 | Bravish Ghosh | The claim-verification gap (the channel authenticates, the claim does not); the proof-carrying extension — the season's three layers built from the same insight |
| Attesting Outputs and Delegation Ancestry in Multi-Agent AI Systems | 2608.30387 | Lifei Liu | The post-incident forensics across independently operated deployers — the attested card's lineage (whose build, which version) |
| Context Lineage Assurance for Non-Human Identities in Critical Multi-Agent Settings | 2509.18415 | Sumana Malkapuram | The verifiable A2A interaction frame — the per-party identity discipline's anchor |
| Byzantine Fault-Tolerant Multi-Agent System for Healthcare: A Gossip Protocol | 2512.17913 | Nihir Chadderwala | The BFT frame applied to LLM multi-agent systems — the honest ceiling's literature anchor (the tolerance this season inherits) |

### 3.2 The trajectory-learning set (07-10)

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| AgentBank: Towards Generalized LLM Agents via Fine-Tuning on 50000+ Interaction Trajectories | 2410.07706 | Yifan Song | The trajectory-data-for-capability lineage — the map's scale, cited as the territory the constraint draws its line before |
| FireAct: Toward Language Agent Fine-tuning | 2310.05915 | Baian Chen | The fine-tuning map — the deep path, taught as doctrine, not built |
| A Systematic Evaluation of Trajectory Data Curation for LoRA Fine-Tuning | 2607.17205 | Yunze Han | The data-quality question — the curation's rail (the never-the-lucky is the same insight, one substrate over) |
| Learning Evolving Latent Strategies for Multi-Agent Language Systems without Fine-Tuning | 2512.20629 | Wenlong Tang | **The scope's license** — strategy evolution in latent memory, not parameters: the season's policy-space approach, stated by the literature |

### 3.3 The canonical classics (lineage citations only)

| Reference | Status |
|---|---|
| Lamport, "Time, Clocks, and the Ordering of Events in a Distributed System" (1978, CACM) | **(canonical)** — happened-before and logical clocks: 07-01/06's causality lineage (the links over the timestamps) |
| Lamport, Shostak & Pease, "The Byzantine Generals Problem" (1982, ACM TOPLAS) | **(canonical)** — the faulty-general model: 07-09's honest ceiling (the ⌊(N−1)/3⌋ bound) |
| Kleppmann, *Designing Data-Intensive Applications* (2017) | **(canonical, secondary)** — the distributed-state vocabulary (epochs, single-writer, log-structured reconstruction): never the authority |

## 4. The rejected IDs (2026-12-28's catches)

Guessed and **found not to match** (excluded from every Season 07 artifact): 1705.04045 (a Facebook-ads epidemiology paper, *not* Lamport), 1911.06134 (a Cherenkov-telescope paper), 1105.5416 (a CDO-pricing paper), 2404.16784 (an optimization paper), 2310.08115 (a causal-inference paper), 2302.10581 (a beam-simulation paper). **The lesson is the protocol's: resolve before citing — the API is the authority, the memory is not.**

## 5. Source-tier policy

1. **The protocols** (MCP, A2A) — the wire-level authority for every shape the season hand-rolls (the framing, the header mirror, the auth model).
2. **The papers** — cited for *patterns* (the claim-verification gap, the attestation, the BFT frame, the curation, the no-fine-tuning license), re-derived in raw Python under the academy's constraints.
3. **The canonical classics** — lineage citations (the pattern's history, not its implementation).
4. **The repo** — Seasons 01–06's anchors carry forward; this sheet adds only what is new.
5. **Never a framework's docs as authority** — and never a broker's "guarantees" either: the delivery semantics are the *lesson* (07-03), and the platform that hides them is the platform the doctrine's questions interrogate (07-12).

*Season 07 of the MCP & Agentic AI Engineering Academy. Protocols and papers verified 2026-12-28. All third-party material cited remains the property of its respective owners.*
