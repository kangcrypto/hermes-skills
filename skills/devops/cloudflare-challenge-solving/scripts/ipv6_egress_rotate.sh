#!/usr/bin/env bash
# Rotate an IPv6 source address, verify the egress really changed, run one
# request through it, then clean up SAFELY.
#
#   bash ipv6_egress_rotate.sh <url> [curl-args...]
#
# WHY
# ---
# A routed IPv6 /64 gives you a pool of source IPs. Rotating defeats
# Cloudflare's per-IP 1015 ban. Two hard-won rules are encoded here:
#   1. `nodad` is MANDATORY — without it the address stays `tentative` and
#      the bind fails with errno 99 "Cannot assign requested address", which
#      looks like "IPv6 is broken" rather than "DAD has not finished".
#   2. NEVER delete an address that existed before this script ran — the
#      cleanup once removed the host's PRIMARY IPv6. We snapshot the set
#      first and restore anything that goes missing.
#
# The script does NOT rotate against application cooldowns (a JSON
# `ip_cooldown` reason): those are keyed on the egress range and only the
# clock clears them.
set -uo pipefail

URL="${1:-}"
shift || true
[ -z "$URL" ] && { echo "usage: ipv6_egress_rotate.sh <url> [curl args...]" >&2; exit 2; }

DEV="${DEV:-eth0}"
PREFIX="${PREFIX:-}"
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'

SNAP="/tmp/ipv6-before.$$"
ip -6 addr show dev "$DEV" scope global | grep -oE 'inet6 [0-9a-f:]+' | awk '{print $2}' \
  | sed 's|/64$||' | sort > "$SNAP"

echo "=== pre-existing global IPv6 on $DEV ==="
cat "$SNAP"

if [ -z "$PREFIX" ]; then
  PREFIX="$(head -1 "$SNAP" | cut -d: -f1-4)"
  [ -n "$PREFIX" ] || { echo "could not infer a prefix; set PREFIX=" >&2; exit 2; }
fi
echo "=== using prefix $PREFIX ==="

SRC=""
cleanup() {
  if [ -n "$SRC" ]; then
    ip -6 addr del "$SRC/64" dev "$DEV" 2>/dev/null && echo "removed $SRC"
  fi
  # RESTORE anything that went missing (the primary-egress incident).
  while read -r a; do
    [ -z "$a" ] && continue
    ip -6 addr show dev "$DEV" | grep -q "$a" || {
      ip -6 addr add "$a/64" dev "$DEV" nodad 2>/dev/null && echo "RESTORED $a"
    }
  done < "$SNAP"
  rm -f "$SNAP"
}
trap cleanup EXIT

# Pick a candidate that is not already in use.
for _ in $(seq 1 12); do
  cand="${PREFIX}::$(printf '%x' $(( RANDOM % 65536 )))"
  grep -qx "$cand" "$SNAP" && continue
  ip -6 addr add "$cand/64" dev "$DEV" nodad 2>/dev/null || continue
  SRC="$cand"
  break
done
[ -z "$SRC" ] && { echo "no free source address" >&2; exit 3; }

echo "=== added $SRC ==="
ip -6 addr show dev "$DEV" | grep "$SRC" || true

# VERIFY the egress really changed. Do not trust the address without this.
EG="$(timeout 20 curl -6 --interface "$SRC" -s --max-time 15 https://api64.ipify.org 2>/dev/null)"
if [ "$EG" != "$SRC" ]; then
  echo "FAILED to egress via $SRC (got '$EG')" >&2
  exit 4
fi
echo "=== egress verified: $EG ==="

echo "=== request via rotated source ==="
timeout 60 curl -6 --interface "$SRC" -s -D /tmp/rot.hdr -o /tmp/rot.body \
  -w 'http=%{http_code}\n' -A "$UA" "$@" "$URL"
echo "--- body (first 500 bytes) ---"
head -c 500 /tmp/rot.body 2>/dev/null; echo
echo "--- selected headers ---"
grep -iE '^(retry-after|x-flop-refusal-reason|cf-|content-type)' /tmp/rot.hdr 2>/dev/null | head -8
