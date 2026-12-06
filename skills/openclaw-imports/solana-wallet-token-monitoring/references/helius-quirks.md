# Helius API Quirks (Boss's VPS)

## Endpoints we use

| Endpoint | Purpose | Auth |
|---|---|---|
| `POST https://mainnet.helius-rpc.com/` (DAS `getAssetsByOwner`) | List all assets (tokens + NFTs) for a wallet | `?api-key=KEY` query param |
| `POST https://mainnet.helius-rpc.com/` (RPC `getBalance`) | Native SOL balance | `?api-key=KEY` |
| `GET https://api.helius.xyz/v0/addresses/{pubkey}/transactions` | Enhanced tx history with type/description/fee | `?api-key=KEY` |
| `GET https://api.helius.xyz/v0/addresses/{pubkey}/transaction-history` | **DEPRECATED** — returns 32603 "Method not found". Don't use. |

## Known pitfalls

### 1. `getAssetsByOwner` responses are LARGE (50–500KB)

If a wallet holds many NFTs (compressed cNFTs especially — JUP rewards,
pump.fun tickets, etc.), the response can be 200KB+ with embedded JSON
URIs and base64 image refs.

**Symptom:** `json.loads()` raises
`json.decoder.JSONDecodeError: Invalid control character at: line 1
column 20001`.

**Fix:** save raw to `/tmp/wallet.json` first, then parse with
`strict=False`:

```python
import subprocess, json
subprocess.run(["curl","-s","-X","POST",
  f"https://mainnet.helius-rpc.com/?api-key={KEY}",
  "-H","Content-Type: application/json",
  "-d", json.dumps({...}), "-o","/tmp/wallet.json"], check=True)
data = json.loads(open("/tmp/wallet.json").read(), strict=False)
```

### 2. The API key on this VPS is the same as in `meridian/.env`

`HELIUS_API_KEY=de3746...ea3` is the free-tier key the bot uses. Reuse
it — no separate provisioning needed.

**DO NOT** store the key in any committed file. Pass via env, or paste
inline in scripts under `/root/.hermes/scripts/` (gitignored).

### 3. Free tier caps

The free plan is ~50k credits/day. Each `getAssetsByOwner` is 1 call;
each tx-history page is 1 call. For hourly polling, 24 calls/day is
fine. If you scale to per-minute polling, watch the credit counter at
https://dashboard.helius.dev.

### 4. Wallet pubkey ≠ bot wallet

Boss's personal wallet pubkey is **different** from the Meridian bot
wallet. As of 2026-06-11:
- Meridian bot wallet: `971Nn9PSKaajZXLW5Av4eqKohDxjJCDJXVnFpxmWSCic`
  (read from `/root/meridian/.env WALLET_PRIVATE_KEY`)
- Boss's hold wallet: `2QFJXFExasF4XVemzWvKETMjn8SM74FxV1ckutgfkUUY`
  (Phantom/hardware, no key on VPS)

**Always confirm** which pubkey Boss means. When in doubt, ask.

### 5. The bot's `getBalance` was returning 0 for Boss

In the 2026-06-09 session, the Meridian bot's `getBalance` call
through Helius was returning 0 lamports despite the wallet holding SOL.
Root cause was the bot's call path going through a different code
branch. The fix was patched: add fallback to direct public RPC. See
`meridian-upstream-porting` skill changelog.
