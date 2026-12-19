# Season 01 — Exercise 01-02: JSON and JSON Schema

**Lesson:** `seasons/season-01/lessons/01-02-json-and-json-schema.md`  
**Lab:** `labs/season-01/lab-01-02-json-and-json-schema.ipynb`  
**Est. total time:** 2.5–3.5 hours

---

## Exercise 1: Precision cliff in Python vs (optionally) Node (20 min)

Demonstrate the 2^53 precision cliff:

```python
import json

big = 2**53 + 1
assert json.loads(str(big)) == big         # Python int — exact

# Now check how JS would see it:
print(f"Python: {big}")
print(f"As float: {float(big)}")           # cliff visible
```

**Optional:** If you have Node installed, run:
```js
JSON.parse((2n**53n + 1n).toString());  // 9007199254740992 — lost the +1!
```

**Task:** Write the integer value `2**53 + 3` into a JSON file as an integer, read it back with Python `json.loads`, then with `float(...)`. Record both values. Where would this break in a system where Python (producer) sends an event ID to a TypeScript consumer?

**Acceptance:** three values (Python int, float, JS if tested); one-sentence diagnosis of the cross-language hazard.

---

## Exercise 2: Hardening a permissive schema (25 min)

This schema is permissive in five ways — find and fix them all:

```json
{
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "properties": {
        "host": {"type": "string"},
        "port": {"type": "integer"},
        "action": {"type": "string"}
    },
    "required": ["host"]
}
```

**Permissive issues to find:**
1. `port` range is unconstrained (negative, >65535)
2. `action` accepts any string — should be `enum` of known actions
3. Extraneous properties pass silently (no `additionalProperties: false`)
4. `host` accepts empty string (add `minLength: 1`)
5. No constraints on how many actions can be specified (no per-host deployment)

Produce the hardened schema and validate it against at least two invalid payloads (one with an invalid port, one with an unknown field).

**Acceptance:** hardened schema with all five fixes; two validation failures correctly caught.

---

## Exercise 3: pydantic model ↔ generated schema bridge (25 min)

```python
from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class RestartRequest(BaseModel):
    service: str = Field(min_length=1, description="Service name to restart.")
    force: bool = Field(default=False)
    timeout_s: int = Field(default=30, ge=1, le=600)
    action: Literal["restart", "reload"] = Field(
        description="Which restart action to perform: 'restart' or 'reload'."
    )
```

**Task:** (a) Call `RestartRequest.model_json_schema()` and print the result. (b) Validate a valid payload. (c) Validate three *invalid* payloads and for each, print the violation path + message. (d) One of the invalid payloads: force given as string `"true"` — is it accepted? Why or why not? (e) Compare the generated schema's `additionalProperties` behavior — are extraneous keys silently accepted or rejected? (Hint: pydantic v2 `model_validate` rejects extras by default. `model_validate` with extra="forbid" vs extra="ignore" — try both and compare.)

**Acceptance:** printed schema; four validation outcomes; explanation of the `"true"` vs `True` type mismatch + extras handling.

---

## Exercise 4: Debug — failure that passes (20 min)

A tool handler validates its arguments like this:

```python
from pydantic import BaseModel

class DiskArgs(BaseModel):
    path: str

def validate_and_run(payload: dict):
    args = DiskArgs.model_validate(payload)
    if args.path.startswith("/var"):
        return {"ok": True, "path": args.path}
    raise ValueError("path must be under /var")

# Call 1: passes
print(validate_and_run({"path": "/var/log/app.log"}))

# Call 2: passes — should it? (hint: what about overlap attack via symlinks?)
print(validate_and_run({"path": "/var/../../../etc/passwd"}))
```

**Task:** Explain the failure that *passes* (path traversal). Fix the handler to resolve the path first (`Path(args.path).resolve()`) then check that the resolved path stays under the allowed root. Verify `/var/../../../etc/passwd` is now rejected.

**Acceptance:** before/after output; one-sentence explanation with the security boundary terminology from 01-01 (§4.4: the process boundary is the security boundary — here, a library-level traversal is a boundary failure within one process that a subprocess boundary would eliminate).

---

## Exercise 5: Design — tool-argument contract (30 min)

The Season 01 project's `parse_log_file` tool needs an argument contract. Design it:

- Tool name: `parse_log_file`
- It reads a plain-text log file (space-separated: ISO timestamp, level, service, free-text message).
- Arguments: file path (required), log level filter (optional), max lines to return (default 100, max 500).
- Security constraint: path must stay within a designated data directory.

Deliverables:
1. The JSON Schema (draft 2020-12) as a hand-written JSON document.
2. An equivalent pydantic v2 `BaseModel`.
3. A test that validates one valid payload and two invalid ones (bad path, out-of-range max lines).

**Acceptance:** schema doc + model class + three validation outcomes.

---

## Exercise 6 (optional): Size-bound a validator (15 min)

Write a function that accepts a JSON schema, a payload (bytes), and a max-size cap. Before validating, it: (a) rejects payloads above 1 MB, (b) `json.loads` with a depth limiter? (CPython already limits recursion — show how to catch `RecursionError` from deeply nested json? Actually CPython 3.12 has a 1000-depth default and raises RecursionError for deeper — demonstrate catching it for a purposely deep string like `"["*2000 + "]"*2000` and converting it to a "payload too deeply nested" error).

**Acceptance:** rejection for oversized (>1 MB) and over-deep (>~1000 level) payloads, both caught before validation.
