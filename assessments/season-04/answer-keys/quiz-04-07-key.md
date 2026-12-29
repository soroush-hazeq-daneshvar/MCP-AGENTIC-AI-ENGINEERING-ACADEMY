# Answer Key — Quiz 04-07

**Chapter:** 04-07 Sandboxing and Access Control · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md`
**Sources:** `mcp-spec/basic__transports__streamable-http.mdx` (Origin validation, DNS rebinding), `seasons/season-03/season-project/logsearch-mcp/src/lib.rs` (`resolve_contained` — the verified reference implementation), Season 01-03 path-containment discipline.

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** The chapter's architecture rule is one server process per trust domain, so the compromise of any one server — through a bug, a poisoned dependency, or an injected tool result that convinces the server to misuse its own credentials — exposes only that server's data source and credentials. Cross-domain attackers must start over for each server. This is blast-radius containment, the OS-level sibling of the OAuth scope design in 04-02/04-03. **Traps:** A invents a protocol rule that does not exist — `streamable_http_app()` can be mounted several times in one ASGI app; B erases the security effect entirely; D is a performance claim with no basis.
**Lesson:** `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md` §4.1 Process isolation: one trust domain per server.

### Q2 — Correct: C

**Why:** The reference implementation (logsearch-mcp's `resolve_contained`) joins the request to the root, then resolves — canonicalizing `..`, absolute inputs, and symlink targets — and finally verifies the real path is still inside the root (`starts_with` in Rust, `relative_to` in Python, which raises `ValueError` on escape). Checking *after* resolution is the point: the OS opens the resolved path, so that is the path the guard must judge. **Traps:** A is the classic prefix bug — `"/srv/mcp-data" == str(DATA_ROOT)` also prefixes `"/srv/mcp-data-evil/secret"`, and a lexically-joined `"../etc/passwd"` still begins with `"/srv/mcp-data"`; B misses absolute paths and symlinks; D checks after the file is already opened — the read happened before the rejection.
**Lesson:** `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md` §4.2 Path containment: resolve, then verify.

### Q3 — Correct: B

**Why:** The server's own environment is full of secrets for *other* systems — cloud credentials, CI tokens, DSNs with passwords — because operators inject them where processes can find them. A child process that inherits it can leak them through error text, crash dumps, or a tool result that echoes environment data; an attacker-controllable child is an exfiltration channel for every secret in the room. The fix is an explicit minimal `env=` dict built from an allowlist of names the helper genuinely needs. **Traps:** A is false — `subprocess` accepts `env=` to replace the child's environment entirely; C invents a POSIX rule; D frames a security control as an optimization.
**Lesson:** `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md` §4.3 Environment allowlists: never inherit.

### Q4 — Correct: C

**Why:** With `shell=True` the interpolated string is parsed by `/bin/sh`, so shell metacharacters in `host` become syntax: a `;`, `&&`, or backtick sequence runs a second command of the attacker's choosing under the server's identity — command injection. Passing an **argv list** with `shell=False` (the default) makes the attacker's string a single argument to `ping`, never syntax; this is the "argv-only execution, no shells" rule. **Traps:** A is exactly the misconception the rule exists for — interpolation into a fixed template is not quoting; B understates a full RCE-class bug; D invents a nonexistent Python behavior.
**Lesson:** `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md` §4.4 Argv-only execution: no shells.

### Q5 — Correct: B

**Why:** The container hardening trio for MCP servers: a dedicated non-root user (the container identity is the tool capability — 04-07's OS ceiling), a **read-only root filesystem** with writes only at an explicit declared path (a compromised tool cannot drop binaries, tamper with the app, or persist), and **all capabilities dropped** (no `NET_ADMIN`, no `CAP_SYS_ADMIN` — nothing to escalate with). Read-only roots are compatible with Python: the venv and code are read-only by design and runtime writes go to a mounted volume. **Traps:** A violates all three rules; C keeps writable root and hand-waves around it; D reintroduces root — read-only mounts do not stop root, and "root can bypass when needed" is the anti-pattern, not a feature.
**Lesson:** `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md` §4.5 Container sandboxing for MCP servers.

### Q6 — Correct: D

**Why:** rlimits bound what a *single tool execution* can consume: file descriptors (`NOFILE` — a descriptor leak cannot exhaust the whole process's table), file size (`FSIZE` — an unbounded log sweep cannot fill the disk), CPU seconds (`CPU` — a spinning tool gets killed, not the server), address space (`AS` — a memory bomb cannot OOM the host). They are the resource-management backstop for the "runaway or compromised tool" case, set per child or per handler, not a protocol or authorization mechanism. **Traps:** A and B promote an OS mechanism into protocol/enforcement roles it does not have — the dispatcher's concurrency limits are the SDK/governor layer from 04-08; C is false — rlimits apply to the process, interpreter included.
**Lesson:** `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md` §4.6 Resource limits as blast-radius control.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The OS identity is the only boundary the *kernel* enforces on every syscall a tool makes, no matter how the tool was tricked into running. OAuth scopes decide what a **request** may ask of the server; the OS user decides what the **process** can actually touch. If the server runs as a user whose permissions match its tool surface — a `mcp-logsearch` user that can read `/srv/logs` and nothing else — then even a full RCE inside a tool body lands in an account with nothing else to reach: no root, no database socket, no SSH keys. That is the ceiling: authorization checks (scopes, allowlists, path containment) are application logic that a compromise can bypass; file permissions are enforced below the application where the compromised code cannot argue. Compose the two layers: a `files:read`-scoped token should fail at the scope check *and*, if that check is ever bypassed, still find the data unreadable by the server user. Operationally: one dedicated user per server, never shared between servers (a shared account re-couples the trust domains process isolation just separated); no sudo rules unless a specific, explicitly enumerated command genuinely requires elevation (and then a pinned argv, not a shell); home directory minimal or absent; ownership set so the server can read its data root and write only its audit/state paths.

**Grading guide:** 5 pts the kernel-enforced vs application-logic distinction; 4 pts the composition with OAuth scopes (two independent layers); 4 pts dedicated-per-user and the no-shared-account rule; 2 pts sudo/policy posture. No credit for "scopes are enough" answers.
**Common traps:** treating the OS user as a convenience; sharing a `mcp` account across servers; granting sudo to "make tools work."
**Lesson:** `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md` §4.1 Process isolation; §4.7 Least privilege as architecture.

### Q8 — Reference answer

Policy: (1) **Argv-only execution** — `subprocess.run([BIN, *args], shell=False)`: defeats shell command injection through untrusted arguments (metacharacters become data). (2) **Fixed binary allowlist** — the executable must come from a hard-coded set of absolute paths, never from the request: defeats arbitrary-command execution. (3) **Environment allowlist** — pass `env={"PATH": "/usr/bin", "LC_ALL": "C"}` (plus only what the helper needs): defeats exfiltration of the server's other credentials through child processes. (4) **Pinned working directory** — `cwd=DATA_ROOT`: defeats relative-path surprises and arguments that depend on where the server happens to start. (5) **Path containment on path arguments** — `resolve` + `relative_to(DATA_ROOT)` before the argument is passed: defeats traversal and symlink escapes out of the data root. (6) **rlimits** in the pre-exec hook (`NOFILE`, `FSIZE`, `CPU`, `AS`): defeats descriptor/file/CPU/memory bombs from a runaway helper. (7) **Wall-clock timeout** — `timeout=` and kill of the process group: defeats a hung helper pinning the tool call and the worker's concurrency slot. (8) **Output caps** — read at most N bytes from stdout/stderr, truncate with a marker: defeats log flooding, memory blowout in the tool result, and context-window stuffing of the model.

**Grading guide:** 2 pts per control (1 for the mechanism, 1 for a correct named threat); cap at 15 — any seven controls with threats earns full marks if the three mandatory ones (argv-only, env allowlist, containment) are present.
**Common traps:** `shell=True` "with quoting"; passing the binary name from the request; inheriting the environment "because the helper needs PATH."
**Lesson:** `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md` §4.3 Environment allowlists; §4.4 Argv-only execution; §4.2 Path containment; §4.6 Resource limits.

### Q9 — Reference answer

**Separate processes** isolate faults and credentials between *servers*: one server's crash or compromise leaves siblings alive with their own identities. They share the host kernel, filesystem namespaces, and (if misconfigured) user accounts — a server compromised as the same user as another can read the sibling's files. Right choice when the boundary is between trust domains (logs vs. database vs. ticketing) on one host or VM. **Containers** add a namespace/cgroup boundary on top: separate root filesystems, separate network identity, resource limits enforced by the kernel, and a minimal image with dropped capabilities. They share the **kernel** with the host — kernel exploits are container escapes — and misconfigured mounts, capabilities, or `--privileged` silently erase the boundary. Right choice as the default fleet packaging (04-09): the unit of deployment and the sandbox in one. **Language-level sandboxing** (restricted interpreters, AST filters, allowlisted builtins) constrains what *code the tool itself runs* can express — but it is famously bypassable (filters are allowlists of syntax, not semantics), it cannot see syscalls, and it does nothing about the process's credentials or filesystem reach. Right choice only as an *additional* layer on already-isolated code, or for evaluating untrusted snippets where you accept residual risk. The chapter's guidance is defense in depth because each boundary fails differently: language filters fail to cleverness, containers fail to kernel exploits and misconfiguration, processes fail to shared identities and host-level reach. Stacking them means an attacker must defeat all three in sequence, while each layer also limits the * blast radius* if the one above it fails.

**Grading guide:** 4 pts per boundary (what it isolates / what it misses / when it fits); 3 pts the defense-in-depth argument with distinct failure modes per layer.
**Common traps:** "containers are VMs"; "AST filtering is enough"; treating processes as isolation without addressing the shared-user problem.
**Lesson:** `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md` §4.5 Container sandboxing; §4.7 Least privilege as architecture.

### Q10 — Reference answer

**(a) Two attacks that pass the string guard:**

1. **Parent-relative escape via `..`:** `name = "../etc/passwd"`. The join yields `/srv/mcp-data/../etc/passwd`; `str()` keeps the literal `..` (no normalization on construction), the prefix check `"/srv/mcp-data/../etc/passwd".startswith("/srv/mcp-data")` is **True**, and the OS resolves the `..` at open time — `/etc/passwd` is read. The comparison inspects the *unresolved string*, while the kernel opens the *resolved path*.
2. **Prefix-confusion via a sibling directory:** `name = "../mcp-data-backup/creds"`. The lexical prefix `/srv/mcp-data` matches (`"/srv/mcp-data-backup/..."` starts with `"/srv/mcp-data"`), but the filesystem target `/srv/mcp-data-backup/creds` is a *different directory* outside the root. `startswith` compares characters, not path-tree containment: it accepts any string whose opening characters match, including paths inside sibling directories whose names share the prefix. (Equally creditable: the **symlink** form — a symlink planted inside the root pointing at `/etc`, so `name = "link/passwd"` contains no suspicious characters at all and the escape happens in the filesystem, not the string.)

**(b) The corrected containment check (resolve, then verify, then open the resolved path):**

```python
from pathlib import Path

from mcp.server.mcpserver.exceptions import ToolError

DATA_ROOT = Path("/srv/mcp-data").resolve(strict=True)

@mcp.tool()
def read_report(name: str) -> str:
    """Read one report file from the data root."""
    candidate = (DATA_ROOT / name).resolve(strict=True)  # follows symlinks, collapses ..
    if not candidate.is_relative_to(DATA_ROOT):          # containment AFTER resolution
        raise ToolError("path escapes the data root")    # the escape signal
    return candidate.read_text()
```

The exception that signals an escape is the **`ToolError` raised by the explicit containment check** — the check itself returns `False` and the handler converts it into the tool error the client sees. The check must happen **after** resolution because resolution is what collapses `..` segments and follows symlinks into the path the OS will *actually open*; checking the unresolved string verifies a fiction. And the file must be opened **via the resolved path** — checking one path and opening another re-opens the TOCTOU race a symlink swap exploits (04-07's rule 4: check the resolved path, open the resolved path).

**(c) Why the denylist is weaker:** a lexical denylist enumerates *spellings*, not *paths*. It catches `"../etc/passwd"` but not the forms the list omits — a `..` expressed through an encoding any upstream layer decodes after the check, doubled forms (`....//`) that survive a naive strip, and above all the **symlink** attack, which contains no `..`, no absolute path, and no `~` — the name is innocent and the escape happens in the filesystem. Resolve-then-verify is stronger because it asks the *kernel* "what path will this actually open?" and compares that answer to containment over the same resolved coordinates: every attack from (a) reduces at resolution time to a path either inside or outside the root, and the check sees the truth. Denylists fail forward (each new spelling needs a new rule); resolve-then-verify fails closed (anything outside the resolved root is refused, by construction).

**Grading guide:** (a) 5 pts per attack — mechanism + concrete value + why the string check misses it (parent-relative, prefix-confusion, or symlink; two required, distinct mechanisms). (b) 6 pts the `resolve` + `is_relative_to` pattern with the open-on-resolved-path point; 2 pts naming `ToolError` as the escape signal; 2 pts the after-resolution argument. (c) 5 pts denylist-as-spellings vs resolution-as-kernel-truth, with at least one (a) attack shown to bypass a plausible denylist.
**Common traps:** keeping the prefix check "because the root is fixed"; claiming `startswith` catches the sibling-directory form; `resolve()` after the containment check; opening the unresolved candidate.
**Lesson:** `seasons/season-04/lessons/04-07-sandboxing-and-access-control.md` §4.2 Path containment (the resolve-then-verify ladder, rule 4).
