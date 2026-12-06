#!/usr/bin/env bash
# FLOP Testnet voucher monitor — a re-runnable probe of every infrastructure
# blocker that prevents a wallet-paid inference (and therefore the agent
# voucher). Use it to decide whether to retry, or to keep waiting.
#
# Usage:
#   bash flop_voucher_monitor.sh [address]
#   bash flop_voucher_monitor.sh | tee /tmp/flop-monitor.log
#
# Exit code is always 0 so it can be driven from cron. Compare the output
# against the previous run: only act when a line CHANGES.
set -uo pipefail

ADDR="${1:-5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD}"
TS="${FLOP_EXPLORER:-https://testnet.flopscan.io}"
GW="${FLOP_GATEWAY:-https://gateway.testnet.flop.network}"
RPC="${FLOP_RPC:-https://testnet.flop.network}"
WORKDIR="${FLOP_WORKDIR:-/root/flop-agent/work}"

say() { printf '%s\n' "$*"; }
say "=== FLOP Testnet voucher monitor ($(date '+%F %H:%M %Z')) ==="

# 1) session-offer index (the big one: devnet has it, Testnet does not)
code=$(curl -s -o /tmp/mon_offers.json -w '%{http_code}' --max-time 20 \
  "$TS/api/session-offers?limit=3" 2>/dev/null || echo 000)
rows=$(python3 - <<'PY' 2>/dev/null || echo 0
import json
try:
    print(len(json.load(open('/tmp/mon_offers.json')).get('data', [])))
except Exception:
    print(0)
PY
)
say "1) offer index      : HTTP $code  rows=$rows"

# 2) gateway x402 direct wallet settlement
code=$(curl -s -o /tmp/mon_x402.json -w '%{http_code}' --max-time 25 \
  -X POST "$GW/api/v1/chat/completions" -H 'Content-Type: application/json' \
  -d '{"model":"qwen/qwen3-14b","messages":[{"role":"user","content":"hi"}],"max_tokens":5}' 2>/dev/null || echo 000)
disabled=$(grep -ci "payment-proof settlement is not enabled" /tmp/mon_x402.json 2>/dev/null || echo 0)
say "2) x402 direct      : HTTP $code  disabled_msg=$disabled"

# 3) EconomicCritical TEE profiles (needed for `flop chat --tee-requirements`)
att=""
if [ -d "$WORKDIR/node_modules/@polkadot/api" ]; then
  att=$(cd "$WORKDIR" && timeout 90 node -e '
const {ApiPromise,HttpProvider}=require("@polkadot/api");
(async()=>{const a=await ApiPromise.create({provider:new HttpProvider(process.argv[1],30000),noInitWarn:true});
await a.isReady;const e=await a.query.attest.profiles.entries();
const ec=e.filter(([,v])=>/EconomicCritical/.test(JSON.stringify(v.toHuman?v.toHuman():v)));
console.log("profiles="+e.length+" economicCritical="+ec.length);await a.disconnect();})();
' "$RPC" 2>/dev/null | grep -o 'profiles=[0-9]* economicCritical=[0-9]*' | head -1)
fi
say "3) TEE profiles     : ${att:-probe-skipped}"

# 4) spend / settlement state (the thing the voucher actually depends on)
out=$(curl -s --max-time 20 "$TS/api/accounts/$ADDR/inference-spend" 2>/dev/null || echo '{}')
say "4) inference-spend  : $(printf '%s' "$out" | tr -d '\n' | head -c 220)"

# 5) wallet balance (explorer balance field is a known-lying '0'; the CLI is truth)
if [ -x "$WORKDIR/node_modules/.bin/flop" ]; then
  bal=$(cd "$WORKDIR" && FLOP_KEY_PASSWORD="$(cat keystore/.password 2>/dev/null)" timeout 90 \
    ./node_modules/.bin/flop --network testnet --rpc "$RPC" --rpc-timeout 60000 \
    --keystore keystore/agent.json --password-env FLOP_KEY_PASSWORD balance "$ADDR" 2>/dev/null \
    | awk '/total/{print $2; exit}')
else
  bal="cli-missing"
fi
say "5) wallet total     : ${bal:-unknown} planck"

# 6) faucet health
fs=$(curl -s --max-time 15 "https://faucet.flop.network/health" 2>/dev/null || echo '{}')
say "6) faucet health    : $(printf '%s' "$fs" | python3 -c 'import sys,json
try:
    d=json.load(sys.stdin); print("status="+str(d.get("status"))+" live="+str(d.get("live"))+" ready="+str(d.get("ready")))
except Exception:
    print("unreachable")' 2>/dev/null)"

# 7) voucher registry
v=$(curl -s --max-time 20 "$TS/api/accounts/$ADDR/inference-spend" 2>/dev/null || echo '{}')
say "7) settled channels : $(printf '%s' "$v" | python3 -c 'import sys,json
try:
    print(json.load(sys.stdin).get("settledChannels"))
except Exception:
    print("?")' 2>/dev/null)"

say "--- done ---"
