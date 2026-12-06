#!/usr/bin/env python3
"""Solana token price alert — generic template.

Outputs a Telegram-friendly one-shot alert for a single SPL token.
Used by the cron job `sol-token-alert`. State (last price) lives in
/tmp/sol_token_alert_state.json so the script can compute delta.

Usage:
    python3 sol_token_alert.py MINT=<mint> [ALERT_DROP_PCT=5] [LABEL=<display>]

Env overrides:
    MINT                  — SPL token mint (required)
    ALERT_DROP_PCT        — threshold for 🚨 icon (default 5)
    LABEL                 — short label for the title row (default = mint[:6])
"""
import json, os, sys, urllib.request, urllib.error
from datetime import datetime

def env_or_arg(name, default=None):
    for tok in sys.argv[1:]:
        if tok.startswith(f"{name}="):
            return tok.split("=", 1)[1]
    return os.environ.get(name, default)

MINT = env_or_arg("MINT")
if not MINT:
    print("⚠️ sol_token_alert: MINT env/arg required", file=sys.stderr)
    sys.exit(1)

ALERT_DROP = float(env_or_arg("ALERT_DROP_PCT", "5"))
LABEL = env_or_arg("LABEL", MINT[:6] + "…" + MINT[-4:])
STATE = "/tmp/sol_token_alert_state.json"
LOG = "/tmp/sol_token_alert.log"

def fetch():
    """DexScreener top pair for MINT, sorted by liquidity desc."""
    try:
        req = urllib.request.Request(
            f"https://api.dexscreener.com/latest/dex/tokens/{MINT}",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        return None, f"DexScreener HTTP {e.code}"
    except Exception as e:
        return None, f"DexScreener error: {e}"
    pairs = data.get("pairs") or []
    if not pairs:
        return None, "no pairs on DexScreener"
    pairs.sort(key=lambda p: (p.get("liquidity") or {}).get("usd", 0), reverse=True)
    p = pairs[0]
    pc = p.get("priceChange") or {}
    vol = p.get("volume") or {}
    liq = p.get("liquidity") or {}
    return {
        "price": float(p.get("priceUsd", 0) or 0),
        "h1": float(pc.get("h1", 0) or 0),
        "h24": float(pc.get("h24", 0) or 0),
        "vol24": float(vol.get("h24", 0) or 0),
        "mc": float(p.get("marketCap", 0) or 0),
        "liq": float(liq.get("usd", 0) or 0),
        "dex": p.get("dexId", "?"),
        "pair": f"{p.get('baseToken',{}).get('symbol','?')}/{p.get('quoteToken',{}).get('symbol','?')}",
    }, None

def fmt(n, dec=2):
    s = f"{abs(n):.{dec}f}%"
    return ("+" if n >= 0 else "-") + s

def main():
    data, err = fetch()
    now = datetime.now()
    ts = now.strftime("%H:%M WIB")
    if err:
        line = f"⚠️ {LABEL} alert: {err}"
        print(line)
        with open(LOG, "a") as f:
            f.write(f"[{now}] ERR {err}\n")
        return

    prev = None
    if os.path.exists(STATE):
        try:
            prev = json.loads(open(STATE).read())
        except Exception:
            prev = None

    price = data["price"]
    delta_pct = 0.0
    if prev and prev.get("price"):
        delta_pct = (price - prev["price"]) / prev["price"] * 100

    icon = "🚨" if data["h1"] <= -ALERT_DROP else "📊"
    msg = (
        f"{icon} {LABEL} ({data['pair']}) @ {data['dex']}\n"
        f"💰 ${price:.10f}\n"
        f"   1h: {fmt(data['h1'])}  |  24h: {fmt(data['h24'])}\n"
        f"   Vol: ${data['vol24']:,.0f}  |  MC: ${data['mc']:,.0f}  |  Liq: ${data['liq']:,.0f}\n"
        f"   Mint: {MINT[:8]}…{MINT[-4:]}\n"
        f"⏰ {ts}"
    )
    print(msg)
    with open(LOG, "a") as f:
        f.write(f"[{now}]\n{msg}\n\n")
    with open(STATE, "w") as f:
        json.dump({"price": price, "ts": str(now), "label": LABEL}, f)

if __name__ == "__main__":
    main()
