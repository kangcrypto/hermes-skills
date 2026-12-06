#!/usr/bin/env bash
# Probe the FLOP Testnet REST gateway and the official CLI surface in one shot.
#
# WHY THIS EXISTS: the gateway's OpenAPI spec and the CLI's --help list reveal
# the vendor's intended workflows. Before hand-driving a vendored SDK to
# emulate a command, run this and check whether that command already exists.
#
# Usage:  ./flop_gateway_probe.sh [network]      # network: testnet (default) | devnet
#
# Read-only. Touches no credentials, spends nothing.

set -uo pipefail

NET="${1:-testnet}"
case "$NET" in
  testnet) GW="https://gateway.testnet.flop.network"; RPC="https://testnet.flop.network"; FAUCET="https://faucet.flop.network" ;;
  devnet)  GW="https://gateway.devnet.flop.network";  RPC="https://rpc.devnet.flop.network";  FAUCET="https://faucet.devnet.flop.network" ;;
  *) echo "usage: $0 [testnet|devnet]" >&2; exit 2 ;;
esac

hr() { printf '\n%s\n' "────────────────────────────────────────────────────────────"; }

hr; echo "### GATEWAY ROOT  $GW"
curl -4 -s --max-time 30 "$GW/" | head -c 900; echo

hr; echo "### GATEWAY HEALTH"
curl -4 -s --max-time 30 "$GW/health" | head -c 700; echo

hr; echo "### ROUTE AVAILABILITY (what actually answers on $NET)"
for p in \
  "/v1/models" \
  "/v1/models/capabilities" \
  "/enroll/wallet/offer?purpose=hermes-tools-v1" \
  "/enroll/wallet/challenge?address=5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD" \
  "/keys/me" \
  "/connect/options" ; do
  code=$(curl -4 -s -o /dev/null -w '%{http_code}' --max-time 25 "$GW$p")
  note=""
  case "$code" in
    404) note="  (devnet-only / not mounted)" ;;
    200) note="  (LIVE)" ;;
    402) note="  (live, needs auth)" ;;
  esac
  printf '  %-3s  %s%s\n' "$code" "$p" "$note"
done

hr; echo "### REGISTERED MODELS + PRICING"
curl -4 -s --max-time 30 "$GW/v1/models" | python3 -c '
import sys, json
try:
    d = json.load(sys.stdin)
except Exception as e:
    print("  parse failed:", e); sys.exit(0)
data = d.get("data", [])
print("  total:", len(data))
for m in data:
    pr = {k: v for k, v in (m.get("pricing") or {}).items() if v not in ("0", 0, None)}
    price = "FREE" if not pr else pr
    tools  = "tools" if "tools" in (m.get("supported_parameters") or []) else ""
    print(f"    {m.get(\"id\"):40} ctx={m.get(\"context_length\")} price={price} {tools}")
' 2>/dev/null || echo "  (models fetch failed)"

hr; echo "### x402 CHALLENGE on /v1/chat/completions (no key)"
curl -4 -s -D /tmp/_gh -o /tmp/_gb --max-time 40 -X POST "$GW/v1/chat/completions" \
  -H 'content-type: application/json' \
  -d '{"model":"qwen/qwen3-8b","messages":[{"role":"user","content":"hi"}],"max_tokens":20}' -w '  HTTP %{http_code}\n'
grep -iE '^(x-payment|www-authenticate|retry-after)' /tmp/_gh | sed 's/^/  /'
head -c 400 /tmp/_gb | sed 's/^/  /'; echo
grep -qi 'not enabled' /tmp/_gb && \
  echo "  → x402 DIRECT SETTLEMENT IS OFF on $NET. Use the direct wallet lane, not x402."

hr; echo "### FAUCET LIMITS  $FAUCET"
curl -4 -s --max-time 30 "$FAUCET/limits" | python3 -c '
import sys, json
try:
    f = json.load(sys.stdin)["faucet"]
except Exception as e:
    print("  (faucet unreachable — 502/1015 is transient, do not panic)"); sys.exit(0)
print("  status        :", f.get("status"))
print("  pendingGrants :", f.get("pendingGrants"), "(high = a queue, not an outage)")
a = f.get("agent") or {}
print("  agent grant   :", a.get("grantFlop"), "FLOP   refill:", a.get("refillFlop"),
      " rolling24hCap:", a.get("rolling24HourCapFlop"))
print("  rolloverRequiresSpend:", a.get("rolloverRequiresSpend"), "(refill needs a prior SPEND)")
pc = f.get("perClient") or {}
print("  perClient     : ipGrantsPerDay", pc.get("ipGrantsPerDay"),
      " ipCooldownSeconds", pc.get("ipCooldownSeconds"))
lk = f.get("linked") or {}
print("  linked tier   : baseFlop", lk.get("baseFlop"), " cap", lk.get("perGrantCapFlop"),
      " identityCooldownSeconds", lk.get("identityCooldownSeconds"))
print("  linkedClaims  :", f.get("linkedClaims"), "(null = needs a REGISTERED agent identity)")
' 2>/dev/null || echo "  (limits parse failed)"

hr; echo "### OFFICIAL CLI COMMANDS (the map of intended workflows)"
CLI="${CLI:-flop}"
if command -v "$CLI" >/dev/null 2>&1; then
  "$CLI" --help 2>/dev/null | grep -E '^  [a-z]' | sed 's/^/  /'
else
  echo "  (flop CLI not on PATH — set CLI=/path/to/flop)"
fi

hr; echo "### AGENT-LANE DRY RUN (spend-free validation of the plan)"
if command -v "$CLI" >/dev/null 2>&1; then
  "$CLI" --network "$NET" --rpc "$RPC" --rpc-timeout 120000 \
    hermes direct --miner 5CwogsYoTNXVcj1qSVEuDqDTXeXo7K3QHTaGDpg3RjdFghPn \
    --endpoint https://edge-06.f.tensormesh.app --model qwen/qwen3-8b \
    --max-flop 0.75 --budget-flop 0.8 --state /tmp/flop-probe-state \
    --dry-run --json 2>/dev/null | sed 's/^/  /'
fi

hr; echo "done — network=$NET"
