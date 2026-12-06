# DexScreener API Quirks

## Endpoints

| Endpoint | Purpose |
|---|---|
| `GET https://api.dexscreener.com/latest/dex/tokens/{mint}` | **Use this.** Returns all pairs for a token. No key needed. |
| `GET https://api.dexscreener.com/latest/dex/pairs/{chain}/{pairAddress}` | Single pair lookup |
| `GET https://api.dexscreener.com/latest/dex/pools/{chain}` | **BLOCKED on this VPS** — Cloudflare 403 "Cannot GET /latest/dex/pools". Don't use. |

## Required headers

```python
urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
```

Without a User-Agent, DexScreener occasionally returns 403. A real
browser UA is enough.

## Pitfalls

### 1. Many pairs per token

A single SPL token often has many `pairs[]` entries:
- Real pool on `pumpswap` / `raydium` (the one Boss cares about)
- Old/dry pools with $0 liquidity
- Fake copies if the ticker is generic (e.g. "TEST")

**Always sort by `liquidity.usd` desc and take pairs[0].**

### 2. Token with no pairs yet

If a brand-new pump.fun token hasn't graduated (still on bonding curve),
DexScreener may not have it. Response is `{"pairs": null}` or empty
list — handle this with a friendly "no pairs" message, don't crash.

### 3. `priceChange` can be null

Some pairs return `{"h1": null, "h24": null}`. Coerce to 0 with
`float(x or 0)` before formatting.

### 4. Price precision

Micro-cap tokens (FDV < $100k) have prices like `$0.00002047`. Use
`{price:.10f}` for 10 decimals, not the default 6.

### 5. Generic tickers = many CLONES, not one token (the #1 Boss gotcha)

Common words like `HYPE`, `PUMP`, `MOON`, `TEST` are minted dozens
of times as memes. DexScreener returns **all of them**.

**Example (2026-06-11):** searching `?q=HYPE` returned 8+ Solana
tokens:
- `JAfR3p...PApo` — price $72, liq **$1.5B** (suspicious, almost
  certainly a fake/wrapper with manipulated liquidity)
- `98sMh...NMh5g` — price $55, liq $5.4M, vol 24h $19M (the one
  Boss actually held)
- 6 others ranging $24–$63 with varying liquidity

**Disambiguation recipe** when Boss gives a ticker (not a CA):

1. Search: `?q=<TICKER>` (DexScreener's `/dex/search` endpoint)
2. Filter to chain `solana` if multi-chain
3. Sort by **24h volume DESC** (not liquidity — fake wrappers can
   have inflated liquidity but no real volume)
4. List top 3 with **mint, price, liquidity, 24h volume**
5. Let Boss pick the CA — only then create the cron job

**Red flags that a ticker-match is a fake wrapper:**
- Liquidity ≫ FDV × 10 (e.g. $1.5B liq on a $20k MC token = fake)
- 1h/24h price change = exactly 0% (real pairs always move)
- Volume ≪ liquidity (no real trading)
- Token has no info/socials on DexScreener

If the pair Boss picks triggers 2+ of these, warn him before
setting up the alert.

### 6. Use `/dex/search` for ticker resolution, NOT `/dex/tokens/`

- `GET /latest/dex/search?q=<TICKER>` — partial match across all
  tokens. **Use this when you have a ticker and need to find the CA.**
- `GET /latest/dex/tokens/{mint}` — exact mint lookup. **Use this
  once you have the CA.**

## pump.fun token flow

Most of Boss's holds are pump.fun graduated tokens. The lifecycle:

1. **Bonding curve** (pump.fun) — only buyable on pump.fun UI, price
   marches up with buys. Not on DexScreener yet.
2. **Graduation** at ~$69k MC — liquidity migrates to `pumpswap` AMM.
3. **Listed on DexScreener** — now price tracks AMM + can be rugged.

So when monitoring a Boss hold, expect the top pair to be on
`pumpswap` (Raydium-based, but with the pump.fun label) or `raydium`
itself. Liquidity below $5k = high rug risk.
