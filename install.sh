#!/usr/bin/env bash
# Install the Google Play policy audit skill into an Android / Flutter / React Native project.
#
#   bash install.sh [PROJECT_DIR] [--tools claude,cursor,agents] [--dir PATH] [--force]
#   bash install.sh --global        # Claude Code: install once for all your projects (~/.claude/skills)
#
# Run from a clone of this repo, or pipe it:
#   curl -fsSL https://raw.githubusercontent.com/mr-hamza-shahid/android-play-policy-audit/main/install.sh | bash
set -euo pipefail

REPO="${PLAY_AUDIT_REPO:-mr-hamza-shahid/android-play-policy-audit}"
REF="${PLAY_AUDIT_REF:-main}"
PROJECT="."
TOOLS="claude,cursor,agents"
SKILL_DIR=".claude/skills/play-policy-audit"
FORCE=0
GLOBAL=0

while [ $# -gt 0 ]; do
  case "$1" in
    --tools) TOOLS="$2"; shift 2 ;;
    --dir) SKILL_DIR="$2"; shift 2 ;;
    --force) FORCE=1; shift ;;
    --global) GLOBAL=1; shift ;;
    -h|--help) sed -n '2,9p' "$0"; exit 0 ;;
    *) PROJECT="$1"; shift ;;
  esac
done

PROJECT="$(cd "$PROJECT" && pwd)"
if [ "$GLOBAL" -eq 1 ]; then
  PROJECT="$HOME"; SKILL_DIR=".claude/skills/play-policy-audit"; TOOLS="claude"; FORCE=1
fi
if [ ! -d "$PROJECT/android" ] && [ ! -f "$PROJECT/settings.gradle" ] && [ ! -f "$PROJECT/settings.gradle.kts" ] \
   && [ ! -f "$PROJECT/app.json" ] && [ ! -f "$PROJECT/pubspec.yaml" ] && [ ! -f "$PROJECT/config.xml" ] \
   && [ ! -f "$PROJECT/ProjectSettings/ProjectSettings.asset" ] && ! ls "$PROJECT"/capacitor.config.* >/dev/null 2>&1 \
   && [ "$FORCE" -eq 0 ]; then
  echo "This doesn't look like an Android, Flutter, React Native, Expo, Capacitor, Cordova or Unity project root: $PROJECT" >&2
  echo "Run it from the project root, or pass --force." >&2
  exit 1
fi

# Find the source: this script's own folder, or download the repo.
SRC=""
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/skills/play-policy-audit/SKILL.md" ]; then
  SRC="$SCRIPT_DIR"
else
  if [ "$REPO" = "OWNER/REPO" ]; then
    echo "Set PLAY_AUDIT_REPO=owner/repo or run install.sh from a clone." >&2; exit 1
  fi
  TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
  echo "Downloading $REPO@$REF ..."
  curl -fsSL "https://codeload.github.com/$REPO/tar.gz/refs/heads/$REF" | tar -xz -C "$TMP"
  SRC="$(find "$TMP" -maxdepth 1 -mindepth 1 -type d | head -n1)"
fi

SCREEN_DIR="$(dirname "$SKILL_DIR")/play-screen-review"
DEST="$PROJECT/$SKILL_DIR"
mkdir -p "$DEST" "$PROJECT/$SCREEN_DIR"
cp -R "$SRC/skills/play-policy-audit/." "$DEST/"
cp -R "$SRC/skills/play-screen-review/." "$PROJECT/$SCREEN_DIR/"
find "$DEST" "$PROJECT/$SCREEN_DIR" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
echo "✓ Skill files   → $SKILL_DIR/ and $SCREEN_DIR/"

render() { sed -e "s#{{SKILL_DIR}}#$SKILL_DIR#g" -e "s#{{SCREEN_DIR}}#$SCREEN_DIR#g" "$1"; }

case ",$TOOLS," in *,claude,*)
  mkdir -p "$PROJECT/.claude/commands"
  for CMD in play-audit play-screen-review; do
    if [ "$GLOBAL" -eq 1 ]; then
      sed -e "s#{{SKILL_DIR}}#$HOME/$SKILL_DIR#g" -e "s#{{SCREEN_DIR}}#$HOME/$SCREEN_DIR#g" "$SRC/adapters/claude/commands/$CMD.md" > "$PROJECT/.claude/commands/$CMD.md"
    else
      render "$SRC/adapters/claude/commands/$CMD.md" > "$PROJECT/.claude/commands/$CMD.md"
    fi
  done
  echo "✓ Claude Code   → /play-audit and /play-screen-review commands (skills load automatically from .claude/skills)"
;; esac

case ",$TOOLS," in *,cursor,*)
  mkdir -p "$PROJECT/.cursor/rules"
  render "$SRC/adapters/cursor/play-policy-audit.mdc" > "$PROJECT/.cursor/rules/play-policy-audit.mdc"
  render "$SRC/adapters/cursor/play-screen-review.mdc" > "$PROJECT/.cursor/rules/play-screen-review.mdc"
  echo "✓ Cursor        → .cursor/rules/play-policy-audit.mdc and play-screen-review.mdc"
;; esac

case ",$TOOLS," in *,agents,*)
  BLOCK="$(render "$SRC/adapters/AGENTS.md")"
  F="$PROJECT/AGENTS.md"
  if [ -f "$F" ] && grep -q "play-policy-audit:start" "$F"; then
    python3 - "$F" "$BLOCK" <<'PY' 2>/dev/null || { awk '/play-policy-audit:start/{skip=1} !skip{print} /play-policy-audit:end/{skip=0}' "$F" > "$F.tmp" && mv "$F.tmp" "$F" && printf '\n%s\n' "$BLOCK" >> "$F"; }
import re, sys
path, block = sys.argv[1], sys.argv[2]
text = open(path, encoding="utf-8").read()
text = re.sub(r"<!-- play-policy-audit:start -->.*?<!-- play-policy-audit:end -->", lambda m: block.strip(), text, flags=re.S)
open(path, "w", encoding="utf-8").write(text)
PY
  else
    [ -f "$F" ] && printf '\n' >> "$F"
    printf '%s\n' "$BLOCK" >> "$F"
  fi
  echo "✓ AGENTS.md     → Codex, Copilot, Gemini CLI, Windsurf, Zed and other AGENTS.md tools"
;; esac

if [ "$GLOBAL" -eq 0 ] && [ -f "$PROJECT/.gitignore" ] && ! grep -q "play-audit.json" "$PROJECT/.gitignore"; then
  printf '\n# Play policy audit output\nplay-audit.json\n' >> "$PROJECT/.gitignore"
fi

cat <<MSG

Done. Now ask your AI tool:
  Claude Code:  /play-audit                       (whole app)
                /play-screen-review paywall.png  (one paywall or ad screen)
  Cursor/other: "Audit this app for Google Play policy issues"
                "Is this paywall screenshot OK for Google Play?"
Or run the scanner alone:
  python3 $SKILL_DIR/scanner/play_audit.py . --data-safety play-data-safety.md
MSG
