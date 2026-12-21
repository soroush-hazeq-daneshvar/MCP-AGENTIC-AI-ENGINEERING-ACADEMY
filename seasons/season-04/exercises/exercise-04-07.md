# Season 04 — Exercise 04-07: Sandboxing and Access Control

**Lesson:** `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md`
**Est. total time:** 5–7 hours
**Stack:** Python 3.12, `mcp` 2.4.0, pytest, httpx. Offline; Docker or
Podman for Exercise 5. No paid APIs, no external services.

Work inside your Season 03 fleet checkout:
`seasons/season-03/season-project/linux-ops-mcp/` unless an exercise
says otherwise. Keep the lab rules: pinned versions in `pyproject.toml`,
`README.md` notes for anything you had to look up.

---

## Exercise 1: The identity theorem, demonstrated (45–60 min)

**Statement.** On your workstation (or a Linux VM/CI container), create
two dedicated users and prove with a deliberately dangerous tool that
the OS envelope — not the handler — is the last line of defense.

**Starter code.** A probe tool you *delete afterwards*:

```python
@server.tool(annotations=READ_ONLY)
def read_any_file(ctx: Context, path: str) -> str:
    """UNSAFE PROBE — used once, in a test, as the wrong user. Deleted after."""
    return Path(path).read_text(encoding="utf-8")[:500]
```

**Acceptance criteria:**

1. `useradd -m mcp-ops` and `useradd -m mcp-monitor`; each owns its own
   home; neither can read the other's home (`sudo -u mcp-ops cat
   /home/mcp-monitor/secret` fails with permission denied — record the
   exact error in your `README.md`).
2. A file only `mcp-monitor` can read (`/home/mcp-monitor/secret`).
   Running linux-ops-mcp **as `mcp-ops`** and calling `read_any_file`
   with that path returns an `is_error=True` result whose message
   comes from `PermissionError` — the kernel refused, the handler had
   no say.
3. Running the same server as your own (admin) user succeeds — proving
   the handler is identical and only the identity changed. One
   sentence in the README on why this is the whole chapter.
4. The probe tool is removed from the final code; a test asserts it is
   gone from `tools/list` output.

**Hints.** `sudo -u mcp-ops .venv/bin/linux-ops-mcp --transport
streamable-http --port 8100` in one terminal, fleet-client or the
in-process `Client` in the other. If you are on macOS, do this part in
a Linux container (`docker run --rm -it -v "$PWD:/app" python:3.12-slim
bash`) — the identity theorem is a POSIX story; document the container
command you used.

---

## Exercise 2: Containment — symlinks, edge cases, `dir_fd` (60 min)

**Statement.** Take `AllowedRoots` from lesson §9.1 into
`src/linux_ops_mcp/paths.py`, then attack it until the attacks fail —
including a `dir_fd`-based open variant that closes the residual TOCTOU
window.

**Acceptance criteria:**

1. Unit tests pin the four rules: absolute path refused; `..` refused
   (including sneaky forms like `a/../..`); a plain relative path
   resolves inside the root; a symlink inside the root pointing outside
   is refused *with the resolved path in the message*.
2. A test plants `good.log -> /etc/hosts` in the root and asserts the
   refusal; a second test plants a *legitimate* internal symlink
   (`today.log -> app.log`) and asserts it still resolves.
3. `resolve_contained("/etc")`-style prefix attacks: a sibling directory
   `/tmp/lab-data-evil` is not accepted when the root is `/tmp/lab-data`
   (the `is_relative_to` guarantee — assert it).
4. **Hardening**: add `open_contained(root_index, requested)` that
   resolves, verifies, and opens via `os.open(resolved, os.O_RDONLY)`
   — and then a variant that opens relative to a directory descriptor
   pinned at startup:
   `dir_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)`, then
   `os.open(relpath, os.O_RDONLY, dir_fd=dir_fd)`. Write one paragraph
   in the module docstring: what race remains in the first variant and
   which one the `dir_fd` form removes.
5. Missing-file behavior is a `ToolError` (model-recoverable), while
   escape attempts are logged at `WARNING` with `ctx.request_id` —
   escape is a security signal, not a user typo.

**Hints.** `Path.resolve(strict=True)` raises `FileNotFoundError` for
missing targets — catch it and convert to a tool error distinct from
an escape. For the `dir_fd` form, note that the *relative* path you
pass must have no `..` and be truly relative; your lexical guards
already guarantee that. `os.open` returns an int — `os.fdopen` to read.

---

## Exercise 3: The full sandbox harness for linux-ops-mcp (75–90 min)

**Statement.** Land `sandbox.py` (lesson §9.3) and the `host_command`
tool (§9.4) in linux-ops-mcp with the test suite that proves every
guarantee the harness claims.

**Starter code.** The menu from the lesson; extend with one entry that
is real on your box (check `/usr/bin/free` exists; use `/usr/bin/id`
if not).

**Acceptance criteria:**

1. Tests pass for: fixed argv, env allowlist scrub (Exercise code from
   §9.4 — add `MONITORING_DB_PATH` to the parent env and assert the
   child never sees it), timeout group-kill, relative-argv refusal,
   output truncation flag set when output exceeds `max_output_bytes`.
2. **Group-kill proof**: a spec running `/bin/sh -c 'sleep 5 & sleep
   30'` with `timeout_seconds=0.5` raises `SandboxTimeoutError`, and a
   follow-up check (`ps` snapshot or `/proc` scan, in the test)
   demonstrates no orphaned `sleep 5` survives. (Test-only `sh` — the
   menu itself never contains `sh`; assert *that* too.)
3. **Menu integrity test**: iterate `COMMAND_MENU.values()` and assert
   every argv[0] is an absolute path to an existing binary, and no
   argv element equals `sh`/`bash`/`zsh`. This is the CI gate that
   keeps future entries honest.
4. `host_command` exposes exactly three `Literal` choices; the schema
   round-trip via in-process `Client` shows no string parameter
   anywhere in `tools/list` for this tool.
5. A `SandboxResult` is returned as structured output; the tool's text
   content is capped at the same limit (01-11 discipline: the model
   never needs 256 KiB of `free` output).

**Hints.** On macOS `/usr/bin/uptime` etc. exist; keep the menu
OS-portable by resolving binaries in a fixture and building the menu in
code (absolute paths asserted, not hard-coded per-OS). For the orphan
check, `subprocess.run(["ps", "-o", "pid,command"])` and parse — or
skip on non-Linux with `pytest.mark.skipif` and note it.

---

## Exercise 4: Debug — the harness that looks safe (45–60 min)

**Statement.** The file below passed two code reviews. It has **four
flaws** taught in this chapter. Find them, write a failing test for
each, then fix them — in the harness, not by wrapping the tool.

**Starter code (buggy, do not deploy):**

```python
def run_check(command: str, data_dir: Path, timeout: float = 10.0) -> dict[str, object]:
    """Runs one of our diagnostic commands."""
    argv = command.split()                    # "flexible for ops"
    proc = subprocess.run(
        argv, cwd=data_dir, capture_output=True,
        text=True, timeout=timeout,
    )
    env_out = subprocess.run(
        ["env"], capture_output=True, text=True, timeout=timeout,
    )
    return {
        "output": proc.stdout[:100_000],
        "env": env_out.stdout,                # "for debugging"
        "returncode": proc.returncode,
    }
```

**Acceptance criteria:**

1. A written flaw list (one line each) naming the class of each bug —
   use the chapter's vocabulary (injection surface, env inheritance,
   group kill, prefix/parse issues).
2. One failing test per flaw before the fix, passing after. For the
   injection flaw, the test drives it through the **MCP tool surface**
   (in-process `Client`) with a crafted `command` value and shows the
   pre-fix version executed something not in the menu.
3. The fixed version delegates to `run_sandboxed` — `run_check` shrinks
   to a menu lookup plus a spec build, and its tests shrink with it.
4. README note: which flaw you would most likely have shipped yourself,
   and which review question would have caught it.

**Hints.** Four classes to check against: (a) string-split argv →
shell-metacharacter/injection surface; (b) inherited environment in
*both* children; (c) no process-group story → orphans on timeout;
(d) `capture_output` with `text=True` and the "env echo" leaks the
parent's secrets into tool output — a *result* the model (and any
injected prompt) can read. There is a fifth candidate if you are
counting (no rlimits, no output-truncation flag) — bonus marks for
naming it, but the four above are the required set.

---

## Exercise 5: Design — the "restart a service" tool (60–90 min)

**Statement.** Write the design memo and the minimal safe
implementation for a `restart_service` tool on linux-ops-mcp: a real
mutation, so the read-only-first doctrine applies (write scope + an
approval gate — the pattern 04-08 establishes formally).

**Deliverables:**

1. **Memo** (≤1 page, in `docs/restart-service-design.md`): threat
   model (who can call it, what prompt injection could make it do),
   at least three options with trade-offs, and your choice. Consider:
   (a) sudo rule pinned to one unit file; (b) a dedicated
   `mcp-restarter` user with a polkit/sudo-scoped helper; (c) defer the
   restart to systemd itself and have the tool only *watch* status.
2. **Implementation** of your chosen option behind a scope check:
   the tool refuses with a clear tool error unless the caller's
   `AccessToken` carries `ops:write` (use the fake-AS token fixtures
   from the 04-02/03 labs; `get_access_token()` is `None` over stdio —
   so run this over HTTP in the test, or inject the check as a
   dependency for the in-process case and say which you did).
3. **Approval gate**: even with `ops:write`, the first call returns a
   confirmation-shaped result describing exactly what will run (the
   argv, the target unit, the timeout) and mints a one-shot approval
   token; only the follow-up call with that token executes. (This is
   the multi-round-trip shape from S03 — the SDK's `InputRequiredResult`
   or a handle pattern both work; say which and why.)
4. **Tests**: scope refusal, gate refusal without token, execution
   with token, token is one-shot (second use fails), and the audit log
   line exists with identity + command + decision (prepare the hook —
   04-08 builds the real sink).
5. **Sandbox tie-in**: whichever option you chose, state which layer
   enforces it (sudo/policy layer vs kernel vs harness) and why a
   prompt injection cannot reach `systemctl restart sshd`.

**Hints.** Option (a) fails the `no-new-privileges` analysis from §4.6
— sudo is setuid. Option (c) is the safest and the smallest; the memo's
job is to make that visible rather than defaulting to the most
powerful design. For the approval token, `secrets.token_urlsafe(32)`
held in the lifespan state with a TTL beats any clever encoding; the
04-08 chapter formalizes the durable version.

---

## Exercise 6 (stretch): Egress policy in the monitoring server (45 min)

**Statement.** monitoring-mcp has no legitimate outbound calls today —
make that a *structural* fact: add `egress.py` (lesson §9.2) with an
empty default policy, a `fetch_slo_webhook` tool that only works
through it, and tests proving the policy refuses private ranges,
non-allowlisted hosts, redirects, and non-HTTPS schemes.

**Acceptance criteria:**

1. `EgressPolicy(allowed_hosts=frozenset())` — every URL is refused by
   default; the refusal is a `ToolError` naming the host.
2. A test with a fake transport (httpx `MockTransport`) proves
   `follow_redirects=False` by returning a 302 and asserting the call
   surfaces as an error, not a followed redirect.
3. `check_ip` refuses `10.0.0.1`, `169.254.169.254`, `127.0.0.1` —
   the 04-06 deny list as a unit test.
4. README: one paragraph on why an *empty* policy is the right default
   for monitoring-mcp (its data is local; egress would be new surface,
   not a feature).

**Hints.** httpx `MockTransport` keeps this offline and deterministic —
no sockets at all in the tests, which is the CI-friendly property
04-11 will rely on.
