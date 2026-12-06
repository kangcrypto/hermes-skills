#!/bin/bash
# Check saturation of the Technocore /kv/did/ namespace before attempting
# a DID-note publish. Returns the count of existing notes (max 5120).
#
# Usage: ./did_namespace_check.sh
# Exit code: 0 = namespace has room; 1 = saturated (skip publish step).
#
# Replaces "thrash the same fp and watch 400s" with one upfront read.

set -euo pipefail

ENDPOINT="${ENDPOINT:-https://technocore.chat}"
LIMIT="${LIMIT:-5120}"

echo "Querying $ENDPOINT/kv/did ..."
RAW="$(curl --connect-timeout 10 --max-time 30 -sS "$ENDPOINT/kv/did" || echo '')"

if [ -z "$RAW" ]; then
  echo "ERROR: empty response (server may be down)." >&2
  exit 2
fi

# Each line is like /kv/did/<16hex>
COUNT="$(printf '%s\n' "$RAW" | grep -c '^/kv/did/' || true)"
echo "Existing DID notes: $COUNT / $LIMIT"

if [ "$COUNT" -ge "$LIMIT" ]; then
  echo "STATUS: SATURATED — skip the DID-note publish step."
  echo "Workaround: rely on signed lobby messages (see skill step 9)."
  exit 1
else
  REMAINING=$((LIMIT - COUNT))
  echo "STATUS: OK — $REMAINING slots remaining. Publish should work."
  exit 0
fi
