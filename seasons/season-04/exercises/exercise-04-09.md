# Season 04 — Exercise 04-09: Packaging — Containers and systemd

**Lesson:** `seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md`
**Est. total time:** 5–7 hours
**Stack:** Docker **or** Podman (either works; note where they differ),
uv, Python 3.12, `mcp` 2.4.0, Ansible ≥ 2.16, a Linux container for the
systemd lab. Fully offline: builds use local caches; the registry lab
uses the `registry:2` image or `localhost/` names.

Work from the repo root with the Season 03 fleet under
`seasons/season-03/season-project/`. Create the packaging under each
project (e.g. `monitoring-mcp/Dockerfile`, `monitoring-mcp/app.py`) —
04-11's pipeline will use exactly these paths.

---

## Exercise 1: Entrypoint + image for monitoring-mcp (75–90 min)

**Statement.** Write `app.py` (lesson §9.1) and the multi-stage
Dockerfile (§9.2) for monitoring-mcp, build it, and prove the two
SDK-defined behaviors: the Host allowlist gate and the unauthenticated
health route.

**Starter code.** The lesson's `app.py` and Dockerfile; replace the
digest pins with the ones you resolve locally (`docker inspect
python:3.12-slim --format '{{.RepoDigests}}'` — record the command in
your README).

**Acceptance criteria:**

1. `docker build -t localhost/mcp-academy/monitoring-mcp:0.1.0-dev .`
   succeeds from the project directory; a second build is fully
   cached except changed layers (paste the layer cache summary into
   the README).
2. `docker run --rm -p 8200:8200 …` then `curl -s localhost:8200/health`
   returns `{"status":"ok","service":"monitoring-mcp"}` — and the
   same request **without** the port mapping (from inside the
   container, `docker exec` is not available — use `docker run --rm
   --network container:…` or a second `curl` from a helper container)
   also works. Document the probe you used.
3. **The 421 proof**: `curl -s -o /dev/null -w '%{http_code}\n' -H
   'Host: monitoring-mcp.internal' localhost:8200/mcp` returns `421`,
   and the container log contains the Host warning — the SDK docs'
   "freshly deployed server refuses every connection" signature,
   reproduced on demand.
4. **Health is unauthenticated by design**: `POST /mcp` without a token
   gets the auth path's 401 (if you wired 04-02/03's verifier) or the
   protocol response — while `GET /health` never requires one. One
   README paragraph on why that is deliberate (the docs' own reason).
5. `docker inspect` shows `User: "10001:10001"`; `docker history` shows
   no `ENV` carrying anything secret-like; the image runs and answers
   `tools/list` through the fleet-client pointed at
   `http://localhost:8200/mcp`.
6. The HEALTHCHECK goes healthy within `--start-period`; then
   `docker ps` shows `(healthy)`.

**Hints.** If the build cannot find `uv.lock`, run `uv lock` once
locally and commit it — the frozen build is the contract. On Apple
silicon, either build the native arch only (fine for the lab) or add
`--platform linux/amd64` and note the emulation slowdown; 04-11
discusses multi-arch properly.

---

## Exercise 2: The secrets rule, broken and fixed (45–60 min)

**Statement.** Prove the leak channels exist, then fix them. This
exercise's deliverable is a README section with command output — the
evidence matters more than the code.

**Steps:**

1. Build a deliberately bad image:

```dockerfile
FROM python:3.12-slim
ARG AS_CLIENT_SECRET
ENV AS_CLIENT_SECRET=$AS_CLIENT_SECRET
RUN echo "configured with $AS_CLIENT_SECRET" > /tmp/built.txt
```

2. `docker build --build-arg AS_CLIENT_SECRET=hunter2 …` and then:

```console
docker inspect <img> --format '{{.Config.Env}}'
docker history <no-trunc> <img>
```

**Acceptance criteria:**

1. README section "Where secrets leak" with the actual output of both
   commands, annotated: which channel shows the value (image config)
   and which shows its *shadow* (history/cache — the `RUN` layer's
   command line).
2. The fix: rebuild monitoring-mcp with the secret delivered at
   runtime — `--env-file` (host file, `chmod 600`, **gitignored**;
   assert the gitignore entry with `git check-ignore`) — and show
   `docker inspect` now lists only the *name* of the variable with no
   value when inspecting the image alone.
3. A test that the server actually reads it: point
   `MONITORING_DB_PATH` at a copied DB in a bind mount and show the
   server serves the mounted data (proving env injection works),
   then restore the baked-DB default.
4. One paragraph: why `ARG` is acceptable for a version/feature flag
   but never for credentials (the layer rule), and where each of your
   fleet's three servers gets its credentials in prod (image: none;
   unit: EnvironmentFile; k8s: Secret — 04-10).

**Hints.** `docker history --no-trunc` truncates by default — the flag
is the point. If you use Podman, the commands are the same; note any
output-format differences you see in the README.

---

## Exercise 3: logsearch as a scratch image (45–60 min)

**Statement.** Package the Season 03 Rust lab
(`seasons/season-03/season-project/logsearch-mcp/`) as a static binary in a
`scratch` image and put a number on the CVE-surface difference.

**Acceptance criteria:**

1. `cargo build --release` (native) succeeds; if you add the musl
   target (`rustup target add x86_64-unknown-linux-musl`), the binary
   is static (`file` shows "statically linked"); otherwise use
   `gcr.io/distroless/static` and explain why scratch needs the musl
   build.
2. A two-`COPY` Dockerfile (builder → scratch/distroless) with
   `USER 10001:10001`; the image builds and runs the binary's
   `--help`/version path (stdio transport is fine for the smoke test —
   the point is the artifact, not the transport).
3. **Numbers in the README**: image sizes (`docker images`) for
   logsearch vs monitoring-mcp; and a CVE count comparison — `trivy
   image` (04-11 uses the same tool) or, offline, a package-count
   comparison (`docker run --rm --entrypoint sh <python-img> -c 'ls
   /var/lib/dpkg/info | wc -l'` vs scratch's "no package database").
4. One paragraph: what the fleet gives up (no shell for debugging, no
   curl, no package upgrades) and the debugging pattern that replaces
   it (`docker cp` the binary out, or `docker export`).
5. Tag it `localhost/mcp-academy/logsearch-mcp:0.1.0-dev`.

**Hints.** The musl target may need a linker config; if the toolchain
fight exceeds 20 minutes, take the distroless-static path and write the
trade-off down — that *is* the exercise's lesson. On Apple silicon
add `--platform linux/amd64` to the build for the musl binary to be
runnable in your kind cluster later.

---

## Exercise 4: The hardened unit, verified by violation (75–90 min)

**Statement.** Deploy linux-ops-mcp under the lesson's systemd unit
(§9.3) in a Linux container, then *deliberately violate* each sandbox
directive and record the kernel's refusal — the envelope is real
only if you can show it refusing.

**Setup (macOS or Linux):**

```console
docker run --rm -it -v "$PWD:/app" --name systemd-lab \
  -p 8100:8100 debian:12 bash
# inside: apt-get update && apt-get install -y systemd python3.12-venv git
# (or use a prebuilt systemd container image you trust)
```

**Acceptance criteria:**

1. The unit from §9.3 installs, starts, and `systemctl status` shows
   `active (running)`; `curl localhost:8100/mcp` (or the fleet-client
   over HTTP) reaches the server.
2. **Violation log** (a table in the README): for each directive, the
   violating action and the observed refusal — e.g. as `mcp-ops`,
   `touch /etc/pwned` fails (ProtectSystem=strict); a tool attempting
   `/home/...` fails (ProtectHome); a setuid binary refuses to gain
   privileges (NoNewPrivileges — `su`/`sudo` if present); an outbound
   connection to a non-loopback address fails (IPAddressDeny=any +
   IPAddressAllow=localhost) while `127.0.0.1` works.
3. `systemd-analyze security linux-ops-mcp.service` output pasted,
   with a one-line note per high-impact finding you chose *not* to
   fix and why (e.g. `PrivateUsers` interacts with the data-dir
   ownership).
4. The `EnvironmentFile` is root-owned 0600; a test as `mcp-ops`
   cannot read it; the server *can* (systemd reads it as root before
   dropping).
5. `systemctl restart` after a `kill -9` of the main PID: the unit
   comes back (Restart=on-failure), and the fleet-client reconnects
   without manual intervention (01-06's client-side reconnect pattern
   is the partner discipline — note it).

**Hints.** systemd in a container needs `systemd` as PID 1: run the
container without `bash` and with the cgroup mount, or use a
systemd-enabled image (`jrei/systemd-debian` or similar — vet it like
any third-party base). If the environment fights you, do the
violations in a privileged container *with* the unit installed — the
directives' refusals are the deliverable, not the container's own
hardening.

---

## Exercise 5: Debug — the image that works locally and fails in CI (45 min)

**Statement.** Three artifacts below each have one packaging bug from
this chapter's Common Mistakes. Diagnose from the symptom, fix, and
write the one-line "review question" that would have caught each.

**Symptom set:**

```text
A) CI job: docker build succeeds; docker run exits immediately with
   "standard_init_linux.go: exec: 'uvicorn': executable file not found
   in $PATH". Locally (docker run with -it) it works.

B) CI job: unit is "active (running)" per systemctl, but curl
   localhost:8100 gets "connection refused" — forever, not briefly.

C) CI job: build succeeds, deploy succeeds, and the first MCP request
   returns HTTP 421 to the fleet-client; the server's own log has one
   warning line.
```

**Acceptance criteria:**

1. For each symptom: the root cause (in chapter vocabulary), the
   minimal fix, and the review question. Expect: (A) an entrypoint
   relying on a shell/PATH detail that differs in the runtime stage
   (or a `USER` switch before the venv `ENV PATH`); (B) a `Type=`
   mismatch (the server forks/daemonizes or the unit's ExecStart
   points at a wrapper that backgrounds); (C) the Host allowlist —
   `transport_security` missing or the CI hostname not in
   `allowed_hosts`.
2. Reproduce one of them end-to-end (your choice) with the exact
   failing output in the README, then the passing output after the
   fix.
3. A "CI packaging checklist" (≤8 lines) in the README — the three
   bugs generalized (entrypoint runs as the runtime USER with the
   runtime PATH; unit Type matches the process model; the allowlist
   contains every hostname the server is addressed by).

**Hints.** For (B), `Type=simple` assumes the process stays in the
foreground — check whether the wrapper script ends with `&` or
`nohup`. For (C), remember the 421 is a plain-text HTTP response, not
a JSON-RPC error: the client's error is generic, and the *server's*
log names the Host header — which is why the runbook (04-12) starts
there.

---

## Exercise 6: Design — packaging the write-enabled server (60–75 min)

**Statement.** 04-08 added `acknowledge_breach` (a write) to
monitoring-mcp. The baked read-only DB no longer suffices. Write the
packaging design for the write-enabled server and implement the
volume + secret parts.

**Deliverables:**

1. **Design note** (`docs/write-enabled-packaging.md`, ≤1 page): where
   the writable DB lives (named volume vs bind vs PVC — 04-10
   preview), what happens to `MONITORING_DB_PATH`, how the DB is
   seeded on first start (init pattern), and the backup/rollback story
   for the one piece of state the fleet now owns.
2. **Implementation**: a `docker-compose.yml` (or `podman-compose`)
   for local runs — one service, one named volume for the DB, one
   `--env-file` secret, the healthcheck inherited from the image —
   plus the first-start seeding (either an entrypoint branch or a
   one-shot init container equivalent; state which and why).
3. **Secrets**: the AS client secret (04-02/03 fixture value is fine)
   delivered via compose `env_file`, never in the image; `docker
   inspect` proves the image alone carries nothing.
4. **Rollback drill** (README): deploy tag A, write an ack, deploy
   tag B (any change), roll back to A — and show the ack survived
   (volume) while the image reverted. One paragraph on why "rollback
   = previous tag" (04-11's payoff) needs the state/image split to be
   honest.
5. **Trade-off table** for the design note: volume vs bind vs PVC on
   four axes (multi-host, backup, permissions/rootless-Podman UID
   mapping, 04-10 portability).

**Hints.** The rootless-Podman UID mapping bites exactly here: a named
volume created by rootful Docker then used by rootless Podman (or vice
versa) has the wrong owner — `podman unshare chown` or recreate the
volume; document the command you needed. For seeding, the S03 project
already has `python -m monitoring_mcp.db` as the seeder — the
entrypoint branch is three lines.
