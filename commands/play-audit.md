---
description: Audit this Android app for Google Play policy issues (fix now, verify, fix soon, later)
argument-hint: "[--release-date YYYY-MM-DD] [--artifact app-release.aab] [rejection notice text]"
---

Use the `play-policy-audit` skill on this project. Its files are in `${CLAUDE_PLUGIN_ROOT}/skills/play-policy-audit/`; run the scanner from there:

```
python3 "${CLAUDE_PLUGIN_ROOT}/skills/play-policy-audit/scanner/play_audit.py" . --format json --out play-audit.json
```

Follow that folder's `SKILL.md` step by step, write `play-policy-report.md` in the project root and summarise the verdict and the most urgent items here. If the arguments below contain a Play rejection or policy email, follow the skill's "Diagnose a rejection notice" path instead.

$ARGUMENTS
