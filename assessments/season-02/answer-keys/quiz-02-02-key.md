# Answer Key — Quiz 02-02

**Chapter:** 02-02 Core Architecture — Hosts, Clients, Servers · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-02/lessons/02-02-core-architecture-hosts-clients-servers.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** The architecture page lists host responsibilities as: creating and managing multiple client instances; controlling client connection permissions and lifecycle; enforcing security policies and consent requirements; handling user authorization decisions; coordinating AI/LLM integration; and aggregating context across clients. **Trap:** A is a client responsibility (clients attach protocol version and capabilities to every request); B is a server responsibility; D is a client responsibility (each client connects 1:1 to exactly one server). **Lesson:** `seasons/season-02/lessons/02-02-core-architecture-hosts-clients-servers.md` §Host Responsibilities.

### Q2 — Correct: A

**Why:** Per the architecture specification, each client is created by the host and "communicates with exactly one server." A host connecting to 4 servers runs 4 client instances, each with a 1:1 relationship to one server. **Trap:** B and D describe multiplexing schemes that don't exist in MCP; C contradicts the 1:1 rule explicitly stated in the spec. **Lesson:** `seasons/season-02/lessons/02-02-core-architecture-hosts-clients-servers.md` §One Client per Server.

### Q3 — Correct: A

**Why:** The statelessness rules state: "Servers MUST NOT rely on prior requests over the same connection to establish context (e.g., capabilities, protocol version, client identity). Every request supplies this metadata in its `_meta` field." **Trap:** B is the direct opposite of the rule. C is wrong — the spec says servers SHOULD NOT require that a client reuse the same connection. D is wrong — clients SHOULD NOT use an individual task/thread/conversation as the lifetime boundary for the stdio process. **Lesson:** `seasons/season-02/lessons/02-02-core-architecture-hosts-clients-servers.md` §The 2026-07-28 Stateless Model; `basic__index.mdx` §Statelessness.

### Q4 — Correct: D

**Why:** Design principle #3 says servers receive only necessary contextual information, full conversation history stays with the host, each server maintains isolation, and cross-server interactions are controlled by the host, with the host process enforcing security boundaries. **Trap:** C invents a "reserved field" mechanism that doesn't exist. B conflates encryption with access control. A puts responsibility on the wrong party — the server cannot be trusted to self-limit. **Lesson:** `seasons/season-02/lessons/02-02-core-architecture-hosts-clients-servers.md` §Design Principles (server isolation); `architecture__index.mdx` §Design Principles.

### Q5 — Correct: B

**Why:** The client's listed responsibilities include: attaches protocol version and capabilities to every request; routes protocol messages bidirectionally; manages subscriptions and notifications; and maintains security boundaries between servers. **Trap:** A is the host's role (creating clients, permissions, LLM integration). C is the server's role. D mixes host duties (context aggregation, authorization) with a client duty (subscriptions). **Lesson:** `seasons/season-02/lessons/02-02-core-architecture-hosts-clients-servers.md` §Client Responsibilities.

### Q6 — Correct: C

**Why:** Both protocols follow the same pattern: a host application creates separate client instances, each connected to an independent server, and the shared protocol is what makes N applications × M servers interoperable with N+M implementations. **Trap:** A, B, and D each invent constraints that neither protocol has. The spec explicitly notes MCP "takes some inspiration from LSP" (spec index.mdx, Overview), and the architecture page's diagram shows one host with multiple clients, each connected to one server. **Lesson:** `seasons/season-02/lessons/02-02-core-architecture-hosts-clients-servers.md` §LSP Comparison.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The **host** is the LLM application (IDE, chat interface, agent runtime) that contains and coordinates everything: it creates client instances, controls connection permissions and lifecycle, enforces security/consent requirements, handles user authorization, coordinates the LLM, and aggregates context across all connected servers.

The **client** is a connector *inside* the host. Each client connects to exactly one server, attaches protocol version and capabilities to every request, routes messages bidirectionally, manages subscriptions, and maintains the security boundary toward its server.

The **server** exposes resources, tools, and prompts; operates independently; and can be a local process or a remote service.

The 1:1 structure exists because each client embodies one trust relationship: the host grants that client — and therefore that server — specific permissions and consent. A single shared client would blur permission boundaries, make it harder to isolate servers from each other, and complicate lifecycle management (one server's crash shouldn't affect the others).

**Grading guide:** 5 pts for a precise host/client/server distinction, 5 pts for 1:1 rationale (trust/permissions/lifecycle), 5 pts for clarity.
**Common traps:** describing the host as "the GUI" (it's the whole application); assigning capability attachment to the host (it's a client job); claiming the 1:1 rule is for performance rather than trust.
**Lesson:** §Host, Client, and Server Roles; §One Client per Server.

### Q8 — Reference answer

The reviewer's comment violates the 2026-07-28 statelessness rules. Specifically:

1. Servers MUST NOT rely on prior requests over the same connection to establish context — capabilities, protocol version, client identity.
2. Servers SHOULD be prepared to handle requests associated with multiple tasks, threads, or conversations — caching a single "the client" assumes one client identity per connection.
3. State spanning multiple requests MUST be referenced by an explicit identifier the client passes on each request — not by connection identity.

Instead, the server must read `params._meta["io.modelcontextprotocol/clientCapabilities"]` and `params._meta["io.modelcontextprotocol/protocolVersion"]` on every request and treat each request independently. If a request requires a capability the client did not declare, the server MUST return a `MissingRequiredClientCapabilityError` (-32021) with `data.requiredCapabilities` listing what's missing — not silently use an older request's capabilities.

**Grading guide:** 6 pts for naming at least two of the three violated requirements (2 pts each, max 6), 5 pts for stating what the server must do instead, 4 pts for naming -32021 or equivalent correct behavior.
**Common traps:** arguing about performance rather than correctness; citing the removed initialize handshake as "the right way to do this once" (it's gone in 2026-07-28); forgetting the -32021 error code.
**Lesson:** §The 2026-07-28 Stateless Model; `basic__index.mdx` §Statelessness; `basic__index.mdx` §_meta (MissingRequiredClientCapabilityError).

### Q9 — Reference answer

**User consent:** the spec's security principles state users must explicitly consent to and understand all data access and operations; hosts MUST obtain explicit user consent before exposing user data to servers, MUST NOT transmit resource data elsewhere without consent, and MUST obtain explicit user consent before invoking any tool. The host is the enforcement point because the host is where the user relationship lives — the protocol has no way to render a dialog or authenticate a human.

**Server isolation:** servers must not be able to read the whole conversation or see into other servers. The host enforces this by passing each server only the necessary context, keeping full conversation history internally, and controlling all cross-server interactions. This matters because servers are independently written, potentially untrusted code — one compromised server must not be able to read data destined for another.

The protocol *cannot* enforce these principles at wire level; it can only define the structure (per-request capabilities, 1:1 clients) that makes host enforcement possible. Implementors SHOULD build consent flows, access controls, and privacy protections on top.

**Grading guide:** 7 pts for consent (what the host MUST do, why the host enforces it), 8 pts for isolation (mechanism + why it matters + role of protocol vs host).
**Common traps:** claiming the protocol enforces consent (it can't — the spec says so explicitly); describing isolation as a server-side responsibility.
**Lesson:** §Trust Model; `index.mdx` §Security and Trust & Safety (Key Principles).

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The code violates the statelessness rule that "servers MUST NOT rely on prior requests over the same connection to establish context (e.g., capabilities, protocol version, client identity). Every request supplies this metadata in its `_meta` field." By caching capabilities/protocol version from the first request it sees, the server treats connection identity as a proxy for client identity — exactly what the rule forbids. Instead, it must read `_meta` fresh on every request and act only on what that request declares.

**(b)** Failure scenario: Request 1 arrives from a client that declares `{"elicitation": {...}}` in `clientCapabilities` — the server caches it. Request 2 arrives on the same connection from a *different* client (a shared connection through a proxy, or simply a host that interleaves requests from multiple clients) that declares `{}` — no elicitation capability. The cached `self.client_capabilities.get("elicitation")` is still truthy, so the server calls `self.call_with_user_prompt(request)` for a client that never declared support for elicitation. This violates "A server MUST NOT rely on capabilities the client has not declared" and "Servers MUST NOT send an inputRequests that the client has not declared support for in its capabilities." The correct behavior for request 2 is to return a `MissingRequiredClientCapabilityError` (error code `-32021`) with `data.requiredCapabilities` listing `elicitation`.

**(c)** Minimal fix: delete the cache fields and read `_meta` on every request:

```python
def handle(self, request):
    meta = request.get("params", {}).get("_meta", {})
    caps = meta.get("io.modelcontextprotocol/clientCapabilities", {})
    version = meta.get("io.modelcontextprotocol/protocolVersion")
    ...
```

This also makes the server safe behind a load balancer routing different clients' requests to the same process: since each request carries its own `_meta`, any request can be served by any instance without sticky sessions or shared state — which is precisely why the stateless design exists (it also enables horizontal scaling without stateful load balancing, the stated motivation for MRTR's design).

**Grading guide:** 7 pts for (a) — exact rule quoted/paraphrased correctly; 10 pts for (b) — a coherent two-request scenario, the wrong behavior identified, and -32021 named; 8 pts for (c) — per-request `_meta` read + load-balancer rationale.
**Common traps:** fixating on thread-safety or performance instead of the protocol violation; proposing to key the cache by connection (still violates the rule — the connection is not the session); for (b), a scenario where both requests come from the same client with the same capabilities (no failure — doesn't demonstrate the bug).
**Lesson:** §The 2026-07-28 Stateless Model; `basic__index.mdx` §Statelessness; `basic__index.mdx` §_meta.

---
*End of answer key.*
