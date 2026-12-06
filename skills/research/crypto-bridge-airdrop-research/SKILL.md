---
name: crypto-airdrop-bridge-research
description: Research crypto bridge protocols for airdrop opportunities - verifies token status before presenting
trigger: bridge protocol airdrop research, cross-chain token potential, no-token bridges
---
# Crypto Bridge Airdrop Research Method

## Common Mistake
Research crypto bridges for airdrop hunting and listing "LayerZero" or "Wormhole" as "no token yet" - this is WRONG. Both already have tokens.

## Correct Approach

### Step 1: Always Verify Token Status FIRST
Before including any project in research, check CoinGecko API:
```bash
for name in "layerzero" "wormhole" "stargate" "synapse" "celer" "across-protocol" "router-protocol" "axelar"; do
  result=$(curl -s "https://api.coingecko.com/api/v3/coins/$name")
  sym=$(echo "$result" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('symbol','NO_TOKEN'))")
  if [ "$sym" != "NO_TOKEN" ]; then echo "HAS_TOKEN: $name ($sym)"; else echo "NO_TOKEN: $name"; fi
done
```

### Step 2: Projects with Tokens (Skip for airdrop)
- LayerZero → **ZRO** ($283M mc)
- Wormhole → **W** (check)
- Stargate → **STG**
- Across → **ACX**
- Chainflip → **FLIP**
- Router → **ROUTER**
- Axelar → **AXL**
- Celer → **CELR**
- Synapse → **SYN**
- Hyperlane → **HYPER**
- Bifrost → **BFC**
- Renzo → **REZ**
- Biconomy → **BICO**
- Nolus → **NLS**
- Kava → **KAVA**

### Step 3: Genuine No-Token Bridges (as of June 2025)
- **Wormhole** - $225M+ funding, $1B+ TVL, but actually HAS token (verify current status)
- **Meson** - cross-chain bridge, no token yet, growing usage
- **Rhino.fi** - multi-chain aggregator, no token yet

### Step 4: Check CoinGecko for "meson" and other candidates
```bash
curl -s "https://api.coingecko.com/api/v3/coins/meson" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('symbol','NO_TOKEN'))"
```

## Key Principle
**Never assume** - even well-known projects like LayerZero were rumored to have no token for years, but ZRO exists. Always verify via API before presenting findings.

## Verification Priority
1. CoinGecko API (fast, reliable for listed tokens)
2. Project docs / announcements
3. Dune Analytics / on-chain data (for actual token mints)

## Common Categories to Check
- Cross-chain bridges
- Bridge aggregators (LI.FI, Socket, Rango, etc.)
- Intent-based protocols
- L2 bridges (Arbitrum, Base, Optimism official bridges)
- BTC L2 bridges (Stacks, etc.)