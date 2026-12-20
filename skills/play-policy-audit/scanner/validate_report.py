#!/usr/bin/env python3
"""Check that a play-policy-report.md written by an AI agent (or the scanner) has the
required shape, so a hurried agent can't hand back a half report.

  python3 <skill-folder>/scanner/validate_report.py play-policy-report.md

Exit 0 when it passes, 1 with a list of problems otherwise. Standard library only.
"""
import re
import sys

BUCKETS = ["Fix now", "Verify now", "Fix soon", "Plan for later", "Advisory"]


def check(text):
    problems = []
    if not re.search(r"(?im)^\*\*Verdict:\s*(Not ready|Fixable before submission|Ready after checks|Ready)\b", text):
        problems.append("No verdict line ('**Verdict: Not ready / Fixable before submission / Ready after checks / Ready**').")
    if "not a google review decision" not in text.lower() and "not google's decision" not in text.lower():
        problems.append("Missing the one-line note that this is a pre-check, not Google's decision.")
    if not any(b.lower() in text.lower() for b in BUCKETS):
        problems.append("No bucket headings (Fix now / Verify now / Fix soon / Plan for later / Advisory).")
    if "play console" not in text.lower():
        problems.append("No Play Console checklist.")
    findings = re.split(r"(?m)^### ", text)[1:]
    for block in findings:
        title = block.splitlines()[0].strip()
        if not re.search(r"`[A-Z0-9][A-Z0-9-]+`", title):
            continue  # a sub-heading, not a finding
        low = block.lower()
        if "**why:**" not in low:
            problems.append("Finding '%s' has no Why." % title)
        if "**fix:**" not in low:
            problems.append("Finding '%s' has no Fix." % title)
        if "**policy:**" not in low or "http" not in low:
            problems.append("Finding '%s' has no policy link." % title)
        if "**evidence:**" not in low and "play console" not in low and "listing" not in low:
            problems.append("Finding '%s' has no evidence and doesn't say it's a Play Console or listing check." % title)
    for m in re.finditer(r"\b(20\d\d-\d\d-\d\d)\b", text):
        y, mo, d = map(int, m.group(1).split("-"))
        if not (1 <= mo <= 12 and 1 <= d <= 31):
            problems.append("Impossible date %s." % m.group(1))
    return problems


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 2
    with open(argv[0], encoding="utf-8") as f:
        problems = check(f.read())
    if problems:
        print("Report needs work:")
        for p in problems:
            print("  - " + p)
        return 1
    print("Report looks complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
