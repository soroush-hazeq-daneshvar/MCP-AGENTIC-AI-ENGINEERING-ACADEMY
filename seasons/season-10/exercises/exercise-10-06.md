# Season 10 — Exercise 10-06: The Evidence Export

**Lesson:** `seasons/season-10/lessons/10-06-the-evidence-export.md`
**Lab:** `labs/season-10/lab-10-06-evidence-export.ipynb`
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic. The honest note: the export builds the technical preconditions (the integrity, the completeness, the reproducibility) — never the legal advice; the counsel's judgment is the professional's own.

---

## Exercise 1: The chronology's build (90 min)

**Statement:** The renderer with the *every-entry-cited* law: the fixture dispute's window (the five events), each with its citation, and the gaps' declaration (the one known gap — the retention's expiry, named).

**Deliverables:**
1. `chronology.py` — the `ChronologyEntry` (the time, the event, the citation, the cause); the `render_chronology(chains, window)` (the records' pure function — the entry without the citation does not appear).
2. `test_chronology.py` — the third party's re-derivation (the citations' walk — the rendering reproduced), the gap's declaration (the named absence — the completeness's honesty).

**Assertions:**
- The re-derivation's match (the expert's re-render == the producer's — the reproduction's form).
- The narrative's anti-case (the postmortem's story entry — *without* a record's citation — does not appear: the law's own catch).

---

## Exercise 2: The declaration's draft (60 min)

**Statement:** The custodian's technical facts (the storage, the access, the procedure) — and the *boundary*: the legal-opining's anti-case caught.

**Deliverables:**
1. `declaration.py` — the `build_declaration(records, procedure)` (the three facts: the storage's policy, the access's log's digest, the integrity's walk).
2. `test_declaration.py` — the boundary's test: the declaration's fields (the technical facts only), the *opining's* anti-case (the "this will be admissible" field — caught: the competence's exceedance).

**Assertions:**
- The declaration contains no legal conclusions (the boundary's machine-check: the forbidden fields' list).
- The integrity's procedure is the *walk's* reference (the 10-07 pointer — the verification's invitation).

---

## Exercise 3: The exhibit's verification (60 min)

**Statement:** The artifacts' pins: the chronology (the Exhibit A), the declaration (B), the records' window (C) — the opposing expert's verification (the digests' checks, the re-derivation's match).

**Deliverables:**
1. `exhibits.py` — the `Exhibit` (the ID, the digest, the citations, the scope's declaration — the withheld categories named, never "everything").
2. `test_exhibits.py` — the expert's walk: the pin's verification (the producer's published pin — the match), the re-derivation (the chronology reproduced), the scope's declaration (the other tenants' — the withheld category, named).

**Assertions:**
- The verification's *invitation* is the strength (the citations' map — the bounded re-derivation).
- The over-production's anti-case (the "everything we have" — the seam's breach: the other tenants' records — caught by the scope's check).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the chronology) | 35 | the re-derivation's match; the narrative's catch |
| 2 (the declaration) | 30 | the forbidden fields' list; the walk's pointer |
| 3 (the exhibits) | 35 | the pin's verification; the over-production's catch |

**Total: 100 · Pass ≥ 80.**
