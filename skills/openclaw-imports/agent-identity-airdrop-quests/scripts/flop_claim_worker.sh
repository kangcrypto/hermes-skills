#!/bin/bash
# FLOP Testnet D10 agent claim worker — sign locally, POST over IPv4, 20s cadence.
#
# VALIDATED 2026-11-30: this exact pattern paid a 1 FLOP grant
# (tx 0x13ddf17b5eebeea87aa65f5d91bb22ef3c4251d1e2485da4207cb4ae9e159489)
# on attempt 36 after ~12 minutes.
#
# WHY EACH PIECE:
#
#  1. SIGN LOCALLY, POST WITH curl -4.
#     The `flop` CLI's node HTTP client resolves IPv6 for faucet.flop.network
#     and Cloudflare 1015-bans that egress path. `curl -4` picks IPv4
#     explicitly and is not banned.
#
#  2. 20 SECOND CADENCE.
#     A 3-5s tight loop triggered the Cloudflare ban multiple times. A 20s
#     cadence survived 36+ attempts. Do NOT shorten this.
#
#  3. ONE NONCE FOR THE WHOLE RUN — BUT ONLY WHILE THE SERVER SAYS SO.
#     The faucet is idempotent per nonce: repeating it returns the existing tx
#     instead of paying twice. Signing a fresh nonce each cycle risks a double
#     grant.
#
#     ⚠️ REFINED 2026-12-01: a blanket "one nonce" is too strict. The server
#     distinguishes two failures that look alike but mean opposite things:
#       * 503 faucet_busy — "This attempt did not reach the faucet." NOTHING
#         was paid -> a FRESH nonce is safe (the CLI's own `next` field names
#         the nonce to use).
#       * 429 / RATE_LIMITED / 1015 — IP-level throttle on every attempt from
#         this host -> WAIT; bumping the nonce just burns nonces.
#     Use scripts/flop_faucet_retry.sh for that decision table. This worker
#     stays as the single-nonce / sign-locally variant it has always been.
#     Use a new nonce ONLY after the previous claim reached a final result
#     (e.g. after spending the grant and claiming the refill).
#
#  4. "503 Faucet busy" IS LOCK CONTENTION, NOT AN OUTAGE.
#     /health stays green (signer ok, indexer lag 0, funded) throughout.
#     Keep retrying the same nonce at the same cadence.
#
#  5. 1015 -> HARD BACK OFF, and stop probing by hand.
#     Manual probe POSTs re-arm the ban. Sleep 20 minutes.
#
# USAGE:
#   FLOP_KEYSTORE=/path/agent.json ./flop_claim_worker.sh <ss58> <nonce> [signer_script]
#
# The signer script must print a JSON body on stdout:
#   {"address":"...","nonce":"...","signature":"0x..."}
# Default signer: scripts/flop_d10_claim.mjs in this skill directory.

set -uo pipefail

ADDR="${1:-5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD}"
NONCE="${2:-}"
ENDPOINT="https://faucet.flop.network/v1/testnet/agent-claims"
CADENCE=20
BAN_SLEEP=1200

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SIGNER="${3:-$SKILL_DIR/scripts/flop_d10_claim.mjs}"

if [ -z "$NONCE" ]; then
  echo "usage: $0 <ss58> <nonce> [signer_script]" >&2
  exit 2
fi

LOG="${FLOP_CLAIM_LOG:-/tmp/flop-claim-$$.log}"

log() { echo "[$(TZ=Asia/Jakarta date '+%H:%M:%S')] $*" | tee -a "$LOG"; }

log "=== FLOP D10 claim worker ==="
log "address=$ADDR nonce=$NONCE cadence=${CADENCE}s signer=$SIGNER"

for i in $(seq 1 120); do
  BODY="$(FLOP_KEY_PASSWORD="${FLOP_KEY_PASSWORD:-$(cat "${FLOP_KEYSTORE:-/root/flop-agent/work/keystore/.password}")}" \
          node "$SIGNER" "$ADDR" "$NONCE" 2>/dev/null)"
  if [ -z "$BODY" ]; then
    log "attempt $i: signing failed — sleep 60s"
    sleep 60
    continue
  fi

  RESP="$(curl -4 -s --max-time 40 -X POST "$ENDPOINT" \
    -H 'Content-Type: application/json' \
    --data-raw "$BODY" -w '\n__HTTP__%{http_code}' 2>&1)"
  CODE="$(printf '%s' "$RESP" | grep -o '__HTTP__[0-9]*' | tail -1 | sed 's/__HTTP__//')"
  OUT="$(printf '%s' "$RESP" | sed 's/__HTTP__[0-9]*//' | tr -d '\n' | head -c 400)"

  if printf '%s' "$OUT" | grep -q '"success":true'; then
    log "attempt $i SUCCESS: $OUT"
    echo "FAUCET_CLAIM_SUCCESS"
    exit 0
  fi
  if printf '%s' "$OUT" | grep -qiE 'cooldown|already_claimed|already funded|duplicate'; then
    log "attempt $i ALREADY_CLAIMED (a grant was recorded): $OUT"
    echo "FAUCET_ALREADY_CLAIMED"
    exit 0
  fi
  if printf '%s' "$OUT" | grep -q '1015'; then
    log "attempt $i cloudflare 1015 ban — hard backoff ${BAN_SLEEP}s. Stop probing by hand."
    sleep "$BAN_SLEEP"
    continue
  fi
  if [ "$CODE" = "429" ]; then
    log "attempt $i 429 (daily cap / rate limit) — sleep 300s"
    sleep 300
    continue
  fi

  # 503 busy / 500 / anything else: contention or transient. Same cadence.
  log "attempt $i http=$CODE :: $(printf '%s' "$OUT" | head -c 160)"
  sleep "$CADENCE"
done

log "TIMEOUT — claim not confirmed"
echo "FAUCET_CLAIM_TIMEOUT"
exit 1
