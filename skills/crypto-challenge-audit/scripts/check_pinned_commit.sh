#!/usr/bin/env bash
# Quick helper: given a crypto challenge repo URL, identify the pinned crypto
# library commit SHA from the challenge's manifest, clone it, and diff against
# the most recent commit to surface unmerged security fixes.
#
# Usage: ./check_pinned_commit.sh <challenge-repo-url>
#   e.g. ./check_pinned_commit.sh https://github.com/octra-labs/hfhe-challenge
#
# Output: prints pinned SHA, HEAD SHA on the crypto lib, commit count between
# them, and lists any commit messages containing "fix", "hardening", "secure".

set -euo pipefail

CHALLENGE_URL="${1:?usage: $0 <challenge-repo-url>}"
WORKDIR="${WORKDIR:-/tmp/challenge-audit-$$}"
mkdir -p "$WORKDIR"
trap 'rm -rf "$WORKDIR"' EXIT

echo "=== Audit: $CHALLENGE_URL ==="
cd "$WORKDIR"

# 1. Clone the challenge
echo "--- Cloning challenge ---"
git clone --depth=50 "$CHALLENGE_URL" challenge 2>&1 | tail -3
cd challenge

# 2. Find pinned SHA references
echo ""
echo "--- Pinned SHA references in challenge ---"
PINNED_SHA=""
for f in manifest.json params.json pvac_commit.txt README.md bounty*.json; do
  [ -f "$f" ] || continue
  SHA=$(grep -iE 'commit|sha|hash' "$f" 2>/dev/null | grep -oE '[a-f0-9]{40}' | head -1 || true)
  if [ -n "$SHA" ]; then
    echo "  $f: $SHA"
    PINNED_SHA="$SHA"
  fi
done

if [ -z "$PINNED_SHA" ]; then
  echo "  (no pinned SHA found — challenge probably uses git tag, check manifest or docs)"
  exit 0
fi

# 3. Identify crypto lib URL (look for submodules or github.com/<org> references)
echo ""
echo "--- Detecting crypto lib URL ---"
LIB_URL=$(grep -rE 'github\.com/[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+' . 2>/dev/null | \
  grep -v 'hfhe-challenge' | \
  grep -oE 'github\.com/[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+' | sort -u | head -1 || true)
if [ -z "$LIB_URL" ]; then
  echo "  (no crypto lib URL detected in challenge files)"
  exit 0
fi
LIB_URL="https://$LIB_URL"
echo "  detected: $LIB_URL"

# 4. Clone the crypto lib and check out pinned SHA
echo ""
echo "--- Cloning crypto lib at pinned SHA ---"
cd "$WORKDIR"
git clone "$LIB_URL" lib 2>&1 | tail -3
cd lib
git checkout "$PINNED_SHA" 2>&1 | tail -1
HEAD_SHA=$(git rev-parse HEAD)
HEAD_DATE=$(git log -1 --format=%ci)

echo ""
echo "=== Diff: pinned vs HEAD ==="
echo "  pinned: $PINNED_SHA"
echo "  HEAD:   $HEAD_SHA ($HEAD_DATE)"

if [ "$PINNED_SHA" = "$HEAD_SHA" ]; then
  echo "  → lib at HEAD == pinned (no later fixes available)"
else
  COUNT=$(git rev-list --count "$PINNED_SHA"..HEAD 2>/dev/null || echo "?")
  echo "  → $COUNT commits between pinned and HEAD"
  echo ""
  echo "--- Fix-style commits between pinned and HEAD ---"
  git log --oneline "$PINNED_SHA"..HEAD 2>/dev/null | \
    grep -iE 'fix|hardening|secure|patch|vuln|cve' || \
    echo "  (no fix-style commits)"
fi

echo ""
echo "=== Done. Next: read tests/*attack* files and git log -50 for full picture. ==="