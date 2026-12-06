#!/usr/bin/env bash
# Hermes Skills Pack installer.
#
# Copies every skill in ./skills/ into ~/.hermes/skills/ (or $HERMES_HOME/skills).
#
#   ./install.sh            -> only install skills that are NOT already present
#   ./install.sh --force    -> overwrite existing skills
#   ./install.sh --dry-run  -> show what would happen, change nothing
#   ./install.sh --to DIR   -> install into a custom directory
#
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/skills"

HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
FORCE=0
DRY=0
TARGET=""

while [ $# -gt 0 ]; do
  case "$1" in
    --force)   FORCE=1 ;;
    --dry-run) DRY=1 ;;
    --to)      shift; TARGET="${1:-}" ;;
    -h|--help)
      sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
      exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

[ -n "$TARGET" ] && DEST="$TARGET" || DEST="$HERMES_HOME/skills"

if [ ! -d "$SRC" ]; then
  echo "ERROR: skills/ not found at $SRC" >&2
  exit 1
fi

echo "Source : $SRC"
echo "Target : $DEST"
echo "Mode   : $([ "$FORCE" = 1 ] && echo 'FORCE (overwrite)' || echo 'safe (skip existing)')"
echo

installed=0; skipped=0; failed=0
failed_list=()

# Walk the skill tree: a skill is any directory containing SKILL.md.
while IFS= read -r skill_md; do
  skill_dir="$(dirname "$skill_md")"
  rel="${skill_dir#"$SRC"/}"
  dest_dir="$DEST/$rel"

  if [ -e "$dest_dir/SKILL.md" ] && [ "$FORCE" != 1 ]; then
    skipped=$((skipped+1))
    continue
  fi

  if [ "$DRY" = 1 ]; then
    echo "  would install  $rel"
    installed=$((installed+1))
    continue
  fi

  mkdir -p "$dest_dir" || { failed=$((failed+1)); failed_list+=("$rel (mkdir)"); continue; }
  # Copy the whole skill dir (SKILL.md + references/ + scripts/ + templates/ + assets/)
  if cp -R "$skill_dir"/. "$dest_dir"/ 2>/dev/null; then
    installed=$((installed+1))
  else
    failed=$((failed+1)); failed_list+=("$rel (copy)")
  fi
done < <(find "$SRC" -name SKILL.md -type f | sort)

# Also copy any loose top-level files (not inside a skill dir).
if [ "$DRY" != 1 ]; then
  find "$SRC" -maxdepth 1 -type f -exec cp {} "$DEST"/ \; 2>/dev/null || true
fi

echo
echo "Installed : $installed"
echo "Skipped   : $skipped (already present — use --force to overwrite)"
[ "$failed" -gt 0 ] && { echo "Failed    : $failed"; for f in "${failed_list[@]}"; do echo "   - $f"; done; }
echo
echo "Done. Skills land in: $DEST"
echo "If a new skill does not appear right away, restart the gateway from a separate"
echo "terminal (Hermes will refuse a gateway restart issued from inside a session)."
