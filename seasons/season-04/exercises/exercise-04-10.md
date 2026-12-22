# Season 04 -- Exercise 04-10: Kubernetes Deployment and Scaling

**Lesson:** `seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md`
**Est. total time:** 6--8 hours
**Stack:** Python 3.12, `mcp` 2.4.0, Docker/Podman, kind >= 0.23, kubectl.
Offline where possible; kind (Kubernetes in Docker) for local clusters.
No paid APIs, no external cloud services.

Work inside your Season 03 fleet checkout:
`seasons/season-03/season-project/monitoring-mcp/` unless an exercise
says otherwise. Keep the lab rules: pinned versions in `pyproject.toml`,
`README.md` notes for anything you had to look up.

---

## Exercise 1: The kind lab cluster and the stateless deploy (60--90 min)

**Statement.** Create a kind cluster with the Calico CNI (to enforce
NetworkPolicies), verify `kind load docker-image` for the 04-09 image,
deploy monitoring-mcp, and demonstrate that any replica serves any
request on the 2026-07-28 revision.

**Acceptance criteria:**

1. A script `scripts/kind-lab.sh` that:
   - Creates a kind cluster with Calico (`kind create cluster --config
     cluster.yaml` with `disableDefaultCNI: true`, then `kubectl apply
     -f calico.yaml`).
   - Installs an ingress controller (nginx or a simple NodePort).
   - Loads the monitoring-mcp image (`kind load docker-image
     monitoring-mcp:local`).
2. Kubernetes manifests in `k8s/monitoring-mcp/`:
   - **Deployment** with `replicas: 2`, `runAsNonRoot: 10001`,
     `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`,
     `capabilities: {drop: [ALL]}`, an `emptyDir` tmpfs `/tmp`.
   - **Service** (ClusterIP, port 8080 -> 8080).
   - **Ingress** or NodePort for external access.
   - A `/health` custom route (the SDK's `@mcp.custom_route` --
     unauthenticated) exposed for the probes.
3. **Probes:**
   - **liveness**: `GET /health` -- a 200 proves the process is alive
     (and the SDK explicitly states custom routes are never
     authenticated, which is right for a liveness probe).
   - **readiness**: `POST /mcp` with a valid minimal JSON-RPC request
     and a `401` as the expected outcome (on an authenticated server,
     the auth middleware fires, proving routing + middleware + auth
     are serving; a `200` demand would never pass without a token).
   - **startup**: `GET /health` with longer `initialDelaySeconds` and
     `failureThreshold` -- gives the Python process time to boot.
4. **Statelessness proof:** deploy with `replicas: 2` and fire 20
   identical `tools/call` requests through the Service; each lands on
   any replica; all return identical results; no request reads
   `Mcp-Session-Id` from the response (the spec revision removed
   protocol-level sessions -- the test asserts the header is absent).
5. README note: what `readOnlyRootFilesystem: true` and the `emptyDir`
   `/tmp` each protect against (write to the container filesystem by a
   compromised server), and what the probe pattern proves (401 on
   readiness = auth middleware alive; 200 on liveness = process alive).

**Hints.** The lesson's §4.4 (probes) uses exactly this split: liveness
= GET /health, readiness = POST /mcp expecting 401. The deploy.md
table says modern requests are self-contained POSTs and need no sticky
sessions -- the test's 20 identical responses prove it. For the probes
in YAML:

```yaml
readinessProbe:
  httpGet:
    path: /mcp
    port: 8080
    scheme: HTTP
  initialDelaySeconds: 10
  periodSeconds: 10
```

This probe will receive a `401` because no token is sent -- and that is
the correct success for an authenticated server.

---

## Exercise 2: The scan-handle failure across replicas (45--60 min)

**Statement.** `deep_scan` mints a handle in per-process memory (the
Season 03 default). Deploy at `replicas: 2` and demonstrate the failure:
round one (mint handle) lands on pod A; round two (consume handle)
lands on pod B and returns `-32602`. Then choose and implement one of
the three fixes. The exercise is the failure, the fix, and the test
that proves the fix holds across replicas.

**Acceptance criteria:**

1. A test file `tests/integration/test_scan_handle_across_replicas.py`:
   - Deploy at `replicas: 2`, call `deep_scan` to mint a handle on
     pod A (the response names the pod).
   - Call `scan_status` or `scan_report` with that handle until it
     reaches pod B (force this with a session/cookie or by repeatedly
     calling; assert the failure when it lands on the wrong pod).
   - Document the exact `-32602` error: `Invalid or expired
     requestState` -- the frozen message the lesson describes.
2. Choose one fix (document the choice in `docs/scan-handle-fix.md`
   with one paragraph on each of the three options):
   - Move handles to a shared Redis store (keyed by handle, any
     replica serves the follow-up).
   - Use `RequestStateSecurity(keys=[...])` with the same shared key
     and server name (the two halves of the documented fix).
   - Single-replica for the handle path via session affinity (the
     cheapest, and only viable for legacy clients on 2025-11-25).
3. Implement the fix -- for Redis: a stub `HandleStore` class that
   stores/retrieves handles in a dict (the in-process test version;
   the real one would be Redis, but the test passes with the dict).
4. The post-fix test: round one → round two → result, from any replica,
   succeeds.
5. README note: one sentence on why the server name (the `audience`
   claim) matters in addition to the shared keys -- the two halves of
   the fix from deploy.md.

**Hints.** The lesson §4.3 and deploy.md's "Workers, and who has to be
sticky" section are the sources. The `requestState` failure across
replicas is the classic "multi-round-trip retry lands on a different
worker" symptom; the fix is `RequestStateSecurity(keys=[...])` AND the
same server name -- the quiz Q3 is the multiple-choice version.

---

## Exercise 3: Requests, limits, and the governor coalition (45--60 min)

**Statement.** Set `resources.requests` and `resources.limits` on the
Deployment, then map the 04-08 per-tenant governor into the manifest
design. Write the design note tying the kernel ceilings (OOMKill,
CPU throttle) to the service-level governors (per-tenant concurrency,
per-request timeout, output caps) -- two layers, two jobs.

**Acceptance criteria:**

1. The Deployment YAML (updated from Exercise 1) with:
   - `resources.requests.cpu: 250m`, `resources.requests.memory: 256Mi`
     (the scheduling guarantee).
   - `resources.limits.cpu: 1000m`, `resources.limits.memory: 512Mi`
     (the kernel ceiling).
2. A design note `docs/governor-coalition.md` (1/2 page) explaining:
   - **Pod-level limits** protect the *node* (OOMKill on memory,
     CPU throttle on burst) -- undiscriminating (not per-tenant),
     opaque (no 429, just a hard kill), slow to recover.
   - **Service-level governors** protect the *tenant fairness*
     (per-identity concurrency cap, per-request timeout) -- targeted,
     explainable (429 + Retry-After), immediate.
   - How they must be derived together: if a pod's memory limit is
     512 Mi and one tenant's scan can allocate 200 Mi of result, the
     governor's output cap must bound results well before three
     concurrent scans OOMKill the pod. The cheap 429 at the governor
     fires before the expensive OOMKill.
3. A test that simulates the coalition: governor `acquire()` denies
   a 9th concurrent call from one tenant (per-tenant cap of 8) --
   the denial is a 429, not an OOMKill.
4. README note: the key difference between `requests` (scheduling
   guarantee -- the HPA uses this) and `limits` (kernel enforcement
   ceiling -- the node uses this).

**Hints.** The lesson §4.5 (requests, limits, governors) and quiz Q5
are the sources. The design note's core argument: "the cheap,
explainable 429 at the governor fires before the opaque, expensive
OOMKill at the kernel."

---

## Exercise 4: NetworkPolicy as egress allowlist (45--60 min)

**Statement.** Write a NetworkPolicy that denies all egress from the
monitoring-mcp pods, then opens exactly the needed destinations:
DNS, the Postgres Service, and the authorization server. Verifies
that a pod can reach only the allowlisted targets (and prove it -- a
test that `nc -zv` fails on forbidden destinations).

**Acceptance criteria:**

1. `k8s/monitoring-mcp/network-policy.yaml`:
   - Default-deny egress for pods matching `app: monitoring-mcp`.
   - Allow UDP/TCP 53 to `kube-dns` (the most commonly forgotten rule).
   - Allow TCP 5432 to the Postgres Service (namespaceSelector or
     podSelector).
   - Allow HTTPS 443 to the authorization server's addresses (an
     `ipBlock` for the AS or its external IP).
2. A test script `scripts/test-egress-policy.sh`:
   - Exec into a monitoring-mcp pod and run `nc -zv dns-host 53`
     (allowed -- should succeed or time out on connection, not on
     policy deny).
   - `nc -zv google.com 443` (denied -- should fail with "Connection
     refused" or timeout within seconds).
   - Document the kind caveat: the default CNI (kindnetd) does not
     enforce NetworkPolicy -- the test passes only with Calico
     (installed in Exercise 1). Mention in the README.
3. `docs/egress-policy-design.md` (1/2 page): the threat the egress
   policy defeats (a compromised server exfiltrating data, reaching
   attacker-controlled endpoints, lateral movement to other
   namespaces); the operational cost (every new dependency is a policy
   change and a review -- which is the point: dependency additions
   become visible, deliberate acts).
4. README note: the lesson's §4.7 discusses the kind caveat and the
   Calico swap; the quiz Q7 is this exercise in short-answer form.

**Hints.** The most commonly forgotten rule is DNS -- without it,
nothing resolves, and pods appear "unreachable from the cluster" when
in fact they cannot resolve the cluster's own Service names. The
lesson's §4.7 calls it out explicitly.

---

## Exercise 5: Design -- HPA signals for an MCP fleet (60--75 min)

**Statement.** Design the HPA configuration and the custom metric the
fleet should scale on. CPU is weak for an IO-bound server -- design
the saturation signal, the Prometheus metric, and the Custom Metrics
API adapter.

**Acceptance criteria:**

1. `docs/hpa-design.md` (1 page):
   - Why CPU misleads: a Python replica whose tool calls are all
     waiting on Postgres sits at 3% CPU while its concurrency slots
     are full -- utilization looks idle while the service is saturated.
     HPA on CPU would scale *down* precisely when it must scale up.
   - The better signal: in-flight requests / governor slots occupied
     (the 04-12 `mcp_in_flight_requests` gauge) -- saturation, not
     utilization.
   - Additional signals: queue depth at the governor, per-tool p95
     latency degradation, 429 emission rate (the governor is already
     telling you demand exceeds capacity).
   - How the signal reaches the HPA: Prometheus adapter mapping the
     recorded series to `PodMetric`, e.g., scale when
     `mcp_inflight > 80% of slots` sustained for 60s.
   - `minReplicas` and `maxReplicas`: set `minReplicas` above zero
     for latency-critical serving (cold start still costs seconds);
     cap `maxReplicas` so a runaway client cannot inflate the bill.
   - Sessionless scale-out: new pods have no session cache to warm,
     no affinity to relearn -- the first request is served in full.
2. A skeleton Prometheus metric stanza (not real code -- just the
   metric name, labels, and the PromQL query for the HPA scale
   threshold).
3. A test that demonstrates the saturation signal: load the server
   with `concurrency=slots+1` concurrent requests, assert the gauge
   reads > 80% of slots, and assert a 429 appears (the governor
   fires).
4. README note: one paragraph on why HPA on latency is the wrong
   signal (latency is an *outcome*, not a *cause* -- by the time
   p99 is high, the queue is already full, and the HPA is reacting
   to damage already done) and why saturation is the leading
   indicator.

**Hints.** The lesson §4.8 and quiz Q8 are the sources. The
saturation-vs-utilization argument is the heart of the design; the
sessionless scale-out argument (see deploy.md -- any worker serves
any request) is the operational payoff of 2026-07-28.

---

## Exercise 6 (stretch): The manifest audit -- security checklist (30 min)

**Statement.** Write a one-page checklist auditing the monitoring-mcp
manifests against the 04-10 security requirements. Each checklist
item is a yes/no question with a reference to the lesson section or
SDK doc that defines the requirement.

**Acceptance criteria:**

1. `docs/k8s-security-checklist.md` with 10--12 items:
   - `runAsNonRoot` set? (yes / lesson §X)
   - `allowPrivilegeEscalation: false`?
   - `readOnlyRootFilesystem: true`?
   - `capabilities: {drop: [ALL]}`?
   - Probes use POST for readiness, GET for liveness?
   - Probes never carry a token (custom routes never authenticated)?
   - `transport_security` allowlisted for the deployed hostname?
   - Image tagged by SHA, not `latest`?
   - Secrets consumed via env (not baked into the image)?
   - NetworkPolicy default-deny egress?
   - Resources requests/limits set?
   - HPA configured on saturation, not CPU?
2. Each item references the lesson (e.g., "§4.4 Probes", "§4.6
   Secrets → env") or the SDK doc.
3. One sentence: which item is most likely to be forgotten in a real
   deploy, and what the failure mode is (unauditable container
   compromise, unexpected egress, broken probes).

**Hints.** This is the operational review checklist from the lesson's
§9 -- apply it to your own manifests. The deploy.md's Host allowlist
story (a freshly deployed server that refuses every connection is a
Host allowlist until proven otherwise) is the most-quoted operational
troubleshooting rule in the SDK docs.