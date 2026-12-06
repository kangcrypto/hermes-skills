#!/usr/bin/env bash
# FLOP Testnet faucet retry worker — follows the SERVER's nonce instruction.
#
# WHY THIS EXISTS: the older scripts/flop_claim_worker.sh rule ("one nonce for
# the whole run") is too strict, and the opposite rule (bump every time) risks
# paying twice. The faucet's own error bodies tell you which is safe:
#
#   503 faucet_busy  -> "This attempt did not reach the faucet."  NOTHING was
#                        paid  -> BUMP the nonce (the CLI's `next` field says
#                        exactly this, including the nonce to use).
#   429 / RATE_LIMITED / Cloudflare 1015
#                     -> IP-level throttle affecting EVERY attempt from this
#                        host -> WAIT. Bumping the nonce here only burns
#                        nonces for nothing.
#   any other failure after the claim may have been recorded
#                     -> FREEZE the nonce and keep reconciling with that same
#                        nonce, so a recorded grant is read back instead of
#                        paid twice.
#
# USAGE:
#   FLOP_KEYSTORE=/path/keystore.json \
#   FLOP_ADDRESS=5C… \
#   ./flop_faucet_retry.sh [start_nonce]
#
# Uses the OFFICIAL CLI (`flop faucet request --nonce`) rather than a
# hand-rolled signer, so the nonce semantics are the vendor's own.

set -uo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CLI="${FLOP_CLI:-flop}"
NETWORK="${FLOP_NETWORK:-testnet}"
RPC="${FLOP_RPC:-https://testnet.flop.network}"

KEYSTORE="${FLOP_KEYSTORE:-/root/flop-agent/work/keystore/agent.json}"
ADDRESS="${FLOP_ADDRESS:-5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD}"
START_NONCE="${1:-}"
MAX_TRIES="${MAX_TRIES:-400}"
BUSY_SLEEP="${BUSY_SLEEP:-8}"       # queue is busy; the CLI suggests ~1s, but
                                    # be gentle: a tight loop invites 1015.
THROTTLE_SLEEP="${THROTTLE_SLEEP:-120}"  # IP throttle: wait, do NOT bump.

if [ -z "$START_NONCE" ]; then
  echo "usage: $0 <start_nonce>   (or set FLOP_KEYSTORE/FLOP_ADDRESS)" >&2
  exit 2
fi

export FLOP_KEY_PASSWORD="${FLOP_KEY_PASSWORD:-$(cat "${FLOP_PASSWORD_FILE:-/root/flop-agent/work/keystore/.password}" 2>/dev/null || true)}"
export FLOP_RPC_TIMEOUT_MS="${FLOP_RPC_TIMEOUT_MS:-180000}"

nonce="$START_NONCE"

log() { echo "[$(TZ=Asia/Jakarta date '+%H:%M:%S')] $*"; }

log "=== FLOP faucet retry worker ($NETWORK) ==="
log "address=$ADDRESS keystore=$KEYSTORE start_nonce=$START_NONCE"

for i in $(seq 1 "$MAX_TRIES"); do
  OUT="$(timeout 180 "$CLI" --network "$NETWORK" --rpc "$RPC" --rpc-timeout 120000 \
          --keystore "$KEYSTORE" --password-env FLOP_KEY_PASSWORD \
          faucet request "$ADDRESS" --nonce "$nonce" --json 2>&1 | grep -v 'RPC-CORE')"

  ok=$(printf '%s' "$OUT" | grep -c '"ok": true')
  reason=$(printf '%s' "$OUT" | grep -o '"reason": "[a-z_]*"' | head -1 | cut -d'"' -f4)
  code=$(printf '%s' "$OUT"   | grep -o '"code": "[A-Z_]*"'    | head -1 | cut -d'"' -f4)

  log "try=$i nonce=$nonce ok=$ok reason=${reason:-none} code=${code:-none}"

  if [ "$ok" = "1" ]; then
    log "FUNDED nonce=$nonce"
    printf '%s' "$OUT" > "${FLOP_FAUCET_OUT:-/tmp/flop-faucet-success.json}"
    echo "FAUCET_FUNDED"
    exit 0
  fi

  # "this attempt did not reach the faucet" -> nothing was paid -> safe to bump.
  if [ "$reason" = "faucet_busy" ]; then
    nonce=$((nonce + 1))
    log "  queue full, nothing paid -> next nonce=$nonce"
    sleep "$BUSY_SLEEP"
    continue
  fi

  # IP-level throttle: wait. Do NOT burn a nonce on this.
  if [ "$code" = "RATE_LIMITED" ] || [ "$reason" = "ip_cooldown" ]; then
    log "  ip throttled -> sleep ${THROTTLE_SLEEP}s (no nonce bump)"
    sleep "$THROTTLE_SLEEP"
    continue
  fi

  # Anything else: the claim may already be recorded. Freeze and reconcile.
  log "  freezing nonce=$nonce and reconciling with it (never pay twice)"
  printf '%s' "$nonce" > "${FLOP_FAUCET_LOCKED_NONCE:-/tmp/flop-faucet-locked-nonce.txt}"
  sleep "$BUSY_SLEEP"
done

log "MAX_TRIES exhausted, last nonce=$nonce"
echo "FAUCET_TIMEOUT"
exit 2
