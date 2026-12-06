#!/usr/bin/env bash
# Discover a Substrate chain's public API routes by mining the explorer's JS
# bundles. Useful when a REST endpoint is 404 and you cannot guess the path.
#
# VALIDATED 2026-11-30 against testnet.flopscan.io (Next.js app).
#
# Usage:
#   ./flop_explorer_api_paths.sh https://testnet.flopscan.io
#
# Prints every /api/... route referenced by the app, plus a live status probe
# for each. Nothing here is FLOP-specific — it works on any Next.js explorer.
set -uo pipefail

BASE="${1:-https://testnet.flopscan.io}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "=== fetching $BASE ==="
curl -4 -s --max-time 30 -A "Mozilla/5.0" "$BASE/" -o "$TMP/index.html" || {
  echo "fetch failed"; exit 1;
}

# Pull every JS chunk the page references, then fetch them all.
grep -oE 'src="[^"]+\.js"' "$TMP/index.html" | sed -E 's/src="([^"]+)"/\1/' | sort -u > "$TMP/chunks.txt"
echo "chunks referenced: $(wc -l < "$TMP/chunks.txt")"

while read -r c; do
  case "$c" in
    http*) url="$c" ;;
    /*)   url="$BASE$c" ;;
    *)    url="$BASE/$c" ;;
  esac
  out="$TMP/$(basename "$c")"
  curl -4 -s --max-time 20 "$url" -o "$out" 2>/dev/null
done < "$TMP/chunks.txt"

echo
echo "=== API routes referenced in bundles ==="
grep -ohE '"/api/[a-zA-Z0-9/_?=&.$-]+"' "$TMP"/*.js 2>/dev/null \
  | tr -d '"' | sort -u > "$TMP/quoted.txt"
# Template-literal routes, e.g. `/api/accounts/${e}/inference-spend`
grep -ohE '`/api/[a-zA-Z0-9/_?=&.${}-]+`' "$TMP"/*.js 2>/dev/null \
  | tr -d '`' | sort -u > "$TMP/tmpl.txt"

cat "$TMP/quoted.txt" "$TMP/tmpl.txt" | sort -u | while read -r p; do
  # Collapse ${...} placeholders into a probe value.
  probe="$(printf '%s' "$p" | sed -E 's/\$\{[^}]*\}/PROBE/g')"
  code="$(curl -4 -s --max-time 10 -o /dev/null -w '%{http_code}' "$BASE$probe" 2>/dev/null)"
  printf '  %-58s HTTP:%s\n' "$p" "$code"
done

echo
echo "=== external hosts referenced (indexer / broker / gateway candidates) ==="
grep -ohE 'https?://[a-zA-Z0-9._-]*(flop|indexer|broker|explorer|scan)[a-zA-Z0-9._:-]*' \
  "$TMP"/*.js "$TMP/index.html" 2>/dev/null | sort -u | head -40
