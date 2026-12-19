# Answer Key — Quiz 01-02

**Chapter:** 01-02 JSON and JSON Schema · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-01/lessons/01-02-json-and-json-schema.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** RFC 8259 defines exactly six value types — string, number, object, array, boolean, null — with a single `number` type and no integer/datetime distinction; dates are conventionally ISO 8601 strings by prior agreement. **Trap:** A imports programming-language intuitions into the wire format; B confuses JSON with JSON5/JS comments; D is wrong because RFC 8259 makes duplicate names *unpredictable* (an interoperability hazard) but not a syntax error — parsers typically keep the last one.
**Lesson:** `seasons/season-01/lessons/01-02-json-and-json-schema.md` §2 RFC 8259 Basics.

### Q2 — Correct: B

**Why:** IEEE 754 doubles have a 53-bit significand, so exactly representable integers top out at 2⁵³ = 9007199254740992. 2⁵³ + 1 is not representable and rounds to 9007199254740992. The JSON *text* was fine — the loss happens when a parser materializes the number into a double. This is why large identifiers (64-bit ids, snowflakes) are sent as strings. **Trap:** A and C invent format limits the RFC does not have; D blames the serializer, but the digits in the text were correct — the receiver's number type lost the information.
**Lesson:** §3 Number Precision (2⁵³ and IEEE 754).

### Q3 — Correct: A

**Why:** In draft 2020-12, `additionalProperties` defaults to `true`: members not covered by `properties` (or `patternProperties`) are simply allowed. The document has a valid string `name`, satisfying `required`, so it validates. **Trap:** B/C describe `additionalProperties: false` semantics, which must be stated explicitly; D invents a `$defs` requirement that does not exist. This default matters operationally: it is what lets a protocol add new fields without breaking older validators.
**Lesson:** §4 JSON Schema Draft 2020-12 Keywords (`additionalProperties` default behavior).

### Q4 — Correct: C

**Why:** `oneOf` asserts exactly one subschema matches. Zero matches fails; two or more matches also fails — that is what distinguishes it from `anyOf` (at least one) and `allOf` (all). **Trap:** A describes `anyOf`; B describes `allOf`; D is subtly wrong because zero matches is a failure. The "more than one fails" behavior is the classic source of surprising validation errors when subschemas overlap.
**Lesson:** §4 JSON Schema Draft 2020-12 Keywords (`oneOf`).

### Q5 — Correct: A

**Why:** A `$ref` with a fragment-only pointer (`#/$defs/port`) resolves against the current schema document: the JSON Pointer `/port` under `/$defs` names the subschema, and both properties are validated by that same subschema. `$defs` is the draft 2020-12 home for reusable subschemas. **Trap:** B describes remote `$ref` (an absolute URI), which validators are not required to fetch — and which is a security hazard for exactly the boundary-validation reasons in Q6; C/D reverse the direction of the reference.
**Lesson:** §4 JSON Schema Draft 2020-12 Keywords (`$defs` and `$ref`).

### Q6 — Correct: B

**Why:** Schema validation is a *post-parse* step: the document must be fully tokenized and built into an in-memory tree before the validator can walk it. A 2 GB array of `[[[[[...]]]]]` nested 100,000 deep consumes memory and recursion depth during parsing, before the schema is ever consulted. Size and depth caps at the boundary are therefore separate, mandatory controls. **Trap:** A and D invent schema limitations that do not exist (`type` works on any top level; `maximum`/`maxLength` work anywhere); C fabricates an RFC rule.
**Lesson:** §5 Validation as a Security Boundary (DoS via nesting and size).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

RFC 8259 gives JSON one `number` type and deliberately does not define a precision or integer range — the *text* can carry arbitrarily many digits, but each implementation materializes it into its own numeric type. Most widely deployed implementations (JavaScript, and many defaults elsewhere) use IEEE 754 doubles, which represent integers exactly only up to 2⁵³. A 64-bit `sessionId` can therefore be corrupted silently at parse time — the value stored is a rounded neighbor, and the round-trip through the server's logs, database, and back to the client no longer matches. Specifying the field as a string (or explicitly constraining it to ≤ 2⁵³ with schema keywords like `maximum`) makes the contract safe for *all* conforming implementations instead of only the ones that happen to use big integers natively.

**Grading guide:** 7 pts for the single-number-type / implementation-defined precision argument, 4 pts for the 2⁵³ mechanism, 4 pts for the string (or explicit constraint) remedy. Accept either remedy if the reasoning is sound.
**Common traps:** "JSON numbers are 64-bit ints" (implementation-specific, not the format); "the problem is the client's serializer" (it is the receiver's number type).
**Lesson:** §3 Number Precision (2⁵³ and IEEE 754).

### Q8 — Reference answer

`additionalProperties: false` rejects any instance member not declared in `properties` (or matched by `patternProperties`), turning the schema from "these fields must look like this" into "these are the *only* fields allowed." The compatibility problem: in an evolving protocol, a newer server may legitimately add a field to a message (e.g., v2 adds `reason` to a restart request). A client or validator running the strict v1 schema will now reject v2 messages that are, by the protocol's own versioning rules, valid — the strictness that was safe for *your* code becomes a break against *other* implementations. This is why `additionalProperties: false` is best reserved for closed, internal object shapes (or must be coordinated with a versioning policy), while open protocol messages keep the permissive default.

**Grading guide:** 6 pts for the behavior change (undeclared members rejected), 9 pts for a concrete evolving-protocol scenario where strictness breaks a valid newer message. Any realistic example counts.
**Common traps:** claiming the default is `false` (it is `true`); framing the problem as "the new server is buggy" rather than a schema-design trade-off.
**Lesson:** §4 JSON Schema Draft 2020-12 Keywords (`additionalProperties` default behavior) and §4.4 Round-Trip and Compatibility Pitfalls.

### Q9 — Reference answer

Validation is a security control because unvalidated input is attacker-controlled data that reaches privileged code paths: a restart endpoint that takes `{"service": ...}` and executes a privileged command is only as trustworthy as the checks applied *before* the command runs. Without validation, a client can send a wrong-typed field (`delay_seconds` as a string, `service` as an array) that flows into string formatting, shell construction, or downstream tools — type confusion and injection follow. Two properties that make validation security-relevant: (1) *type and shape enforcement* — only the declared structure reaches the privileged operation, eliminating whole classes of injection and type-confusion bugs; and (2) *resource bounds* — limits on size, string length, and nesting make the boundary resistant to memory/CPU exhaustion (DoS). Validation is the last line of defense the server fully controls at its edge.

**Grading guide:** 7 pts for the attacker-controlled-input / privileged-path argument with a concrete example, 4 pts each for two named validation properties (type/shape enforcement; resource bounds). Accept other defensible properties (e.g., enum-restricted values preventing unintended operations).
**Common traps:** "validation is about data quality / user experience" only; answers that name properties without connecting them to a threat.
**Lesson:** §5 Validation as a Security Boundary.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The three calls print:

```
restarting nginx in 5s
restarting nginx in 5s
REJECTED
```

**(b)** The second document contains an undeclared member `extra`. pydantic v2's default for extra fields is `ignore` (model config `extra="ignore"`): the field is silently dropped during validation and the model is accepted. This matches JSON Schema's default `additionalProperties: true` behavior from Q3 — unknown members are permitted by default. The third call is rejected because `service` is a required field with no default, so a document without it fails validation and `handle` returns `"REJECTED"`.

**(c)** The model enforces that `service` is a *string* — not *which* string. `{"service": "postgresql"}` validates and would be "restarted" just as happily as nginx, so the endpoint acts on any service name the client supplies. The minimal fix is to restrict the value with a literal-annotation enum:

```python
from typing import Literal

class RestartRequest(BaseModel):
    service: Literal["nginx", "crond"]
    delay_seconds: int = 0
```

Now `postgresql` is a validation error and `handle` returns `"REJECTED"` — the boundary check happens before any privileged action.

**Grading guide:** 9 pts for (a) — all three lines correct (all-or-nothing per line: 3 each); 8 pts for (b) — must name pydantic's ignore-by-default behavior and connect it to `additionalProperties` defaulting to true; 8 pts for (c) — must state the model checks type but not membership, and give a working constraint (`Literal`/`enum`, or `field_validator` raising on unknown values).
**Common traps:** predicting `REJECTED` for the second call (assuming pydantic forbids extras by default — it does not); for (c), proposing a runtime `if` check inside `handle` (that is validation logic escaping the boundary model — acceptable only if they note the model is the right place and the check is equivalent; full credit requires the schema-level fix).
**Lesson:** §6 pydantic v2 and `model_json_schema()` (defaults, required fields, extra-field behavior) and §5 Validation as a Security Boundary.
