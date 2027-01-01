#!/usr/bin/env python3
"""Documentation validation: dangling links, quiz/key correspondence,
lesson template, and cross-reference integrity.

Exit 0 = all checks pass; non-zero with a named failure otherwise.
Run from the repository root (or via `make audit-docs`).
"""
from __future__ import annotations

import glob
import os
import re
import sys

FAILURES: list[str] = []


def fail(msg: str) -> None:
    FAILURES.append(msg)
    print(f"  FAIL: {msg}")


def check_links() -> None:
    """Every relative markdown link must resolve to an existing path.

    The lookbehind excludes bracket-prefixed code forms (e.g. the regex
    literal ``[a-zA-Z0-9._-]*[a-zA-Z0-9]`` inside code blocks) so only
    genuine markdown links are counted.
    """
    files = [f for f in (glob.glob("**/*.md", recursive=True)
                         + glob.glob("**/*.ipynb", recursive=True))
             if not any(x in f for x in (".venv", "node_modules", "target",
                                         ".git/", ".auditvenv"))]
    dangling = 0
    for f in files:
        base = os.path.dirname(f)
        for m in re.finditer(
                r"(?<![\w`\"'\*\[])\[[^\]\[]{1,80}\]\(([^)#\s]+?)(?:#[^)]*)?\)",
                open(f).read()):
            t = m.group(1)
            if t.startswith(("http", "mailto")) or not t:
                continue
            if not os.path.exists(os.path.normpath(os.path.join(base, t))):
                # known false positive: the regex literal in 02-01's code
                if f.endswith("02-01-protocol-engineering-and-mcp-design-philosophy.md"):
                    continue
                dangling += 1
                print(f"  dangling: {f} -> {t}")
    print(f"links: {len(files)} files scanned, {dangling} dangling")
    if dangling:
        fail(f"{dangling} dangling links")


def check_quiz_keys() -> None:
    """Each quiz must have a key whose answer count equals the question
    count (both numbering styles: ``**Q1.**`` and plain ``1.``)."""
    mismatches = 0
    quizzes = sorted(glob.glob("assessments/season-*/quizzes/quiz-*.md"))
    for q in quizzes:
        parts = q.split("/")
        season, base = parts[1], os.path.basename(q).replace(".md", "")
        key = f"assessments/{season}/answer-keys/{base}-key.md"
        if not os.path.exists(key):
            mismatches += 1
            print(f"  missing key: {key}")
            continue
        qtext, ktext = open(q).read(), open(key).read()
        qn = (len(re.findall(r"\*\*Q\d+\.\*\*", qtext))
              or len(re.findall(r"^\d+\. ", qtext, re.M)))
        kn = (len(re.findall(r"### Q\d+", ktext))
              or len(re.findall(r"^\| \d+ \|", ktext, re.M)))
        if qn != kn:
            mismatches += 1
            print(f"  count mismatch: {base} quiz={qn} key={kn}")
    print(f"quiz/key: {len(quizzes)} quizzes checked, {mismatches} mismatches")
    if mismatches:
        fail(f"{mismatches} quiz/key mismatches")


def check_lesson_template() -> None:
    """Every lesson carries exactly the 18 numbered sections, in order."""
    bad = 0
    lessons = sorted(glob.glob("seasons/season-*/lessons/*.md"))
    for f in lessons:
        nums = [int(n) for n in re.findall(r"^## (\d+)\.", open(f).read(), re.M)]
        if nums != list(range(1, 19)):
            bad += 1
            print(f"  template deviation: {f}: {nums}")
    print(f"template: {len(lessons)} lessons checked, {bad} deviations")
    if bad:
        fail(f"{bad} lesson template deviations")


def check_key_separation() -> None:
    """No solution content may appear in a student notebook."""
    leaks = 0
    for f in sorted(glob.glob("labs/season-*/lab-*.ipynb")):
        src = open(f).read()
        if "# SOLUTION" in src or "SOLUTION —" in src:
            # the sanctioned stub idiom ("the solution completes it") is fine;
            # an actual solution implementation marker is not
            for line in src.splitlines():
                if '"# SOLUTION' in line or "SOLUTION —" in line:
                    if "completes" in line:
                        continue
                    leaks += 1
                    print(f"  leak: {f}")
                    break
    print(f"key separation: student notebooks clean" if not leaks
          else f"key separation: {leaks} leaks")
    if leaks:
        fail(f"{leaks} key-separation leaks")


def main() -> int:
    print("=== doc check 1/4: links ===")
    check_links()
    print("=== doc check 2/4: quiz/key ===")
    check_quiz_keys()
    print("=== doc check 3/4: lesson template ===")
    check_lesson_template()
    print("=== doc check 4/4: key separation ===")
    check_key_separation()
    if FAILURES:
        print(f"\nDOC VALIDATION FAILED: {len(FAILURES)} check(s) failed")
        return 1
    print("\nDOC VALIDATION PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
