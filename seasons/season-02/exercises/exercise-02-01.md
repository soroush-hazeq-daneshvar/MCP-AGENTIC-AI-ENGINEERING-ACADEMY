# Exercise 02-01 — Protocol Engineering and MCP Design Philosophy

- **Lesson:** [seasons/season-02/lessons/02-01-protocol-engineering-and-mcp-design-philosophy.md](../lessons/02-01-protocol-engineering-and-mcp-design-philosophy.md)
- **Estimated time:** 3–4 hours
- **Environment:** Python 3.12, `pydantic` v2, `pytest`. No MCP SDKs — raw protocol thinking only.
- **Setup:** create a working directory `exercises/work/02-01/` and place each solution in its own module. Run `pytest` from that directory.

---

## Exercise 1 (basic) — Revision ledger queries

**Statement.** Extend the `revision_timeline.py` ledger from the lesson so it can answer conformance-relevant queries about the MCP revision history. Your tool will become the reference used in later chapters ("was X removed before or after Y?").

**Requirements.**

1. `LEDGER.first_revision_where(predicate)` already exists; add:
   - `last_revision_where(predicate) -> str | None`
   - `removed_in(version: str) -> list[str]` — summaries of everything removed in that revision.
   - `deprecated_in(version: str) -> list[str]` — summaries of everything deprecated in that revision.
2. Add a `--cli` entry point: `python revision_cli.py removed 2026-07-28` prints one summary per line with its SEP when known.

**Starter code.**

```python
# revision_cli.py
from revision_timeline import LEDGER, RevisionLedger
import sys


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] not in {"removed", "deprecated"}:
        print("usage: revision_cli.py {removed|deprecated} <version>", file=sys.stderr)
        return 2
    ledger: RevisionLedger = LEDGER
    for rev in ledger.revisions:
        if rev.version != argv[2]:
            continue
        items = rev.removed() if argv[1] == "removed" else rev.deprecated()
        for change in items:
            print(f"- {change.summary}" + (f" ({change.sep})" if change.sep else ""))
        return 0
    print(f"unknown revision {argv[2]!r}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
```

**Acceptance criteria.**

- `python revision_cli.py removed 2026-07-28` prints, at minimum, the SEP-2575 removals (`initialize`, `ping`, `logging/setLevel`, `notifications/roots/list_changed`, SSE resumability) and the session/`Mcp-Session-Id` removal.
- `LEDGER.last_revision_where(lambda c: "batching" in c.summary.lower()) == "2025-06-18"` passes as a pytest test.
- Every summary your ledger emits is traceable to the changelog — no invented entries.

**Hints.**

- `revision_timeline.py` already models `kind` as a `StrEnum` — filtering is a one-liner per method.
- Write one pytest per query method, asserting against *revisions*, not dates you remember: `assert [r.version for r in LEDGER.revisions if r.removed()] == ["2025-06-18", "2026-07-28"]`.

---

## Exercise 2 (basic) — `_meta` key linter

**Statement.** You are the platform team's protocol reviewer. Build a linter that scans JSON files (proposed client payloads) and reports `_meta` keys that violate the naming grammar or abuse the reserved prefix space.

**Requirements.**

1. Reuse `meta_keys.py`'s `split_meta_key`, `is_reserved`.
2. `lint_meta(payload: dict) -> list[str]` returns violations for:
   - malformed keys (bad prefix labels, bad name segments);
   - **third-party keys using a reserved prefix** (e.g. a vendor shipping `dev.mcp/experimental` — reserved, so only MCP itself may define it);
   - **official-looking keys misspelled** (e.g. `io.modelcontextprotocol/protocolversion` — lowercase `v` — is *not* the reserved key, so a client relying on it is broken).
3. `python meta_lint.py file.json` exits `0` clean, `1` with violations, `2` on unreadable JSON.

**Starter code.**

```python
# meta_lint.py
import json
import sys

from meta_keys import is_reserved, split_meta_key

OFFICIAL_KEYS = {
    "io.modelcontextprotocol/protocolVersion",
    "io.modelcontextprotocol/clientInfo",
    "io.modelcontextprotocol/clientCapabilities",
    "io.modelcontextprotocol/logLevel",
    "io.modelcontextprotocol/serverInfo",
    "io.modelcontextprotocol/subscriptionId",
}


def lint_meta(payload: dict) -> list[str]:
    violations: list[str] = []
    for key in (payload.get("params", {}) or {}).get("_meta", {}):
        # TODO: your checks here — grammar, reserved-prefix abuse, lookalikes.
        ...
    return violations
```

**Acceptance criteria.**

- A payload with `"com.example.corp/tenant-id"` lints clean.
- A payload with `"com.example.mcp/tenant"` (reserved second label? no — `example` is the second label, but `com.example.mcp`'s *third* label is `mcp`…) — think carefully and encode the correct rule: only the **second** label decides.
- `"dev.mcp/x"` is flagged as reserved-prefix abuse *unless* the linting context says the payload comes from the MCP project itself (add a `--trusted` flag).
- Misspelled official keys produce a distinct message suggesting the correct key.

**Hints.**

- `is_reserved` already implements the second-label rule from the lesson — call it, don't re-derive.
- For lookalikes: a key that shares a prefix `io.modelcontextprotocol/` but is not in `OFFICIAL_KEYS` is suspicious only if it *nearly matches* one (Levenshtein ≤ 3); otherwise it may be a legitimate extension key.

---

## Exercise 3 (intermediate, design) — The adoption RFC

**Statement.** Write a one-page RFC for adopting MCP in a fictional platform team ("Acme Cloud"), replacing M×N bespoke LLM integrations. This is a writing exercise with strict factual constraints: every protocol claim must be spec-accurate.

**Requirements.** Your RFC must:

1. Quantify the N×M problem (pick real numbers, e.g. 5 LLM apps × 18 data sources) and the N+M replacement.
2. State the three base-protocol facts (JSON-RPC 2.0 base; stateless self-contained requests; per-request capability negotiation) with revision `2026-07-28` named.
3. Identify two deprecation risks on your roadmap (Roots/Sampling/Logging — deprecated `2026-07-28`, earliest removal on-or-after `2027-07-28`) and the migration path for each.
4. Recommend a dual-era vs. modern-only client strategy, citing the compatibility-matrix failure mode for modern client → legacy server.

**Acceptance criteria.**

- ≤ 600 words, sections: Problem / Proposal / Risks / Rollout.
- A reviewer with the spec open can verify every normative claim (no "MCP requires sessions" — it removed them in `2026-07-28`).
- The deprecation section names the migration paths: tool params / resource URIs / config for Roots; direct LLM provider APIs for Sampling; stderr + OpenTelemetry for Logging.

**Hints.**

- Steal structure from Chapter 02-01 §10 (Practical Engineering Scenarios) — but use your own numbers.
- The compatibility matrix is in the lesson's §4.6 source (`basic__versioning.mdx`); the failure row is Modern client + Legacy server.

---

## Exercise 4 (debugging) — Find the protocol violations in a captured session

**Statement.** A "capture" of five request fixtures from a misbehaving client is planted below. Write a checker that classifies each fixture as valid or invalid for revision `2026-07-28`, and name the exact rule violated. One fixture is valid — do not over-flag.

**Captured fixtures (`fixtures/capture.jsonl`).**

```jsonl
{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
{"jsonrpc":"2.0","id":null,"method":"tools/call","params":{"name":"drain_node","arguments":{},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
[{"jsonrpc":"2.0","id":4,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}},{"jsonrpc":"2.0","id":5,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}]
{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"drain_node","arguments":{"node":"web-1"},"_meta":{"io.modelcontextprotocol/clientCapabilities":{}}}}
```

**Requirements.**

1. `check_fixture(line: str) -> str` returns `"ok"` or a message naming the violated rule (ID reuse while in flight, null ID, batching removed, missing required `_meta` field, …).
2. Process the file **in order**, one line per fixture — the ID-reuse violation only exists in sequence, because no responses appear in the capture.
3. A pytest asserts exactly four invalid fixtures and one valid one, with four distinct violation messages.

**Acceptance criteria.**

- Fixture 1 is `"ok"`.
- Fixture 2 is rejected for reusing ID `1` while it is still in flight (the capture contains no responses, so every earlier ID is still pending).
- The null-ID fixture is rejected with "ID MUST NOT be null".
- The batching fixture is rejected with a message that names the removal revision (`2025-06-18`).
- The last fixture is rejected for a missing required `_meta` field (name the field in the message).

**Hints.**

- Track pending IDs as you stream the file: an ID is "in flight" until a response with that ID appears. In this capture there are no responses, so the second use of ID `1` is a violation even though the IDs are not globally duplicated.
- `json.loads` will happily parse a top-level array — classify *after* parsing, and reject arrays explicitly with the batching rule.

---

## Exercise 5 (advanced) — Dual-era decision function

**Statement.** Implement the era-decision function that Chapter 02-04's client will call: given a probe outcome, decide `MODERN`, `MODERN_WRONG_VERSION`, or `LEGACY`, and produce the next action. This exercise builds the decision core without transport.

**Requirements.**

1. Model probe outcomes as a pydantic discriminated union: `DiscoverResultOutcome`, `ModernErrorOutcome` (carries `code`, `data.supported`), `OtherErrorOutcome`, `TimeoutOutcome`.
2. `decide_era(outcome) -> EraDecision` where `EraDecision` is one of:
   - `EraDecision(kind="modern", version=...)` — pick a mutually supported version from `supportedVersions` (or `data.supported`), preferring `"2026-07-28"`;
   - `EraDecision(kind="legacy")` — fall back to `initialize`.
3. The recognized modern error codes are exactly `-32020`, `-32021`, `-32022` — anything else is `OtherErrorOutcome`.

**Starter code.**

```python
# era_decision.py
from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field, Tag

MODERN_ERROR_CODES = frozenset({-32020, -32021, -32022})
PREFERRED = ("2026-07-28",)


class DiscoverResultOutcome(BaseModel):
    kind: Literal["discover_result"] = "discover_result"
    supported_versions: tuple[str, ...]


class ModernErrorOutcome(BaseModel):
    kind: Literal["modern_error"] = "modern_error"
    code: int
    supported: tuple[str, ...] = ()


class OtherErrorOutcome(BaseModel):
    kind: Literal["other_error"] = "other_error"
    code: int | None = None


class TimeoutOutcome(BaseModel):
    kind: Literal["timeout"] = "timeout"


ProbeOutcome = Annotated[
    Union[DiscoverResultOutcome, ModernErrorOutcome, OtherErrorOutcome, TimeoutOutcome],
    Field(discriminator="kind"),
]


class EraDecision(BaseModel):
    kind: Literal["modern", "legacy"]
    version: str | None = None
    rationale: str


def decide_era(outcome: ProbeOutcome) -> EraDecision:
    ...
```

**Acceptance criteria.**

- `decide_era(DiscoverResultOutcome(supported_versions=("2025-11-25",)))` → `modern` with `version="2025-11-25"` (no mutually preferred version; pick from the list).
- `decide_era(ModernErrorOutcome(code=-32022, supported=("2025-11-25",)))` → `modern` (never fall back on a recognized modern error).
- `decide_era(OtherErrorOutcome(code=-32601))` → `legacy` with a rationale naming the "fallback MUST NOT be keyed to one specific error code" rule.
- `decide_era(TimeoutOutcome())` → `legacy`.
- Five pytest cases cover each outcome type.

**Hints.**

- This mirrors Chapter 02-04 §9.2's `detect_era` — but here the outcome is a *value*, not an I/O event, which makes it trivially testable. Build your transport so it produces these values.
- Version selection: intersect `PREFERRED` with the server list first; fall back to the server's first entry.

---

**When you are done:** every normative claim in your RFC and every rule in your checkers should be re-verifiable against the local spec corpus (`index.mdx`, `changelog.mdx`, `basic__index.mdx`, `basic__versioning.mdx`, `schema.ts`). If you cannot find the rule in the corpus, you have invented it — remove it.
