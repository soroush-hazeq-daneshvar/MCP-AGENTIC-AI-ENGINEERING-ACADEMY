# Chapter 02-12: Versioning, Protocol Errors, Interoperability, and the SEP Process

```
Chapter:      02-12
Title:        Versioning, Protocol Errors, Interoperability, and the SEP Process
Est. time:    4–6 hours
Prerequisites: Season 02 chapters 02-01..02-11 (this is the season finale)
Lesson file:  seasons/season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md
Exercises:    seasons/season-02/exercises/exercise-02-12.md
Quiz:         assessments/season-02/quizzes/quiz-02-12.md
Spec revision: 2026-07-28 (primary); full revision timeline 2024-11-05 → 2026-07-28
```

## 1. Chapter Introduction

Season 02 opened with the wire format and closes with the machinery that keeps the
wire format *honest over time*: how clients and servers agree on a protocol version
(per request, in `2026-07-28` — no handshake), how the error-code space is
partitioned so implementations cannot collide, how a protocol evolves additively
while deprecating loudly, and how the whole process runs in public through SEPs and
the changelog. This is the chapter you will reread every time a new revision drops.

It is also the season's capstone in a practical sense: the code artifact is an
**interoperability test harness** for your raw server — a version matrix that
probes supported versions, exercises the `-32022` negotiation, checks capability
gating (`-32021`), validates header handling (`-32020`), and walks the dual-era
compatibility matrix from the spec. If your server passes this harness, it will
interoperate; if it fails, you have found a bug before your users did.

We close with a preview of Season 03 — the official SDKs (Python `mcp` v2,
TypeScript v2 split packages, Rust `rmcp`) — one paragraph each, no API teaching,
just enough to know what you will be trading your hand-built dispatcher for.

> **Spec sources for this chapter** (local corpus, downloaded 2026-12-19):
> `basic__versioning.mdx` (Versioning and Compatibility, rev `2026-07-28`),
> `basic__index.mdx` (error-code allocation, rev `2026-07-28`), `changelog.mdx`
> (rev `2026-07-28`), `deprecated.mdx` (registry, rev `2026-07-28`),
> `basic__transports__stdio.mdx` + `basic__transports__streamable-http.mdx` (era
> detection, rev `2026-07-28`), `schema.ts` (rev `2026-07-28`).

## 2. Learning Objectives

After completing this chapter you can:

1. State the version-negotiation model of rev `2026-07-28`: version declared on
   every request in `_meta` (and mirrored in the HTTP header), no handshake;
   unsupported version → `-32022` `UnsupportedProtocolVersionError` listing
   supported versions; client SHOULD pick from the list and retry.
2. Explain extension negotiation: the `extensions` capability map, the mandatory
   prefixed naming, and the fallback rule (revert to core behavior or reject).
3. Recite the error-code allocation policy: JSON-RPC standard codes;
   `-32000..-32019` legacy (closed); `-32020..-32099` reserved for the MCP
   specification (`-32020` HeaderMismatch, `-32021`
   MissingRequiredClientCapability, `-32022` UnsupportedProtocolVersion);
   grandfathered reserved codes (`-32002`, `-32042`); where application codes go.
4. Explain backward/forward compatibility as the spec frames it — modern, legacy,
   dual-era; era detection per transport; the nine-row compatibility matrix; and
   the additive-evolution discipline (capability-gated features, `resultType`
   absent = `"complete"`).
5. Apply the interoperability checklist for servers (the "writing interoperable
   servers" discipline assembled from the spec's MUSTs).
6. Describe the feature lifecycle policy (SEP-2596): Active → Deprecated → Removed,
   the minimum twelve-month deprecation window, the registry as a derived view kept
   consistent with the normative per-feature notices and changelog.
7. Track spec evolution: the SEP process (PR-based, `seps/` directory, PR-derived
   numbering, status via labels — SEP-1850), the changelog, and the revision
   timeline `2024-11-05` → `2025-03-26` → `2025-06-18` → `2025-11-25` →
   `2026-07-28`.
8. Build and run a conformance-oriented interoperability harness for a raw server:
   version matrix, capability gating, header validation, era detection.

## 3. Prerequisites

- **Season 02**: everything — `_meta` (02-01..02-03), utilities and error codes
  (02-08), MRTR (02-09), tasks and the extension mechanism (02-10), transports and
  era detection (02-11).
- **Season 01**: the dispatcher's error taxonomy (`01-03`) — this chapter
  formalizes it.
- Python 3.12, pydantic v2, httpx, pytest.

## 4. Theory: Detailed Explanation

### 4.1 Version negotiation — no handshake, every request declares

"There is no negotiation handshake. Every request carries its protocol version, and
the server accepts or rejects each request independently" (Versioning, rev
`2026-07-28`). The client declares its version in
`_meta["io.modelcontextprotocol/protocolVersion"]` (required on every request); on
HTTP it is also mirrored in the `MCP-Protocol-Version` header, which MUST match the
body (mismatch → `400` + `-32020`, chapter 02-11).

If the server does not implement the requested version — unknown, or a known
version it chose not to support — it **MUST** respond with
`UnsupportedProtocolVersionError`:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "error": {
    "code": -32022,
    "message": "Unsupported protocol version",
    "data": { "supported": ["2026-07-28", "2025-11-25"], "requested": "1900-01-01" }
  }
}
```

The client **SHOULD** select a mutually supported version from the `supported`
list and retry, or surface an error to the user if none exists. Servers **MUST**
implement `server/discover`; clients **MAY** call it before any other request to
learn supported versions up front, but are not required to — invoking any RPC
inline and handling `-32022` is equally conformant. On HTTP, the same negotiation
surfaces as `400 Bad Request` with the `-32022` body (Streamable HTTP, rev
`2026-07-28`).

### 4.2 Extension negotiation

Extensions are advertised in the `extensions` field of capabilities — a map of
extension identifiers to per-extension settings objects. Extension identifiers
**MUST** follow the `_meta` key naming rules with a mandatory prefix (the
`io.modelcontextprotocol/`-style reverse-DNS convention; any prefix whose second
label is `modelcontextprotocol` or `mcp` is reserved for MCP use). An empty object
indicates support with no additional settings. The tasks extension (02-10) is the
example you have implemented: `"extensions": {"io.modelcontextprotocol/tasks": {}}`.

If one party supports an extension and the other does not, the supporting party
**MUST** either revert to core protocol behavior or reject the request with an
appropriate error; extensions **SHOULD** document their expected fallback. This is
the additive-evolution rule in one sentence: new behavior ships *behind* a
negotiated extension, and the core contract never breaks.

### 4.3 The error-code allocation policy

MCP uses the standard JSON-RPC 2.0 codes (`-32700`, `-32600`..`-32603`) for protocol
failures. JSON-RPC reserves `-32000..-32099` for implementation-defined server
errors; rev `2026-07-28` partitions it (base spec, Error Codes):

- **`-32000` to `-32019` — legacy.** Allocated by implementations before the policy
  existed. New codes **MUST NOT** be allocated here; new implementations **SHOULD
  NOT** use codes from this sub-range at all. Receivers **MUST NOT** assume any
  specific meaning — apart from `-32002` (below).
- **`-32020` to `-32099` — reserved for the MCP specification.** Defined
  exclusively by the spec and recorded in the schema; implementations **MUST NOT**
  emit any code from this sub-range that the spec does not define, and **MUST** use
  defined codes only with their specified meanings.

The spec-defined codes (rev `2026-07-28`):

| Code | Name | Meaning |
|---|---|---|
| `-32020` | `HeaderMismatch` | HTTP headers do not match the body, or required headers are missing/malformed |
| `-32021` | `MissingRequiredClientCapability` | Request needs a client capability the client did not declare (`data.requiredCapabilities` lists them) |
| `-32022` | `UnsupportedProtocolVersion` | Version not supported; `data.supported` lists supported versions |

Codes defined by earlier protocol versions remain reserved and MUST NOT be emitted
by implementations of this version: `-32002` — resource not found (`2025-11-25`
and earlier; replaced by `-32602`; clients SHOULD still accept it from older
servers); `-32042` — URL elicitation required (`2025-11-25` only). Application
error codes SHOULD be allocated **outside** the JSON-RPC reserved range
(`-32768` to `-32000`); the rest of the integer space is yours. Purely local errors
(e.g., an SDK-internal timeout) are not assigned codes — implementations surfacing
them in JSON-RPC-shaped structures must ensure they cannot be mistaken for peer
errors.

The engineering discipline this encodes: **error codes are a shared namespace with
an owner**. You met the grandfathered `-32002` in 02-05 (resources) and the
renumbering story in the changelog — the `2026-07-28` draft codes
`-32001`/`-32003`/`-32004` were renumbered to `-32020`/`-32021`/`-32022` precisely
to respect this partition.

### 4.4 Backward and forward compatibility — the era model

The spec's terminology (Versioning, rev `2026-07-28`):

- **Modern**: revisions conveying version, identity, and capabilities as per-request
  metadata (`2026-07-28` and later).
- **Legacy**: revisions establishing a session with an `initialize` handshake
  (`2025-11-25` and earlier).
- **Dual-era**: an implementation supporting both.

A server that wishes to support both **MAY** implement both behaviors, selecting
from how the client opens: a request carrying modern per-request `_meta` is served
statelessly per the modern revision; an `initialize` request selects legacy
semantics scoped to the stdio process or the (legacy) session. A dual-era server
**MAY** serve both eras concurrently on the same endpoint or process.

Era detection is transport-specific (02-11 has the details): stdio probes with
`server/discover` and falls back on any error that is not a recognized modern
error; HTTP attempts a modern request and inspects the body of a `400` before
falling back. A recognized modern JSON-RPC error identifies a modern server — the
client retries with a supported version rather than falling back; anything else
identifies a legacy server. The era determination is a property of the *server*,
not of individual requests: clients **SHOULD** cache it for the lifetime of the
server process (stdio) or origin (HTTP), and **MAY** persist it across restarts of
the same server configuration, re-probing if the cached assumption later fails.

The compatibility matrix (Versioning, rev `2026-07-28`) — nine rows, three
outcomes:

| Client | Server | Outcome |
|---|---|---|
| Modern | Modern | Works; `-32022` on mismatch → retry with supported version |
| Modern | Legacy | **Fails** (implementation-defined error, silence, or era-ambiguous processing); stdio: probe first to fail deterministically |
| Modern | Dual-era | Works (served statelessly) |
| Dual-era | Modern | Works (stays modern) |
| Dual-era | Legacy | Works (falls back to `initialize`; possibly further to HTTP+SSE) |
| Dual-era | Dual-era | Works (mutually supported modern version if any) |
| Legacy | Modern | **Fails** — legacy clients have no fall-forward mechanism; a modern-only server SHOULD name its supported versions in any error returned to `initialize`, as that message may be the only diagnostic the legacy client can show |
| Legacy | Dual-era | Works (served per the negotiated legacy revision) |
| Legacy | Legacy | Works per the legacy revision (out of scope) |

**Additive evolution.** The forward-compatibility rules you have implemented all
season are the matrix's foundation: unknown `resultType` is invalid but *absent*
`resultType` MUST be treated as `"complete"` (older servers); unknown methods
yield `-32601`; new features ride capabilities and extensions, never new
obligations; `_meta` keys are namespaced so unknown keys can be ignored.

### 4.5 The interoperability checklist for servers

Assembled from the normative statements of rev `2026-07-28` — the list your harness
will enforce:

1. **`_meta` gate on every request**: require
   `io.modelcontextprotocol/protocolVersion` and `clientCapabilities`; missing →
   `-32602` (HTTP: `400`).
2. **Version handling**: unsupported version → `-32022` with `data.supported`
   (HTTP: `400`); never guess.
3. **`server/discover` implemented** (MUST) with `supportedVersions`, capabilities,
   `serverInfo` in result `_meta` (SHOULD), and cache hints.
4. **Capability honesty**: never emit `inputRequests` for undeclared client
   capabilities (`-32021` when required); never rely on capabilities the client did
   not declare; advertise only what you implement (extensions included).
5. **Error-code discipline**: JSON-RPC standard codes for protocol failures;
   spec-reserved codes only with their meanings; application codes outside the
   reserved range; never emit `-32002`/`-32042`.
6. **`resultType` on every result**; treat clients that ignore it as their problem,
   and never send `input_required` outside `tools/call`/`resources/read`/
   `prompts/get`.
7. **Statelessness**: no connection-scoped behavior; per-request credentials may
   vary results; cross-call state only via explicit server-minted handles.
8. **Transport conformance**: framing rules, header validation (`-32020`),
   Origin checks (HTTP), stderr discipline (stdio), cancellation semantics per
   transport.
9. **Deprecation hygiene**: deprecated features flagged, migration paths documented
   (registry + per-feature notices), no new adoption of Roots/Sampling/Logging.
10. **Determinism**: stable list ordering, stable cursors, idempotent-ish behavior
    where clients may retry (no resumability means retries *will* happen).

### 4.6 The feature lifecycle policy (SEP-2596)

The governance section of the changelog (rev `2026-07-28`) records the adoption of
a specification feature lifecycle and deprecation policy defining **Active**,
**Deprecated**, and **Removed** feature states, a **minimum twelve-month
deprecation window**, and a registry of deprecated features. Features typically
enter the spec with an experimental designation on their own pages (e.g., tasks in
`2025-11-25`: "currently considered **experimental**"; URL-mode elicitation:
introduced in `2025-11-25`, "design and implementation may change"), then become
Active; SEP-2596 formalizes the rest of the arc.

A Deprecated feature remains part of the specification but is scheduled for
removal: new implementations **SHOULD NOT** adopt it, and existing implementations
**SHOULD** migrate before the feature's earliest removal. The earliest removal marks
when a feature becomes *eligible* for removal; actual removal is a Core Maintainer
decision taken during release preparation and may happen later
(deprecated.mdx, rev `2026-07-28`).

One nuance the registry itself is careful about: the registry is "a derived view
kept consistent with the per-feature deprecation notices and changelog entries,
which are the normative records." When a deprecation matters to your implementation,
read the feature page's notice and the changelog entry — the registry is the
index, not the law. As of rev `2026-07-28`, the Deprecated list holds: Roots,
Sampling, Logging (SEP-2577, earliest removal ≥ 2027-07-28); Dynamic Client
Registration (PR #2858, migrate to Client ID Metadata Documents);
`includeContext: "thisServer"`/`"allServers"` (SEP-2596, deprecated since
`2025-11-25`); and the HTTP+SSE transport (deprecated since `2025-03-26`). No
feature has been Removed under the policy yet.

### 4.7 Tracking spec evolution — SEPs, changelog, and the timeline

**The SEP process.** The changelog's process section (rev `2026-07-28`) records the
formalized PR-based SEP workflow: markdown files in the `seps/` directory,
PR-derived numbering, sponsor responsibilities, and status management via PR
labels (SEP-1850). Every breaking or structural change you have met this season
carries a SEP number: SEP-2322 (MRTR), SEP-2575 (stateless protocol), SEP-2577
(deprecations), SEP-2567 (session removal), SEP-2663 (tasks extension), SEP-2596
(lifecycle), SEP-2549 (caching), SEP-2164 (resource error code). When you need the
*why* behind a rule, the SEP is the design document; the spec page is the *what*.

**The changelog.** Each revision's changelog lists major changes, minor changes,
deprecations, and governance/process updates — read it before writing any
"what changed when" statement. The revision timeline (changelog + registry):

| Revision | Headline changes |
|---|---|
| `2024-11-05` | Initial spec: HTTP+SSE and stdio transports, tools/resources/prompts |
| `2025-03-26` | **Streamable HTTP replaces HTTP+SSE** (HTTP+SSE deprecated) |
| `2025-06-18` | Elicitation, structured tool output, OAuth protected-resource metadata; **JSON-RPC batching REMOVED** |
| `2025-11-25` | Tasks (experimental), URL-mode elicitation, `includeContext` soft-deprecated |
| `2026-07-28` | Stateless protocol (no `initialize`), `server/discover`, MRTR, per-request `_meta`, sessions + GET stream + SSE resumability removed, ping/`logging/setLevel` removed, caching hints, tasks → extension, Roots/Sampling/Logging deprecated |

**Conformance testing thinking.** The spec is prose; your server is code; the gap
between them is where interop dies. The harness pattern: encode the checklist as
executable assertions — a version matrix (each supported version × each request
kind), capability-gating probes (expect `-32021`), header-validation probes (expect
`-32020`), era probes (modern/legacy/dual-era expectations from the matrix), and
negative tests for every MUST NOT. The local corpus's `schema-2026-07-28.json` (the
JSON Schema export of the canonical TypeScript schema) can drive structural
validation of your responses — the same jsonschema workflow you used in Season 01.

### 4.8 Season 03 preview — the SDK landscape (one paragraph each, no APIs)

Season 02 is raw protocol by design: you now know what the SDKs automate. Season 03
teaches them hands-on; the landscape as of late 2026:

- **Python — `mcp` v2.** The official Python SDK, aligned with the `2026-07-28`
  stateless model, with `MCPServer` and `Client` abstractions over the transports
  you hand-built in 02-11. It replaces your dispatcher, framing loops, and era
  probes with configuration; your Season 02 knowledge is exactly the layer you
  will be looking *through* when it misbehaves.
- **TypeScript — v2 split packages.** The official TypeScript SDK ships as
  `@modelcontextprotocol/server` and `@modelcontextprotocol/client` (split from the
  original single package), with Standard Schema support for tool input/output
  validation — the JSON Schema discipline of 02-07/02-08, typed.
- **Rust — `rmcp`.** The official Rust implementation (sponsored under the
  modelcontextprotocol organization), for high-performance servers and clients;
  the same protocol, the same SEPs, compiled.

The point of the preview is calibration, not teaching: every SDK is a convenience
wrapper over the wire format you can now read, write, and debug raw.

## 5. Fundamental Concepts

1. **Per-request versioning** — the version travels with every request; negotiation
   is a retry loop, not a handshake.
2. **Error codes are governed** — `-32020..-32099` belongs to the spec;
   `-32000..-32019` is closed legacy; application codes live outside the reserved
   range.
3. **Era is a server property** — modern/legacy/dual-era; detect once per
   process/origin, cache, re-probe on failure.
4. **Additive evolution** — new behavior ships behind capabilities and extensions;
   absent fields mean old behavior (`resultType` absent = `"complete"`); unknown
   methods error cleanly.
5. **Deprecation is a process** — Active → Deprecated (≥12 months, registry +
   normative notices) → Removed (maintainer decision at release time).
6. **SEPs are the design record** — PR-based, numbered, labeled; the changelog is
   the release record; the registry is the derived index.
7. **Conformance is testable** — every MUST/MUST NOT is an assertion waiting for a
   harness.
8. **SDKs are wrappers** — Season 03's SDKs automate the raw protocol you can now
   build from scratch.

## 6. Technical Architecture

The interoperability harness as a system:

```text
┌───────────────────── INTEROP HARNESS (pytest) ─────────────────────┐
│                                                                    │
│  ┌──────────────┐   ┌────────────────┐   ┌──────────────────────┐ │
│  │ version      │   │ capability     │   │ era probes           │ │
│  │ matrix       │   │ gating checks  │   │ (stdio + HTTP)       │ │
│  │ 2026-07-28 × │   │ -32021 cases   │   │ modern/legacy/dual   │ │
│  │ 2025-11-25 × │   │ undeclared     │   │ expected outcomes    │ │
│  │ request kinds│   │ caps, ext caps │   │ from the matrix      │ │
│  └──────┬───────┘   └───────┬────────┘   └──────────┬───────────┘ │
│         │                   │                       │             │
│         ▼                   ▼                       ▼             │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │ assertion library: spec rules as code                        │  │
│  │  - _meta gate → -32602/400      - resultType on results     │  │
│  │  - -32022 + data.supported       - input_required only on    │  │
│  │  - -32020 on header mismatch       the three MRTR methods     │  │
│  │  - -32021 + requiredCapabilities - no -32002/-32042 emitted  │  │
│  │  - 404 + -32601 unknown method   - deprecated features off   │  │
│  └──────────────────────────┬──────────────────────────────────┘  │
│                             │                                     │
│         ┌───────────────────┼───────────────────┐                 │
│         ▼                   ▼                   ▼                 │
│  ┌─────────────┐    ┌──────────────┐    ┌──────────────┐          │
│  │ raw server  │    │ schema-2026- │    │ report:      │          │
│  │ (in-proc)   │    │ 07-28.json   │    │ pass/fail per│          │
│  │ under test  │    │ (jsonschema  │    │ checklist    │          │
│  └─────────────┘    │  validation) │    │ item         │          │
│                     └──────────────┘    └──────────────┘          │
└────────────────────────────────────────────────────────────────────┘
```

Design decisions:

- **In-process transport for speed, socket transport for realism.** Most checks run
  against the dispatcher directly (fast, deterministic); a smoke subset runs over
  real stdio/HTTP sockets to catch framing and header bugs the in-proc path cannot.
- **The assertion library is the checklist.** Each §4.5 item is one function with a
  docstring citing the spec sentence — the harness doubles as executable
  documentation.
- **The version matrix is data, not code.** Rows: (supported version × request kind
  × expectation). Adding `2026-XX-XX` support to your server means adding a row,
  not writing new tests.
- **Schema validation as a backstop.** Every response the server emits is validated
  against the exported JSON Schema (`schema-2026-07-28.json`) — catching shape
  drift the hand-written assertions miss.

## 7. Internal Execution Details

**The version matrix walk.** For each supported version (e.g. `2026-07-28`,
`2025-11-25` in a dual-era server) and each request kind (`server/discover`,
`tools/list`, `tools/call`, `prompts/get`), the harness sends a well-formed request
and asserts: success shape, `resultType` presence, and correct error codes on the
negative variants (bad version → `-32022` + `supported`; missing `_meta` →
`-32602`). The unsupported-version probe sends `"1999-01-01"` and asserts the
`supported` list is present and non-empty — the client's retry depends on it.

**Capability-gating checks.** Three probes: (1) a request without `elicitation`
declared against an MRTR-requiring tool → expect `-32021` with
`data.requiredCapabilities` containing `elicitation`; (2) an extension-optional
path (tasks) with a client that did not advertise the extension → expect core
fallback behavior, never a task handle; (3) a client that declares everything →
full behavior. These encode the MUST NOTs of 02-09/02-10.

**Era probes.** Against the same server: a modern request (valid `_meta`) must
succeed; an `initialize` (legacy) must be answered if the server is dual-era (and
then `ping` works, per 02-08); a modern-only server must reject `initialize` with
an error that — per the spec's SHOULD — names its supported versions, because a
legacy client has no fall-forward mechanism and this message may be its only
diagnostic.

**Header-validation checks (HTTP lane).** Mutate one header at a time
(`MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`) and expect `400` + `-32020`;
delete them and expect the same; send a Base64-sentinel `Mcp-Name` and expect
correct decoding (the value matches the body after decode).

**Schema backstop.** Load `schema-2026-07-28.json`, extract the definition for each
result type (`DiscoverResult`, `ListToolsResult`, `CallToolResult`,
`GetPromptResult`, `InputRequiredResult`, …), and validate every response the
matrix collects. One caveat: the schema is the *source of truth's export* — when
prose and schema disagree, check the canonical `schema.ts` first (the anchor rule
of this whole season).

**Reporting.** The harness emits one line per checklist item: `PASS/FAIL — item —
spec citation`. A FAIL with a citation is a bug report; a PASS with a citation is
your conformance statement.

## 8. Diagrams

**Version negotiation (retry loop):**

```text
 Client                                        Server
   │ request (_meta: protocolVersion "1999-01-01")
   │───────────────────────────────────────────►│
   │◄───────────────────────────────────────────│
   │   error -32022 UnsupportedProtocolVersion   │
   │   data.supported: ["2026-07-28",            │
   │                    "2025-11-25"]           │
   │ client SHOULD pick one and retry            │
   │ request (_meta: protocolVersion "2026-07-28")
   │───────────────────────────────────────────►│
   │◄───────────────────────────────────────────│ result (resultType: "complete")
```

**The era decision tree (client side, cached per server/origin):**

```text
                send modern request / discover probe
                              │
        ┌─────────────────────┼──────────────────────┐
   recognized modern     success                other error /
   error (-32022 etc.)      │                   timeout
        │                    │                       │
        ▼                    ▼                       ▼
   modern server         modern server          LEGACY server
   retry with a         (era = modern;          (era = legacy;
   supported version    cache it)               initialize handshake)
   (do NOT fall back)                            cache it
```

**Error-code space map (rev `2026-07-28`):**

```text
-32768 ... -32000  JSON-RPC reserved (standard + implementation range)
  -32700 parse  -32600 invalid  -32601 method  -32602 params  -32603 internal
  -32000..-32019  LEGACY sub-range: closed for new codes; no assumed meanings
                  (exception: -32002 resource-not-found, pre-2026 — accept, never emit)
  -32020..-32099  RESERVED FOR THE MCP SPECIFICATION
                  -32020 HeaderMismatch
                  -32021 MissingRequiredClientCapability
                  -32022 UnsupportedProtocolVersion
                  (also reserved, never emit: -32042 URL-elicitation-required, 2025-11-25)
  ... rest of integer space: application-defined errors (SHOULD live here)
```

## 9. Code Examples

### 9.1 The spec-rule assertion library

```python
"""Assertions as spec citations — every check names its rule.
Sources: basic__index.mdx + basic__versioning.mdx (rev 2026-07-28)."""
from __future__ import annotations

from typing import Any

SUPPORTED_VERSIONS: list[str] = ["2026-07-28", "2025-11-25"]


def assert_meta_gate(server: Any) -> None:
    """A request missing required _meta fields is malformed → -32602 (HTTP: 400)."""
    resp = server.dispatch({"jsonrpc": "2.0", "id": 1, "method": "tools/list",
                            "params": {}})          # no _meta at all
    assert resp["error"]["code"] == -32602, "missing _meta must be -32602"


def assert_version_negotiation(server: Any) -> None:
    """Unsupported version → -32022 with data.supported (Versioning, 2026-07-28)."""
    resp = server.dispatch({"jsonrpc": "2.0", "id": 2, "method": "tools/list",
        "params": {"_meta": {
            "io.modelcontextprotocol/protocolVersion": "1999-01-01",
            "io.modelcontextprotocol/clientCapabilities": {}}}})
    err = resp["error"]
    assert err["code"] == -32022
    supported = err["data"]["supported"]
    assert isinstance(supported, list) and supported, "supported list is required"
    assert any(v in SUPPORTED_VERSIONS for v in supported)


def assert_capability_gating(server: Any) -> None:
    """Missing required client capability → -32021 with requiredCapabilities."""
    resp = server.dispatch({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "rollback", "arguments": {"service": "api"},
                   "_meta": {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {}}}})   # no elicitation
    assert resp["error"]["code"] == -32021
    assert "elicitation" in resp["error"]["data"]["requiredCapabilities"]


def assert_result_type(server: Any) -> None:
    """Every result carries resultType; absent (older server) == 'complete'."""
    resp = server.dispatch({"jsonrpc": "2.0", "id": 4, "method": "server/discover",
        "params": {"_meta": {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {}}}})
    assert resp["result"].get("resultType", "complete") == "complete"


def assert_no_reserved_codes(server: Any, emitted: set[int]) -> None:
    """Implementations MUST NOT emit -32002/-32042 or undefined -3202x codes."""
    assert -32002 not in emitted and -32042 not in emitted
    assert not ({-32023, -32024, -32025} & emitted)  # undefined in this revision
```

### 9.2 The version-matrix walk

```python
"""Version matrix: (supported version × request kind) → expectations."""
from __future__ import annotations

from typing import Any

import pytest

REQUEST_KINDS: list[str] = ["server/discover", "tools/list", "prompts/list",
                            "tools/call", "prompts/get"]


def make_request(kind: str, version: str, caps: dict[str, Any] | None = None) -> dict[str, Any]:
    params: dict[str, Any] = {"_meta": {
        "io.modelcontextprotocol/protocolVersion": version,
        "io.modelcontextprotocol/clientCapabilities": caps or {}}}
    if kind == "tools/call":
        params.update({"name": "get_metrics", "arguments": {"host": "db-1"}})
    if kind == "prompts/get":
        params.update({"name": "deploy_summary", "arguments": {"service": "api"}})
    return {"jsonrpc": "2.0", "id": 99, "method": kind, "params": params}


@pytest.mark.parametrize("version", ["2026-07-28", "2025-11-25"])
@pytest.mark.parametrize("kind", REQUEST_KINDS)
async def test_version_matrix(raw_server: Any, version: str, kind: str) -> None:
    resp = await raw_server.dispatch(make_request(kind, version))
    if "error" in resp:
        # Legacy-era methods may legitimately fail on the modern lane and vice
        # versa — but only with the documented codes, never -3202x misuse.
        assert resp["error"]["code"] in (-32601, -32602, -32022)
    else:
        assert resp["result"].get("resultType", "complete") == "complete"


async def test_unsupported_version_lists_supported(raw_server: Any) -> None:
    resp = await raw_server.dispatch(make_request("tools/list", "1900-01-01"))
    assert resp["error"]["code"] == -32022
    assert set(resp["error"]["data"]["supported"]) >= {"2026-07-28"}
```

### 9.3 The era-probe harness (dual-era expectations)

```python
"""Era probes: the client-side decision tree as tests (Versioning, rev 2026-07-28)."""
from __future__ import annotations

from typing import Any


async def probe_era_stdio(send: Any, timeout_s: float = 1.0) -> str:
    """Returns 'modern', 'modern-wrong-version', or 'legacy'."""
    try:
        resp = await send("server/discover", {"_meta": {
            "io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientCapabilities": {}}})
    except TimeoutError:
        return "legacy"                       # no response → legacy (spec rule 3)
    if "result" in resp:
        return "modern"
    code = resp.get("error", {}).get("code")
    if code == -32022:
        return "modern-wrong-version"         # retry with supported[]; do NOT fall back
    return "legacy"                           # any other error → legacy


async def test_dual_era_server_answers_both_lanes(dual_server: Any) -> None:
    # Modern lane: per-request _meta, no initialize.
    modern = await dual_server.dispatch({"jsonrpc": "2.0", "id": 1,
        "method": "server/discover", "params": {"_meta": {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {}}}})
    assert "result" in modern and "supportedVersions" in modern["result"]

    # Legacy lane: initialize selects legacy semantics (ping then works).
    init = await dual_server.dispatch({"jsonrpc": "2.0", "id": 2,
        "method": "initialize",
        "params": {"protocolVersion": "2025-11-25",
                   "capabilities": {},
                   "clientInfo": {"name": "t", "version": "0"}}})
    assert "result" in init
    pong = await dual_server.dispatch({"jsonrpc": "2.0", "id": 3, "method": "ping"})
    assert "result" in pong


async def test_modern_only_server_names_versions_in_initialize_error(
        modern_server: Any) -> None:
    """A modern-only server SHOULD name supported versions in any error returned
    to initialize — a legacy client's only possible diagnostic."""
    resp = await modern_server.dispatch({"jsonrpc": "2.0", "id": 1,
        "method": "initialize",
        "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                   "clientInfo": {"name": "t", "version": "0"}}})
    assert "error" in resp
    assert any(v in str(resp) for v in ("2026-07-28",))  # version surfaced
```

### 9.4 The schema backstop

```python
"""Validate every emitted result against the exported JSON Schema
(schema-2026-07-28.json — generated from the canonical schema.ts)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema

SCHEMA_PATH = Path("spec/schema-2026-07-28.json")
DEFINITIONS: dict[str, Any] = json.loads(SCHEMA_PATH.read_text())["definitions"]


def validate_result(result: dict[str, Any], definition: str) -> list[str]:
    """Returns a list of violations (empty = valid). Unknown resultType → invalid."""
    schema = DEFINITIONS[definition]
    validator = jsonschema.Draft202012Validator(schema)
    return [e.message for e in validator.iter_errors(result)]


async def test_all_results_schema_valid(collected_results: list[tuple[str, dict[str, Any]]]) -> None:
    """collected_results: [(definition_name, result_dict)] from the matrix walk."""
    for definition, result in collected_results:
        violations = validate_result(result, definition)
        assert not violations, f"{definition}: {violations}"
```

## 10. Practical Engineering Scenarios

1. **Upgrading your fleet across a revision.** Your servers support `2025-11-25`;
   clients update to `2026-07-28`-only. The compatibility matrix says
   Legacy-server/Modern-client **fails** — so the rollout order is: dual-era
   servers first (both rows work), then clients. The matrix is your rollout plan.
2. **A client reports "your server broke after the update".** The harness's
   version-matrix row for the new revision fails: your `_meta` gate rejects the
   client's request because the client sends `clientCapabilities` under the legacy
   location. The citation in the FAIL line points to the exact spec sentence — the
   bug report writes itself.
3. **Choosing an application error code.** Your deploy tool fails with "change
   window closed". Not `-32002` (reserved, grandfathered), not `-32000..-32019`
   (closed legacy), not `-3202x` (spec-owned): the base spec's SHOULD puts
   application codes outside `-32768..-32000` — you pick `-40001` and document it.
4. **Deprecation planning.** Your product uses Sampling heavily. The registry says
   deprecated `2026-07-28`, earliest removal ≥ `2027-07-28`, migration "integrate
   directly with LLM provider APIs". You schedule the migration against the
   *earliest removal* date, not the deprecation date — and you read the per-feature
   notice (normative) rather than trusting the registry row alone.
5. **Contributing a change.** Your team wants a new list operation. The process:
   read the SEPs for precedent (SEP-2322 for anything touching request flow),
   write a SEP in `seps/`, get a sponsor, manage status via PR labels — the spec
   you learned this season is the output of exactly that pipeline.

## 11. Common Mistakes

1. **Emitting spec-range codes for app errors.** `-32025` for "change window
   closed" violates the MUST NOT: `-32020..-32099` is reserved for the
   specification. Use the application range.
2. **Reusing legacy codes.** `-32002` (resource not found) is grandfathered:
   clients SHOULD still accept it from older servers, but implementations of the
   current version MUST NOT emit it — use `-32602`.
3. **Falling back on `-32022`.** A recognized modern error means a *modern*
   server with a version problem: retry with a supported version, do **not** fall
   back to `initialize`. Falling back on `-32022` breaks the matrix row
   Modern-client/Modern-server.
4. **Probing per request.** Era is a server property: detect once, cache for the
   process/origin, re-probe only when the cached assumption fails. Per-request
   probing doubles your latency and races itself.
5. **Silent version coercion.** Accepting `2025-11-25` requests but answering with
   `2026-07-28` shapes (e.g. `resultType` on a legacy lane where the client does
   not expect it) — serve each era per its negotiated revision; unknown fields are
   ignorable, but semantics are not.
6. **Treating the registry as the law.** The registry is a derived view; the
   per-feature deprecation notices and changelog entries are the normative
   records. Cite the notice, index with the registry.
7. **Skipping the `initialize`-error SHOULD.** A modern-only server that answers
   legacy `initialize` with a bare `-32601` strands legacy clients with no
   diagnostic; the spec's SHOULD says to name your supported versions in that
   error — it may be the only thing the legacy client can display.
8. **Assuming the schema export replaces the prose.** The JSON Schema export is
   generated from `schema.ts`; prose and schema cover different concerns (MUSTs
   live in prose). Conformance needs both — the harness runs assertions *and*
   schema validation.
9. **Testing only the happy path.** The compatibility matrix has two "Fails" rows;
   your harness must assert *deterministic* failure (right error, right code) for
   them, not just success for the working rows.

## 12. Security Implications

- **Version downgrade attacks.** An attacker who can force an old version can
  strip protections added in newer revisions (e.g., header validation). Servers
  SHOULD treat supported versions as a deliberate policy: supporting `2025-03-26`
  for old clients re-enables a pre-header-validation era on that lane. List what
  you actually support; do not accept everything.
- **Error messages leak capability maps.** `-32021`'s `data.requiredCapabilities`
  and `-32022`'s `data.supported` are informative by design — but they tell a
  prober exactly which capabilities gate which operations. Rate-limit probes;
  do not enumerate internal capability names beyond the protocol set.
- **Era confusion as a state-isolation bug.** A dual-era server MUST keep lanes
  separate: a legacy client's `initialize` must not create state visible to
  modern requests (and vice versa). Cross-lane state leakage is an authorization
  bug, not just an interop bug.
- **Schema-validation DoS.** The base spec's composition-keyword guidance
  (rev `2026-07-28`): apply bounds (max depth, subschema count, time budget) when
  validating untrusted schemas — a malicious schema is a DoS vector against your
  validator; `$ref`s to network URIs MUST NOT be dereferenced automatically.
- **Deprecation as attack-surface reduction.** The deprecations you can *act* on
  are security wins: Sampling off means no server-initiated LLM spend through
  your client; Logging off means no log-content channel to the client. Migrate
  early, not just-in-time.
- **SDK supply chain (Season 03 preview).** Raw protocol means you read what you
  run; SDKs mean you trust a dependency. Pin, audit, and read the SDK's emitted
  frames against the spec — you now can.

## 13. Performance Considerations

- **The `-32022` retry costs one round trip once.** Per-request versioning means a
  wrong version fails fast on the first request, not at handshake time for the
  whole connection; after the client caches the server's supported list, the cost
  is zero. Design clients to cache (they SHOULD anyway, for the era).
- **Matrix size is linear in supported versions.** Each supported revision is a
  row in your conformance matrix and a lane in your server. Supporting three
  revisions triples the surface — prune aggressively; the deprecation registry
  tells you when you can.
- **Probe caching.** Era detection is a network round trip (stdio) or an HTTP
  request; caching it per process/origin (SHOULD) turns it into a constant. A
  client that re-probes per request doubles its latency budget for nothing.
- **Schema validation cost.** Validating every response against the JSON export
  is a development-time backstop, not a production hot path — gate it behind a
  debug flag in production, run it in CI on every matrix walk.
- **Deterministic ordering pays twice.** The changelog's SHOULD on deterministic
  `tools/list` ordering exists for client-side caching and LLM prompt-cache hit
  rates — free performance from a stable sort.

## 14. Engineering Trade-offs

- **Modern-only vs dual-era.** Dual-era maximizes reach and doubles your test
  matrix, your method tables, and your state lanes. Modern-only is simpler and
  fails legacy clients deterministically. Choose by client census, not by
  principle — and remember the matrix's two "Fails" rows are *your* clients when
  you ship modern-only.
- **Supported-version policy.** Long support tail = broad interop + old
  protections re-enabled per lane; short tail = clean surface + stranded clients.
  Anchor the decision to the deprecation registry's dates, which exist precisely
  to make this plannable.
- **Where application errors live.** Inside the JSON-RPC reserved range is
  "convenient" (clients may already log -32xxx) and forbidden; outside it is
  spec-blessed and requires your own documentation. The spec's SHOULD (outside)
  is also the interoperable choice — take it.
- **Harness depth.** Full matrix + schema backstop + era probes is thorough and
  slow; a smoke subset is fast and shallow. The compromise: full matrix in CI
  nightly, smoke on every commit, socket-lane tests on release candidates.
- **Reading SEPs vs reading the spec.** SEPs give rationale and rejected
  alternatives; spec pages give the contract. Engineering time is finite: read the
  page to build, the SEP when the page surprises you.

## 15. Official References

All URLs accessed 2026-12-19.

- Versioning and Compatibility, revision `2026-07-28` — negotiation, extensions,
  era model, compatibility matrix:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning
- Base protocol overview — error-code allocation policy, `_meta` rules, revision
  `2026-07-28`: https://modelcontextprotocol.io/specification/2026-07-28/basic/index
- Key changes (changelog), revision `2026-07-28` — including governance (SEP-2596
  lifecycle) and process (SEP-1850) sections:
  https://modelcontextprotocol.io/specification/2026-07-28/changelog
- Deprecated features registry, revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/deprecated
- Feature lifecycle and deprecation policy (community):
  https://modelcontextprotocol.io/community/feature-lifecycle
- Canonical TypeScript schema, revision `2026-07-28`:
  https://github.com/modelcontextprotocol/specification/blob/main/schema/2026-07-28/schema.ts
- JSON Schema export, revision `2026-07-28` (generated from schema.ts):
  https://github.com/modelcontextprotocol/specification/blob/main/schema/2026-07-28/schema.json
- stdio transport (era probe), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio
- Streamable HTTP transport (era probe, header validation), revision `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http
- JSON-RPC 2.0 specification: https://www.jsonrpc.org/specification
- SEP-2596 (feature lifecycle and deprecation policy):
  https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2596
- SEP-1850 (SEP workflow process):
  https://github.com/modelcontextprotocol/specification/pull/1850
- SEPs directory: https://github.com/modelcontextprotocol/modelcontextprotocol/tree/main/seps
- Python SDK (`mcp`), TypeScript SDK (`@modelcontextprotocol/server`, `client`),
  Rust SDK (`rmcp`) — Season 03 subjects:
  https://github.com/modelcontextprotocol/python-sdk,
  https://github.com/modelcontextprotocol/typescript-sdk,
  https://github.com/modelcontextprotocol/rust-sdk

## 16. Practical Exercises

Work the exercises in `seasons/season-02/exercises/exercise-02-12.md`:

1. Build the assertion library (spec rules as cited code).
2. Run the version matrix against your season server.
3. Implement the era-probe harness with dual-era expectations.
4. **Debug**: fix a server that fails five harness checks.
5. **Design**: your product's supported-version and deprecation policy.

## 17. Knowledge Review

**Q1. How does version negotiation work in revision `2026-07-28`, and what does the
client do on `-32022`?**
A1. There is no handshake: every request carries
`_meta["io.modelcontextprotocol/protocolVersion"]` (mirrored in the HTTP
`MCP-Protocol-Version` header). A server that does not implement the requested
version MUST respond with `-32022` `UnsupportedProtocolVersionError` whose
`data.supported` lists the versions it supports; the client SHOULD pick a mutually
supported version and retry — or surface an error if none exists (Versioning, rev
`2026-07-28`).

**Q2. Which error-code sub-ranges exist in the `-32000..-32099` space, and what are
the three spec-defined codes?**
A2. `-32000..-32019` is legacy: closed to new allocations, no assumed meanings
(exception: `-32002`, grandfathered resource-not-found — clients SHOULD accept it
from older servers; current implementations MUST NOT emit it). `-32020..-32099` is
reserved for the specification: `-32020` HeaderMismatch, `-32021`
MissingRequiredClientCapability, `-32022` UnsupportedProtocolVersion.
Implementations MUST NOT emit undefined codes from the reserved sub-range;
application codes SHOULD live outside `-32768..-32000` (base spec, rev
`2026-07-28`).

**Q3. What are the three era terms, and what does a dual-era server do?**
A3. Modern (per-request metadata, `2026-07-28`+), Legacy (`initialize` handshake,
`2025-11-25` and earlier), Dual-era (supports both). A dual-era server selects its
behavior from how the client opens: modern `_meta` → served statelessly per the
modern revision; `initialize` → legacy semantics scoped to the stdio process or
session. It MAY serve both eras concurrently (Versioning, rev `2026-07-28`).

**Q4. Summarize the feature lifecycle policy.**
A4. SEP-2596 defines Active, Deprecated, and Removed states with a minimum
twelve-month deprecation window and a registry of deprecated features. A
Deprecated feature remains in the specification: new implementations SHOULD NOT
adopt it, existing ones SHOULD migrate before the earliest removal (eligibility,
not a guaranteed date — removal is a maintainer decision at release time). The
registry is a derived view; the per-feature deprecation notices and changelog
entries are the normative records (changelog + deprecated.mdx, rev `2026-07-28`).

**Q5. Name the five revisions and one headline change for each.**
A5. `2024-11-05` (initial spec, HTTP+SSE transport); `2025-03-26` (Streamable HTTP
replaces HTTP+SSE); `2025-06-18` (elicitation, structured tool output, batching
REMOVED); `2025-11-25` (experimental tasks, URL-mode elicitation); `2026-07-28`
(stateless protocol — no `initialize`, `server/discover`, MRTR, per-request
`_meta`, sessions/resumability/ping removed, Roots/Sampling/Logging deprecated)
(changelog, rev `2026-07-28`).

## 18. Chapter Examination

Take the season's final quiz: `assessments/season-02/quizzes/quiz-02-12.md` (12
questions spanning the whole season: negotiation, error-code policy, the
compatibility matrix, lifecycle policy, revision history, and the interop
checklist). Passing it completes Season 02. Season 03 begins where this chapter's
preview ended: the official SDKs — Python `mcp` v2, TypeScript v2 split packages,
and Rust `rmcp` — as conveniences layered over the raw protocol you can now build,
read, and debug from first principles.
