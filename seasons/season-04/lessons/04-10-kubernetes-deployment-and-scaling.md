# Chapter 04-10: Kubernetes Deployment and Scaling

```
Chapter:      04-10
Title:        Kubernetes Deployment and Scaling — the Stateless Payoff
Est. time:    6–8 hours
Prerequisites: Season 02 (the 2026-07-28 revision: sessionless serving), Season 03 (the fleet), Season 04 chapters 04-01..04-09 (the image from 04-09; governors from 04-08)
Lesson file:  seasons/season-04/lessons/04-10-kubernetes-deployment-and-scaling.md
Exercises:    seasons/season-04/exercises/exercise-04-10.md
Quiz:         assessments/season-04/quizzes/quiz-04-10.md
SDK pin:      Python mcp 2.4.0 (PyPI); Python 3.12; image from 04-09; kind ≥ 0.23; kubectl; Docker/Podman
Spec revision: 2026-07-28 (primary; 2025-11-25 interop)
```

## 1. Chapter Introduction

Here is the moment a protocol design decision pays an operational
dividend. On the **2026-07-28** revision, an MCP request over Streamable
HTTP is one self-contained POST: "no `initialize` handshake before it,
no `Mcp-Session-Id` on the response, nothing for a second request to
come back *to*. Route it to any worker" (`docs_run_deploy.md`). The
spec made servers **stateless by construction** — and stateless is
the property horizontal scaling is made of.

This chapter cashes that in for monitoring-mcp: a Deployment, a
Service, an Ingress, probes, resource envelopes, an HPA, a Secret, and
a NetworkPolicy — the full manifest set, deployed into **kind** (Kubernetes
in Docker), the lab cluster that runs on your workstation with no
external dependencies except the images it loads.

But the chapter is honest about the asterisk, because your Season 03
server has one: the request is stateless; **the process is not**. The
scan registry (`start_deep_scan` mints a handle, `scan_status`/
`scan_report` consume it), the 04-08 rate buckets, and the approval
tokens all live in per-process memory. The S03 code says so itself:
"In a real (stateless, load-balanced) deployment it moves behind the
server: Redis or a table, keyed by handle, so any replica can serve
the follow-up calls." At `replicas=1` none of that matters; the moment
the HPA adds a second pod, it matters exactly and only for those
handle-following calls. We will demonstrate the failure, then choose
between the three fixes — and that choice is the real lesson of the
chapter, because "stateless" is always a statement about *which*
state, never a binary.

You have run Kubernetes for years. The fast path is yours; the slow
path — where the MCP-specific decisions live — is the probes (MCP
endpoints need POST; the SDK's answer is the unauthenticated custom
route), the Host allowlist behind an Ingress, and the per-tenant vs
per-pod governor mapping.

> **Doc sources for this chapter** (local corpus, downloaded 2026-12-21):
> `mcp-sdks/py/docs_run_deploy.md` (statelessness across workers;
> legacy stickiness; `requestState` across replicas; `SubscriptionBus`;
> proxy headers; Host allowlist), `mcp-sdks/py/docs_run_asgi.md`
> (custom routes; `streamable_http_app()`), `mcp-sdks/py/docs_run_
> index.md` (transport options), `mcp-sdks/py/docs_whats-new.md` (the
> HTTP lifespan runs once, shared state). Kubernetes and kind claims
> cite their official docs (accessed 2026-12-21); the one environment
> caveat — kind's default CNI does not enforce NetworkPolicy — is
> called out and handled.

## 2. Learning Objectives

After completing this chapter you can:

1. State precisely **what 2026-07-28 statelessness buys** — any replica
   serves any request, no sticky sessions, no session store, "no use
   for an EventStore" — and what it does not (per-process handle
   registries, rate buckets, approval tokens).
2. Write the **Deployment/Service/Ingress set** for monitoring-mcp with
   a hardened `securityContext` (runAsNonRoot 10001,
   `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`,
   `capabilities: drop: ["ALL"]`) and an emptyDir tmpfs `/tmp`.
3. Configure **probes correctly for MCP**: the SDK exposes
   `GET /health` as a custom route — never authenticated — because
   k8s probes are GETs and the MCP endpoint needs POST with protocol
   headers; startup/liveness/readiness each get distinct thresholds.
4. Map **resource requests/limits to the 04-08 governors**: pod-level
   kernel ceilings (OOM kill, CPU throttle) versus per-identity
   fairness — two layers with different jobs, and why the HPA needs
   `requests` set to mean anything.
5. Run **HPA on CPU** and articulate the better MCP-specific signal
   (refusal rate / queue depth) that a custom metric would carry —
   and why CPU is still the lab default.
6. Inject **credentials via k8s Secret → env**, connecting the spec's
   STDIO rule ("credentials from the environment") to the container
   layer rule from 04-09, with etcd-at-rest and RBAC caveats stated.
7. Enforce the **egress allowlist at cluster level** with
   NetworkPolicies — including the kind caveat: the default CNI
   (kindnetd) does not enforce them, so the lab cluster swaps in
   Calico.
8. Set up **kind** as a reproducible lab cluster (CNI swap, ingress
   controller, `kind load docker-image` for offline image delivery)
   and demonstrate the **scan-handle failure across replicas** and its
   three fixes.

## 3. Prerequisites

- **Season 02**: the 2026-07-28 revision's sessionless serving (vs
  2025-11-25 legacy sessions) — the fact this chapter operationalizes.
- **Season 03**: monitoring-mcp (the scan-handle pattern, the
  lifespan-held DB), fleet-client (the caller used for load tests).
- **Season 04**: 04-09's image (`localhost/mcp-academy/
  monitoring-mcp:0.1.0-dev`) and entrypoint; 04-08's governors.
- Tools: Docker or Podman, `kind` ≥ 0.23, `kubectl` ≥ 1.30. One-time
  network use is documented where unavoidable (ingress controller,
  Calico manifests); the application images themselves are loaded
  locally with `kind load docker-image` — no registry required.
- Working k8s fluency: Deployments, Services, probes, HPA assumed;
  NetworkPolicy YAML and kind configuration get the slow treatment.

## 4. Theory: Detailed Explanation

### 4.1 The statelessness payoff, precisely

The deployment docs' worker table is the whole theory, compressed:

| Client's protocol version | Session | Load balancer must |
|---|---|---|
| **2026-07-28** | None. `Mcp-Session-Id` never set. | Nothing. Any worker serves any request. |
| 2025-11-25 and earlier | `Mcp-Session-Id`, in one worker's memory | Sticky sessions, or `stateless_http=True` (legacy leg only) |
| 2025-11-25 + `stateless_http=True` | None | Nothing — at the cost of the server→client back-channel |

Three consequences for the Deployment you write:

1. **`replicas: 2` is not a decision.** There is no session affinity to
   configure, no Redis for protocol state, no "which pod owns this
   client". The Service is a plain ClusterIP round-robin.
2. **`stateless_http=True` is a legacy knob.** "The transport routes on
   the `MCP-Protocol-Version` request header, hands a modern request to
   the modern handler, and **returns**. The line that reads
   `stateless_http` comes *after* that return." Do not cargo-cult it
   onto a 2026-07-28 deployment; the modern path is sessionless by
   construction.
3. **Rolling deploys are structurally safe.** Any replica can serve
   any request, so `maxUnavailable`/`maxSurge` are pure capacity
   arithmetic. The 04-09 tag contract plus a rolling update *is* the
   rollback story — `kubectl rollout undo` re-deploys the previous
   ReplicaSet (the previous image tag), and no session state is lost
   because there is none.

The asterisk — per-process state — is §4.5.

### 4.2 Probes: why the health route exists

A Kubernetes probe is an HTTP GET (or exec/tcpSocket/grpc). An MCP
endpoint is a POST endpoint speaking JSON-RPC with protocol headers —
a GET to `/mcp` is not a health check, it is a protocol violation.
The SDK's answer is the one the docs state flatly: "No health-check
route. `@mcp.custom_route("/health", methods=["GET"])` is the whole
answer, and it is never authenticated even when the rest of the server
is. That is right for a liveness probe, wrong for anything private."

Three probes, three jobs, one route:

- **startupProbe**: slow first import (pydantic model building, SDK
  setup) must not be mistaken for a crash loop — generous
  `failureThreshold × periodSeconds` budget.
- **livenessProbe**: "is the process wedged?" — `/health`, tight
  period, restart on persistent failure.
- **readinessProbe**: "should this pod receive traffic?" — `/health`,
  removed from Service endpoints on failure. During a rolling deploy
  this is what protects in-flight requests: the new pod answers
  `/health` only after the lifespan opened the DB.

### 4.3 Resource envelope: kernel ceiling vs tenant fairness

Two limiters with different jobs, deliberately both present:

```text
container resources (limits)  → kernel ceiling for the WHOLE pod:
                                OOMKill at memory limit, CPU throttle
                                at cpu limit. Protects the NODE.
04-08 TenantGovernors         → per-IDENTITY fairness INSIDE the pod:
                                refuses tenant #6, times out call #31s.
                                Protects the OTHER TENANTS.
```

The HPA reads CPU **utilization against requests** — `requests` are
the denominator, which is why a Deployment without `requests` makes
the HPA meaningless (`unknown` metrics). The mapping to 04-08: pick
`limits.memory` above the working set plus pydantic headroom;
`limits.cpu` where the event loop plus worker threads breathe; and let
the per-tenant governors do the fine-grained refusing — a pod-level
OOM kill is a blunt instrument that takes *all* tenants down with it,
so the kernel ceiling is the backstop, not the policy.

### 4.4 The HPA signal: CPU now, queue depth later

`autoscaling/v2` on CPU utilization is the lab default because it
needs no extra plumbing. But CPU is a *proxy* for MCP load: the honest
signal is how close the fleet is to refusing work — the 04-08
governors' refusal rate (`-32021` concurrency refusals) or average
in-flight tool time. On the custom-metrics path
(`PodMonitor`/Prometheus Adapter or a metrics API), scale on refusal
rate per pod; on the external path, scale on a fleet-wide queue depth
if you move scans to a work queue. The chapter's manifest uses CPU;
the trade-off table names the upgrade path, and 04-12's metrics are
the prerequisite.

### 4.5 The per-process asterisk: what HPA actually breaks

With `replicas > 1`, three kinds of state stop being reliable:

| State | Owner | Failure mode at >1 replica | Fixes |
|---|---|---|---|
| Scan handles (`start_deep_scan` → `scan_status`) | per-process registry | `scan_status` lands on a replica that never minted the handle → `ToolError: Unknown scan handle` | externalize (Redis/table); work-queue pattern; affinity |
| 04-08 rate buckets | per-process dict | fleet-wide limit = `N × rate` | externalize (04-08 ex.6 prototype); accept slack |
| 04-08 approval tokens | per-process dict | confirmation minted on A, consumed on B → "unknown or expired" | externalize; single-replica write path |

The spec-level sibling of this problem is **`requestState` across
workers** (multi-round-trip tools): the default key is
`os.urandom(32)` minted per process, so "a multi-round-trip retry that
reaches a different worker fails with `-32602` 'Invalid or expired
requestState'". The documented fix has two halves: `RequestStateSecurity
(keys=[...])` with the same ≥32-byte secret on every instance, **and
the same server name** — "the name is the token's default audience
claim. Same keys, same name" (or one explicit `audience=`). Our
04-08 approval gate deliberately used the handle pattern instead,
which is why it degrades the same way the scan handles do — visibly,
as a tool error — rather than silently.

Change notifications have their own cross-replica story: the
`SubscriptionBus` protocol is two methods (`publish`/`subscribe`) that
you implement over real pub/sub and hand to every replica — "the SDK
ships no bus that can help you" across processes, and streams are not
resumable: "losing a replica drops its streams; the clients re-listen
and re-fetch." monitoring-mcp exposes no subscriptions, so the lab
skips the bus; the reference is in §15.

### 4.6 The Host allowlist behind an Ingress

The 04-09 entrypoint arms DNS-rebinding protection with an allowlist.
Behind ingress-nginx, the `Host` header your app sees is the Ingress
rule's host (`monitoring-mcp.internal`), so the allowlist must contain
exactly that — or, if a fronting layer owns and rewrites `Host`, the
documented switch is `validate_host=False` ("Behind a reverse proxy
that already controls the `Host` header, switch that check off:
replace `allowed_hosts=` with `validate_host=False`. `Origin` is still
checked"). The wiring is by env var so one image serves kind and any
real cluster: `MCP_ALLOWED_HOSTS=monitoring-mcp.internal`. The one-time
421 signature — every request refused, the reason only in the server
log — is the first entry in 04-12's runbook, and the exercise
reproduces it on purpose.

## 5. Fundamental Concepts

| Concept | Definition | Where it lives |
|---|---|---|
| Stateless serving | 2026-07-28: one POST per request, no session, no `Mcp-Session-Id` | protocol |
| Per-process state | Lifespan-held registries/buckets — visible only to one replica | application |
| Sticky routing | Required only for legacy (≤2025-11-25) sessions | load balancer |
| `requestState` sealing | Cross-replica multi-round-trip: shared keys + same name | `RequestStateSecurity` |
| Probe route | `GET /health` custom route, never authenticated | entrypoint |
| startup/liveness/readiness | Boot budget / wedge detector / traffic gate | Deployment |
| requests vs limits | Scheduler floor vs kernel ceiling | Deployment |
| HPA | Scale on CPU utilization (custom: refusal rate, queue depth) | autoscaling/v2 |
| Secret → env | Credential injection at pod start; the STDIO rule, containerized | Secret + Deployment |
| NetworkPolicy | Cluster-level ingress/egress allowlist (needs an enforcing CNI) | namespace |
| kind | K8s-in-Docker lab cluster; images loaded, not pulled | workstation |
| `kind load docker-image` | Offline image delivery into the node's containerd | CLI |

## 6. Technical Architecture

The lab cluster this chapter builds:

```text
workstation
└─ kind: cluster "mcp-lab"  (1 control-plane node, CNI: Calico)
    ├─ ingress-nginx (node-labeled, hostPorts 80/443)
    └─ namespace mcp-fleet
        ├─ Deployment monitoring-mcp  (image loaded via kind load)
        │    pods: 2 (HPA min), USER 10001, read-only rootfs
        │    probes: GET /health (startup/live/ready)
        │    env: MONITORING_DB_PATH (in-image), MCP_ALLOWED_HOSTS,
        │         AS_CLIENT_SECRET  ← Secret (env injection)
        ├─ Service monitoring-mcp :8200 (ClusterIP)
        ├─ Ingress  monitoring-mcp.internal → /health, /mcp
        ├─ HPA      CPU 70% → replicas 2..4
        └─ NetworkPolicy
             ingress: from ingress-nginx namespace only
             egress:  DNS (kube-dns :53) only — nothing else
```

Traffic path for a fleet-client call:

```text
fleet-client (host) ── http://monitoring-mcp.internal/mcp
        │ (hostPort 80 → node)
        ▼
  ingress-nginx ── Host: monitoring-mcp.internal ──▶ Service
        ▼                                              │ round-robin
  pod monitoring-mcp-7d9c6b-x2k4t ◀───────────────────┘
        │ transport_security: allowed_hosts matches the Ingress host
        │ 401 path: 04-02/03 token verification (if wired)
        ▼
  tools/call ──▶ [audit → rate → governors] ──▶ handler ──▶ sqlite (ro)
```

The same image, unchanged from 04-09, serves all of this — the
cluster adds the envelope (NetworkPolicy, securityContext) and the
scaling (HPA), never new code except the two env-driven knobs the
entrypoint already reads.

## 7. Internal Execution Details

**The lifespan once per process.** "The streamable HTTP lifespan runs
once, at startup, and its state is shared by every connection for the
life of the process" (`docs_whats-new.md`). Per *process* — which is
per pod. Every replica opens the sqlite file at startup (read-only
data baked into the image, so all replicas read identical bytes);
every replica has its own scan registry, buckets, and approval
tokens. The HPA changes the replica count, never the per-replica
behavior.

**Probe plumbing.** The custom route rides on the same Starlette app:
`app.routes` is `/mcp` and `/health`. The kubelet hits `/health` on
the container port — plain GET, no protocol headers, no token (custom
routes are never authenticated). The health handler returns status
and version only — the docs' "nothing private" rule — because
anything reachable without authentication is public by definition.

**Image delivery without a registry.** `kind load docker-image
localhost/mcp-academy/monitoring-mcp:0.1.0-dev` pushes the image into
the node's containerd, and the manifest references the bare tag with
`imagePullPolicy: IfNotPresent`. This is the offline lab's
substitute for 04-11's registry stage — the pipeline swaps `kind
load` for `docker push` and the tag for the registry-qualified one.

**Proxy headers inside the cluster.** The 04-09 entrypoint already
runs uvicorn with `--proxy-headers --forwarded-allow-ips` set for the
cluster's pod network. Ingress-nginx terminates HTTP and forwards;
uvicorn trusting exactly the cluster's node IP is the documented
shape ("`*` trusts every hop, which is only right when nothing but
the proxy can reach uvicorn").

**OOM vs throttle.** `limits.memory` exceeded → OOMKill (`134`,
`OOMKilled` in events) → all tenants on that pod lose in-flight work
→ readiness gate removes the pod. `limits.cpu` exceeded → throttling
→ latency, no kill. The 04-08 governors exist so you hit neither at
tenant scale: refuse early at the identity level, and the pod-level
ceiling stays a backstop for aggregate surprises.

**NetworkPolicy needs an enforcing CNI.** kind's default CNI
(kindnetd) is a minimal implementation that **does not enforce
NetworkPolicy**. The lab config sets `disableDefaultCNI: true` and
installs Calico (patching its IP pool to kind's `10.244.0.0/16`). In
a real cluster you get this for granted — the lesson's manifest set
is identical either way; only the lab bootstrap differs.

## 8. Diagrams

What statelessness means for a rolling deploy (and where the
asterisk bites):

```text
        Service (ClusterIP, round-robin)          per-process state
   ┌─────────┬─────────┬─────────┐
   ▼         ▼         ▼         │              pod A registry:
 pod-1      pod-2     pod-3     pod-4           scan-abc12
 (v1)       (v1)      (v2)◄new  (v2)◄new        pod B registry: {}
   │         │         │         │
   │ rolling update: v2 pods pass /health,      tools/call start_deep_scan
   │ Service endpoints shift; any pod serves    → routed to A, handle minted
   │ ANY request (no sessions to lose)              │
   │                                               tools/call scan_status
   │            ✗ ──────────────────────── routed to B →
   │                                    "Unknown scan handle" (ToolError)
```

The probe/governor/resource layering:

```text
 kubelet ──GET /health──▶ pod (startup → liveness → readiness gates)
                            │
 traffic ──POST /mcp──────▶ │ securityContext: runAsNonRoot 10001,
 (via Ingress+Service)      │   readOnlyRootfs, caps dropped, seccomp default
                            ▼
                      NetworkPolicy: ingress only from ingress-ns,
                            │       egress only DNS
                            ▼
                      04-08 middleware: audit → bucket(identity)
                            │              → governors(identity)
                            ▼
                      handler ──▶ sqlite (read-only, in image)
   kernel backstop: limits.memory → OOMKill; limits.cpu → throttle
   HPA signal:     CPU util% (requests as denominator)
```

## 9. Code Examples

### 9.1 The kind cluster (offline, NetworkPolicy-capable)

```yaml
# kind-config.yaml — one node, Calico (NetworkPolicy enforcement),
# ingress-nginx ready via node label + host ports.
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
networking:
  disableDefaultCNI: true   # kindnetd does not enforce NetworkPolicy
  podSubnet: 10.244.0.0/16  # match Calico's patched IPPool below
nodes:
  - role: control-plane
    kubeadmConfigPatches:
      - |
        kind: InitConfiguration
        nodeRegistration:
          kubeletExtraArgs:
            node-labels: "ingress-ready=true"
    extraPortMappings:
      - containerPort: 80
        hostPort: 80
        protocol: TCP
      - containerPort: 443
        hostPort: 443
        protocol: TCP
```

```console
# Bootstrap (the two network fetches are one-time, documented):
kind create cluster --name mcp-lab --config kind-config.yaml
kubectl apply -f https://raw.githubusercontent.com/projectcalico/calico/v3.28.2/manifests/calico.yaml
kubectl patch installation default -n kube-system --type merge \
  -p '{"spec":{"calicoNetwork":{"ipPools":[{"cidr":"10.244.0.0/16"," blockSize":26}]}}}'
kubectl wait --for=condition=Ready nodes --all --timeout=180s
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/kind/deployed.yaml

# The application image needs no registry at all:
docker build -t localhost/mcp-academy/monitoring-mcp:0.1.0-dev \
  seasons/season-03/season-project/monitoring-mcp/   # (04-09 Dockerfile)
kind load docker-image localhost/mcp-academy/monitoring-mcp:0.1.0-dev --name mcp-lab
```

### 9.2 Deployment + Service (the core manifest)

```yaml
# 02-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: monitoring-mcp
  namespace: mcp-fleet
  labels: { app: monitoring-mcp }
spec:
  replicas: 2                  # stateless: any replica serves any request
  selector:
    matchLabels: { app: monitoring-mcp }
  strategy:
    type: RollingUpdate
    rollingUpdate: { maxUnavailable: 0, maxSurge: 1 }  # readiness-gated
  template:
    metadata:
      labels: { app: monitoring-mcp }
    spec:
      securityContext:                     # the 04-07 envelope, cluster form
        runAsNonRoot: true
        runAsUser: 10001
        runAsGroup: 10001
        seccompProfile: { type: RuntimeDefault }
      containers:
        - name: server
          # Loaded with `kind load docker-image` — no registry:
          image: localhost/mcp-academy/monitoring-mcp:0.1.0-dev
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 8200
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities: { drop: ["ALL"] }
          env:
            - name: MCP_ALLOWED_HOSTS
              value: "monitoring-mcp.internal"   # Host allowlist (04-09 wiring)
            - name: MCP_BIND_HOST
              value: "0.0.0.0"
            # STDIO rule, containerized: credentials arrive from the
            # environment — never from the image (04-09 layer rule):
            - name: AS_CLIENT_SECRET
              valueFrom:
                secretKeyRef: { name: monitoring-secrets, key: as-client-secret }
          volumeMounts:
            - { name: tmp, mountPath: /tmp }    # readOnlyRootFilesystem needs a /tmp
          resources:
            requests: { cpu: 100m, memory: 256Mi }   # HPA denominator
            limits:   { cpu: "1",  memory: 512Mi }   # kernel backstop
          startupProbe:                          # slow imports ≠ crash loop
            httpGet: { path: /health, port: 8200 }
            periodSeconds: 3
            failureThreshold: 30                 # 90s boot budget
          livenessProbe:                         # "is it wedged?"
            httpGet: { path: /health, port: 8200 }
            periodSeconds: 10
            failureThreshold: 3
          readinessProbe:                        # "should it take traffic?"
            httpGet: { path: /health, port: 8200 }
            periodSeconds: 5
            failureThreshold: 2
      volumes:
        - name: tmp
          emptyDir: { medium: Memory }           # tmpfs /tmp
---
apiVersion: v1
kind: Service
metadata:
  name: monitoring-mcp
  namespace: mcp-fleet
spec:
  selector: { app: monitoring-mcp }
  ports:
    - port: 8200
      targetPort: 8200
```

### 9.3 Ingress + Secret + HPA + NetworkPolicy

```yaml
# 03-ingress.yaml — Host flows through; the app allowlist must match.
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: monitoring-mcp
  namespace: mcp-fleet
spec:
  ingressClassName: nginx
  rules:
    - host: monitoring-mcp.internal
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: monitoring-mcp
                port: { number: 8200 }
---
# 04-secret.yaml — base64 is ENCODING, not encryption (etcd
# encryption + RBAC are the real controls; 04-11 adds sealed secrets).
apiVersion: v1
kind: Secret
metadata:
  name: monitoring-secrets
  namespace: mcp-fleet
type: Opaque
stringData:                 # plain text here; k8s encodes it
  as-client-secret: dev-only-rotate-me
---
# 05-hpa.yaml — CPU now; refusal-rate is the MCP-honest upgrade.
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: monitoring-mcp
  namespace: mcp-fleet
spec:
  scaleTargetRef: { apiVersion: apps/v1, kind: Deployment, name: monitoring-mcp }
  minReplicaCount: 2
  maxReplicas: 4
  metrics:
    - type: Resource
      resource:
        name: cpu
        target: { type: Utilization, averageUtilization: 70 }
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 120   # scan handles: don't churn pods
---
# 06-networkpolicy.yaml — the 04-06/04-07 egress allowlist, cluster-level.
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: monitoring-mcp-default-deny
  namespace: mcp-fleet
spec:
  podSelector: { matchLabels: { app: monitoring-mcp } }
  policyTypes: [Ingress, Egress]
  ingress:
    - from:
        - namespaceSelector:
            matchLabels: { kubernetes.io/metadata.name: ingress-nginx }
      ports:
        - protocol: TCP
          port: 8200
  egress:
    - to:
        - namespaceSelector:
            matchLabels: { kubernetes.io/metadata.name: kube-system }
          podSelector:
            matchLabels: { k8s-app: kube-dns }
      ports:                       # DNS only: this server calls nothing
        - { protocol: UDP, port: 53 }
        - { protocol: TCP, port: 53 }
```

### 9.4 The entrypoint change that makes it deployable (diff)

Two env-driven knobs in the 04-09 `app.py` — the whole diff between
"runs on a laptop" and "runs in the cluster":

```python
# app.py (delta from 04-09) — one image, every environment
allowed_hosts = [h for h in os.environ.get("MCP_ALLOWED_HOSTS", "").split(",") if h]

app = server.streamable_http_app(
    transport_security=TransportSecuritySettings(
        allowed_hosts=allowed_hosts or ["127.0.0.1:8200", "localhost:8200"],
        allowed_origins=[],
        # Behind a fronting layer that OWNS the Host header, the
        # documented switch is validate_host=False (Origin still
        # checked). Ingress-nginx preserves Host, so we allowlist it.
    ),
)
```

```console
# Deploy and prove:
kubectl apply -f 01-namespace.yaml -f 04-secret.yaml -f 02-deployment.yaml \
                -f 03-ingress.yaml -f 05-hpa.yaml -f 06-networkpolicy.yaml
kubectl -n mcp-fleet rollout status deploy/monitoring-mcp
curl -s http://localhost/health -H 'Host: monitoring-mcp.internal'
# → {"status":"ok","service":"monitoring-mcp"}
# fleet-client → http://monitoring-mcp.internal/mcp (add /etc/hosts entry:
# 127.0.0.1 monitoring-mcp.internal)
```

## 10. Practical Engineering Scenarios

1. **Black Friday load arrives.** HPA 2→4 on CPU; requests keep
   flowing because any replica serves any request; the 04-08 buckets
   per replica mean fleet-wide rate is 4× per-identity — the slack
   you already documented in 04-08, now visible in the metrics.
2. **The scan-handle report.** A user reports "scan_status says
   unknown handle intermittently". You reproduce it deterministically
   with `replicas=2` and 20 alternating calls; the fix decision
   (externalize vs queue vs affinity) lands in the 04-08 design memo,
   and the incident becomes the threat-model entry in 04-12's loop.
3. **A bad image ships.** Readiness fails on all new pods (the health
   route 500s on a broken DB path), the rollout stalls at
   `maxUnavailable: 0`, traffic never shifts, `kubectl rollout undo`
   restores the previous ReplicaSet — the stateless payoff as a
   rollback story.
4. **The pen test reaches a pod.** runAsNonRoot + read-only rootfs +
   dropped capabilities + seccomp default + egress-to-DNS-only: the
   04-07 envelope, now enforced by the cluster; the report's
   "no lateral movement from container" is the NetworkPolicy doing
   its job.
5. **Compliance asks where the AS secret lives.** The answer is a
   diagram: Secret object → env injection at pod start → the spec's
   STDIO rule ("credentials from the environment") applied to
   containers; at-rest is etcd encryption config + RBAC on the
   Secret, and 04-11 moves the *source* into sealed secrets.

## 11. Common Mistakes

1. **Probing `/mcp` with GET.** The MCP endpoint is POST+JSON-RPC; a
   GET there is a protocol violation, not a health check. The custom
   `/health` route is the documented home for probes.
2. **HPA without `requests`.** Utilization is a percentage *of
   requests*; unset requests → `unknown` / `<unknown>` metrics → no
   scaling, silently.
3. **`stateless_http=True` on a 2026-07-28 deployment.** A legacy-leg
   knob that "is never reached" on the modern path. It costs the
   back-channel on legacy clients and buys nothing on modern ones.
4. **Forgetting the Host allowlist behind the Ingress.** Every request
   421s; the client sees generic transport errors; the reason is one
   warning line in the pod log. (Deliberately reproduced in the
   exercise — it is *the* signature.)
5. **Assuming `replicas=2` "just works" for handle tools.** The
   request is stateless; the registry is not. Demonstrate, then
   externalize — the S03 code's own caveat, now load-bearing.
6. **NetworkPolicy in kind without swapping the CNI.** kindnetd
   silently does not enforce policies: the YAML applies, nothing
   blocks. Calico (or Cilium) is the lab fix; real clusters usually
   have it already — *verify*, don't assume.
7. **`readOnlyRootFilesystem` without a `/tmp`.** Some libraries
   insist on temp writes; the pod crash-loops on the first tool call.
   One tmpfs emptyDir is the standard fix.
8. **Scaling on CPU for a latency-bound server.** CPU is a proxy;
   when the honest signal is refusal rate or queue depth, wire the
   custom metric — otherwise the HPA reacts to pydantic imports, not
   tenant pressure.

## 12. Security Implications

- **The envelope is cluster-enforced.** securityContext +
  NetworkPolicy + the 04-09 image reproduce the entire 04-07 control
  set with the cluster as the enforcement point: nothing the process
  can do at runtime escapes it.
- **Egress default-deny is SSRF's structural end.** 04-06 defended
  per call; 04-07 per process; here the *pod* can reach only DNS.
  Even a fully hijacked tool cannot exfiltrate except through the
  Ingress path it already answers on.
- **Secrets: know the two gaps.** base64 is encoding, not encryption
  — enable etcd encryption at rest and lock RBAC on the Secret; and
  the Secret's *source* in Git needs sealing (04-11) so the repo
  itself is not the credential store.
- **Probes are unauthenticated by design — keep them dumb.** The
  health route returns status and version; anything richer is a
  public information leak the docs explicitly warn about.
- **Pod churn is a security event too.** Short HPA
  `stabilizationWindowSeconds` churns pods, which invalidates
  per-process approval tokens faster than their TTLs — one more
  reason the write path's state belongs behind the server.

## 13. Performance Considerations

- **Scale-out is cheap because state is absent.** No session
  replication, no sticky tables: a new replica is pull-image + startup
  probe (90 s budget in the manifest; measured ~3–5 s for this image).
- **`kind load` vs registry pulls.** In the lab, image delivery is
  node-local (seconds); in prod, pull time on scale-up is image-size
  (04-09) plus registry proximity — the digest-pinned slim image is
  the optimization.
- **CPU limits and the event loop.** Throttling an async server shows
  up as latency spikes, not errors — size `limits.cpu` with headroom
  and let the 04-08 governors refuse work *before* the kernel
  throttles it.
- **tmpfs /tmp is memory.** The emptyDir `medium: Memory` counts
  against the container's memory limit; for this server it holds
  nothing but interpreter temp files, but the budget is real.
- **Readiness period vs rolling speed.** `periodSeconds: 5,
  failureThreshold: 2` gates traffic in ≤10 s; `maxUnavailable: 0`
  makes deploys capacity-neutral at the cost of surge pods. Tune the
  pair, not one side.

## 14. Engineering Trade-offs

| Decision | For | Against | Verdict |
|---|---|---|---|
| Externalize handles vs queue vs affinity | Exact limits, any-replica serving | New infra (Redis), new failure modes | Externalize when writes/HPA are real; queue when scans are the product; affinity never (fights statelessness) |
| CPU HPA vs custom metric | Zero plumbing | Proxy signal | CPU in the lab; refusal-rate when 04-12's metrics exist |
| `maxUnavailable: 0` | No capacity dip, safe rolls | Slower, surge pods | 0 for small fleets; revisit at >10 replicas |
| validate_host=False vs allowlist | Simplicity behind a trusted front | Trusts the front's Host hygiene | Allowlist the Ingress host; `False` only with a Host-owning proxy |
| Secret vs sealed secret in Git | Plain Secret is native | Repo becomes the credential store | Secret in-cluster; sealed in Git (04-11) |
| kind+Calico vs a managed dev cluster | Laptop, reproducible, free | CNI swap is one documented step | kind for the academy; the manifests are identical either way |

## 15. Official References

All URLs accessed 2026-12-21. Local corpus files verified the same day.

- Python SDK deploy & scale (the worker/statelessness table,
  `requestState` across replicas — "same keys, same name",
  `SubscriptionBus`, proxy headers, Host allowlist):
  https://github.com/modelcontextprotocol/python-sdk — local:
  `mcp-sdks/py/docs_run_deploy.md`.
- Python SDK ASGI (custom routes; `streamable_http_app()`):
  local: `mcp-sdks/py/docs_run_asgi.md`.
- Python SDK what's new (HTTP lifespan runs once, shared state):
  local: `mcp-sdks/py/docs_whats-new.md`.
- MCP spec rev `2026-07-28` (Streamable HTTP transport, sessionless
  serving): https://modelcontextprotocol.io/specification/2026-07-28
- Kubernetes Deployments (strategies, rollout status/undo):
  https://kubernetes.io/docs/concepts/workloads/controllers/deployment/
- Kubernetes probes (startup/liveness/readiness semantics):
  https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/
- Kubernetes SecurityContext:
  https://kubernetes.io/docs/tasks/configure-pod-container/security-context/
- Kubernetes HPA (autoscaling/v2; behavior/stabilization):
  https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/
- Kubernetes Secrets (base64-is-encoding caveat; RBAC):
  https://kubernetes.io/docs/concepts/configuration/secret/
- Kubernetes NetworkPolicy:
  https://kubernetes.io/docs/concepts/services-networking/network-policies/
- kind documentation (cluster config, `disableDefaultCNI`,
  extraPortMappings, ingress guide, `kind load docker-image`):
  https://kind.sigs.k8s.io/docs/user/configuration/ ·
  https://kind.sigs.k8s.io/docs/user/ingress/
- ingress-nginx: https://kubernetes.github.io/ingress-nginx/
- Calico (NetworkPolicy enforcement; kind IP pool patching):
  https://docs.tigera.io/calico/latest/getting-started/kubernetes/kind

## 16. Practical Exercises

Work the exercises in `seasons/season-04/exercises/exercise-04-10.md`:

1. Bootstrap the kind cluster (CNI swap included) and deploy the full
   manifest set; prove traffic end-to-end through the Ingress.
2. Reproduce the 421 Host-allowlist failure, then fix it by env wiring.
3. Demonstrate the scan-handle failure across replicas; implement the
   externalized registry (sqlite shared store prototype).
4. Load-test to make the HPA scale, and measure what "stateless"
   bought you (no session errors, zero config).
5. **Debug**: a pod that fails only under the NetworkPolicy, and an
   HPA that never scales.
6. **Design**: the scaling plan for the write-enabled server (shared
   store, HPA signal, pod churn vs approval TTLs).

## 17. Knowledge Review

**Q1. What exactly does 2026-07-28 statelessness buy operationally,
and what does it not?**
A1. Buys: any replica serves any request (no sessions, no
`Mcp-Session-Id`, no sticky routing, no session store or EventStore);
rolling deploys and rollbacks are pure capacity arithmetic; the
Service is a plain round-robin. Does not buy: shared per-process
state — scan handles, rate buckets, approval tokens are per-replica,
and `requestState` (multi-round-trip) needs shared keys *and* the
same server name to survive cross-replica retries.

**Q2. Why is `stateless_http=True` irrelevant on the modern protocol,
and who is it for?**
A2. The transport routes on the `MCP-Protocol-Version` request header;
a modern request is handed to the modern handler and the routing
returns — "the line that reads `stateless_http` comes *after* that
return". It is a legacy-leg knob (≤2025-11-25 clients), and its cost
there is the server→client back-channel and resumability.

**Q3. How do you probe an MCP server in Kubernetes, and why not
`/mcp`?**
A3. Probes are GETs; the MCP endpoint is a POST JSON-RPC endpoint
requiring protocol headers. The SDK's documented answer is a custom
route — `@server.custom_route("/health", methods=["GET"])` — which is
never authenticated (deliberately: probes must work before tokens
exist) and therefore returns nothing private. startupProbe covers
slow imports, liveness detects wedges, readiness gates traffic.

**Q4. Map the two resource-limiting layers and their different jobs.**
A4. Container `limits` are kernel ceilings for the whole pod —
OOMKill (all tenants lose in-flight work) and CPU throttling
(latency) — protecting the node. The 04-08 governors are per-identity
fairness inside the pod — refuse the 6th concurrent call, time out
the 31st second — protecting the other tenants. Governors are the
policy; limits are the backstop. The HPA's CPU utilization needs
`requests` as its denominator, which is why they are non-optional.

**Q5. What does a NetworkPolicy add over the 04-07 egress allowlist,
and what is the kind caveat?**
A5. It moves the allowlist from "the process cooperates" to "the
cluster enforces": the pod's only egress is DNS — even a fully
hijacked tool cannot exfiltrate. Caveat: kind's default CNI (kindnetd)
does not enforce NetworkPolicy at all; the lab cluster must set
`disableDefaultCNI: true` and install Calico (patching the IPPool to
`10.244.0.0/16`). In real clusters the manifest set is identical —
verify enforcement rather than assume it.

## 18. Chapter Examination

Take the chapter quiz: `assessments/season-04/quizzes/quiz-04-10.md`
(10 questions: the statelessness table, legacy stickiness, probes and
the custom route, requests/limits vs governors, HPA signals,
Secret→env and the STDIO rule, NetworkPolicy + kind's CNI caveat,
per-process state across replicas, rollback semantics). Then continue
to chapter 04-11: CI/CD for MCP services — where the image you just
deployed gets a pipeline, a scanner, and a signature.
