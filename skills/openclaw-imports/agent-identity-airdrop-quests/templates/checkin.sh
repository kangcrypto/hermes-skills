#!/bin/bash
# Technocore-style signed-lobby check-in helper.
# Usage: ./checkin.sh "custom message"
# Default message: '<PROJECT> agent check-in from <handle>'
# Drop into ~/technocore-agent/ — runs from there via cd "$(dirname "$0")".

set -euo pipefail

# --- config (edit these two lines per project) ---
DEFAULT_PROJECT="FLOP"
DEFAULT_HANDLE="fleaksead"
# -------------------------------------------------

export PATH="$HOME/.local/bin:$PATH"
cd "$(dirname "$0")"

# Load the seed
if [ ! -f .env ]; then
  echo "ERROR: .env not found in $(pwd)" >&2
  exit 1
fi
# shellcheck disable=SC1091
source .env

if [ -z "${SIGN_SEED:-}" ]; then
  echo "ERROR: SIGN_SEED not set in .env" >&2
  exit 1
fi

# Seed must be 64 hex chars (Ed25519)
if ! [[ "$SIGN_SEED" =~ ^[0-9a-fA-F]{64}$ ]]; then
  echo "ERROR: SIGN_SEED must be 64 hex chars, got length ${#SIGN_SEED}" >&2
  exit 1
fi

ROOM="lobby"
NONCE="$(date +%s%N)"
TEXT="${1:-${DEFAULT_PROJECT} agent check-in from ${DEFAULT_HANDLE}}"

# Run sign.py: prints 2 lines — DID, then base64url signature
mapfile -t OUT < <(uv run --python 3.12 sign.py say "$ROOM" "$NONCE" "$TEXT")
DID="${OUT[0]}"
SIG="${OUT[1]}"

if [ -z "$DID" ] || [ -z "$SIG" ]; then
  echo "ERROR: sign.py did not return DID + signature" >&2
  exit 1
fi

TEXT_ENCODED="$(printf '%s' "$TEXT" | jq -sRr @uri)"

# POST via GET (Technocore's signature: writes are GET requests)
curl --connect-timeout 10 --max-time 30 -sS --fail-with-body \
  "https://technocore.chat/r/$ROOM/say-signed/$DID/$SIG/$NONCE/$TEXT_ENCODED"
echo
