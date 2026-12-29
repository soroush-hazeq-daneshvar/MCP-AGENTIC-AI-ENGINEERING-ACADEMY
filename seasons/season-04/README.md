# Season 04 — Advanced MCP, Security and Production

> **Status:** complete — produced, validated, reviewed, approved (2026-12-22) · **Chapters:** 12 · **Estimated effort:** ≈ 69 h of chapters + 12–16 h project + 2–4 h exam · **Primary language:** Python (`mcp` **2.4.0**, carried over from Season 03)
> **Prerequisites:** Season 03 complete — especially 03-01/03-02 (Python SDK and tool engineering), 03-08 (client engineering), 03-09 (errors, timeouts, cancellation), 03-10 (state and multi-worker deployment notes), and the Fleet's **`monitoring-mcp`** (the Season 03 Streamable HTTP server this season hardens).
> **Verified corpora (2026-12-21):** MCP specification `2026-07-28` including the **authorization pages** (`basic/authorization/*`, verified against the `modelcontextprotocol/modelcontextprotocol` repository), the governing RFCs (9728, 8414, 7636, 6749, 7519, 6750, 8707, 9207), the OAuth 2.1 draft (`draft-ietf-oauth-v2-1-13`), and the three SDKs' OAuth/deploy/OTel documentation. The register is [`references/official-sources.md`](references/official-sources.md).
> **Hardware policy:** unchanged — an 8–16 GB laptop, no paid APIs, no real external authorization server. Labs run a **fake authorization server** with local token fixtures; the Kubernetes lab uses **kind** on the same machine.

---

## Mission

Season 03 ended with a fleet: four working MCP servers in three languages and a multi-server client, all built on the official SDKs. Every one of them would fail a first security review — not because the SDKs are bad, but because nothing about them is *protected* yet: no authentication, no authorization model, no injection defenses, no audit trail, no deployment story. Season 04 is where you do to that fleet what production does to every service that survives. The mission, in one sentence:

> **Take the Season 03 fleet — concretely, your own `monitoring-mcp` — and attack it, harden it, authenticate it, deploy it, and operate it.**

The order of those verbs is the season's structure, and it is deliberate. You threat-model *before* you choose controls (04-01), you put identity on the wire *before* you expose it (04-02 → 04-04), you study the attack classes *before* trusting your defenses (04-05 → 04-07), you add the operational controls that make violations visible (04-08), and only then do you package, deploy, and observe (04-09 → 04-12). Deploying an unauthenticated, unaudited MCP server is the failure mode this season exists to prevent.

Four commitments define the season:

1. **Every protocol claim is sourced.** The MCP authorization pages (`2026-07-28` revision), the governing RFCs, and the SDK OAuth documentation were downloaded and read before authoring; every MUST/SHOULD/MAY quoted in the lessons and architecture documents is preserved exactly and traceable through [`references/official-sources.md`](references/official-sources.md). Dynamic Client Registration is taught as what it is — **deprecated as of `2026-07-28`** — with Client ID Metadata Documents as the current path. The OAuth 2.1 draft is cited as a draft (`-13`), because it is one.
2. **Threats first, controls second.** The season opens with a formal threat model ([`architecture/01-threat-model-catalog.md`](architecture/01-threat-model-catalog.md)) and every later chapter closes the loop by naming the threats its controls defeat ([`architecture/03-defense-in-depth-stack.md`](architecture/03-defense-in-depth-stack.md) is the full mapping). Security without a threat model is decoration.
3. **Your infrastructure background is an asset, not a prerequisite to re-earn.** Fifteen years of Kubernetes, GitLab, Prometheus, and Ansible means **chapters 09–12 deliberately move faster** than chapters 01–08: less time on what a Deployment or a pipeline stage *is*, more time on what is *different* when the workload is an MCP server (statelessness payoff, sealed-handle keys across replicas, probes on unauthenticated custom routes, manifest validation in CI). The hard chapters of this season are the security chapters, not the deployment ones.
4. **Offline-first, attack-ready labs.** The authorization labs run a fake authorization server and HS256 token fixtures — no real IdP, no network dependency — while preserving the exact wire shapes production uses (401 + `WWW-Authenticate`, Protected Resource Metadata, `insufficient_scope` challenges). The attack labs actually execute injection, SSRF, and traversal attempts against a deliberately vulnerable target and then repair it.

**Why this order matters:** controls chosen before threats are controls chosen by habit. The catalog-first structure is what makes the season's project a security engineering exercise rather than a checklist exercise.

---

## Learning outcomes

By the end of this season you can:

1. Build a trust-boundary model of an MCP deployment — host/client/server/external — and derive a ranked threat catalog using STRIDE plus the MCP-specific classes (04-01).
2. Implement the MCP authorization discovery stack: Protected Resource Metadata (RFC 9728), the 401 + `WWW-Authenticate` flow, AS metadata discovery (RFC 8414 / OIDC), and the client-registration decision between Client ID Metadata Documents, pre-registration, and deprecated DCR (04-02).
3. Validate inbound tokens as a resource server — issuer, audience (RFC 8707), expiry, scopes — gate tools on scopes at action time, propagate identity, and drive the step-up authorization flow (04-03).
4. Harden the transport edge: TLS (real and proxy-terminated), Origin validation (the spec's MUST), Host allowlists and DNS-rebinding protection, and local-sandbox hardening (04-04).
5. Recognize and defend against prompt injection and tool poisoning: untrusted tool output, indirect injection, description tampering, and the rug-pull (04-05).
6. Apply the three server-side exposure controls — SSRF egress discipline, credential-exposure hygiene, confused-deputy prevention — including token-passthrough refusal (04-06).
7. Contain execution: sandboxing, path containment against traversal and TOCTOU, argv-only command construction, and least-privilege access control (04-07).
8. Run the operational controls: append-only audit trails with correlation, rate limiting, timeouts, output caps, and forge-resistant server-minted handle lifecycles (04-08).
9. Package the server for production: containers, a hardened systemd unit for the host-local deployment, and the stdio-vs-HTTP credential rule from the spec (04-09).
10. Deploy and scale it on Kubernetes: the 2026-07-28 statelessness payoff, probes, NetworkPolicies, HPA, shared `requestState` keys, and cross-replica notification fan-out (04-10).
11. Build the CI pipeline for an MCP service — lint → test → build → scan → deploy — including security tests and manifest validation before rollout (04-11).
12. Observe it in production: the three signals mapped to MCP concerns, the SDK's automatic OpenTelemetry spans, security-monitoring counters and alerts, and the runbook loop (04-12).

---

## The 12 chapters

Lesson files are relative to `seasons/season-04/`; labs are relative to the repository root. All quizzes live in `assessments/season-04/quizzes/`. **Chapters 04-04, 04-09, and 04-11 have no notebook** — their material is exercised through the lessons' exercises and the season project, which covers TLS edge, packaging, and CI end-to-end. Estimated hours include reading, lab work, and the quiz.

| Code | Chapter | Lesson file | Lab | Est. hours | Quiz |
|---|---|---|---|---|---|
| 04-01 | Threat Modeling for MCP Services | `lessons/04-01-threat-modeling-for-mcp-services.md` | `labs/season-04/lab-04-01-threat-modeling.ipynb` | 5 | `quiz-04-01.md` |
| 04-02 | OAuth 2.1 and Protected Resource Metadata | `lessons/04-02-oauth-21-and-protected-resource-metadata.md` | `labs/season-04/lab-04-02-protected-resource-metadata-and-discovery.ipynb` | 7 | `quiz-04-02.md` |
| 04-03 | Token Validation, Scopes, Identity Propagation | `lessons/04-03-token-validation-scopes-identity-propagation.md` | `labs/season-04/lab-04-03-token-validation-and-scopes.ipynb` | 7 | `quiz-04-03.md` |
| 04-04 | TLS, Edge Security, and Local Hardening | `lessons/04-04-tls-edge-security-local-hardening.md` | — (exercises + season project) | 5 | `quiz-04-04.md` |
| 04-05 | Prompt Injection and Tool Poisoning | `lessons/04-05-prompt-injection-and-tool-poisoning.md` | `labs/season-04/lab-04-05-injection-attack-and-defense.ipynb` | 7 | `quiz-04-05.md` |
| 04-06 | SSRF, Credential Exposure, Confused Deputy | `lessons/04-06-ssrf-credential-exposure-confused-deputy.md` | `labs/season-04/lab-04-06-ssrf-and-confused-deputy.ipynb` | 6 | `quiz-04-06.md` |
| 04-07 | Sandboxing and Access Control | `lessons/04-07-sandboxing-and-access-control.md` | `labs/season-04/lab-04-07-sandboxed-tool-execution.ipynb` | 7 | `quiz-04-07.md` |
| 04-08 | Audit Trails, Rate Limiting, Resource Management | `lessons/04-08-audit-trails-rate-limiting-resource-management.md` | `labs/season-04/lab-04-08-audit-and-rate-limiting.ipynb` | 6 | `quiz-04-08.md` |
| 04-09 | Packaging, Containers, and systemd | `lessons/04-09-packaging-containers-and-systemd.md` | — (exercises + season project) | 4 | `quiz-04-09.md` |
| 04-10 | Kubernetes Deployment and Scaling | `lessons/04-10-kubernetes-deployment-and-scaling.md` | `labs/season-04/lab-04-10-kubernetes-deployment.ipynb` | 6 | `quiz-04-10.md` |
| 04-11 | CI/CD for MCP Services | `lessons/04-11-cicd-for-mcp-services.md` | — (exercises + season project) | 4 | `quiz-04-11.md` |
| 04-12 | Observability and Operations | `lessons/04-12-observability-and-operations.md` | `labs/season-04/lab-04-12-observability.ipynb` | 5 | `quiz-04-12.md` |

Lab solutions are provided in `labs/season-04/solutions/` — consult them only after a serious attempt.

The chapters sum to ≈ 69 hours. With the season project (12–16 h) and the season exam (2–4 h), the season lands at ≈ 83–89 hours. Chapters 09–12 are the fast ones: they assume your Kubernetes, GitLab, and Prometheus experience and spend their hours on what is MCP-specific.

---

## Study order

Read the chapters **linearly on a first pass (04-01 → 04-12)**. The phases below exist for review, pacing, and dependency management.

### Phase I — Threats and authentication (04-01 → 04-04)

The model, then the identity stack, then the edge. Nothing else in the season makes sense without the catalog; nothing runs safely on a network without the auth and transport layers.

- **Prerequisites:** Season 03 complete. Non-negotiable: the `monitoring-mcp` project server and 03-09 (error channels).
- **Output:** a written threat model for your own server; a deployed resource server with PRM discovery, token validation, and scope-gated tools; TLS and Host/Origin hardening in front of it.
- **Feeds:** every later phase; the season project's authorization core.

### Phase II — Threat classes in depth (04-05 → 04-07)

The attack classes that survive Phase I: injection, poisoning, SSRF, credential leakage, confused deputies, traversal, command injection — each executed against a deliberately vulnerable target, then closed.

- **Prerequisites:** Phase I. The labs assume an authenticated server to attack.
- **Output:** injection/SSRF/deputy defenses and a sandboxed execution layer with path containment and argv-only command construction.
- **Feeds:** the season project's tool hardening and the security tests in CI.

### Phase III — Operational controls (04-08)

The controls that make violations visible and survivable: audit, rate limits, timeouts, output caps, handle lifecycles.

- **Prerequisites:** Phases I–II.
- **Output:** an append-only audit trail, per-principal rate limits, forge-resistant scan handles.
- **Feeds:** Phase V's security monitoring; the project's audit and runbook.

### Phase IV — Deploy (04-09 → 04-11)

Packaging, Kubernetes, CI/CD. Fast chapters by design: the platforms are assumed, the MCP-specific parts are not.

- **Prerequisites:** Phases I–III; your existing K8s/GitLab fluency.
- **Output:** a container image, a hardened systemd unit, k8s manifests that validate, and a pipeline that tests before it deploys.
- **Feeds:** the season project's deployment story.

### Phase V — Observe (04-12)

The three signals, the SDK's automatic OTel spans, security-monitoring dashboards and alerts, and the runbook loop that closes the season into operations.

- **Prerequisites:** the whole season.
- **Output:** dashboards, alerts, and a runbook exercised against real failure.
- **Feeds:** the season project's final acceptance; Season 05's agent loop (an observed system is a debuggable agent).

**Minimum viable order if time-constrained:** 04-01 → 04-02 → 04-03 → 04-05 → 04-06 → 04-08 → 04-10, then backfill 04-04, 04-07, 04-09, 04-11, 04-12. This is a compromise, not a recommendation: the season project assumes you covered everything, and 04-12 is what makes the deployed service operable.

---

## The season project — "Secure Remote Monitoring MCP"

**Project:** `seasons/season-04/season-project/secure-monitoring-mcp/`

> The Secure Remote Monitoring MCP is the Season 03 `monitoring-mcp` — your own server, not a tutorial example — hardened to the standard this season teaches. Read-only by default, deployed like production, observable when it breaks.

The hardening checklist, all of it applied to the existing server:

- **OAuth 2.1 resource-server auth** — Protected Resource Metadata, token validation (issuer, audience, expiry), a fake authorization server and fixture tokens for offline runs.
- **Scope-gated tools** — read scopes required everywhere; a **write path gated by an explicit scope plus an approval step** (the academy's read-only-first doctrine: initial operation is read-only, every write requires explicit permission and human approval).
- **Injection and SSRF defenses** — untrusted-output discipline, egress allowlists, no token passthrough.
- **Sandboxing** — contained execution for the tool surface, path containment, argv-only process launches.
- **Audit + rate limiting** — an append-only audit trail with request correlation, per-principal limits and timeouts.
- **Containerized, with a systemd unit, Kubernetes manifests, and a GitLab CI pipeline** — lint → test → build → scan → deploy, including the project's security tests and manifest validation.
- **OpenTelemetry + Prometheus observability and a runbook** — the three signals, security-monitoring counters, alert definitions, and the operational loop documented as a runbook an on-call engineer can follow.

**Validation:** the project's functional tests *and* security tests (injection, SSRF, traversal, forged-token, forged-handle, scope-bypass attempts) pass; the Kubernetes manifests validate (client-side dry-run / schema validation, plus a kind-based smoke deployment); the audit trail and observability stack demonstrably record an attack attempt. Full acceptance criteria live in the project's own README.

---

## Environment setup (summary)

Season 03's Python 3.11+ environment and the pinned `mcp` 2.4.0 carry over. New in this season: the fake authorization server and token fixtures (local, offline), **kind** (Kubernetes-in-Docker) for lab-04-10 and the project's cluster smoke test, and the OpenTelemetry exporter packages. No real external authorization server, no cloud identity provider, and no paid API is required anywhere in the season.

**Full, verified setup instructions: [`labs/season-04/README.md`](../../labs/season-04/README.md).** Set the environment up before starting 04-01.

---

## Season completion criteria

Season 04 is complete when **all** of the following hold:

1. **All 12 lessons read** — including the labs' prerequisite reading.
2. **All labs executed** — every notebook run top-to-bottom with real outputs; chapters 04-04, 04-09, and 04-11 covered by their lesson exercises and the season project.
3. **Season project built and tested** — the Secure Remote Monitoring MCP's **functional tests and security tests pass**, and its **Kubernetes manifests validate** (schema validation and/or a kind-based deployment smoke).
4. **Quizzes: ≥ 80% average** across `quiz-04-01.md` … `quiz-04-12.md`.
5. **Season exam: ≥ 80%.**

Progression to Season 05 is gated on these criteria.

---

## Assessment policy

Assessments live in [`assessments/season-04/`](../../assessments/season-04/): per-chapter quizzes (`quizzes/quiz-04-01.md` … `quiz-04-12.md`), the season exam, practicals, and rubrics.

- **Pass mark:** **80%** for the season (component weights in the master course document and the assessment pack).
- **Answer keys are separate** — instructor material; do not open them until you have passed.

---

## Season reference shelf

Reference material produced for this season:

- [`architecture/01-threat-model-catalog.md`](architecture/01-threat-model-catalog.md) — **the season's core artifact**: the trust-boundary model and the threat catalog (STRIDE + MCP-specific classes), with each threat's description, example, defenses, and covering chapter
- [`architecture/02-authorization-flow.md`](architecture/02-authorization-flow.md) — the full MCP OAuth flow: PRM discovery, PKCE, client registration (Client ID Metadata Documents vs deprecated DCR), token presentation, scope-gated tools, step-up, the error-code layering, and the offline-lab adaptation
- [`architecture/03-defense-in-depth-stack.md`](architecture/03-defense-in-depth-stack.md) — the seven-layer defense stack and the control→threat mapping back to the catalog
- [`architecture/04-deployment-topology.md`](architecture/04-deployment-topology.md) — the three deployment topologies (stdio, host-local HTTP + systemd, Kubernetes), the proxy/ASGI path, secrets flow, and the CI pipeline stages
- [`architecture/05-observability-model.md`](architecture/05-observability-model.md) — the three signals mapped to MCP concerns, the OTel span model, security monitoring, dashboard/alert design, and the runbook loop
- [`references/official-sources.md`](references/official-sources.md) — verified register of the MCP authorization spec pages, RFCs, the OAuth 2.1 draft, SDK docs, and platform documentation, with stability tiers
- [`references/further-reading.md`](references/further-reading.md) — curated optional reading: the RFCs worth reading fully, the draft as a study doc, and the Season 01–03 lessons to re-skim

---

*Season 04 of the MCP & Agentic AI Engineering Academy. All protocol and SDK claims are traceable to the local verified corpora — the MCP specification `2026-07-28` authorization pages, the governing RFCs, and the SDK documentation (verified 2026-12-21); see `references/official-sources.md`. All third-party documentation cited remains the property of its respective owners.*
