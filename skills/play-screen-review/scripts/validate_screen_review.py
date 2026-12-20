#!/usr/bin/env python3
"""Check that a screen review written by an AI agent has the required shape.

  python3 validate_screen_review.py play-screen-review.md

Exit 0 when it passes, 1 with a list of problems. Standard library only.
"""
import re
import sys

SECTIONS = ["Violations", "Potential issues", "Can't tell from the image", "Checked and OK"]


def check(text):
    problems = []
    m = re.search(r"(?im)^\*\*Verdict:\s*(Violation|Potential issue|Looks OK)\b", text)
    if not m:
        problems.append("No verdict line ('**Verdict: Violation / Potential issue / Looks OK.**').")
    low = text.lower()
    if "not google's decision" not in low and "not a google review decision" not in low:
        problems.append("Missing the note that this is a pre-check, not Google's decision.")
    if "**screen:**" not in low:
        problems.append("No '**Screen:**' line saying what kind of screen this is.")
    for s in SECTIONS:
        if s.lower() not in low:
            problems.append("Missing section '%s' (write 'None' under it if empty)." % s)

    violations = potentials = 0
    current = None
    for block in re.split(r"(?m)^(?=## |### )", text):
        head = block.splitlines()[0] if block.strip() else ""
        if head.startswith("## "):
            h = head.lower()
            current = "v" if "violations" in h else "p" if "potential issues" in h else None
            continue
        if not head.startswith("### "):
            continue
        title = head[4:].strip()
        if not re.search(r"`[A-Z]{2,4}(-[A-Z0-9]+)+`", title):
            continue
        if current == "v":
            violations += 1
        elif current == "p":
            potentials += 1
        b = block.lower()
        for field in ("**where:**", "**what i see:**", "**why:**", "**fix:**"):
            if field not in b:
                problems.append("Finding '%s' has no %s." % (title, field.strip("*").rstrip(":").title()))
        if "**policy:**" not in b or "http" not in b:
            problems.append("Finding '%s' has no policy link." % title)

    if m:
        verdict = m.group(1).lower()
        if verdict == "violation" and violations == 0:
            problems.append("Verdict is Violation but no finding is listed under Violations.")
        if verdict == "looks ok" and violations:
            problems.append("Verdict is Looks OK but there are findings under Violations.")
        if verdict == "potential issue" and violations:
            problems.append("Verdict is Potential issue but there are findings under Violations; use Violation.")
        if verdict == "potential issue" and not potentials:
            problems.append("Verdict is Potential issue but no finding is listed under Potential issues.")
    return problems


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 2
    with open(argv[0], encoding="utf-8") as f:
        problems = check(f.read())
    if problems:
        print("Screen review needs work:")
        for p in problems:
            print("  - " + p)
        return 1
    print("Screen review looks complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
