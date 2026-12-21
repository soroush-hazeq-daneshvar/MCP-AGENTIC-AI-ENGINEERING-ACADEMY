# Chapter 04-01 — Threat Modeling for MCP Services

```yaml
chapter_code: "04-01"
title: "Threat Modeling for MCP Services"
season: "Season 04 — Advanced MCP, Security and Production"
estimated_time: "5–6 hours"
prerequisites:
  - "Seasons 01–03 complete, especially 01-01-protocols-apis-and-system-boundaries.md, 01-05-concurrency-and-async-models.md, 01-06-python-asyncio-engineering.md, 02-02-core-architecture-hosts-clients-servers.md, 02-05-tools.md, 02-11-transports-stdio-and-streamable-http.md"
  - "Season 03 project: seasons/season-03/season-project/ (monitoring-mcp is this chapter's running example)"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; Python 3.12)"
  pydantic: "v2"
spec_revision: "2026-07-28 (all spec citations); OAuth 2.1 cited as draft-ietf-oauth-v2-1-13"
exercise_file: "exercises/exercise-04-01.md"
quiz_file: "assessments/season-04/quizzes/quiz-04-01.md"
doc_verification_date: "2026-12-21 (local corpus: mcp-auth/ + mcp-spec/ + mcp-sdks/, downloaded from the official repositories)"
```

## 1. Chapter Introduction

Through three seasons you built MCP systems the way infrastructure is built: first the wire protocol by hand (Season 02's `raw-mcp`), then a fleet on the official SDKs (Season 03's `linux-ops-mcp`, `monitoring-mcp`, `k8s-status-mcp`, `logsearch-mcp`, `fleet-client`). Every one of those systems is now a **privileged intermediary between an LLM and real infrastructure**: a database, a service registry, a Kubernetes cluster, a log store. Season 04 is the season in which you stop asking *"does it work?"* and start asking *"what can an attacker make it do?"* — and threat modeling is the discipline that makes that question answerable instead of rhetorical.

This chapter is deliberately first. Threat modeling is not a feature you add; it is the map that tells you where the features of the next five chapters go. When chapter 04-02 has you publish Protected Resource Metadata, when 04-03 has you pin a JWT algorithm, when 04-05 has you mark tool-result provenance, when 04-06 has you deny private IP ranges in a fetch tool — each of those is a *control*, and a control without a threat it demonstrably mitigates is theater. The threat model is the document that names the threats, binds each control to one, and records which risks you consciously accepted.

The running example is your own code: **monitoring-mcp** from `seasons/season-03/season-project/monitoring-mcp/`. It is a perfect specimen because it is ordinary: an HTTP endpoint, a sqlite (lab) / PostgreSQL (prod) database, server-minted scan handles, and tool arguments that arrive from a language model. By the end of this chapter you will have enumerated its attack surfaces, run STRIDE across its trust boundaries, and encoded the result as a versioned, test-checked document that fails CI when the code and the model drift apart.

**Sources used in this chapter** (local corpus, verified 2026-12-21): `mcp-auth/spec_auth_index.mdx` (Authorization overview, 2026-07-28), `mcp-auth/spec_auth_security.mdx` (Authorization Security Considerations, 2026-07-28), `mcp-spec/basic__transports__streamable-http.mdx` (§ Security & Endpoint), `mcp-spec/basic__transports__stdio.mdx`, `mcp-spec/deprecated.mdx`, `mcp-sdks/py/docs_run_deploy.md`, `mcp-sdks/py/docs_run_asgi.md`. Methodology (STRIDE, attack trees) is cited as first-principles engineering practice with standard public references; every protocol/SDK claim carries a spec page or SDK doc citation.

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **Enumerate the assets** of an MCP deployment in four categories — data, credentials, capabilities, availability — and state for each where it lives and who wants it.
2. **Draw the trust boundaries** of the four-party MCP model (host ↔ client ↔ server ↔ external systems) and explain why each boundary crossing changes what a message's sender *means*.
3. **Apply STRIDE** (Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege) systematically to each boundary, not as a checklist ritual but as a generator of concrete, testable threats.
4. **Recite the MCP threat catalog** — untrusted tool output, confused deputy, SSRF, credential exposure, resource exhaustion, and tool poisoning — and point to the chapter of this season that owns each control.
5. **Treat the Season 01/03 governors as security controls**: argue why concurrency limits, timeouts, and output caps are denial-of-service mitigations, not performance tuning.
6. **Enumerate monitoring-mcp's real attack surface from the wire** — `tools/list` and `resources/list` are the attacker's map of your server, and therefore yours.
7. **Maintain the threat model as a living document**: encode it in data, diff it against the server it describes, and make drift a test failure.

## 3. Prerequisites

- **Season 03 artifacts** (you built these): `seasons/season-03/season-project/monitoring-mcp/` — `server.py` (SQL tools, `deep_scan`, scan handles), `db.py` (lifespan-held connection, parameterized SQL), `schemas.py` (pydantic result models). You should be able to run `make test` (17 tests) from that directory.
- **Season 01/02 concepts you will reuse**: trust boundaries and protocol layering (01-01); the concurrency governors — timeouts, bounded parallelism, output caps (01-05, 01-06); tool result shape and `readOnlyHint` annotations (02-05); the Streamable HTTP endpoint and its security requirements (02-11).
- **Software**: Python 3.12, the `mcp` SDK **2.4.0**, `pydantic` v2, `pytest` + `anyio`, `httpx`. No paid APIs; everything in this season runs offline against your own fleet.
- **Mindset**: you are no longer the only author of what your server does. From this chapter on, assume every input channel — tool arguments, tool results, resource bodies, log lines, HTTP headers — has a hostile author.

## 4. Theory: Detailed Explanation

### 4.1 Why threat modeling comes first

A threat model is a structured answer to four questions: *What am I protecting? Who can reach it? What can they do through that reach? What am I doing about each thing they can do?* In MCP terms the questions sharpen, because MCP servers have a property most web services do not: **their inputs are interpreted by an LLM before they act**. A conventional API's request is authored by a program with a fixed intent; an MCP server's `tools/call` arguments are authored by a model that has been *reading text the attacker may have written*. That single fact — the model sits between the attacker and your privileged handler — generates the two threats that define this season: **untrusted tool output** (the model consumes attacker-authored text) and the **confused deputy** (your server is the deputy, and the model is the attacker-influenced input channel).

The authorization spec acknowledges this class of system explicitly: a protected MCP server acts as an "OAuth 2.1 resource server" and an MCP client as an "OAuth 2.1 client" (spec Authorization overview, 2026-07-28, § Roles). And the spec's Security Considerations page exists precisely because the protocol's authors enumerated threats before writing requirements: token audience binding, token theft, communication security, authorization code protection, mix-up attacks, open redirection, and the confused deputy problem each get a named section (spec Authorization Security Considerations, 2026-07-28). This chapter teaches you to do the same work for *your* server; chapters 04-02 through 04-06 install the controls the spec and this model demand.

### 4.2 Assets: what an MCP deployment protects

An asset is anything whose compromise costs something. For an MCP service, four categories cover the field:

| Category | Definition | monitoring-mcp instances |
|---|---|---|
| **Data** | Anything the server can read or return | The metrics DB (`service_hosts`, `slo_targets`, metric rows); scan reports; the SQL text echoed in results |
| **Credentials** | Anything that authenticates or authorizes | (Today: the sqlite file path and, in prod, the PostgreSQL connection string; from 04-02 on: bearer tokens, JWKS keys) |
| **Capabilities** | Actions the server can perform on behalf of a caller | Running SQL (even parameterized); minting and consuming scan handles; holding a DB connection open |
| **Availability** | The server's presence and responsiveness | The HTTP endpoint; the DB connection pool; the scan-handle registry; the model's context window itself (a 500 MB tool result is a denial of service against the *model*) |

Note the last row's parenthetical. In an MCP system, **the model's context window is an availability asset**. A tool that returns an unbounded result does not just slow the client down; it can evict the conversation's working state. Your Season 01 output caps were protecting an asset you had not yet named.

### 4.3 Trust boundaries: the four-party model

A trust boundary is a line a message crosses where the *meaning* of its sender changes — where "who wrote this?" has a different answer, and therefore where validation obligations begin. The MCP deployment has four parties and at least five boundaries:

```
   human user ──(B0: consent)── host/LLM ──(B1: prompt→arguments)── MCP client
                                                    │
                                        (B2: HTTP POST, JSON-RPC)
                                                    ▼
                                              MCP server ──(B3: SQL/handle)── external systems
                                                    │                                     (DB, APIs)
                                                    └──(B4: tool result)──▶ back to the model
```

- **B0 — user consent.** The user authorizes the host to act. In MCP this is a real boundary, not a formality: the host decides which tools to expose and which arguments to surface for approval. A tool call the user never saw is a call that crossed B0 without authorization.
- **B1 — prompt to arguments.** The model turns conversation (which may contain attacker text — see 04-05) into `tools/call` arguments. Nothing at this boundary is authenticated *as intent*: the arguments are well-typed but their *purpose* is inferred.
- **B2 — client to server.** The transport boundary. On Streamable HTTP this is where the spec places its transport-level MUSTs: "Servers **MUST** validate the `Origin` header on all incoming connections to prevent DNS rebinding attacks" and, when running locally, "**SHOULD** bind only to localhost (127.0.0.1) rather than all network interfaces (0.0.0.0)", plus "**SHOULD** implement proper authentication for all connections" (spec Basic › Transports › Streamable HTTP, § Security & Endpoint, 2026-07-28). Authorization is OPTIONAL in MCP, but "when supported: implementations using an HTTP-based transport **SHOULD** conform to this specification" (spec Authorization overview, § Protocol Requirements, 2026-07-28).
- **B3 — server to external systems.** Your handler's connection to the DB or upstream API. The server holds real credentials here; the caller does not. This asymmetry is the confused deputy's habitat (04-06).
- **B4 — tool result to model.** The return path, and the one conventional API threat models forget: the *consumer* of your output is an LLM that treats returned text as instructions-in-context. A log line your tool returns is a prompt fragment (04-05).

On stdio the boundaries relocate rather than disappear: "implementations using an STDIO transport **SHOULD NOT** follow this specification, and instead retrieve credentials from the environment" (spec Authorization overview, § Protocol Requirements, 2026-07-28) — meaning B2 collapses into the *process boundary* between host and server. The server's security perimeter on stdio is "the process that launched it" (Python SDK, `docs_run_authorization.md`): whoever can spawn your process controls it, and everything in the inherited environment is inside the perimeter. Chapter 04-04 handles the consequences.

### 4.4 Attack surfaces: where the boundaries are crossable

An attack surface is a place where untrusted input enters, or trusted output leaves. Enumerate them mechanically — a surface you list from memory is a surface you will forget:

1. **The HTTP endpoint** (`POST /mcp`). Reachable by anything that can route to the port. Sub-surfaces: the JSON-RPC body, the HTTP headers (`Origin`, `MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`), and — from 04-02 — the `Authorization` header.
2. **Tool arguments.** Every property of every `inputSchema`. These arrive *from the model*, which means they arrive with attacker influence already baked in (B1). Schema validation proves shape, never intent.
3. **Resource URIs.** `resources/read` with a caller-chosen URI; URI templates with caller-chosen placeholders. Season 02/03's path-containment discipline exists because of this surface.
4. **Tool results and resource bodies.** An *output* surface: whatever the handler returns enters the model's context and is obeyed to the extent the model obeys anything.
5. **The database (or upstream system) connection.** Reachable through any tool whose arguments reach a query; also reachable through the scan-handle registry, whose handles are caller-supplied strings on `scan_status`/`scan_report`.
6. **The environment.** Stdio servers inherit it; HTTP servers read it for configuration. Credentials live here (04-04, 04-06).
7. **Server-minted handles.** monitoring-mcp's `start_deep_scan` mints an opaque handle; `scan_status`/`scan_report` accept one. A handle is a *capability* — forging, guessing, or replaying one is an elevation-of-privilege threat, and consuming one twice is a TOCTOU question (04-06).

### 4.5 STRIDE applied to the MCP model

STRIDE is a classification of *effects*, useful because each class implies a control family. Applied across the boundaries of §4.3:

| Boundary | S | T | R | I | D | E |
|---|---|---|---|---|---|---|
| **B0 consent** | Host impersonates user intent (tool runs unapproved) | — | User cannot prove what they approved | — | Approval fatigue makes consent meaningless | Tool runs with rights the user never granted |
| **B1 prompt→args** | Model spoofed by injected instructions (04-05) | Arguments tampered in transit (needs B2 fix) | No record of *why* the model chose an argument | — | — | Model talked into privileged tool variant |
| **B2 transport** | Unauthenticated caller (401 story, 04-02/03); DNS rebinding (04-04) | Request tampering (TLS, 04-04) | No request provenance for audit | Token in a URL, a header echoed in a log (04-06) | Connection floods, giant bodies, slow-loris (governors) | Origin confusion; token audience confusion (04-03) |
| **B3 server→DB** | Handle forgery/replay | SQL built from untrusted text (parameterization) | Scan actions unattributable to a principal | Error messages leaking schema; results leaking rows the caller should not see | Unbounded scans; connection exhaustion | A read-only caller reaching a write path |
| **B4 result→model** | — | Attacker text returned as tool output (04-05) | — | Secrets in tool output (04-06); over-broad rows | Context-window exhaustion by huge results | Injection escalates to tool use (04-05) |

Read the table as a *generator*, not a scorecard: each cell that is non-empty is a candidate threat; each candidate becomes a row in the model only when you can name a plausible attacker and path.

### 4.6 The MCP threat catalog

Six threat classes recur in every MCP deployment. Each names its control chapter:

1. **Untrusted tool output.** The model consumes tool results as context. An attacker who controls a log line the tool returns controls part of the prompt (04-05). The spec's own security page frames the adjacent risk: attackers "can exploit MCP servers acting as intermediaries to third-party APIs" (spec Authorization Security Considerations, § Confused Deputy Problem, 2026-07-28).
2. **Confused deputy.** A privileged server acts on input the attacker influenced — and in MCP, *the model is that input channel*. The deputy problem is spec-level vocabulary (ibid.); the fix is authorization at the action, not the channel (04-06).
3. **SSRF.** Any tool that fetches a URL — or any *client* that fetches a metadata URL during discovery, a risk RFC 9728 §7.7 names explicitly for OAuth clients — is a pivot into your network: cloud metadata at `169.254.169.254`, internal admin panels, loopback services (04-06).
4. **Credential exposure.** Four paths: the environment (inherited by child processes), logs (tokens in query strings/headers), error messages (tracebacks — the Season 01 rule), and tool outputs (a config-reading tool that returns secrets into the model's context) (04-06, 04-04).
5. **Resource exhaustion.** Concurrency limits, timeouts, and output caps are *security controls*: they bound what one request can cost you. The Season 01-05/01-06 governors and Season 03's per-server timeout policy were DoS controls avant la lettre.
6. **Tool poisoning.** A third-party server's `tools/list` — descriptions, schemas, annotations — is itself an input channel to your model (04-05). Supply-chain discipline applies: pin, review diffs, and treat new tool descriptions as code review, not data.

### 4.7 User consent as a boundary

Consent in MCP is not the OAuth consent screen alone (that arrives in 04-02). It is the host's decision surface: which tools are exposed, which calls require approval, and what the user sees of the arguments. Threat-model it explicitly: a fleet with 40 tools and "approve everything" fatigue has a B0 that fails open. The read-only-first doctrine from the academy charter is the structural answer — write operations require an explicit scope *and* an approval gate — and it becomes concrete in 04-03 (scopes) and 04-05 (HITL gate).

### 4.8 The threat model as a living document

A threat model rots at the speed of your release cadence. The engineering answer is the same one you apply to schemas: **encode it in data, generate the parts the wire can generate, and test the rest**. Concretely:

- Assets, boundaries, surfaces, threats, controls: typed records (pydantic), versioned with the repo.
- The surface list is *derived* — `tools/list` and `resources/list` are its ground truth (§9, example 2).
- Every `mitigated` threat names a control; every control names a test that proves it exists. A new tool that no threat covers is a CI failure, not a code-review memory.
- Every `accepted` risk names a date for re-review. An acceptance without a date is a denial.

## 5. Fundamental Concepts

| Term | Definition (this season's usage) |
|---|---|
| **Asset** | Something whose compromise costs: data, credential, capability, or availability |
| **Trust boundary** | A line where "who wrote this message?" changes answer, and validation obligations begin |
| **Attack surface** | An input channel (or output channel, for tool results) crossing a boundary |
| **STRIDE** | Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege — an effect taxonomy for generating threats |
| **Threat** | A plausible attacker + path + effect, tied to a surface |
| **Control** | A mechanism that prevents, detects, or corrects a threat; named by its chapter in this season |
| **Risk acceptance** | An explicit, dated decision *not* to mitigate; the complement of a control |
| **Untrusted tool output** | Tool results/resource bodies treated as prompt content by the model (B4) |
| **Confused deputy** | A privileged component acting on attacker-influenced input; in MCP the model itself is the influence channel |
| **Governor** | A bound (timeout, concurrency cap, output limit) that converts an unbounded threat into a bounded one |
| **Capability (handle)** | An unforgeable, unguessable reference to a right (e.g., a scan handle); forging one is elevation of privilege |

## 6. Technical Architecture

The reference architecture for this season is the Season 03 fleet with its boundaries drawn on it. monitoring-mcp annotated:

```
                          ┌────────────────────────────────────────────┐
                          │                host / LLM                  │
                          │  (B0: user consent for tool exposure)     │
                          └───────────────┬────────────────────────────┘
                                          │ B1: prompt → tools/call arguments
                                          │     (attacker text may be in context)
                          ┌───────────────▼────────────────┐
                          │          fleet-client           │
                          │  registry · router · timeouts   │
                          └───────────────┬────────────────┘
                                          │ B2: POST /mcp (JSON-RPC over HTTP)
                    ┌─────────────────────▼──────────────────────┐
                    │               monitoring-mcp                │
                    │  ┌────────────────────────────────────┐    │
                    │  │ transport security (Origin/Host)  │◄───┼── 04-04
                    │  ├────────────────────────────────────┤    │
                    │  │ auth middleware (401/403)          │◄───┼── 04-02/03
                    │  ├────────────────────────────────────┤    │
                    │  │ dispatcher → tool handlers        │    │
                    │  │  · schema-validated arguments     │◄───┼── B1 lands here
                    │  │  · governors: limits, timeouts    │◄───┼── DoS controls
                    │  ├────────────────────────────────────┤    │
                    │  │ scan-handle registry (lifespan)    │◄───┼── capability surface
                    │  └────────────────────────────────────┘    │
                    └───────────────┬────────────────────────────┘
                                    │ B3: SQL over a lifespan-held connection
                          ┌─────────▼──────────┐
                          │  metrics.db / PG   │   credentials live here,
                          │  (data asset)      │   inside the server's perimeter
                          └────────────────────┘
                    ┌───────────────┬ B4: tool results ──▶ model context
                    └────────────────┴ (output surface — 04-05)
```

Two architectural facts from Season 03 become security facts here. First, the **lifespan-held DB connection** means every handler shares one privileged channel to the data asset: any handler that can be talked into misusing SQL misuses it *with the server's own authority*. Second, the **server-minted scan handles** are the stateless-era replacement for session-bound tasks — which makes them the only state an unauthenticated caller can create and later reference. Both are first-class rows in the threat model, not implementation trivia.

## 7. Internal Execution Details

Trace one call — `scan_report` with a caller-supplied handle — and mark every boundary crossing:

1. **TCP connect + `POST /mcp`.** B2 crossed. In Season 03's shape there is no `Authorization` header: the request is anonymous, and the only transport-level checks are the SDK's Host/Origin allowlist (the DNS-rebinding protection that answers `421 Misdirected Request` / `403 Forbidden` per `docs_run_deploy.md`). Every threat that begins "an unauthenticated caller…" is live from this line on.
2. **Header validation.** The SDK checks `MCP-Protocol-Version` against the body's `_meta` and `Mcp-Method`/`Mcp-Name` against `params` — a `400` + `-32020 HeaderMismatch` on mismatch (spec Streamable HTTP, § Server Validation, 2026-07-28). This is a *tampering* control at B2: it prevents different network components trusting different sources of truth.
3. **Dispatcher → handler.** The SDK validates arguments against the `inputSchema` generated from type hints (Season 03's lesson 03-02). Shape is proven; intent is not. B1's threats (attacker-influenced arguments) are *not* mitigated here — the schema is where you bound them (`Field(ge=1, le=500)` is a governor).
4. **Handle lookup.** The handler reads the scan-handle registry from the lifespan context. The handle is an opaque string; the registry is a plain dict. Threats at this step: unknown handle (error path), replay of a consumed handle (the one-shot rule is a control), and — if handles were ever sequential — guessing (they are not: Season 03 mints them opaque; keep it that way).
5. **DB read.** B3 crossed with the server's own connection. Parameterized SQL is the tampering control; the *row scope* of what the report contains is an information-disclosure question the SQL cannot answer for you.
6. **Result assembly → HTTP response → model context.** B4 crossed. Whatever the report's text contains will be read as context by the model. If the DB ever stored attacker-controlled strings (a host label, a service name), the report is an injection carrier — 04-05's exact scenario.

The trace yields the chapter's central lesson: **each numbered step is a place a control can live, and a threat without a step is a fantasy.** When you write a threat row, name its step.

## 8. Diagrams

**Attack tree — "read data the caller should not see" (monitoring-mcp, pre-04-02):**

```
Read protected rows
├── call query_metrics directly (no auth ⇒ anyone who can reach the port)
│   └── blocked only by: network reachability (localhost binding)
├── influence arguments via the model (B1)
│   ├── prompt injection through a tool result (B4) ──▶ 04-05
│   └── over-broad tool: query_metrics returns rows for any host ──▶ 04-03 scopes
├── abuse a scan handle
│   ├── guess/forge (needs handle entropy audit)
│   └── replay a consumed handle (one-shot rule = control; test it)
└── read the DB file out-of-band (sqlite in repo dir; prod: PG network policy)
    └── out of MCP scope — but the model must record it as accepted/external
```

**STRIDE → control-chapter map (the season's plan in one picture):**

```
 STRIDE effect        MCP-shaped threat                    control chapter
 ────────────         ────────────────────                 ──────────────
 Spoofing          ─▶ no caller identity on HTTP        ─▶ 04-02 discovery + 04-03 validation
 Spoofing          ─▶ DNS rebinding to local server     ─▶ 04-04 Origin/Host allowlist
 Tampering         ─▶ SQL from untrusted text           ─▶ parameterization (S03) + 04-06
 Tampering         ─▶ request tampering in transit      ─▶ 04-04 TLS
 Repudiation       ─▶ action with no attributable user   ─▶ 04-03 identity propagation
 Info disclosure   ─▶ tokens in logs / errors / results  ─▶ 04-06
 Info disclosure   ─▶ over-broad tool results           ─▶ 04-03 scopes + 04-05 allowlists
 DoS               ─▶ floods, giant bodies, slow calls  ─▶ governors (01-05/06) + 04-04
 Elevation         ─▶ token for another audience        ─▶ 04-03 audience pinning
 Elevation         ─▶ model talked into write path      ─▶ 04-05 HITL + read-only-first
```

## 9. Code Examples

### 9.1 The threat model as typed data (`threatmodel.py`)

```python
"""threatmodel.py — the monitoring-mcp threat model as a versioned document.

Encoding the model in pydantic makes drift detectable: the surface list is
regenerated from the wire (see surface_scan.py), and the tests assert that
every threat is mitigated-by-a-named-control or accepted-with-a-date.
"""
from __future__ import annotations

import enum
from datetime import date

from pydantic import BaseModel, Field, model_validator


class Stride(str, enum.Enum):
    SPOOFING = "spoofing"
    TAMPERING = "tampering"
    REPUDIATION = "repudiation"
    INFO_DISCLOSURE = "information-disclosure"
    DOS = "denial-of-service"
    ELEVATION = "elevation-of-privilege"


class Boundary(BaseModel):
    """A line where 'who wrote this?' changes answer."""
    name: str
    outside: str
    inside: str
    crossing: str          # what actually crosses (messages, SQL, results)


class Asset(BaseModel):
    name: str
    kind: str              # data | credential | capability | availability
    sensitivity: str       # public | internal | secret
    where: str


class Surface(BaseModel):
    name: str              # must match a wire-observable item (tool/resource name)
    kind: str              # http-endpoint | tool-argument | resource-uri | handle | output
    untrusted_author: str  # who can write it
    reaches: str           # what it can influence


class Threat(BaseModel):
    id: str
    stride: Stride
    surface: str
    description: str
    status: str            # mitigated | accepted | open


class Control(BaseModel):
    id: str
    kind: str             # preventive | detective | corrective
    mitigates: list[str] = Field(default_factory=list)
    implemented_in: str   # file / chapter pointer
    verified_by: str      # test id


class Acceptance(BaseModel):
    threat_id: str
    reason: str
    re_review: date       # an acceptance without a date is a denial


class ThreatModel(BaseModel):
    system: str
    spec_revision: str = "2026-07-28"
    version: str
    last_reviewed: date
    boundaries: list[Boundary]
    assets: list[Asset]
    surfaces: list[Surface]
    threats: list[Threat]
    controls: list[Control]
    acceptances: list[Acceptance] = Field(default_factory=list)

    @model_validator(mode="after")
    def _statuses_are_closed_set(self) -> "ThreatModel":
        allowed = {"mitigated", "accepted", "open"}
        for t in self.threats:
            if t.status not in allowed:
                raise ValueError(f"{t.id}: status must be one of {sorted(allowed)}")
        return self

    def open_threats(self) -> list[str]:
        return [t.id for t in self.threats if t.status == "open"]

    def unmitigated_claims(self) -> list[str]:
        """Threats marked mitigated but named by no control — a modeling bug."""
        controlled = {tid for c in self.controls for tid in c.mitigates}
        return [
            t.id for t in self.threats
            if t.status == "mitigated" and t.id not in controlled
        ]

    def stale_acceptances(self, today: date) -> list[str]:
        return [a.threat_id for a in self.acceptances if a.re_review < today]

    def surfaces_without_threats(self) -> list[str]:
        named = {t.surface for t in self.threats}
        return [s.name for s in self.surfaces if s.name not in named]
```

### 9.2 Deriving the surface list from the wire (`surface_scan.py`)

The registry is ground truth: `tools/list` and `resources/list` are exactly what a hostile client (or a poisoned model) sees.

```python
"""surface_scan.py — enumerate monitoring-mcp's attack surface from the wire."""
from __future__ import annotations

import json
from typing import Any

from mcp import Client

from monitoring_mcp.server import mcp as monitoring_server


async def enumerate_surface(server: Any) -> dict[str, list[dict[str, Any]]]:
    """One tools/list + one resources/list: the surface the model can reach."""
    async with Client(server) as client:
        tools_result = await client.list_tools()
        resources_result = await client.list_resources()

    tools: list[dict[str, Any]] = []
    for tool in tools_result.tools:
        annotations = tool.annotations.model_dump() if tool.annotations else {}
        tools.append({
            "surface": f"tool:{tool.name}",
            "read_only_hint": annotations.get("read_only_hint", False),
            "argument_properties": sorted(tool.input_schema.get("properties", {})),
            "has_output_schema": tool.output_schema is not None,
        })

    resources: list[dict[str, Any]] = [
        {"surface": f"resource:{res.uri}", "mime_type": res.mime_type}
        for res in resources_result.resources
    ]
    return {"tools": tools, "resources": resources}


def to_surface_rows(report: dict[str, list[dict[str, Any]]]) -> list[str]:
    """Flatten to the Surface.name values the threat model must cover."""
    rows = [t["surface"] for t in report["tools"]]
    rows += [r["surface"] for r in report["resources"]]
    # Handles are not in tools/list, but they are caller-supplied strings:
    rows += ["handle:scan_handle", "endpoint:POST /mcp"]
    return rows


if __name__ == "__main__":
    import asyncio

    report = asyncio.run(enumerate_surface(monitoring_server))
    print(json.dumps(report, indent=2))
    print("\nModel must cover:", *to_surface_rows(report), sep="\n  - ")
```

### 9.3 Drift tests: the model that fails CI (`test_threat_model.py`)

```python
"""test_threat_model.py — the threat model is a contract; drift breaks the build."""
from __future__ import annotations

import asyncio
from datetime import date

import pytest

from surface_scan import enumerate_surface, to_surface_rows
from threatmodel import ThreatModel

from monitoring_mcp.server import mcp as monitoring_server


@pytest.fixture()
def model() -> ThreatModel:
    return ThreatModel.model_validate_json(
        (pytest.APP_ROOT / "threat-model.json").read_text()
    )


@pytest.fixture()
def live_surface() -> list[str]:
    report = asyncio.run(enumerate_surface(monitoring_server))
    return to_surface_rows(report)


def test_every_live_surface_is_in_the_model(model: ThreatModel, live_surface: list[str]) -> None:
    """A new tool/resource without a model row fails the build."""
    known = {s.name for s in model.surfaces}
    missing = [name for name in live_surface if name not in known]
    assert not missing, f"unmodeled attack surfaces: {missing}"


def test_every_threat_is_mitigated_or_accepted(model: ThreatModel) -> None:
    assert not model.open_threats(), f"open threats: {model.open_threats()}"


def test_mitigated_claims_name_a_control(model: ThreatModel) -> None:
    assert not model.unmitigated_claims(), "mitigated threats with no control"


def test_acceptances_expire(model: ThreatModel) -> None:
    stale = model.stale_acceptances(date.today())
    assert not stale, f"acceptances past re-review: {stale}"


def test_handle_and_endpoint_are_modeled(model: ThreatModel) -> None:
    """The two surfaces tools/list cannot see must not be forgotten."""
    known = {s.name for s in model.surfaces}
    assert "handle:scan_handle" in known
    assert "endpoint:POST /mcp" in known
```

Run with the model checked in as `threat-model.json` next to the tests. The suite's job is not to prove you are safe; it is to make the *model* impossible to forget.

## 10. Practical Engineering Scenarios

**Scenario A — a new tool joins the fleet.** A teammate proposes `fetch_dashboard(url: str)` for monitoring-mcp: render a Grafana panel image for the model. The threat-model review asks, in order: which surface does it add (`tool:fetch_dashboard`)? Which boundary does it cross that no prior tool crossed (B3 → *outbound* HTTP: SSRF, 04-06)? Which asset does it touch (the server's network position — a capability)? Which STRIDE rows does it open (info disclosure via redirect-following; DoS via huge responses)? The tool ships only with rows for each answer — and the drift test in §9.3 forces the rows to exist before the tool does.

**Scenario B — post-incident model review.** An agent was found calling `query_metrics` with a host name taken verbatim from a log line the model had been shown. Nothing was breached — the SQL was parameterized — but the review question is: which threat did we *think* covered this, and did it? The model's row for B1/B4 (untrusted output → argument influence) should have pointed at 04-05's provenance marking; if it pointed at "the model is instructed to be careful," that row was a control that does not exist, and the incident is the proof.

**Scenario C — the security audit.** An auditor asks "how do you know your MCP servers are safe?" The answer this chapter equips you to give is not an opinion: here is the model (versioned), here is the surface derived from the wire (reproducible), here is each threat bound to a control with a test id, and here are the accepted risks with review dates. That is the difference between *asserting* security and *engineering* it.

## 11. Common Mistakes

1. **Modeling the server, not the system.** The model that omits the host, the model, and the user misses B0, B1, and B4 — the boundaries where MCP's distinctive threats live.
2. **Treating schema validation as authorization.** A type-checked `host: str` proves shape, not the caller's right to that host. Scopes (04-03) are the right to act; schemas are the grammar of the action.
3. **Listing surfaces from memory.** The registry is on the wire. Enumerate with `tools/list`/`resources/list` (§9.2) or your model is a recitation of last release.
4. **Confusing "mitigated" with "intended."** A control nobody wired to a test is a plan. The `unmitigated_claims()` check exists to catch exactly this.
5. **Accepting risks forever.** "We accept prompt injection risk for now" with no date and no re-review trigger is how a temporary decision becomes an architecture.
6. **Forgetting availability as an asset.** Unbounded scans, unlimited result sizes, and permissive CORS on an unauthenticated endpoint are DoS findings, not style issues. The governors are controls; document them as such.
7. **Threat-modeling once.** The model that does not change when `server.py` changes is a historical document, and a misleading one.

## 12. Security Implications

This chapter's direct security output is *sight*: the enumerated surfaces and named threats are what the next five chapters act on. Three implications deserve emphasis. First, **the model is an input channel**: every argument your handlers receive has passed through an LLM that may have been influenced, so B1 threats apply to every tool without exception — including the ones with `readOnlyHint`. Second, **output is an input**: B4 means your result text is prompt text, and a monitoring system that faithfully returns attacker-controlled strings (host names, service labels from the registry) is an injection relay; 04-05 builds the provenance discipline that contains it. Third, **the spec's own security pages are the floor, not the ceiling**: the Authorization Security Considerations (2026-07-28) name token theft, mix-up attacks, open redirection, confused deputies, and audience restriction — your model must cover all of them *plus* everything specific to your data and infrastructure.

## 13. Performance Considerations

Threat modeling is cheap; its controls are where performance is spent. Budget deliberately: the surface scan (§9.2) is two list calls and fits in any CI job. The drift tests run with the rest of your suite — they are pure data comparisons. The expensive controls arrive in later chapters and each has a cost line worth pre-allocating now: token validation (04-03) is a JWKS fetch plus a signature check per request — cache the JWKS, budget ~microseconds per call after the first; TLS termination (04-04) belongs at the proxy, not the app; output caps and timeouts (already present from Season 01) cost nothing new but should be *documented* as controls so nobody "optimizes" them away. A threat model that ignores the cost of its controls produces controls that get disabled in production — which is a threat (tampering with your own mitigation, by you).

## 14. Engineering Trade-offs

- **Model depth vs. maintenance.** A 400-row model nobody updates is worse than a 40-row model wired to CI. Prefer coarse rows that the drift tests can check over exhaustive prose.
- **Derived surfaces vs. hand-written.** Deriving from the wire (§9.2) guarantees freshness for tools/resources but cannot see handles, endpoints, or environment — keep a hand-maintained supplement for exactly those, and test that it exists.
- **Accept vs. mitigate.** Mitigation has ongoing cost (code, tests, review); acceptance has tail risk. The dated acceptance is the honest middle: it makes the tail risk visible and scheduled.
- **STRIDE vs. attack trees.** STRIDE generates breadth (nothing forgotten by category); attack trees generate depth (one goal, all paths). Use STRIDE for the model's rows and attack trees for the two or three threats that dominate your risk — for monitoring-mcp, unauthenticated read and injection-through-results.
- **Central model vs. per-server models.** The fleet could share one model or each server could own one. Per-server models match ownership and review cadence; a shared "fleet threats" annex covers what is common (transport, tokens). This season's project uses per-server models plus a shared annex.

## 15. Official References

All URLs accessed 2026-12-21. Spec pages are the 2026-07-28 revision; RFCs cited by number; OAuth 2.1 cited as a draft.

1. MCP Specification — Authorization (overview): https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization — protocol requirements (OPTIONAL; HTTP SHOULD conform; STDIO SHOULD NOT, credentials from the environment), roles, scope selection, step-up flow.
2. MCP Specification — Authorization Security Considerations: https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations — token audience binding, token theft, confused deputy problem, access token privilege restriction.
3. MCP Specification — Streamable HTTP transport: https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http — § Security & Endpoint (Origin validation, localhost binding, authentication SHOULD), § Server Validation (`-32020`).
4. MCP Specification — stdio transport: https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio — stdout is the wire; stderr for logs.
5. MCP Specification — Deprecated features registry: https://modelcontextprotocol.io/specification/2026-07-28/deprecated — lifecycle of deprecated features (relevant to supply-chain review of third-party servers).
6. MCP Security Best Practices (tutorial, referenced normatively by the spec's security page): https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices — token passthrough, confused deputy problem.
7. Python SDK — Deploy & scale (`docs_run_deploy.md`): https://modelcontextprotocol.io/python-sdk/deploy — Host/Origin allowlist, `421`/`403` behavior, DNS-rebinding protection.
8. OWASP Top 10 for LLM Applications (community-tier supplementary source, per this academy's source policy): https://genai.owasp.org/llm-top-10/ — prompt injection and excessive agency as leading LLM application risks.
9. Microsoft SDL — STRIDE threat categorization (methodology reference): https://learn.microsoft.com/en-us/azure/security/fundamentals/stride-model — the effect taxonomy used in §4.5.

## 16. Practical Exercises

Work `exercises/exercise-04-01.md`. You will build the full threat model for monitoring-mcp as data, derive its surface from the wire, write the drift tests, run STRIDE against a proposed new tool (a URL fetcher — deliberately, because 04-06 will harden it), and debug a model that claims a control the code does not have. The final exercise is a design task: the consent boundary (B0) for the fleet-client, in writing.

## 17. Knowledge Review

1. **Q: Why is the model (LLM) itself a trust boundary crossing rather than a trusted component?**
   **A:** Because the model's output — the `tools/call` arguments — is derived from context that may contain attacker-authored text (tool results, resource bodies, user-provided documents). The arguments arrive well-typed but with inferred intent; validation of shape cannot restore authenticity of purpose. This is boundary B1, and it is why every tool argument is attacker-influenced by default.
2. **Q: What does the Streamable HTTP page make MUST for local servers, and what attack does it stop?**
   **A:** "Servers MUST validate the `Origin` header on all incoming connections to prevent DNS rebinding attacks" (with an invalid `Origin` answered by `403 Forbidden`); servers SHOULD additionally bind only to localhost and SHOULD implement authentication. The attack: a remote web page rebinding a DNS name to `127.0.0.1` and driving the local server from the browser.
3. **Q: Name the six threat classes of the MCP catalog and the chapter of this season that owns each control.**
   **A:** Untrusted tool output (04-05), confused deputy (04-06), SSRF (04-06), credential exposure (04-06 + 04-04), resource exhaustion (governors from 01-05/01-06, hardened in 04-04), tool poisoning (04-05).
4. **Q: Why are the Season 01 output caps and timeouts security controls rather than performance tuning?**
   **A:** They bound what a single request can cost — in CPU, wall-clock, memory, and model context. Without them, one call (or one flood) is an availability threat against the server and the model's context window; with them, the worst case is a bounded, logged failure. A control that bounds a threat is a security control regardless of which team configured it.
5. **Q: What makes a threat-model row "covered," in this chapter's discipline?**
   **A:** Status `mitigated` requires a named control, and the control must name a test that verifies it; status `accepted` requires a written reason and a re-review date. A row with neither is `open`, and the drift tests fail the build on open rows.

## 18. Chapter Examination

The graded assessment for this chapter is `assessments/season-04/quizzes/quiz-04-01.md`. It tests boundary identification (given a message, name the boundary it crossed), STRIDE generation against a concrete tool, the MCP threat catalog with its control chapters, and the living-document discipline (what the drift tests assert and why).

Chapter 04-02 turns the largest `open` row in your fresh model — *the HTTP endpoint has no caller identity* — into the MCP authorization model: OAuth 2.1, RFC 9728 Protected Resource Metadata, and the discovery flow that lets a client that has never met your server find out how to prove itself.
