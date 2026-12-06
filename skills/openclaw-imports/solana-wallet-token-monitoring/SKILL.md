---
name: solana-wallet-token-monitoring
description: >
  Monitor a Solana wallet's holdings and a specific token's price action,
  with optional periodic alerts to Telegram. Combines Helius DAS API
  (holdings + tx history + native SOL balance) with DexScreener (price,
  24h/1h change, volume, MC, liquidity, top pair). Use when Boss wants to
  track a position in a Solana token ("hold di wallet", "monitor token X",
  "kasih alert price", "berapa value portfolio"), check what tokens a
  wallet holds, or set up hourly/daily price alerts. Triggers: "hold token",
  "di wallet", "kasi alert", "per jam", "harga token", "monitor price",
  "berapa isinya", "cek wallet", "PORTFOLIO value", "hype 50", "exit
  strategy", "wait for cooldown". Boss is a trader — keep responses terse,
  action-oriented, Indonesian. Confirm wallet pubkey + token mint + alert
  cadence before setting up cron jobs.
---

# Solana Wallet & Token Monitoring

For Boss's "hold a token, get periodic updates" workflow. Combines two
data sources into one actionable view, optionally delivered on a cron.

## Data Sources

| Source | What it gives | Auth | When to use |
|---|---|---|---|
| **Helius DAS API** | All fungible tokens + native SOL balance for a wallet, with USD prices already attached | API key (free tier OK) | "What does this wallet hold?", portfolio value |
| **DexScreener** | Per-token: price, 1h/24h change, volume, FDV, MC, liquidity, top pair, socials | None (no key needed) | "What's the price of X?", "Which DEX is it on?" |
| **Helius tx history** | Recent transactions with type, fees, SOL movements | API key | "Where did my SOL go?", "Did the position close?" |

> **Important pitfall:** Boss's "wallet" can be a different pubkey than the
> one in `meridian/.env` (the DLMM bot wallet). When Boss says "wallet
> saya", ALWAYS confirm the pubkey — don't assume the bot's wallet is the
> same as the one Boss holds tokens in. The Meridian wallet `971Nn9...SCic`
> held the bot's LP capital; Boss's personal holds live in Phantom/HW
> wallets that you do NOT have keys to.

## Quick Wallet Check (no keys needed for viewing, just pubkey)

```python
# Save to /tmp first, then parse with strict=False — big JSON can have
# control chars that break json.loads()
import json, urllib.request, os
API_KEY = os.environ["HELIUS_API_KEY"]  # or hardcode if short-lived
PUBKEY  = "<boss-pubkey>"

# 1. Native SOL
r = urllib.request.urlopen(urllib.request.Request(
  "https://mainnet.helius-rpc.com/", method="POST",
  headers={"Content-Type":"application/json"},
  data=json.dumps({"jsonrpc":"2.0","id":"1",
    "method":"getBalance","params":[PUBKEY]}).encode()))
print("SOL:", json.loads(r.read())["result"]["value"]/1e9)

# 2. All fungible tokens (save to /tmp/ first!)
import subprocess
subprocess.run(["curl","-s","-X","POST",
  f"https://mainnet.helius-rpc.com/?api-key={API_KEY}",
  "-H","Content-Type: application/json",
  "-d", json.dumps({"jsonrpc":"2.0","id":"1",
    "method":"getAssetsByOwner",
    "params":{"ownerAddress":PUBKEY,
              "displayOptions":{"showFungible":True,"showNativeBalance":True},
              "page":1,"limit":100}}),
  "-o","/tmp/wallet.json"], check=True)
data = json.loads(open("/tmp/wallet.json").read(), strict=False)
```

> **Pitfall:** Calling `json.loads()` on a >20KB Helius response inline
> can hit "Invalid control character" errors because of how the JSON
> streamer is buffering. **Always save raw to `/tmp/wallet.json` first,
> then `open().read()` with `strict=False`.**

## Quick Price Check

```python
# No API key needed for DexScreener public endpoint
import json, urllib.request
MINT = "<token-mint>"
r = urllib.request.urlopen(urllib.request.Request(
  f"https://api.dexscreener.com/latest/dex/tokens/{MINT}",
  headers={"User-Agent":"Mozilla/5.0"}))  # UA helps avoid 403
data = json.loads(r.read())
pairs = sorted(data.get("pairs") or [],
               key=lambda p:(p.get("liquidity") or {}).get("usd",0),
               reverse=True)
top = pairs[0]
# top["priceUsd"], top["priceChange"]["h1"], top["priceChange"]["h24"],
# top["volume"]["h24"], top["fdv"], top["marketCap"], top["liquidity"]["usd"]
```

> **Pitfall:** DexScreener returns MANY pairs for a token (cross-DEX
> listings, fake/old pairs). Always sort by `liquidity.usd` desc and take
> the top one. A pump.fun token's "real" pair is usually the highest-liq
> one, often on `pumpswap` or `raydium`.

## Hourly/Daily Cron Alert Pattern

The reusable shape:

1. **Write a Python script** that fetches the data and prints a clean
   message to stdout. No LLM logic — just data + formatting.
2. **Save state** (last price) to `/tmp/<token>_state.json` so the
   script can compute delta from previous tick.
3. **Create a cron job** with `no_agent=False`, prompt tells the agent
   "run this script, take stdout, send as Telegram message, no extra
   commentary".

This keeps cron jobs **cheap and deterministic** — the LLM only formats,
never does the fetching. The script is the source of truth.

See `scripts/sol_token_alert.py` for a copy-paste template.

## Cron Job Wiring

```python
# Use the cronjob tool
cronjob(action="create",
  name="<TOKEN> Hourly Price Alert",
  schedule="every 1h",
  prompt="""Run `python3 /root/.hermes/scripts/sol_token_alert.py MINT=<mint>`.
  Take stdout verbatim and deliver to current chat. No commentary.""",
  deliver="origin",
  enabled_toolsets=["terminal"])
```

For multi-token / multi-wallet portfolios, build a single script that
fans out to N tokens and prints N lines.

## Boss's Terse Style — Match It

Boss uses Indonesian shorthand: "kasi alert aja", "per jam", "cl aja",
"di wallet saya". Skip:
- Long preambles ("Sure! Let me help you with that...")
- Re-explaining what the data is
- Over-formatting tables when one line is enough
- Apologizing for things that aren't errors

Match:
- Bullet output (Telegram-friendly, no tables)
- Emojis used sparingly (🚨 for alert, 📊 for normal, 💰 for money)
- One-line context after the data ("Hype note: target zone 50% dari peak")

## ⚠️ CRITICAL Pitfalls (read these before any cron setup)

### A. Don't default to a remembered token when the new request is ambiguous

If Boss says "alert price token X" and X is a common word ("HYPE",
"PUMP", "MOON", "TEST"), DO NOT assume the token from prior context
or memory. Solanamemes are full of clones. Always:
1. Search DexScreener for the ticker first
2. If >1 plausible candidate (different CAs, non-trivial liquidity),
   present a shortlist and let Boss pick
3. Only then create the cron job

**Bad pattern (2026-06-11):** Boss said "alert price token HYPE". I
defaulted to PATCHA from prior context, wrote the script, created a
cron job, then Boss had to correct me — wasted two iterations.

**Good pattern:** Search `?q=HYPE` on DexScreener, list top 3 by
liquidity with mint addresses, ask "which one?".

### B. Verify the wallet actually holds the token Boss claims

After confirming the mint, fetch the wallet's holdings via Helius
DAS. If the token is **not** in the wallet:
- Don't silently fall through to "price-only" monitoring
- Surface the discrepancy: "Wallet X has 0.096 SOL but no HYPE —
  token is held elsewhere?"
- Ask Boss for the correct wallet pubkey OR confirm price-only is OK

### C. Cron job name + script must stay in sync with the token

When the token changes (e.g. Boss corrects from PATCHA to HYPE
mid-session):
1. Rewrite the script with the new MINT
2. Update the cron job's `name` field too — don't leave a stale
   "PATCHA Hourly" job running a HYPE script
3. If a stale state file exists at `/tmp/<oldtoken>_state.json`,
   leave it (cheap, harmless) or delete it

### D. Multi-mint state files when monitoring several tokens

If you scale to >1 token, use per-mint state files to avoid the
delta-from-wrong-token bug:

```python
STATE = f"/tmp/sol_token_{MINT[:8]}_state.json"
```

Default `/tmp/sol_token_alert_state.json` is fine for one token
(the script template uses it). Switch to the per-mint form only
when fanning out.

## Reference Files

- `references/helius-quirks.md` — known Helius API quirks (large response
  control chars, rate limits, free tier caps, fallback to public RPC)
- `references/dexscreener-quirks.md` — pair sort order, Cloudflare 403 on
  the older `/latest/dex/pools` endpoint (must use `/tokens/` instead)
- `references/cron-alert-patterns.md` — the exact prompt + script shape
  for hourly price alerts, daily portfolio snapshots, and exit-zone
  triggers (e.g. "alert when RSI < 30" or "alert when price < X% of peak")
