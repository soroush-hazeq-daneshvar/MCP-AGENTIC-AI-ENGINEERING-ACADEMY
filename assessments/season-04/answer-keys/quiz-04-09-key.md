# Answer Key — Quiz 04-09

**Chapter:** 04-09 Packaging: Containers and systemd · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md`
**Sources:** Season 04 production facts (`mcp-auth/SEASON04-VERIFIED-FACTS.md` rule 1: STDIO servers retrieve credentials from the environment, not OAuth); `mcp-spec/basic__authorization` protocol requirements; systemd unit documentation (ProtectSystem, NoNewPrivileges, RestrictAddressFamilies are standard, stable systemd directives); rmcp single-binary deployment (Season 03-07 corpus).

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** The builder stage exists to hold everything the *build* needs — compilers, headers, `pip`'s build tooling, dev extras — none of which the runtime needs. The runtime stage receives only the application and its installed venv, so the shipped image has a fraction of the packages: fewer CVEs for the scanner to find, fewer tools (gcc, curl, shell utilities) for an attacker who lands in the container to abuse, and a much smaller image to pull and patch fleet-wide. **Traps:** A invents an SDK rule; B confuses build speed (a real but minor benefit) with the security rationale; D — multi-stage does not produce multiple deployment personalities from one image.
**Lesson:** `seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md` §4.1 Multi-stage images for the Python fleet.

### Q2 — Correct: B

**Why:** Docker images are layered, and each `RUN` produces an immutable layer; the `ARG` value is also recorded in the image configuration/history. The secret existed in the intermediate layer — deleting the file in a *later* command only creates a whiteout in a new layer; the earlier layer still contains it, and `docker history`, `docker save`, or any registry that stores the layers yields it. The rule: secrets arrive at **runtime** — mounted files, injected environment (Kubernetes Secrets, systemd `EnvironmentFile`), or a secret store — never as build arguments. **Traps:** A inverts the layering model; C — private registries do not sanitize image history, and every node that pulls the image has the layers anyway; D — encrypting with a build-time key means the decryption key ships with the image or is itself a build arg.
**Lesson:** `seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md` §4.2 Secrets never live in layers.

### Q3 — Correct: D

**Why:** `USER 65532` is the container expression of 04-07's "the server user is the tool capability": the kernel enforces the UID's permissions on every syscall, so a tool-body RCE lands in an account that cannot write the read-only root filesystem, cannot bind privileged ports, and owns nothing but its declared data paths. The blast radius becomes a property of the identity, not of the attacker's skill. **Traps:** A is false — UID enforcement is exactly what the kernel does, root (0) included; B is false — Kubernetes honors the image's `USER` unless the pod spec overrides it (and `runAsNonRoot: true` *enforces* a non-root image); C confuses registry auth with process identity.
**Lesson:** `seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md` §4.3 Non-root by default.

### Q4 — Correct: A

**Why:** The Rust payoff is *packaging*, not raw speed: a statically linked musl binary has no interpreter to patch, no venv to rebuild, no dynamic libraries whose CVEs you now own. It runs from `scratch` or distroless-static in a few megabytes, its systemd unit is one `ExecStart=/usr/local/bin/logsearch-mcp` line, and cold start is near-instant — which makes scale-from-zero and per-host agents cheap. The CVE surface is essentially "your code + musl," the smallest of any fleet option. **Traps:** B may be true in microbenchmarks but is not the deployment claim; C — the Rust server still gets container/systemd isolation like everything else; D — protocol versions are behavior, not something static linking "embeds."
**Lesson:** `seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md` §4.4 The Rust single-binary payoff.

### Q5 — Correct: C

**Why:** `ProtectSystem=strict` mounts the entire hierarchy (`/usr`, `/etc`, `/boot`, …) read-only for the service — the only writable paths are `PrivateTmp` and those you explicitly re-open with `ReadWritePaths=`; a compromised server cannot modify its own code, unit files, or system config. `NoNewPrivileges=true` makes the process and all its descendants unable to acquire privileges through setuid/setgid binaries or file capabilities (`execve` of `/usr/bin/sudo` simply does not elevate) — it closes the classic escape from an unprivileged service account. **Traps:** A assigns network and coredump meanings that belong to other directives; B invents a chroot and a false alias; D — syscall *filtering* is `SystemCallFilter=`, and `NoNewPrivileges` does not block `execve`.
**Lesson:** `seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md` §4.5 systemd hardening for MCP services.

### Q6 — Correct: B

**Why:** `RestrictAddressFamilies=` is a syscall-argument filter: any `socket()` call with a family outside the allowlist fails. With only `AF_UNIX`, `AF_INET`, `AF_INET6` permitted, the service cannot open raw/packet sockets (`AF_PACKET` — sniffing and spoofing), netlink sockets (`AF_NETLINK` — talking to kernel subsystems, enumerating neighbors, manipulating routes where permitted), or exotic families. For an MCP server the threat is concrete: an injected tool result that convinces the server to run attacker code now finds the host's network stack largely out of reach. **Traps:** A is `AmbientCapabilities`/port-binding territory; C — NetworkPolicies filter *traffic*, this filters *socket types*; D — it constrains the service's own syscalls, not clients.
**Lesson:** `seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md` §4.5 systemd hardening for MCP services.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

```ini
[Unit]
Description=secure-monitoring-mcp (Streamable HTTP)
After=network-online.target

[Service]
ExecStart=/opt/secure-monitoring-mcp/venv/bin/python -m secure_monitoring_mcp
User=mcp-monitor                      # dedicated identity: the tool capability (04-07)
DynamicUser=yes                       # (alternative) ephemeral UID, no login shell, no home
ProtectSystem=strict                  # whole hierarchy read-only for the service
ReadWritePaths=/var/lib/secure-monitoring-mcp   # the only writable path: state/audit sink
NoNewPrivileges=true                  # no setuid/setgid/file-cap elevation, ever
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6  # no raw/packet/netlink sockets
PrivateTmp=yes                         # isolated /tmp: no cross-service tmp attacks
CapabilityBoundingSet=                # empty: no capabilities to keep or regain
MemoryDenyWriteExecute=yes            # no W+X memory: blocks shellcode-injected pages
SystemCallFilter=@system-service      # allowlist of ordinary service syscalls
SystemCallArchitectures=native         # blocks 32-bit-on-64-bit filter bypasses
EnvironmentFile=/etc/secure-monitoring-mcp/env   # 0600, root-owned: credentials at runtime
Restart=on-failure
```

Justifications: dedicated user — an RCE lands in an account that owns nothing (04-07's OS ceiling); `ProtectSystem=strict` — a compromised server cannot rewrite its own binary, unit, or config and persist; `ReadWritePaths` — the audit/state directory is the only thing it can touch, so damage is bounded; `NoNewPrivileges` — kills the setuid escape path from the service account; `RestrictAddressFamilies` — blocks raw-packet/netlink abuse by injected code; `PrivateTmp` — removes shared-`/tmp` symlink and snooping attacks; `CapabilityBoundingSet=` empty — even a bug granting caps grants nothing; `MemoryDenyWriteExecute` — injected code cannot turn writable pages executable (classic ROP/shellcode hardening); `SystemCallFilter=@system-service` — exotic syscalls (`ptrace`, `bpf`, kernel modules) are refused outright; `EnvironmentFile` — credentials arrive at runtime with root-only readability, never in the image.

**Grading guide:** 1 pt per directive with a correct one-line justification (max 12); 3 pts overall coherence (writable path declared, identity dedicated, credentials at runtime).
**Common traps:** `ProtectSystem=full` (leaves `/etc` writable) sold as strict; forgetting `ReadWritePaths` (the service then cannot write its state at all); capabilities "kept just in case."
**Lesson:** `seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md` §4.5 systemd hardening; §4.6 The unit file as policy.

### Q8 — Reference answer

Idempotency: running the playbook twice converges to the same state with **zero changes** the second time — the role describes the *desired state* (package installed, unit file content, image tag, env file mode) rather than imperative steps. Achieved with declarative modules (`ansible.builtin.copy` with `content:` compares before writing; `template` + `notify`; `systemd` module for enabled/started), handlers notified **on change** (`Restart` handler fires only when the unit file or env file actually changed), and `changed_when:` discipline for command tasks (a migration script that reports "already applied" must not report `changed`). As a *security* property: (1) **drift elimination** — a weekly (or continuous) run over the fleet repairs any manual tampering or forgotten node back to the declared hardening posture; the unit file's `NoNewPrivileges` cannot "accidentally" disappear. (2) **Safe re-runs** — after a partial failure mid-rollout, re-running converges the stragglers without re-doing side-effectful steps on the ones that succeeded. (3) **Exactly-once restarts** — a config change restarts the service once, when the change lands; a non-idempotent role that restarts on every run turns every playbook into a fleet-wide outage window and trains the team to stop running it — which is how hardening drift begins. Bonus: idempotent roles make the *next* hardening directive a one-line diff that provably reaches every host.

**Grading guide:** 4 pts the definition (convergence, second run = 0 changed); 4 pts mechanisms (declarative modules, handlers on change, `changed_when`); 7 pts the three security properties (drift, safe re-runs, exactly-once restart) — 2-3 pts each.
**Common traps:** `command:`/`shell:` tasks that always report changed; handlers fired unconditionally; "idempotency is just good hygiene" with no security linkage.
**Lesson:** `seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md` §4.7 The Ansible role: idempotency as a security property.

### Q9 — Reference answer

**Baked into a layer:** simplest, but the credential is in the artifact forever — every node that pulls the image, every backup of the registry, every `docker history` reader has it; rotating it means rebuilding and redeploying every image. Never acceptable for secrets. **Runtime environment:** the image stays secret-free and identical across environments; the credential arrives per-host/per-pod from a root-owned `EnvironmentFile=` (systemd, mode 0600) or a Kubernetes Secret projected as env vars or files — rotation is a Secret update plus a restart, and access is auditable at the platform layer. Cost: the process (and a tool-body RCE) can read its own environment — so the allowlist discipline from 04-07 applies, and env vars leak into crash dumps and child processes unless explicitly managed. **Instance/cloud metadata:** the workload fetches short-lived credentials at boot from the platform's metadata service (IAM roles, workload identity); nothing static to rotate, per-instance scoping. Cost: it couples you to the platform, and a metadata-service SSRF (the classic cloud escape) can mint credentials — mitigated by IMDSv2-style session requirements and egress allowlists (04-10). **The season's rule:** secrets never in layers; they arrive at runtime from the environment or platform. The spec-level motivation: MCP's authorization spec says implementations using a **STDIO transport SHOULD NOT** follow the OAuth flow and instead **retrieve credentials from the environment** — the environment is the *designed* credential channel for process-local MCP servers, and the same pattern carries to HTTP servers for their upstream credentials.

**Grading guide:** 4 pts per channel (mechanism + trade-offs); 4 pts the rule (never in layers; runtime injection) with the STDIO spec fact quoted in substance.
**Common traps:** "private registry makes baking safe"; metadata presented as risk-free; missing the STDIO-credentials fact entirely.
**Lesson:** `seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md` §4.2 Secrets never live in layers; §4.8 Credential delivery patterns.

### Q10 — Reference answer

**(a) The three packaging defects:**

1. **The database password is baked into the image as `ENV`.** The `ENV MONITORING_DB_URL="postgres://monitor:${MONITORING_DB_PASSWORD}@…"` line stores the resolved credential in the image **configuration** — `docker inspect` prints it, the registry distributes it to everyone with pull access, and every container inherits it. An attacker or scanner reads the credential without touching a running pod.
2. **`COPY . .` copies the whole build context** — `.git/`, local `.env` files, fixtures, anything un-gitignored — into the image, shipping workspace secrets and bloating layers; it also defeats layer caching (every source change invalidates all later layers).
3. **The build toolchain ships in the runtime image**: `build`, pip caches, the source tree, and the wheel remain in the final image — a larger attack surface (compilers, the full dev layer), slower pulls, more CVEs for the scanner. (Also creditable: the floating `python:3.12-bookworm` tag — no digest pin, no reproducible rebuilds; and no `USER` — the container runs as root.)

**(b) The two-stage rewrite:**

```dockerfile
# ---- builder: toolchain, source, the wheel build ----
FROM python:3.12-bookworm@sha256:<digest> AS builder
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src/ ./src/
RUN pip install --no-cache-dir build && python -m build --wheel /app

# ---- runtime: the wheel's dependency closure only, non-root ----
FROM python:3.12-slim-bookworm@sha256:<digest>
RUN useradd --system --no-create-home mcp
WORKDIR /app
COPY --from=builder /app/dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl && rm /tmp/*.whl
USER mcp
EXPOSE 8000
CMD ["python", "-m", "secure_monitoring_mcp"]
```

The **builder** stage holds `build`, the source, and the wheel build; the **runtime** stage holds the slim digest-pinned base, the installed wheel and its dependency closure, and a dedicated non-root user. The database URL is provided at **runtime** from the orchestrator's secret store — a Kubernetes `Secret` injected via `secretKeyRef` env, a Docker secret, or a vault sidecar — so the image carries no credential and is the same artifact across environments.

**(c) Why both halves of the defense fail:** "the file is deleted at the end of the build" is false — `ENV` is not a build-time temp but an instruction written into the image **configuration** (the metadata shipped with every layer reference); it survives to the final image and is readable via `docker inspect` and the registry's config APIs regardless of what happens to the Dockerfile afterward. And "the registry is private" fails because private ≠ trust boundary: every developer, CI runner, and pull-credential holder reads the config; registries are breached and tokens leak (at which point image *history* hands over every past credential); and the value is additionally recoverable from **layer history** — `docker history --no-trunc` exposes build-step arguments, and a command-line `ARG` lands in the same history. The layer rule stands (§4.3): **secrets never enter layers or config; they are injected at runtime from the secret store.**

**Grading guide:** (a) 3 pts per defect with the concrete consequence; (b) 4 pts the two-stage structure (builder = toolchain + source + wheel; runtime = slim base + wheel only), 3 pts digest pinning + non-root + runtime secret injection, 3 pts naming where the URL lives instead; (c) 3 pts the image-configuration truth, 2 pts layer history, 2 pts the private-registry argument.
**Common traps:** "multi-stage hides the ENV" (config is per-image — the env must simply not exist); passing the secret as a build `ARG` (same history leak); "slim because smaller" without the toolchain-removal security point; forgetting `USER`.
**Lesson:** `seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md` §4.3 Secrets: the layer rule; §4.2 The two-stage build; §4.6 Digest pinning.
