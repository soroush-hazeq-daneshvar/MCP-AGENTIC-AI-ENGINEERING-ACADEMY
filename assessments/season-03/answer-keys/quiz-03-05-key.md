# Answer Key — Quiz 03-05

**Chapter:** 03-05 Structured Tool Outputs · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-03/lessons/03-05-structured-tool-outputs.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** A bare `int` isn't a JSON object, so the SDK **wraps** every scalar in `{"result": ...}`. The return value 17 therefore produces `structured_content: {"result": 17}`. Every scalar — `str`, `int`, `float`, `bool`, `bytes`, `None` — gets the same wrapper. **Trap:** A ignores the wrapper; C confuses `content` (the model channel) with `structured_content`; D — scalars absolutely produce structured output. **Lesson:** `seasons/season-03/lessons/03-05-structured-tool-outputs.md` §The Return Annotation Is the Output Schema; SDK docs (mcp 2.4.0) `docs_servers_structured-output.md` §The output schema.

### Q2 — Correct: C

**Why:** A Pydantic `BaseModel` **is** the schema now — no wrapper, no `result` key. `tools/list` publishes the model's JSON Schema in `output_schema`, and `structured_content` is the object field for field. The model still gets a `content` channel — the same object serialized to JSON text. **Trap:** A applies the scalar/list wrapper to a model; B claims models opt out of structured output; D — `structured_content` is typed data, not a JSON string. **Lesson:** §The Return Annotation Is the Output Schema; SDK docs `docs_servers_structured-output.md` §Return a model.

### Q3 — Correct: D

**Why:** `dict[str, ...]` already **is** a JSON object, so it is not wrapped. The schema is `{"additionalProperties": {"type": "number"}, "type": "object"}` and `structured_content` is `{"London": 16.2, "Reykjavik": 4.4}`. Keys must be `str`; a `dict[int, float]` can't be a JSON object and would fall back to the `{"result": ...}` wrapper. **Trap:** A applies the wrapper; B — a bare `dict` opts out, but `dict[str, float]` has enough information to produce a schema; C — no such requirement. **Lesson:** §The Return Annotation Is the Output Schema; SDK docs `docs_servers_structured-output.md` §Dictionaries.

### Q4 — Correct: B

**Why:** A `list[...]` isn't a JSON object either, so it gets the `{"result": [...]}` wrapper. The special extra is what `content` does: a list is **flattened** for the model rather than dumped as one string — `["wind", "rain"]` becomes two `TextContent` blocks, one per item (an empty list becomes a single `[]` block). **Trap:** C gets the wrapper right but misses the flattening; A misses the wrapper; D — bare `list` opts out, but `list[str]` does not. **Lesson:** §The Return Annotation Is the Output Schema; SDK docs `docs_servers_structured-output.md` §Lists.

### Q5 — Correct: A

**Why:** Output validation is not documentation — whatever the function returns is validated against the output schema before it leaves the server. A missing required field means the call fails with an `is_error=True` result: "Error executing tool get_weather". The model knows the call failed instead of confidently reading nonexistent weather, while the server log at `ERROR` records the pydantic `ValidationError` with the missing field name. **Trap:** B is a protocol error, but validation failures are tool errors; C/D silently deliver bad data — the exact failure mode the SDK prevents. **Lesson:** §Output Validation; SDK docs `docs_servers_structured-output.md` §Validation.

### Q6 — Correct: C

**Why:** Per SEP-2106, `structuredContent` may be **any JSON value** — object, array, string, number, boolean, or null — as long as it conforms to the tool's `outputSchema` (which may use any 2020-12 keywords). It is not restricted to objects. **Trap:** A and B understate the flexibility; D — `content` is for the model and is not a schema-bound mirror of `structuredContent`. **Lesson:** §SEP-2106: Any JSON Value; SDK docs (SEP-2106, referenced in `docs_servers_structured-output.md` §Validation; also the Season 02 deprecation-bank definition of `structuredContent`).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The three artifacts are:

- `output_schema`: the contract, published in `tools/list` before the tool is ever called. It tells the **application** what shape of structured data to expect.
- `structured_content`: typed data for the **application** (the host or downstream code). For a tool returning a number, this is `{"result": 17}` — the value the app uses, not the model.
- `content`: text (and media) for the **model** to read. A language model does not read `structured_content` — it reads this channel.

The same value is sent twice because the model and the application have different needs: the model needs human-readable or at least language-readable text; the application needs typed, validated, programmatically consumable data. Structured output beats plain content blocks when downstream code wants typed data without parsing text (e.g., a UI that renders a weather dashboard, not a sentence). `Image`, `Audio`, embedded resources, and content blocks are opted out by default because they are already for the model: the SDK would otherwise send each image twice (once as a block for the model, once as base64 in `structured_content`), which is usually wrong; a bare `list` or `tuple` is opted out because its items *could* be content blocks — write the item type (`list[str]`) or pass `structured_output=True` to opt back in.

**Grading guide:** 4 pts the three consumers, 3 pts the two-channel rationale, 3 pts when structured wins (typed data for the app), 5 pts the opt-out rule for content blocks and bare list/tuple (and why). **Common traps:** saying the model reads `structured_content` (it reads `content`); treating `output_schema` as optional decoration; claiming media is base64'd into `structured_content` by default. **Lesson:** §The Return Annotation Is the Output Schema, §When Structured Beats Content Blocks; SDK docs `docs_servers_structured-output.md` §Two channels, §Content blocks and media.

### Q8 — Reference answer

**Wrapped in `{"result": ...}`:** scalars (`str`, `int`, `float`, `bool`, `bytes`, `None`), `list[...]`, `tuple[...]`, `set[...]`, `frozenset[...]`, and unions whose arms would otherwise not be objects. **Not wrapped:** Pydantic `BaseModel`, `TypedDict`, dataclasses, ordinary annotated classes, `dict[str, ...]`, and `RootModel` (a model, so it is the schema itself, even if its root is a list/scalar). A **bare `dict`** opts out because the SDK doesn't know the key/value types — you must write `dict[str, ...]` or pass `structured_output=True`, which treats it as `dict[str, Any]`. A **bare `list`/`tuple`** opts out because its items could be content blocks — write the item type (`list[str]`, `tuple[int, ...]`) or pass `structured_output=True`, keeping in mind that if the items *are* content blocks the call will fail because they cannot be serialised to JSON. **Legacy clients:** a `RootModel` result that is not an object (e.g., a list) is wrapped as `{"result": [...]}` for legacy clients, because legacy clients accept only objects in `structuredContent`.

**Grading guide:** 5 pts wrapped vs unwrapped list (must include scalars/list/tuple/set/union vs models/TypedDict/dataclass/dict/RootModel), 4 pts the two opt-out reasons (dict: key/value unknown; list/tuple: could be content blocks), 3 pts what `structured_output=True` changes, 3 pts the RootModel legacy wrap. **Common traps:** saying `dict` is always wrapped (only `dict[str, ...]` avoids the opt-out); saying `list` is always wrapped (bare `list` opts out); forgetting the legacy-client RootModel detail. **Lesson:** §The Return Annotation Is the Output Schema, §When Structured Beats Content Blocks; SDK docs `docs_servers_structured-output.md` §Lists, §Dictionaries, §A `RootModel`.

### Q9 — Reference answer

Output validation: whatever the function returns is validated against the **return type annotation** (`output_schema`) before it leaves the server. A mismatch produces a tool error (`is_error=True`, message "Error executing tool <name>") so the model knows the call failed; the server log at `ERROR` contains the pydantic `ValidationError`, including the field that failed. This is the same principle as input validation, but on the result side. **NaN/infinity:** JSON has no way to write `nan` or `inf`, so in `structured_content` they are sent as `null`. The schema for a plain `float` does not allow `null`, so a strict client rejects it; if a number can be undefined, declare `float | None` (then `null` validates). **Annotation-less class:** a class whose attributes are set only in `__init__` and have no type annotations is silently unstructured: `output_schema` is `None`, `structured_content` is `None`, and the model reads the object's `repr` (e.g., `"<server.Station object at 0x...>"`). No error, no warning. Pass `structured_output=True` to make it a hard `ImportError` at import time: `Function get_station: return type <class> is not serializable for structured output`.

**Grading guide:** 3 pts what is validated and when (value against return-type schema before leaving), 3 pts client vs log output on failure, 3 pts the NaN/inf → null rule + why plain `float` fails + correct `float | None` annotation, 3 pts the silent class failure (repr in content, no error), 3 pts `structured_output=True` import-time guard. **Common traps:** "validation happens on the Python type" (it happens on the value — a plain dict is fine); "NaN becomes 0/null in the schema" (null is in the value, the schema must allow it); "missing annotations raise an error by default" (they fail silently — the guard is opt-in). **Lesson:** §Output Validation, §The Return Annotation Is the Output Schema; SDK docs `docs_servers_structured-output.md` §Validation, §NaN and infinity, §A class without type hints.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)**

- `current`: `output_schema` is the `Reading` schema itself (no wrapper), with `temperature` as a required number with the description "Degrees Celsius." and `humidity` as a nullable number (because `float | None` with a default of `None` — not required). The model title `Reading` **is** kept in `output_schema` — unlike input schemas, where the SDK strips Pydantic-generated titles.
- `cities`: `output_schema` is `{"type": "object", "additionalProperties": {"type": "number"}}` — not wrapped, because `dict[str, float]` already is a JSON object.
- `badges`: `output_schema` wraps the list: `{"type": "object", "properties": {"result": {"type": "array", "items": {"type": "string"}}}, "required": ["result"]}`.

**(b)** The call **succeeds**. Returning a plain `dict` from a `-> Reading` tool is fine — the SDK validates the value, not the Python type. `humidity` is optional (default `None`), so `{"temperature": 16.2}` validates. `structured_content` is `{"temperature": 16.2, "humidity": None}` (serialized as `null` in JSON); the model reads `content` as the JSON text of the same object, e.g. `'{"temperature": 16.2, "humidity": null}'`.

**(c)** For `badges`, `structured_content` is `{"result": ["wind", "rain"]}`. `content` holds **two** `TextContent` blocks: `"wind"` and `"rain"` (a list is flattened for the model). For a legacy (pre-2026) client, **none** of the three results needs changing: `current` and `cities` are already objects, and `badges` is already wrapped for every client. Legacy clients cannot accept non-objects in `structuredContent`, but the only unwrapped non-object results in this server are the `list[str]` (already wrapped) and the `RootModel` example in the docs (not present here) — the SDK wraps a `RootModel` like `RootModel[list[str]]` as `{"result": [...]}` for legacy clients.

**Grading guide:** (a) 9 pts — `current` schema with `temperature` required and `humidity` nullable/not required (3), `cities` not wrapped with `additionalProperties` (2), `badges` wrapped (2), the title-keeping difference from input schemas (2). (b) 8 pts — call succeeds (2), validation on value not type (2), exact `structured_content` (2), `content` as JSON text (2). (c) 8 pts — `structured_content = {"result": ["wind", "rain"]}` (2), two `TextContent` blocks (2), none of the three change for legacy clients (2), the legacy rule: non-objects are the issue and `RootModel` is the example that triggers re-wrap (2). **Common traps:** putting `humidity` in `required` (it has a default `None` and is not required); claiming the plain-dict return is a type error (it's not — validation is on the value); saying `current` gets re-wrapped for legacy clients (objects are fine); double-wrapping `badges` for legacy. **Lesson:** `seasons/season-03/lessons/03-05-structured-tool-outputs.md` §The Return Annotation Is the Output Schema, §Output Validation; SDK docs `docs_servers_structured-output.md` §Return a model, §Dictionaries, §Lists, §Validation.

---
*End of answer key.*
