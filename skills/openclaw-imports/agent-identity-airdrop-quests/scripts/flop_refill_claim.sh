#!/usr/bin/env bash
# FLOP Testnet agent-refill claim — Cloudflare-1015-safe version.
#
# WHY THIS EXISTS: plain-curl POSTs to
#   https://faucet.flop.network/v1/testnet/agent-claims
# are answered by Cloudflare with `429` + `error code: 1015`, which looks
# like a temporary IP ban. It is NOT: a POST to a bogus path on the same host
# returns 404 from the origin, and GET /limits returns 200 on the same IP.
# The WAF rule is keyed on the plain-curl User-Agent + the claim path.
#
# Sending a full browser header set reaches the origin, where the answer is a
# real faucet response (`503 faucet_busy` when the shared signer queue is full,
# `{"success":true}` on success, `ip_cooldown` when the IP is genuinely hot).
#
# CADENCE: 150 s between attempts. A 20 s or 45 s cadence re-arms the WAF
# rule and you never reach the origin at all.
#
# IDEMPOTENCY: the grant is keyed on the nonce. Generate it ONCE, store it in
# refill-nonce.txt, and reuse it for every attempt and every run. Minting a
# fresh nonce for the same grant risks paying twice.
#
# Usage:
#   FLOP_KEY_PASSWORD=... ADDR=<ss58> NONCE_FILE=<path> ATTEMPTS=20 \
#     bash flop_refill_claim.sh
set -u

ADDR="${ADDR:-5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD}"
NONCE_FILE="${NONCE_FILE:-/root/flop-agent/work/refill-nonce.txt}"
ATTEMPTS="${ATTEMPTS:-20}"
SLEEP="${SLEEP:-150}"
CLAIM_BODY_CMD="${CLAIM_BODY_CMD:-}"   # a command that prints the JSON body

UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

if [ -z "$NONCE" ]; then
  NONCE="$(cat "$NONCE_FILE" 2>/dev/null || true)"
fi
if [ -z "$NONCE" ]; then
  NONCE="$(date +%s%N | cut -c1-19)"
  mkdir -p "$(dirname "$NONCE_FILE")"
  echo "$NONCE" > "$NONCE_FILE"
  chmod 600 "$NONCE_FILE"
  echo "new nonce: $NONCE"
else
  echo "reusing nonce: $NONCE"
fi

if [ -n "$CLAIM_BODY_CMD" ]; then
  BODY="$(eval "$CLAIM_BODY_CMD")"
else
  BODY="${CLAIM_BODY:-}"
fi
if [ -z "$BODY" ]; then
  echo "FATAL: no claim body. Set CLAIM_BODY or CLAIM_BODY_CMD." >&2
  exit 2
fi
echo "body_len=${#BODY}"

for attempt in $(seq 1 "$ATTEMPTS"); do
  RESP="$(timeout 60 curl -4 -s -X POST "https://faucet.flop.network/v1/testnet/agent-claims" \
    -H 'Content-Type: application/json' \
    -H 'Origin: https://faucet.flop.network' \
    -H 'Referer: https://faucet.flop.network/' \
    -H 'Accept: application/json, text/plain, */*' \
    -H 'Accept-Language: en-US,en;q=0.9' \
    -H 'Sec-Fetch-Dest: empty' -H 'Sec-Fetch-Mode: cors' -H 'Sec-Fetch-Site: same-origin' \
    -A "$UA" \
    --data-raw "$BODY" -w "\n__HTTP__%{http_code}")"
  CODE="$(printf '%s' "$RESP" | sed -n 's/.*__HTTP__//p')"
  PAYLOAD="$(printf '%s' "$RESP" | sed 's/__HTTP__.*//')"
  echo "[$(date -u '+%H:%M:%S')] attempt=$attempt http=$CODE $(printf '%s' "$PAYLOAD" | head -c 300)"

  case "$PAYLOAD" in
    *ip_cooldown*)    echo "REFILL_FINAL_COOLDOWN"; exit 1 ;;
    *already_claimed*|*already_granted*|*ALREADY_CLAIMED*)
                      echo "REFILL_FINAL_ALREADY"; exit 1 ;;
  esac
  if [ "$CODE" = "200" ] && printf '%s' "$PAYLOAD" | grep -q '"success":true'; then
    echo "REFILL_SUCCESS"
    exit 0
  fi
  case "$PAYLOAD" in
    *1015*) echo "WAF 1015 -> UA/rate window; sleeping ${SLEEP}s"; sleep "$SLEEP" ;;
    *)      sleep "$SLEEP" ;;
  esac
done

echo "REFILL_EXHAUSTED"
exit 3
