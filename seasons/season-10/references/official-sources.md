# Season 10 — Official Sources

> Season 10 reference · Verification date: **2026-12-29** · Papers verified on **arXiv, 2026-12-29** (via the official export API — identifiers, titles, first authors, and abstracts confirmed; **zero wrong-ID catches this season**: every candidate resolved on the first query) · The fetched target: the **AWS FIS user guide** (retrieved in full, 2026-12-29) · The unreachable source: the **Sedona Conference** (the fetch attempted and logged — §4) · SDK pin: **none** — no SDK, no broker, no framework, no PyTorch, no numpy

## 1. Verification protocol

- **Every new arXiv identifier below was resolved via the export API on 2026-12-29**, with the titles, the first authorships, and the abstracts read and confirmed. The two searches (the incident/postmortem and the provenance/lineage) each returned four candidates; the selected four were confirmed by the title + the abstract (§2). **The wrong-ID log is empty this season** — the discipline's clean run (after the S07's six catches and the S09's one), held.
- **The AWS Fault Injection Service's user guide was fetched and read in full on 2026-12-29** (https://docs.aws.amazon.com/fis/latest/userguide/what-is.html): the experiment template ("it contains the actions, targets, and stop conditions"), the actions (the duration), the targets (the tags or the state), the stop conditions (the CloudWatch alarm's threshold), the guardrails (the auto-rollback), the pricing's note — and the service's *own warning*: "AWS FIS carries out real actions on real AWS resources in your system. Therefore, before you use AWS FIS to run experiments in production, we strongly recommend that you complete a planning phase and run the experiments in a pre-production environment." **The bridge's honest frame, quoted from the target itself.**
- **The Sedona Conference's ESI principles: the live fetch attempted (twice), the site unreachable (HTTP 522)** — the principles are cited as the *canonical lineage* only (the discovery's vocabulary: the proportionality, the custodian's duties, the metadata's preservation — standard bibliographic knowledge), and the fetch's failure is *logged* (§4): the honest tier's downgrade, the protocol's own discipline.
- **"Verified" markers**: **(arxiv)** — resolved via the export API, 2026-12-29; **(fetched)** — retrieved in full, 2026-12-29; **(carried)** — the S08/S09 verification, re-anchored; **(canonical)** — a classic cited for lineage only (no live fetch; standard bibliographic knowledge); **(unreachable)** — the fetch attempted, the site down, the canonical tier stated.
- The season's code verifies against nothing outside this sheet and the Seasons 01–09 anchors. **No framework's docs, no vendor's "guarantees", no cloud's "solutions" — ever cited as authority; the FIS page is the *target* (the mapping's interface), never the academy's endorsement.**

## 2. The papers and the fetched target

### 2.1 The incident-ingestion set (chapters 10-04/05) — all (arxiv), 2026-12-29

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| SCRIBE: A Source-Cumulative Retrospective Incident-Briefing Engine for Automating Postmortem Generation | **2612.13716v1** | Shawn Pan | **The automated postmortem's form** — the agent-orchestrated pipeline from the incident's evidence to the structured brief: the ingestion's mechanization anchor |
| PostScore: Measuring Incident Postmortem Quality and Its Relationship to Future Incidents | **2612.21360v1** | Luan Pham | **The postmortem's quality's metric** — the learning content's migration across the fields, the framework for the assessment: the closure's quality bar |

### 2.2 The provenance/lineage set (chapters 10-08/09) — all (arxiv), 2026-12-29

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| yProv4ML: Effortless Provenance Tracking for Machine Learning Systems | **2507.01078v1** | Gabriele Padovani | **The provenance's capture** — the ML pipeline's lineage (the data → the training → the artifact): the audit's lineage anchor, the trail's academic form |
| Who Built This Model? Tracing LLM Lineage via Spectral Fingerprints in Weight Space | **2608.07786v2** | Yiwei Chen | **The artifact's identity** — the weights' own signature, the lineage's verification beyond the records' attestations: the audit's section D's anchor (the two proofs' complement) |

### 2.3 The carried set (re-anchored; the S08/S09 sheets stand)

The weights lineage (LoRA 2106.09685, the Model Cards 1810.03993, AgentBank 2410.07706, FireAct 2310.05915, the curation 2607.17205, the latent 2512.20629), the multi-tenant set (2310.18547, 2609.18112, 2603.10726), the geo set (2505.23554, 2610.14571), the BFT anchor (2512.17913), the red-team set (2202.03286, 2502.14847, 2511.05269, 2505.24239), the serving anchors (2309.06180, 2310.18547), and the fetched chaos principles (principlesofchaos.org, 2026-12-29) — all verified, all re-anchored.

### 2.4 The fetched target (the connector's interface)

| Source | URL | What Season 10 uses it for | Verified |
|---|---|---|---|
| **AWS Fault Injection Service — the user guide** | https://docs.aws.amazon.com/fis/latest/userguide/what-is.html | **The connector's mapping's target**: the experiment template (the actions, the targets, the stop conditions — the tripwires' translation), the guardrails (the auto-rollback — the graceful abort), the pricing's note (the production's line item), and the service's *own warning* (the pre-production recommendation) — **the bridge's honest frame, quoted from the target** | 2026-12-29 (fetched in full) |

## 3. The canonical lineage (no live fetch; standard knowledge)

- **The Sedona Conference's ESI principles** — the discovery's vocabulary (the proportionality, the custodian's duties, the metadata's preservation): the export's legal-technical lineage. **(canonical — the fetch attempted and logged, §4)**
- **SLSA's levels** — the provenance's levels: the audit's environment's pin's vocabulary (carried).
- **The timestamping's lineage** (the RFC 3161's form) — the trusted timestamp's shape: the notarization's first rung's standard.
- The carried canonicals: the SRE books, the ICS, the chaos lineage, the attack trees, MITRE ATLAS, Lamport through DRF, **the five manifestos** (the doctrine's own lineage — the first through the fourth, cited as the arc's own record).

## 4. The logs (the honest protocol's own records)

### 4.1 The wrong-ID log (2026-12-29)

**Empty.** Every candidate resolved on the first query (the incident and provenance searches' four each, confirmed by title + abstract). The discipline's third season: **resolve before citing; the memory is not the authority** — now with three seasons of receipts (the S07's six catches, the S09's one, the S10's clean run).

### 4.2 The unreachable-source log (2026-12-29)

- **sedonaconference.org** — two fetch attempts (the principles' page and the root), both returned HTTP 52x (the origin's unavailability). The ESI principles are cited as the **canonical lineage** (the vocabulary, standard bibliographic knowledge) — never as a live-fetched claim. The honest downgrade: the fetch was attempted, the site was down, the tier is stated.

## 5. Source-tier policy

1. **The fetched target** (the FIS) — the connector's mapping's interface: the *target*, quoted (including its own warning); never the academy's endorsement of the execution.
2. **The fetched method** (the chaos principles, carried) — the drills' method's authority: the four steps the connector translates, unchanged.
3. **The papers** — cited for *patterns* (the mechanization's form, the quality's metric, the provenance's capture, the identity's signature), re-derived in raw Python under the academy's constraints.
4. **The canonical classics** — lineage citations; the Sedona's fetch failure logged, the tier honestly downgraded.
5. **The repo** — Seasons 01–09's anchors carry forward; this sheet adds only what is new. **Never a framework's docs as authority — and never a cloud's "managed chaos" as the reason: the connector cites the target's *interface* (the mapping's need), and the bridge's own warning is the target's.**

*Season 10 of the MCP & Agentic AI Engineering Academy. Papers verified 2026-12-29 via the arXiv export API; the FIS fetched 2026-12-29; the Sedona's unreachability logged. All third-party material cited remains the property of its respective owners.*
