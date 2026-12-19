# Answer Key — Quiz 02-01

**Chapter:** 02-01 Protocol Engineering and MCP Design Philosophy · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-02/lessons/02-01-protocol-engineering-and-mcp-design-philosophy.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: D

**Why:** The N×M formula gives 9×7 = 63 pairwise integrations today. After adopting one shared protocol, each participant implements the protocol once: 9+7 = 16 implementations. This is the classic N×M → N+M cost reduction — a quadratic cost becomes linear. **Trap:** A/B incorrectly add 9+7 and call it 16 integrations (the pairwise cost is multiplicative, not additive). C correctly counts integrations but claims protocol adoption still requires 63 implementations (misunderstanding how a shared standard works). **Lesson:** `seasons/season-02/lessons/02-01-protocol-engineering-and-mcp-design-philosophy.md` §The N×M Interoperability Problem.

### Q2 — Correct: C

**Why:** MCP itself says it "takes some inspiration from the Language Server Protocol" (spec index.mdx, Overview). The borrowing is architectural pattern recognition, not wire format: LSP showed that standardizing one surface (IDE↔language server) gives every editor access to every language; MCP does the same for AI applications↔context/tools. **Trap:** A is wrong — MCP uses JSON-RPC 2.0 (not LSP's wire format). B is wrong — the 2026-07-28 MCP explicitly *removed* the initialize handshake. D is wrong — MCP servers receive only necessary context, not full conversation state. **Lesson:** `seasons/season-02/lessons/02-01-protocol-engineering-and-mcp-design-philosophy.md` §LSP Inspiration.

### Q3 — Correct: A

**Why:** The changelog specifies that batching was removed in the `2025-06-18` revision. This is an important lesson in version hygiene: JSON-RPC 2.0 base spec *defines* batching, but MCP removed it, so any statement about "MCP supports X" must pin a revision. **Trap:** D (2026-07-28) is the current revision but batching was already gone by then. B (2024-11-05) was before removal. C (2025-03-26) introduced Streamable HTTP but didn't touch batching. **Lesson:** `seasons/season-02/lessons/02-01-protocol-engineering-and-mcp-design-philosophy.md` §Revision Timeline; `changelog.mdx` (2025-06-18 changes).

### Q4 — Correct: A

**Why:** The 2026-07-28 spec states the base protocol is "Stateless, self-contained requests" with "Per-request capability negotiation." The changelog confirms: "Make MCP stateless: remove the initialize handshake. Every request now carries its protocol version and client capabilities in _meta." **Trap:** B describes the legacy 2025-11-25 model. C is false in both directions (batching was removed; requests have correlation via `id`). D is false — `_meta` with `protocolVersion` and `clientCapabilities` is REQUIRED on every request; there is no "already negotiated" state. **Lesson:** `seasons/season-02/lessons/02-01-protocol-engineering-and-mcp-design-philosophy.md` §Base Protocol, Per-Request Model.

### Q5 — Correct: B

**Why:** This is the RFC 2119 definition of SHOULD, which the spec formally adopts. A is the meaning of MAY. C is the meaning of MUST. D is not in the RFC 2119 vocabulary at all. **Trap:** Candidates who've seen "SHOULD" used loosely in blogs often confuse it with MAY; the RFC 2119 definition is a precise normative statement about weighing implications. **Lesson:** `seasons/season-02/lessons/02-01-protocol-engineering-and-mcp-design-philosophy.md` §RFC 2119 Keyword Semantics.

### Q6 — Correct: C

**Why:** Extension identifiers MUST use the `io.modelcontextprotocol/`-style prefixed naming with a mandatory prefix (per `basic__versioning.mdx` §Extension Negotiation and the `_meta` key naming rules). The identifier `io.modelcontextprotocol/tasks` is the exact string used for the Tasks extension. **Trap:** A lacks a prefix entirely. B reverses the segment order (domain segments use dots, the final separator before the name is a slash). D uses a `extensions/` prefix which is not a registered reverse-DNS style prefix. **Lesson:** `seasons/season-02/lessons/02-01-protocol-engineering-and-mcp-design-philosophy.md` §Extension System; `basic__versioning.mdx` §Extension Negotiation.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The N×M problem means every pair of applications and servers needs a unique integration — N×M total — because there is no common language. With a shared protocol, the work goes from N×M (pairwise) to N+M (per-participant): each application and server implements the protocol once and interoperates with everyone else.

Computation: 12 applications × 5 providers = 60 pairwise integrations today. With MCP: 12 + 5 = 17 protocol implementations.

Cost NOT removed: the protocol specification itself has a fixed creation cost (design, review, governance, tooling); protocol implementations have a correctness burden; and the protocol constrains what can be expressed (design is trade-offs, not magic). Any of these counts.

**Grading guide:** 5 pts for explaining N×M → N+M, 5 pts for correct numbers (60 and 17), 5 pts for naming a cost not removed. Half-credit if they name the right pattern but miscalculate.
**Common traps:** claiming the protocol cost is zero; computing 12+5=17 but also claiming 60 integrations "after" somehow; forgetting to name a cost and just saying "it's not free."
**Lesson:** §The N×M Interoperability Problem.

### Q8 — Reference answer

Timeline (each item must include the date and a correct change):
1. **2024-11-05** — Initial public revision.
2. **2025-03-26** — Streamable HTTP replaced HTTP+SSE as the transport.
3. **2025-06-18** — Batching removed; elicitation added; structured tool output added; OAuth protected-resource metadata.
4. **2025-11-25** — Initialize-based session model; `ping` existed; `logging/setLevel` existed.
5. **2026-07-28** — Stateless per-request model (removed initialize); per-request capability negotiation; `server/discover`; MRTR; extension negotiation; tasks-as-extension; removed `ping`/`logging/setLevel`/`notifications/roots/list_changed`; SSE resumability removed; batching already gone.

Batching example: JSON-RPC 2.0 base spec defines batching; MCP 2024-11-05 supported it; MCP 2025-06-18 removed it. So "MCP supports batching" is true in some revisions and false in others. A statement without a revision date is ambiguous and wrong for some readers. This is why every protocol claim must pin a specific revision.

**Grading guide:** 6 pts for the correct timeline (at least all five dates with one change each), 6 pts for the batching revision-pinning explanation, 3 pts for the general principle.
**Common traps:** reversing 2025-03-26 and 2025-06-18; claiming batching was removed in 2026-07-28; omitting the general principle and just naming dates.
**Lesson:** §Revision Timeline; §Version Hygiene.

### Q9 — Reference answer

**MUST:** an absolute requirement of the specification; implementations that violate it are non-conformant. **SHOULD:** the recommended behavior; implementations that deviate must understand the full implications and weigh them carefully — but valid reasons to deviate exist. **MAY:** truly optional.

An interoperability protocol needs this vocabulary because ambiguity at the spec level causes runtime failures: if one implementer reads "you probably want to..." as optional and the other reads it as mandatory, they will not interoperate. MUST/SHOULD/MAY gives implementers the exact degree of freedom they have, so both sides know what they can assume about the other.

SEP matching (any three):
- **SEP-2575** — Made MCP stateless (removed initialize, added per-request _meta), added `server/discover`, removed `ping`/`logging/setLevel`/`notifications/roots/list_changed`, removed SSE resumability.
- **SEP-2322** — Multi Round-Trip Requests (MRTR), replacing server-initiated requests with `InputRequiredResult`.
- **SEP-2663** — Moved tasks out of core into the `io.modelcontextprotocol/tasks` extension.
- **SEP-2577** — Deprecated Roots, Sampling, and Logging.
- **SEP-2596** — Adopted the feature lifecycle and deprecation policy.

**Grading guide:** 5 pts for MUST/SHOULD/MAY definitions and the "why" for protocols, 10 pts for three SEP descriptions (3–4 pts each, accept any three that are accurate).
**Common traps:** defining SHOULD as "really strong MAY"; SEP-2663 cited as "introduced tasks" (tasks existed in 2025-11-25; SEP-2663 moved them to an extension and redesigned them).
**Lesson:** §RFC 2119 Keyword Semantics; §The SEP Process; §Revision Timeline.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The `tools/list` request is missing required `_meta` fields: `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities`. The server MUST reject it with JSON-RPC error code `-32602` (Invalid params). On HTTP, the response status MUST be `400 Bad Request`.

**(b)** "Stateless" in MCP 2026-07-28 means servers MUST NOT rely on prior requests to establish protocol version, capabilities, or client identity — every request is self-contained. Concretely, every request MUST carry an `_meta` object in its `params` with at minimum:
- `io.modelcontextprotocol/protocolVersion` (string, REQUIRED) — e.g., `"2026-07-28"`
- `io.modelcontextprotocol/clientCapabilities` (object, REQUIRED) — the client's capabilities for this request
- `io.modelcontextprotocol/clientInfo` (object, optional/SHOULD) — client name and version

The developer's comment "no metadata needed" gets it exactly backwards: the protocol being stateless means you can NOT rely on prior state — you must include metadata on *every* call.

**(c)** Corrected minimal `params`:

```python
def list_tools():
    return post({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/list",
        "params": {
            "_meta": {
                "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                "io.modelcontextprotocol/clientCapabilities": {}
            }
        }
    })
```

Yes, `call_tool()` has exactly the same defect: it sends `params` without `_meta` and will be rejected identically. The `_meta` requirement is universal — every method, every call.

**Grading guide:** 8 pts for (a) — correct code (-32602) + HTTP status (400) + explanation; 9 pts for (b) — must name both required keys, note that `clientInfo` is SHOULD (optional), and correctly explain statelessness; 8 pts for (c) — correct `_meta` structure + identifies `call_tool()` also broken.
**Common traps:** citing `-32700` (Parse error — the JSON is valid, the params are just missing required fields); citing `-32601` (method unknown — the method `tools/list` is well-known, the params are wrong); claiming `_meta` is optional in 2026-07-28 (it is REQUIRED on every request); fixing `list_tools` but claiming `call_tool` is fine because "it's just a tool call" (same requirement applies).
**Lesson:** `seasons/season-02/lessons/02-01-protocol-engineering-and-mcp-design-philosophy.md` §Per-Request Capability Negotiation, §Statelessness; `basic__index.mdx` §_meta (Per-request protocol fields).

---
*End of answer key.*
