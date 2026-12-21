# Answer Key — Quiz 04-10

**Chapter:** 04-10 Kubernetes Deployment and Scaling · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md`
**Sources:** `mcp-sdks/py/docs_run_deploy.md` (statelessness table, `stateless_http` legacy-only, `requestState` keys + server name, custom health route), `mcp-spec/basic__transports__streamable-http.mdx` (POST-only endpoint, 405 on GET/DELETE for modern-only servers), `mcp-spec/basic__authorization` (STDIO credentials from the environment), `mcp-sdks/py/docs_run_asgi.md` (custom routes never authenticated).

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: D

**Why:** On 2026-07-28 "a modern request is one self-contained POST: no `initialize` handshake before it, no `Mcp-Session-Id` on the response, nothing for a second request to come back *to*." The spec revision removed protocol-level sessions, so there is no per-replica state for a load balancer to respect: any replica serves any request, and the deployment doc's table says exactly that ("Nothing. Any worker serves any request."). This is the operational payoff of the S02 spec fact. **Traps:** A and B describe the *legacy* leg (2025-11-25 and earlier), where a session lives in one worker's memory and follow-ups need stickiness; C inverts the mechanism — the modern path is sessionless by construction, not via the flag.
**Lesson:** `seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md` §4.1 The 2026-07-28 statelessness payoff.

### Q2 — Correct: A

**Why:** The transport routes on the `MCP-Protocol-Version` request header: a modern request goes to the modern handler and the request is answered — "the line that reads `stateless_http` comes *after* that return. It isn't that the flag is ignored on the 2026-07-28 path; it is never reached." `stateless_http=True` is the knob for legacy clients: it removes their sessions (and with them the back-channel — sampling, push elicitation, `roots/list` — and resumability). **Traps:** B — nothing is required to *enable* modern statelessness; C invents a feature-removal side effect; D — no session store is shipped or implied ("The SDK ships no bus that can help you" is the subscriptions story; sessions are simply not kept).
**Lesson:** `seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md` §4.2 `stateless_http` is a legacy knob.

### Q3 — Correct: B

**Why:** The default `requestState` key is `os.urandom(32)` minted per process — three pods, three keys, none shared, so worker B cannot unseal worker A's token and the retry fails with the frozen `-32602` message. The documented fix has **two halves**: `RequestStateSecurity(keys=[...])` with the same ≥32-byte secret on every instance (keys[0] seals, every key unseals — the rotation ring), **and** the same server name on every instance, because the sealed token carries the server's `name` as an audience claim checked strictly on the way in. Same keys without the same name still fails cross-instance retries — the log then says `audience` instead of `unknown key`, and the client cannot tell the difference. **Traps:** A copies the *random* default around (and treats a per-pod ephemeral secret as a config item); C is the wrong knob — multi-round-trip state is sealed tokens, not transport sessions; D — session affinity avoids the symptom for legacy traffic but is not the documented fix and does nothing for a retry that arrives after a reschedule.
**Lesson:** `seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md` §4.3 The two stateful exceptions: `requestState` across replicas.

### Q4 — Correct: C

**Why:** Liveness asks "is the process alive" — an unauthenticated custom route (`GET /health`) is the documented answer ("it is never authenticated even when the rest of the server is. That is right for a liveness probe"). Readiness asks "should this pod receive traffic" — it must prove the path that traffic takes: a POST to `/mcp` exercising routing, middleware, and auth. On an authenticated server the probe has no token, so the expected outcome is `401` — and a `401` from the auth middleware proves the entire chain is serving; a probe that demands `200` would never pass. **Traps:** A — the modern MCP endpoint answers GET with `405 Method Not Allowed` (a modern-only server rejects GET/DELETE by design), so the probe fails forever; B — an accepting socket proves nothing about the ASGI app or middleware; D — building token acquisition into probes couples cluster health to the AS's availability and puts a live credential in probe config.
**Lesson:** `seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md` §4.4 Probes for MCP servers: the POST-endpoint readiness pattern.

### Q5 — Correct: A

**Why:** Two layers, two jobs: requests/limits bound the *pod's* physical resources (CPU, memory — what the scheduler places and what the kubelet enforces), while the 04-08 governors bound the *logical* load (per-tenant concurrency, output caps, per-identity rate limits). They must be derived together — e.g., if a pod's memory limit is 512 Mi and one tenant's scan can produce 200 Mi of result, the governor's output cap must bound results well before three concurrent scans OOMKill the pod. The design goal: the cheap, explainable `429` at the governor fires before the expensive, opaque OOMKill/CPU-throttle at the kernel. **Traps:** B — limits cannot express "per-tenant" or "per-identity"; they are per-pod; C swaps the meanings (requests are the scheduling guarantee, limits are the ceiling); D — both layers matter in both fleet shapes.
**Lesson:** `seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md` §4.5 Requests, limits, and the governors they carry.

### Q6 — Correct: C

**Why:** The authorization spec is explicit: "Implementations using an STDIO transport **SHOULD NOT** follow this specification, and instead retrieve credentials from the environment." A pipe has no `Authorization` header — the SDK's token verifier is never consulted on stdio, and "a `stdio` server's security boundary is the process that launched it." In Kubernetes the pattern is: Secret → env var (or projected volume) on the gateway Pod → the gateway injects it into the child's environment (per 04-07's allowlist discipline). **Traps:** A is the named "OAuth on STDIO" misconception — the spec says SHOULD NOT; B — ConfigMaps are not for secrets (no encryption at rest, no access control); D hands the child the gateway's cluster identity, violating least privilege.
**Lesson:** `seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md` §4.6 Secrets → env: the STDIO-credentials rule.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

Start with a default-deny egress policy for the workload's labels — the pod may open no connection unless a policy allows it. Then allow, minimally: (1) **DNS** — UDP/TCP 53 to `kube-dns` (or the cluster's resolver): without it, nothing resolves, and it is the most commonly forgotten rule; (2) **the metrics database** — TCP 5432 to the Postgres Service (namespaceSelector/podSelector or an IPBlock for the managed instance): the server's data path; (3) **the authorization server / introspection endpoint** — HTTPS 443 to the AS's addresses (needed for JWKS fetch or RFC 7662 introspection, and for any upstream token exchange — never forwarding the inbound MCP token, per 04-06); (4) optionally the audit forwarder's endpoint. The posture defeats the same threat as the application-level SSRF controls from 04-06: a compromised or injected server that tries to exfiltrate data, reach attacker-controlled endpoints, or lateral-move to other namespaces' services finds every connection refused except the enumerated few — the NetworkPolicy is the cluster-level allowlist under the application's own allowlist. Operational cost: every new dependency is a policy change and a review — which is the point (dependency additions become visible, deliberate acts), but it must be planned for: the practical assessment's new dependency exercise is exactly this.

**Grading guide:** 3 pts default-deny start; 6 pts the allow rules with destinations (DNS 2, DB 2, AS 2); 3 pts the SSRF/exfiltration threat linkage; 3 pts the operational cost of allowlists.
**Common traps:** forgetting DNS; allowing all egress within the namespace "for convenience"; confusing ingress and egress halves.
**Lesson:** `seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md` §4.7 NetworkPolicies as egress allowlists.

### Q8 — Reference answer

CPU is weak because the server is **IO-bound**: a Python replica whose tool calls are all waiting on Postgres sits at 3% CPU while its concurrency slots are full and requests queue — utilization looks idle while the service is saturated. HPA on CPU would scale *down* precisely when it must scale up. Better signals come from the server's own Prometheus exporter, chosen for **saturation, not utilization**: (1) in-flight requests / governor slots occupied — the direct measure of "how close to full is this replica"; (2) queue depth or wait time at the governor — pressure before rejection; (3) per-method (or per-tool) p95 latency — degradation as the DB or a tool slows; (4) 429 emission rate — the governor is already telling you demand exceeds capacity. These reach the HPA through the custom-metrics API (Prometheus adapter mapping the recorded series to `PodMetric`s), e.g., scale when `mcp_inflight > 80% of slots` sustained for 60s. Sessionlessness is what makes the scaled replicas immediately useful: a new pod has no session cache to warm, no affinity to relearn — the first request it receives is served in full, so scale-out latency is just pod start time (which the Rust-fleet single binary makes trivial and the Python image makes a few seconds). Set `minReplicas` above zero for latency-critical serving (cold start still costs seconds) and cap `maxReplicas` so a runaway client cannot inflate the fleet bill.

**Grading guide:** 4 pts why CPU misleads for IO-bound (idle-but-saturated); 6 pts at least three saturation metrics with meaning (2 each); 3 pts the custom-metrics plumbing; 2 pts the sessionless scale-out argument + min/max posture.
**Common traps:** "CPU is fine, just set the threshold lower"; scaling on error rates alone (late signal); forgetting that HPA needs the metrics pipeline deployed.
**Lesson:** `seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md` §4.8 HPA signals for an MCP fleet.

### Q9 — Reference answer

A rolling update replaces pods gradually (maxSurge/maxUnavailable). For 2026-07-28 clients there is **no session drain** to perform: each request is a self-contained POST, so a pod terminating mid-roll only affects requests *in flight on that pod* — the client's next POST lands on any replica and is served. Two stateful exceptions survive the roll only with preparation. (1) **`subscriptions/listen` streams**: each long-lived SSE response is pinned to one replica for its whole life; killing that replica drops the stream. The spec's model is already recovery-oriented — streams are not resumable, events are not replayed; clients re-listen and re-fetch. Preparation: treat dropped-listener spikes as expected during deploys (don't page), and if change notifications must cross replicas, deploy a shared `SubscriptionBus` (the SDK ships only the in-process model; the two-method Protocol over Redis/NATS is yours to implement). (2) **Multi-round-trip `requestState`**: round one seals a token on an old pod; the client's retry is a new POST that may land on a new pod. Preparation is the Q3 fix deployed *before* the roll: same `RequestStateSecurity(keys=[...])` on old and new versions (key rotation via the keys ring makes this a non-event) and the same server name/audience — then any pod, old or new, unseals any sibling's token and the roll is invisible. Without it, every deploy breaks in-flight confirmations with the frozen `-32602`.

**Grading guide:** 4 pts the no-drain argument (self-contained POST, any replica); 5 pts the subscriptions exception (pinned stream, not resumable, re-listen, optional bus); 6 pts the requestState exception (sealed token, shared keys + name, deploy-order note).
**Common traps:** "roll deploys need connection draining like the SSE era"; forgetting the audience claim; planning stickiness as the mitigation.
**Lesson:** `seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md` §4.9 Rolling updates and the stateless fleet.
