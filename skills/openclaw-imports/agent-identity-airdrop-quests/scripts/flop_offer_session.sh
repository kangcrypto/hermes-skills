#!/usr/bin/env bash
# FLOP Testnet — OFFER-LANE paid session to a DUST-floor miner, then verify.
#
# WHY THIS EXISTS (validated 2026-12-02, VOUCHER MINTED):
#   * The offer lane (`openChannelWithProfiledOffer`) is the ONLY lane where a
#     miner ACKs — `--via force` sends enclaveKey 0x00..00 which the miner
#     cannot verify, so it never acks and the channel sits in pendingAck.
#   * A DUST-floor miner (minEscrow = 2e-8 FLOP, e.g. t-miner.husonode.xyz)
#     serves a channel with only 0.05 FLOP of escrow. The 0.75/0.9 FLOP floors
#     everyone quotes are PER-MINER POLICY, not a chain property.
#   * A cooperative settle on that channel mints an Agent voucher
#     (assets.Issued + ledger.Issued in the settle's own events).
#
# USAGE:
#   MINER=5CRyinwgvwQ93bLPuYWKEvh8E2BPxcv2DBv6q9EgrR6Cuibd \
#   ENDPOINT=https://t-miner.husonode.xyz \
#   MODEL=qwen/qwen3-4b MAX_FLOP_RAW=50000000000000000 \
#   FLOP_KEY_PASSWORD=... bash flop_offer_session.sh
#
# Requires offer-session.mjs next to this script (the SDK driver that keeps the
# session seed, reconciles the timed-out open, drives the turn and settles).
set -uo pipefail

cd "$(dirname "$0")"

MINER="${MINER:-5CRyinwgvwQ93bLPuYWKEvh8E2BPxcv2DBv6q9EgrR6Cuibd}"
ENDPOINT="${ENDPOINT:-https://t-miner.husonode.xyz}"
MODEL="${MODEL:-qwen/qwen3-4b}"
MAX_FLOP_RAW="${MAX_FLOP_RAW:-50000000000000000}"   # 0.05 FLOP
PROMPT="${PROMPT:-Say hello in five words. /no_think}"
MAX_TOKENS="${MAX_TOKENS:-600}"
ROUNDS="${ROUNDS:-4}"

export FLOP_KEY_PASSWORD="${FLOP_KEY_PASSWORD:-$(cat keystore/.password)}"
export FLOP_RPC_TIMEOUT_MS="${FLOP_RPC_TIMEOUT_MS:-180000}"

echo "miner=$MINER endpoint=$ENDPOINT model=$MODEL escrow=$MAX_FLOP_RAW"

MINER="$MINER" ENDPOINT="$ENDPOINT" MODEL="$MODEL" \
MAX_FLOP_RAW="$MAX_FLOP_RAW" PROMPT="$PROMPT" MAX_TOKENS="$MAX_TOKENS" ROUNDS="$ROUNDS" \
  timeout 900 node offer-session.mjs
rc=$?

echo "--- session driver exit=$rc ---"
[ -f last-session-result.json ] && cat last-session-result.json | head -c 800
echo
exit $rc
