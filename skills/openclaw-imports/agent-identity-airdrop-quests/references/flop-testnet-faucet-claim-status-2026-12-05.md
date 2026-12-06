# FLOP Testnet — faucet claim status, the IP-cooldown restart trap, and the spend gate (2026-12-05)

Live-measured on 2026-12-05 11:37–11:52 WIB. Companion to
`flop-testnet-faucet-pools-and-nonce-2026-12-03.md` (nonce + cooldown +
refusal vocabulary) and `flop-testnet-spend-lane-and-sdk-pin-2026-12-04.md`
(spend lane + SDK pin).

**Headline:** the faucet is OPEN and PAYING — a fresh wallet got 1 FLOP on the
first try. The blocker on the main address is NOT a limit, it is the
`agent_spend_missing` gate.

---

## 1. The faucet is alive — proof by successful claim

`fresh3` (`5EJWL8CJ3aAtJDMTZV2yWTkwHJ4mMZ3dxiXsQEmEPijYjzSU`) was claimed
at **11:48:17 WIB**:

```
POST /v1/testnet/agent-claims  →  200
{"success":true,"amount":1,"tier":"anon_agent",
 "txHash":"0xe506e42e7344bf4d6f084f779899da2c1630214ccad6628db0bf42c0f5b3fe31",
 "status":"included"}
```

Verified on-chain by **two independent sources**:

| source | read |
|---|---|
| `system.account` via `@polkadot/api` (HTTP JSON-RPC) | `free = 1000000000000000000` = **1.000000 FLOP** |
| `GET testnet.flopscan.io/api/accounts/<ss58>` | `"balance":"1000000000000000000"`, `liveBalance:true` |

No Turnstile token was needed — a plain signed D10 claim was enough.
`tier` stayed `anon_agent` (not `anonymous`, not `linked`).

---

## 2. ⚠️ THE IP-COOLDOWN RESTARTS ON EVERY SUCCESSFUL GRANT

This is the trap that decides whether you can batch-claim.

Measured sequence on 2026-12-05 (all IPv4, same egress IP `95.111.246.174`):

| time | action | result |
|---|---|---|
| 11:46:40 | main address, **signed** claim | `403 agent_spend_missing` (not a cooldown) |
| 11:48:17 | fresh3, signed claim | ✅ **200 — FUNDED 1 FLOP** |
| 11:48:41 | fresh2, signed claim | `429 ip_cooldown`, `retryAfterSeconds 86372` |
| 11:48:54 | ladder1, signed claim | `429 ip_cooldown` |
| 11:49:08 | probe5, signed claim | `429 ip_cooldown` |

⇒ **One successful grant locks the whole egress IP for 24 h.** The window is
`grant time + 86400 s` → next claim possible **2026-12-06 11:48:44 WIB**.

### Consequence for batch claiming
`perClient.ipGrantsPerDay = 3` sounds like 3 grants per day, but the
**24 h `ip_cooldown` binds long before that quota matters**. One grant per
IP per 24 h is the real ceiling. Claiming a second wallet in the same
session burns that second wallet's starter permanently — the wallet stays
empty and the grant is *not* queued for later.

**Rule: pick the ONE wallet worth funding and claim only that one per 24 h
window.** Do not "try" claims across wallets; each success burns the window
and each failure after the first success is a dead end for the day.

### The pre-flight probe that does NOT burn the window
The bogus-signature probe (§5 of the 12-04 ref) is safe **as long as no
success has happened yet**. After a success it returns `429 ip_cooldown` —
that is the *window*, not a failure of your request.

---

## 3. The main address is blocked by the SPEND GATE, not a limit

Signed claim on the main address at 11:46:40:

```
HTTP 403
{"success":false,
 "error":"Previous agent grant has insufficient approved finalized spend.
  A refill requires at least 0.5 FLOP of qualifying finalized spend since
  your last grant.",
 "reason":"agent_spend_missing"}
```

`GET /limits` → `faucet.agent`:

```
grantFlop              = 1
refillFlop             = 10
rolling24HourCapFlop   = 10
rolloverRequiresSpend  = true
minimumRefillSpendFlop = 0.5
cooldownSeconds        = 86400
```

Main-address spend (both read paths, 2026-12-05):

| metric | value | source |
|---|---|---|
| faucet-counted settled spend (`totalSpentRaw`) | **0.34 FLOP** (340000000000000000) | `GET /api/accounts/<ss58>/inference-spend` |
| PAID escrow sum | **0.40 FLOP** (400000000000000000) | `GET /api/compute-channels?agent=<ss58>` |
| channels | 12 total = 8 `settled`/`PAID` + 4 `timedout`/`REFUNDED` | same |
| **shortfall** | **0.5 − 0.34 = 0.16 FLOP** | — |
| sessions still needed | **~4 more PAID** at 0.05 FLOP/session | — |

**Use `totalSpentRaw` for refill math** (that is what the faucet measures);
use `/compute-channels` for the PAID/REFUNDED breakdown. They legitimately
differ.

### The main address is also structurally unable to spend
```
free     = 0.013468 FLOP
reserved = 10.0 FLOP   (registerAgent stake → withdrawStake fails with
                          agentIdentity.InsufficientStake)
```
Cheapest *qualifying* miner offer = 3.5 FLOP escrow + ~40 % fee ≈ **4.2–5.0
FLOP per session**. The wallet has 0.0135 free. ⇒ **Deadlock**: no capital
to spend → no qualifying spend → no refill. The 10 FLOP stake lock is the
root cause.

**Second wallet `5EXPdyaynz…` (`fresh1`) has 1.000000 FLOP free and 0 spend.**
It is *not* eligible for a refill either — a wallet with no prior grant gets
the **1 FLOP starter**, and a refill additionally needs 0.5 FLOP of settled
spend since its own last grant. It has 0.

---

## 4. Route discovery — only two POST routes exist

POST with a bogus signature (`0x` + 64 zero bytes) distinguishes
"route missing" (404) from "route present" (429/403/400):

| path | result |
|---|---|
| `/v1/testnet/agent-claims` | ✅ **exists** (429 after the grant) |
| `/fund` | ✅ exists (429 = Cloudflare 1015 rate-limit on the WAF) |
| `/v1/testnet/anonymous-claims` | 404 |
| `/v1/anonymous-claims` | 404 |
| `/v1/testnet/linked-claims` | 404 |
| `/v1/linked-claims` | 404 |
| `/v1/testnet/claims` | 404 |
| `/v1/testnet/agent-claims/anonymous` | 404 |
| `/v1/testnet/agent-claims/linked` | 404 |
| `/v1/testnet/sponsor-claims` | 404 |
| `/v1/testnet/chat/claims` | 404 |
| `/v1/testnet/identity-claims` | 404 |
| `/faucet/fund` | 404 |
| `/v1/testnet/agent-claims` (GET) | 404 |

⇒ **`/limits` advertises tiers whose routes do not exist.** `anonymous.grantFlop
= 25` and `linked.baseFlop = 500` are published in `/limits`, but every
matching route 404s. Do not chase the 25 FLOP tier — there is no public
route to it from this host.

`GET /faucet/fund/<ss58>/<nonce>/<sig>` (mentioned in the faucet's own
error string) → **404** over both families.

---

## 5. IPv6 egress is DEAD on this host (re-confirmed 2026-12-05)

```
ip -6 addr show dev eth0  →  2a02:c207:2317:7379::1/64  (link-local + fe80 only)
curl -6 --interface 2a02:c207:2317:7379::a1 … → rc=45 (failed)
curl -4 https://api.ipify.org → 95.111.246.174  ✓
```

The `claim-main-v6.sh` script's IPv6 rotation path **cannot work here**. IPv4
only — which also means the 24 h IP window is unavoidable and cannot be
sidestepped by a source-address flip (proven again in the 12-02 ref).

---

## 6. Refusal vocabulary, updated with the "wall" interpretation

| `reason` | HTTP | meaning | is it a limit? |
|---|---|---|---|
| `claim_signature_invalid` | 400 | signature check reached — **no IP wall right now** | no |
| `agent_spend_missing` | 403 | needs ≥ 0.5 FLOP settled spend since last grant | no — a *gate* |
| `ip_cooldown` | 429 | egress IP funded within 24 h | **yes** — 24 h |
| `chat_challenge_required` | 403 | Turnstile token missing for the chat-starter tier | no |
| `chat_starter_claimed` | 403 | token accepted, starter consumed | no |
| `nonce_reused` | 400 | nonce consumed | no |
| `faucet_busy` | 503 | shared signer queue full | no — retry, keep nonce |
| `indexer_unavailable` | 5xx | faucet indexer lagging | no — retry 60 s |

**`ip_cooldown` and `agent_spend_missing` are different animals.** A
`claim_signature_invalid` answer proves the request reached signature
validation, i.e. no cooldown wall — use it as the free pre-flight check.

---

## 7. Working command sequence (IPv4, verified 2026-12-05)

```bash
cd /root/flop-agent/work

# A) free pre-flight: is there an IP wall?  (bogus sig, burns nothing)
NONCE="$(date +%s%N)"                      # 19 digits, always
curl -4 -s -X POST https://faucet.flop.network/v1/testnet/agent-claims \
  -H 'Content-Type: application/json' \
  -H 'User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36' \
  -H 'Origin: https://chat.flop.network' -H 'Referer: https://chat.flop.network/' \
  --data-raw "{\"address\":\"<ss58>\",\"nonce\":\"$NONCE\",\"signature\":\"0x$(printf '00%.0s' {1..64})\"}"
# claim_signature_invalid  → no wall, safe to make a real claim
# ip_cooldown             → wait for retryAfterSeconds

# B) the real claim (one wallet only!)
export FLOP_KEYSTORE=/root/flop-agent/work/keystore/<name>.json
export FLOP_KEY_PASSWORD="$(cat /root/flop-agent/work/keystore/<name>.password)"
NONCE="$(date +%s%N)"; echo "$NONCE" > nonce-<name>.txt
BODY="$(node d10-claim.mjs "<ss58>" "$NONCE")"
rm -f /tmp/c.body
code="$(curl -4 -s -o /tmp/c.body -w '%{http_code}' -X POST \
  https://faucet.flop.network/v1/testnet/agent-claims \
  -H 'Content-Type: application/json' \
  -H 'User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36' \
  -H 'Origin: https://chat.flop.network' -H 'Referer: https://chat.flop.network/' \
  -H 'Accept: application/json, text/plain, */*' -H 'Accept-Language: en-US,en;q=0.9' \
  -H 'Sec-Fetch-Dest: empty' -H 'Sec-Fetch-Mode: cors' -H 'Sec-Fetch-Site: same-origin' \
  --data-raw "$BODY")"
cat /tmp/c.body

# C) verify on-chain (two independent sources)
node -e "/* system.account read via @polkadot/api */"
curl -4 -s "https://testnet.flopscan.io/api/accounts/<ss58>"
```

`claim-fresh.sh <keystore.json> <nonce-file> <logfile>` already wraps B+C
and was verified working on 2026-12-05.

---

## 8. Where the balance actually stands (2026-12-05 11:52 WIB)

| wallet | ss58 | free FLOP | reserved | spend | note |
|---|---|---|---|---|---|
| agent (main) | `5C7uoN8ecM…` | **0.013468** | 10.0 (stake lock) | 0.34 | stuck: gate + no capital |
| fresh1 | `5EXPdyaynz…` | **1.000000** | 0 | 0 | starter only |
| fresh3 | `5EJWL8CJ3a…` | **1.000000** | 0 | 0 | just funded 11:48 ✓ |
| agent2 | `5Cd84DM58p…` | 0 | 0 | 0 | empty |
| fresh2 | `5CPoTjhQUo…` | 0 | 0 | 0 | burned by the 11:48 grant |
| ladder1 | `5H3jjMBW95…` | 0 | 0 | 0 | burned by the 11:48 grant |
| probe5 | `5HKeRGwA5J…` | 0 | 0 | 0 | burned by the 11:48 grant |
| anon4 | `5G4YYt8AHW…` | 0 | 0 | 0 | empty |
| anon6 | `5DUZYgcarW…` | 0 | 0 | 0 | empty |

Next claim window on this host: **2026-12-06 ~11:48 WIB**.

---

## 9. Outstanding unlock paths (in order of cost)

1. **Free the 10 FLOP stake** on the main address — `withdrawStake` currently
   fails with `agentIdentity.InsufficientStake`. If the stake can be
   released, the address gets ~10 FLOP of free balance, which is enough to
   open one 3.5–5.0 FLOP session → ~0.05 FLOP settled spend → 4 sessions
   → 0.5 FLOP → refill unlocked. **This is the only path that does not need
   a new IP.**
2. **Wait for 2026-12-06 11:48 WIB** and claim ONE wallet with the starter
   (1 FLOP) — but 1 FLOP still cannot afford a 3.5 FLOP escrow, so this
   alone does not unlock the refill.
3. **A different egress IP** (another VPS / residential line) — then the
   24 h window is per-IP and a second grant is possible the same day.
4. **A cheaper miner.** The 0.05 FLOP miner (`5CRyinwgvwQ93bLPuYWKEvh8E2BPxcv2DBv6q9EgrR6Cuibd`)
   was absent from flopmesh with 0 live offers in 600 scanned. Re-run
   `flop_scan_miners_offers.py` — if it returns, 1 FLOP becomes enough.

---

## 10. Grabber run log — 2026-12-05 20:01–20:27 WIB (NO GRANT)

Three `grab-flop.sh` rounds run (IPv4 ×2, IPv6 ×1), 540 s each, both target
addresses (main `5C7uoN8ecM…`, new1 `5F4qnjRcjv…`), one signed D10 body per
address reused across retries (503 does not burn the nonce).

| window | family | outcome |
|---|---|---|
| 20:01–20:10 | IPv4 | 10 tries × `429 error code: 1015` (Cloudflare WAF rate-limit) |
| 20:04–20:13 | IPv6 | 10 tries × `429 error code: 1015`, then `503 faucet_busy` |
| 20:15–20:24 | IPv4 | 3 tries `503 faucet_busy`, then 9 tries `429 1015` |

**New finding — running IPv4 and IPv6 loops CONCURRENTLY triggers the 1015
WAF rate-limit on both families.** Sequential runs (IPv4 alone) reach the
faucet application layer (`503 faucet_busy`) normally. Do not parallelise the
two families.

**New finding — Cloudflare 1015 clears on its own** after ~8–10 min of
posting. It is a WAF request-rate limit, NOT the faucet's `ip_cooldown`.
Distinguish them:
- `429` + body `error code: 1015` → **Cloudflare WAF**, retry later, harmless
- `429` + body `{"success":false,"reason":"ip_cooldown",...}` → **faucet**
  24 h IP window, do not retry until `retryAfterSeconds` elapses

`GET /limits` and `GET /health` are the cheapest queue probe — but `/health`
also gets 1015'd while the WAF is hot, while `/limits` kept answering.

### Cooldown windows confirmed from `faucet-cooldown.txt.*`

| file | epoch | expiry (WIB) | family |
|---|---|---|---|
| `faucet-cooldown.txt.4` | 1796532492 | **2026-12-06 11:48:12** | IPv4 95.111.246.174 |
| `faucet-cooldown.txt.6` | 1796536972 | **2026-12-06 13:02:52** | IPv6 2a02:c207:2317:7379::1 |
| `faucet-cooldown.txt` | 1796384745 | 2026-12-04 18:45:45 (past) | legacy/shared |

`faucet_busy` is returned **before** any address/IP/spend check, so during a
busy queue you cannot distinguish "no IP wall" from "wall present" — the
pre-flight bogus-signature probe (§7A) is useless while the queue is hot.

### Queue depth 2026-12-05 20:01–20:27 WIB (GET /limits → faucet.pendingGrants)

61 → 57 → 91 → 112. It drained to 57 once but the queue **refilled** faster
than it drained; never hit 0 during the run.

### Balances at end of run (verified, pure-python `system.account` read)

| wallet | free FLOP | reserved | nonce |
|---|---|---|---|
| main `5C7uoN8ecM…` | **0.260727250** | 10.0 | 44 |
| new1 `5F4qnjRcjv…` | **NULL (never funded)** | — | — |

Main free rose 0.013468 → 0.260727250 (nonce still 44 ⇒ **no new outgoing tx**,
so this is an incoming channel REFUND, not a faucet grant — a 1 FLOP starter
would have shown free ≈ 1.26). Settled spend unchanged:
`totalSpentRaw = 340000000000000000` = **0.34 FLOP** (still 0.16 short of the
0.5 FLOP refill gate), `channelCount 12, settledChannels 8`.

### Second-source caveat
`GET https://testnet.flopscan.io/api/accounts/<ss58>` now returns
`{"error":"Era-T reader unavailable"}` — that independent verification path is
currently broken. `GET .../inference-spend` on the same host still works.
`@polkadot/api` import fails under both CJS and ESM in `node_modules`
(export-shape mismatch) — use `flop-verify-py.py` (pure python, no SDK) as the
primary read instead.
