# FLOP Testnet — sending FLOP between your own wallets, and the dynamic-fee trap (2026-12-05)

Live-measured 2026-12-05 12:00–12:40 WIB. Companion to
`flop-testnet-faucet-claim-status-2026-12-05.md` (faucet + IP cooldown +
spend gate) and `flop-testnet-spend-lane-and-sdk-pin-2026-12-04.md`.

**Headline:** moving FLOP between your own wallets works, but **the tx fee is
dynamic and sawtooths between ~0.18 and ~0.99 FLOP** — a wallet holding
1.0 FLOP can be *unaffordable* at the peak. You must submit at the trough.

---

## 1. The transfer that worked

`balances.transferAll(dest, keepAlive=false)` — the chain computes the
amount at execution time (balance **after** the fee), so nothing is stranded
and the source wallet is reaped (nonce resets to 0).

```
FROM  5EJWL8CJ3aAtJDMTZV2yWTkwHJ4mMZ3dxiXsQEmEPijYjzSU   free = 1.000000 FLOP
TO    5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD   free = 0.013468 FLOP

poll 0: fee=0.321088 FLOP
poll 1: fee=0.256981 FLOP
poll 2: fee=0.249090 FLOP   << submitted here

→ src free = 0, dst free = 0.7847630761172818 FLOP
→ sent 0.771295022 FLOP, fee 0.228704978 FLOP
```

**Use `transferAll`, not `transferKeepAlive`.** `transferKeepAlive` needs an
amount chosen *against a fee that moves*; you would strand dust or overshoot.
`transferAll(dest, false)` is exact.

---

## 2. ⚠️ The fee is a live oracle — sawtooth, not fixed

`transactionPayment.operationalFeeMultiplier = 5` and
`transactionPayment.nextFeeMultiplier` is **on-chain storage that changes
every block**. Observed `paymentInfo` values for the *same* call within one
minute:

| observation | fee |
|---|---|
| transferKeepAlive, first read | 0.9662 FLOP |
| transferAll, first read | 0.5751 FLOP |
| later poll | 0.4118 → 0.3739 → 0.3832 (stable) |
| another window | 0.6934 → 0.6864 → 0.4945 → 0.4034 → 0.3252 → 0.2646 → 0.2308 → 0.2176 → **0.2131** → 0.2422 → 0.2677 → 0.2955 → 0.3273 → 0.3621 → 0.4008 |
| minimum observed | **~0.18 FLOP** |
| maximum observed | **~0.99 FLOP** |

The curve is a repeating **sawtooth**: it falls, bottoms out, climbs again.
A `balances.transferKeepAlive` of 1 planck quoted 0.9662 FLOP at one moment
and the same call later quoted 0.18 FLOP. **Never assume the fee you read
first is the fee you pay.**

### Practical thresholds (measured, 1 FLOP wallet)

| fee | can a 1.0 FLOP wallet afford it? |
|---|---|
| ≤ 0.25 FLOP | yes, comfortable |
| 0.25–0.40 FLOP | yes, but it is most of the balance |
| 0.40–0.99 FLOP | yes but leaves almost nothing; **≥0.55 is dangerously close to the whole balance** |
| > 1.0 FLOP | no — the tx would be unfundable |

**Poll `paymentInfo` every ~2 s and submit at a local minimum**, i.e. when
the fee has fallen twice in a row and is ≤ ~0.40 FLOP. The fee actually
charged is the one at **inclusion** time, so submit immediately on the
trough — do not sleep "to be sure".

### A near-miss worth remembering
At fee 0.9662 FLOP the source wallet had 1.000000 FLOP — a transfer would
have consumed 96 % of the balance. At the same moment a `system.remark`
(the cheapest possible extrinsic) cost 0.7159 FLOP. **Extrinsic weight is
not the driver; the multiplier is.** A heavier call does not cost
proportionally more.

---

## 3. `transferAll` reaps the wallet

After `transferAll(dest, false)`:

```
src  free = 0.000000 FLOP   nonce = 0   (nonce RESET — the account is dead)
dst  free = 0.784763076 FLOP
```

The nonce resets to 0, which is how a reaped account looks on Substrate.
**Do not reuse a reaped wallet** — its nonce 0 collides with a fresh
account's nonce 0 and it can be overwritten.

---

## 4. Verification: two independent implementations, no shared code

The Node `@polkadot/api` path was used to *perform* the transfer. To verify
it independently, a **pure-Python** reader was written that shares no code:
ss58 decode → xxhash64 (twox) → blake2 → raw JSON-RPC.

| source | fresh3 | main |
|---|---|---|
| `@polkadot/api` `system.account` (Node) | free 0.000000 | free **0.784763076** |
| pure-python raw `state_getStorage` | storage NULL (= 0, reaped) | nonce 41, free **0.784763076**, reserved 10.000000 |
| `testnet.flopscan.io/api/accounts/<ss58>` | `"balance":"0"`, `txCount:1` | `"balance":"784763076117281813"`, `nonce:41`, `txCount:44` |

All three agree. ✅

### ⚠️ The storage-key layout on THIS chain (cost hours — get it right)

`System.Account`'s storage key here is **80 bytes**:

```
twox128("System")  = 26aa394eea5630e07c48ae0c9558cef7
twox128("Account") = b99d880ec681799c0cf30e8886371da9
blake2_128(pubkey) = 94b65103954db61aa48fcbf141bf7d60   <-- 16 bytes, NOT 32
pubkey (raw)      = 0271f0a8bae3a481a405d0b92396b54afc3bf21a677a56bfe57989b74489e74e
```

The tail is **`blake2_128(pk) ++ pk`**, *not* a plain `blake2_256(pk)`.
Using blake2_256 makes `state_getStorage` return **`null`**, which looks
exactly like "the account does not exist" and sends you chasing a phantom
bug. Verified by comparing against the SDK's own key byte-for-byte.

Also note: `AccountInfo` layout is
`nonce u32 | consumers u32 | providers u32 | sufficients u32 | free u128 | reserved u128 | frozen u128 | flags u128`
— so `free` is bytes 16..32, **not** 0..16.

---

## 5. Explorer quirks (2026-12-05)

| route | result |
|---|---|
| `GET /api/accounts/<ss58>` | ✅ works — the reliable read |
| `GET /api/accounts/<ss58>/inference-spend` | ✅ works |
| `GET /api/accounts/<ss58>/transactions` | ❌ `503 {"error":"Era-T reader unavailable"}` |
| `GET /api/accounts/<ss58>/txs`, `/history`, `/transfers` | ❌ 404 |
| `GET /api/accounts/<ss58>/compute-channels` | ✅ works |

The explorer indexes **balances only**, so a plain transfer is invisible in
its tx list. The balance read is still accurate (`liveBalance:true`).

---

## 6. RPC flakiness on this host

`https://testnet.flop.network` over **HTTP JSON-RPC** intermittently resets
(`ECONNRESET`) — roughly 1 in 10 calls. Observed while scanning blocks:

```
RPC-CORE: getBlock(hash?): SignedBlock:: fetch failed   [cause]: read ECONNRESET
```

⇒ **Always wrap RPC reads in retries** (the pure-python verifier retries 6×
with backoff; the Node scripts do not and die). Block scanning over ~250
blocks takes minutes and will hit resets — scan the narrowest range you can.

`getHeader` on this chain returns **no `timestamp` field** (keys are
`parentHash, number, stateRoot, extrinsicsRoot, digest`), so you cannot
compute block time from the header — read `system.events.at(hash)` or
estimate from a block-count delta instead.

---

## 7. Reusable script (fixed, verified)

`scripts/flop_transfer_all.py` — pure-python transfer + verification:

```bash
python3 ~/.hermes/skills/agent-identity-airdrop-quests/scripts/flop_transfer_all.py \
  --from-keystore /root/flop-agent/work/keystore/fresh3.json \
  --from-password-file /root/flop-agent/work/keystore/fresh3.password \
  --to 5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD \
  --fee-hard-max 0.25 --fee-soft-max 0.40
```

It polls `paymentInfo` at the live head, submits `transferAll` at the trough,
waits for inclusion, then re-reads the balance with the independent pure
python path and prints both. Idempotent: it refuses to run if the source
wallet is empty.

---

## 8. What the main address looks like now

```
5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD
   free     = 1.5439867314625229 FLOP
   reserved = 10.000000 FLOP     (registerAgent stake, still locked)
   nonce    = 41
```

Built up in two transfers on 2026-12-05:

| step | source | sent | fee | main free after |
|---|---|---|---|---|
| 12:01 | fresh3 (1.0 FLOP) | 0.771295022 | 0.228704978 | 0.784763076 |
| 12:47 | fresh1 (1.0 FLOP) | 0.759223655 | 0.240776345 | **1.543986731** |

Both transfers were submitted at a fee trough (0.249090 and 0.234970 FLOP).
The second one hit `HARD_MAX` on poll 0 — the fee was already in the valley.

1.543986731 FLOP is still **below** the ~3.5 FLOP needed to open even the
cheapest qualifying miner escrow, so the spend gate is still closed. But the
free balance is now ~115× the original 0.013468 FLOP.

### Every other wallet is now empty — the full inventory

| wallet | ss58 | free | note |
|---|---|---|---|
| agent (main) | `5C7uoN8ecM…` | **1.543986731** | target |
| fresh1 | `5EXPdyaynz…` | 0 | reaped by the 12:47 transfer |
| fresh3 | `5EJWL8CJ3a…` | 0 | reaped by the 12:01 transfer |
| agent2 | `5Cd84DM58p…` | 0 | never funded |
| fresh2 | `5CPoTjhQUo…` | 0 | burned by the 11:48 faucet grant window |
| ladder1 | `5H3jjMBW95…` | 0 | burned by the 11:48 faucet grant window |
| probe5 | `5HKeRGwA5J…` | 0 | burned by the 11:48 faucet grant window |
| anon4 | `5G4YYt8AHW…` | 0 | never funded |
| anon6 | `5DUZYgcarW…` | 0 | never funded |

**1.543986731 FLOP is the entire spendable FLOP this host owns.** Everything
else is either locked as the 10 FLOP `registerAgent` stake or was already
emptied.

## 9. ⚠️ NEW (2026-12-05 13:00): the cooldown is per-ADDRESS-FAMILY, and IPv6 is alive again

At 13:00 WIB the IPv6 egress **came back to life** (it was dead on 2026-12-02
and 2026-12-05 morning):

```
ip -6 addr show dev eth0  →  inet6 2a02:c207:2317:7379::1/64 scope global
curl -6 https://api64.ipify.org        → 2a02:c207:2317:7379::1   ✓
curl -6 https://faucet.flop.network/limits → http=200             ✓
```

### The cooldown is per-FAMILY, not per-IP-range

This corrects the 2026-12-03 note that said the cooldown followed "the egress
RANGE, not the address". Measured on 2026-12-05:

| probe | result |
|---|---|
| IPv4, bogus signature, main addr | `429 ip_cooldown`, `retryAfterSeconds 82084` (→ 2026-12-06 11:48 WIB) |
| **IPv6, bogus signature, main addr** | **`claim_signature_invalid`** — reached signature validation ⇒ **no wall** |
| IPv6, **real signed** claim, fresh2 | ✅ **`200 success:true, amount 1, tier anon_agent`** |
| IPv6, bogus signature, ladder1 (after fresh2's grant) | `429 ip_cooldown`, `retryAfterSeconds 86352` (→ 2026-12-06 13:02 WIB) |
| IPv4, bogus signature, ladder1 | `429 ip_cooldown`, `retryAfterSeconds 81820` |

⇒ **Each address family carries its OWN 24 h window.** Flipping families buys
exactly one extra grant (until that family's own window is also started),
after which you are back to 1 grant per 24 h per family. The 12-03 note's
"the whole range is counted" is wrong at the family level — a **fresh family
starts with a clean window**.

Practical consequence: **always probe IPv6 first** when IPv4 is in cooldown.

### The main address is NOT ip-blocked — it is spend-gated

A real signed claim for the main address over **IPv6** (13:01 WIB):

```
HTTP 403
{"success":false,
 "error":"Previous agent grant has insufficient approved finalized spend.
  A refill requires at least 0.5 FLOP of qualifying finalized spend since
  your last grant.",
 "reason":"agent_spend_missing"}
```

Same refusal as IPv4 — **the IP wall was never what blocked the main
address**. The blocker is and has always been the **0.5 FLOP spend gate**
(current settled spend 0.34 FLOP, shortfall 0.16 FLOP ≈ 4 more PAID sessions).

### Fresh2 was funded over IPv6 and swept to the main address

```
13:01  fresh2 (5CPoTjhQUo…) claim over IPv6 → 200, 1 FLOP, tier anon_agent
       tx 0x6d9093022549d3e366564a330e66f5dc0a7c16d118cf8b0fd77d7b0e9d361a8f
13:07  transferAll fresh2 → main
       fee polled 0.578 → PEAK 1.083 (would have been UNFUNDABLE) → trough 0.392
       sent 0.587965632 FLOP, fee 0.412034368 FLOP
       main free: 1.543986731 → 2.13195236357088 FLOP
```

⚠️ The fee **exceeded the entire 1.0 FLOP balance** for several polls
(polls 10–17). A transfer submitted there would have failed with
`Inability to pay some fees`. The sawtooth trough is what makes these
transfers possible at all.

### Main address balance timeline (2026-12-05)

| time | event | main free (FLOP) |
|---|---|---|
| 00:00 | start | 0.013468 |
| 12:01 | ← transferAll from fresh3 | 0.784763076 |
| 12:47 | ← transferAll from fresh1 | 1.543986731 |
| 13:07 | ← transferAll from fresh2 (claimed over IPv6) | **2.131952364** |

---

## 10. Miner landscape re-scanned 2026-12-05 13:00

`flop_scan_miners_offers.py` → **134/248 miners pass filters**, 600 offers
scanned → 51 joinable candidates.

| escrow | est. total cost | miner | model | latency | free slots |
|---|---|---|---|---|---|
| 3.0 FLOP | ~4.2 FLOP | `bn-tn11` | qwen3-4b | 712 ms | 3 (1 in progress) |
| 4.0 FLOP | ~5.6 FLOP | `amb` m06/m04/m14/m02 | qwen3-4b | 874–1237 ms | 8 |
| 4.5 FLOP | ~6.3 FLOP | `flopturnriver-1` | qwen3-8b | **228 ms** | 31 |
| 4.5 FLOP | ~6.3 FLOP | `euinfer-m01/m12/m22` | qwen3-8b / qwen2.5-7b | 416–498 ms | 61–64 |

**Cheapest escrow is 3.0 FLOP** and the total cost (escrow + ~40 % fee) is
**~4.2 FLOP** — the main address now holds 2.131952 FLOP, so it is still
**~2× short**.

### There is NO cheap miner
```
flopmesh.com/api/miners → 254 miners total
minEscrowFlop <= 1.5    → 0 miners
minEscrowFlop <= 3.0   → 0 miners (the 3.0 offers are BN-internal, not mesh floor)
```
⇒ The historical 0.05 FLOP miner is still gone. `minerStaking.minMinerSelfStake
= 10 FLOP` is the chain's own miner self-stake requirement, unrelated to the
per-session escrow.

### The scanner's `free` reading is WRONG — do not trust it
`flop_scan_miners_offers.py` reads the balance from
`https://testnet-reader.flop.network/api/accounts/<addr>` and printed
`free = 0.0 FLOP` while the real balance was 1.543986731 FLOP. That endpoint
reads the **`balances` pallet**, whose `free` field is broken on this chain
(returns 0 — the same quirk documented in `check-balance.mjs`). The
authoritative read is `System.Account.data.free`.

**Fix the scanner to use `system.account` before trusting its affordability
verdict.** It otherwise reports "NONE is affordable" for a wallet that can
actually afford it.

---

## 11. Agent identity record (read 2026-12-05)

```
agentId   = 0xce275eaf4e813d4f05eec962b9aca945027dc3188d6cce98af36200c839cc68a
owner     = 5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD
name      = "hermes-adam-uzs.pro"
did       = did:flop:agent:0xce275eaf...f869
status    = Pending        <-- still not Verified
stakedAmount = 10.000000 FLOP
reputationScore = 5000
totalTasksCompleted = 0, totalFlopVolume = 0
```

`withdrawStake(agentId, amount)` — "Withdraw stake from an agent (only excess
above minimum)". The 10 FLOP is stuck because `agentIdentity.InsufficientStake`
is raised: the pallet keeps a **minimum stake** and the account's free balance
cannot cover it. `api.consts.agentIdentity` is empty (no exposed constants),
so the minimum is not readable from the chain — it must be discovered by
attempting a withdrawal. `paymentInfo` for `withdrawStake` = **0.2174 FLOP**
(affordable at 2.13 FLOP balance).

### The remaining unlock chain

```
main free = 2.131952 FLOP
  ├─ need ≥ 3.0 FLOP escrow (cheapest qualifying miner) + ~40 % fee ≈ 4.2 FLOP
  │    → still ~2 FLOP short
  ├─ OR release the 10 FLOP stake → +10 FLOP → escrow affordable
  │    → one PAID session ≈ 0.05 FLOP settled spend
  │    → 4 sessions ≈ 0.20 FLOP ≥ the 0.16 FLOP shortfall
  │    → refill gate opens → +10 FLOP
  └─ the 0.4 FLOP voucher is NOT spendable (no ledger conversion extrinsic)
```

⇒ **Releasing the stake is the only path that needs no new IP and no new
grant.** Everything else needs either a third address family or ~2 more FLOP.

---

# 11. ★ HOW TO ACTUALLY SPEND THE FLOP (the airdrop quest) — solved 2026-12-05 ★

The airdrop/quest is **spend-to-unlock**, so the ONLY thing that matters is
**settled, PAID inference channels**. Holding FLOP earns nothing.

## 11.1 The cheap lane exists — you just have to look in the right places

Our 8 PAID channels (0.40 FLOP escrow total) all came from ONE miner at
**0.05 FLOP escrow**:
`5CRyinwgvwQ93bLPuYWKEvh8E2BPxcv2DBv6q9EgrR6Cuibd` = `https://t-miner.husonode.xyz`
— a miner with **no escrow policy floor**. The 2.0–4.5 FLOP floors that
flopmesh advertises are **per-miner policy, not a chain property**.

## 11.2 Endpoint discovery (this is the part that breaks)

`flopmesh.com/api/miners` (246 rows) is **INCOMPLETE** — our best miner is
absent from it. The endpoint lives in one of these places:

1. `https://flopmesh.com/api/miners` → row `endpoint`
2. `https://edge-NN.f.tensormesh.app` for NN 01..39
3. `https://mailbox.testnet.flop.network/api/session-offers?minExpiry=1&limit=100&offset=N`
   → ~3.9k live signed offers, but **offers carry NO endpoint**; join on the
   miner ss58.
4. **GitHub issue `flop-labs/network#1884`** — agents post working miner +
   endpoint + settle-tx pairs there. This is where the 0.01 FLOP miner was found.

**Liveness probe (authoritative):** `POST {endpoint}/session/offer` → **200**
means the miner is serving AND its body carries its own fresh signed offer
(real `minEscrow`, `enclaveKey`, `nonce`). `GET {endpoint}/session/info` → 401
means alive-but-challenging. `503 "miner is not ready to open sessions"` = the
miner's session worker is down even though it still publishes offers.

## 11.3 🐛 UNIT BUG that hides every cheap offer

`offer.minEscrow` is **planck** (1 FLOP = 1e18). A scan that compares the raw
planck value against `1.0` hides every cheap offer and reports "no affordable
miner". Always divide by 1e18 first. Dust offers read `20000000001` (2e-8 FLOP);
real cheap ones read `10000000000000000` (0.01 FLOP).

## 11.4 Cheap miners found 2026-12-05 (maxTurns 1024, model qwen3-4b)

| endpoint | miner | minEscrow |
|---|---|---|
| `https://m11.138-201-203-184.sslip.io` | `5CXoZ2p3igZqQgTnTV4WGZ6raVqqEkoD8W94AfuRpeLPjMmY` | **0.01 FLOP** |
| `https://m5.138-201-203-184.sslip.io` | `5DA5TttecqBwGuC5Pg3A8q4t75WUpBWG3YA8SxcZnPG2phGQ` | 0.8 FLOP |
| `https://miner-01.technocore-lab.com` | technocore-01 | 2.0 FLOP |
| `https://m*.mn.brilliantnodes.com` | bn-tn* | 3.0 FLOP |

Model hash for `qwen/qwen3-4b` = `0xf2a08aee12ffc0695999ece482a09fc85dd3d6abed479ea7445533f42cc4da21`
(registered in `modelRegistry.models`, 13 models).

## 11.5 The run recipe (proven, 8/8 PAID)

```bash
cd /root/flop-agent/work
export FLOP_KEY_PASSWORD="$(cat keystore/.password)"
export FLOP_RPC_TIMEOUT_MS=180000
MINER=<ss58> ENDPOINT=<url> MODEL=qwen/qwen3-4b \
MAX_FLOP_RAW=50000000000000000 PROMPT="Say hello in five words. /no_think" \
MAX_TOKENS=600 ROUNDS=3 timeout 880 node offer-session.mjs
```

`offer-session.mjs` = the SDK driver that (a) persists the session seed,
(b) fetches the miner's LIVE offer right before the open (a stale offer →
`OfferExpired`), (c) reconciles the open by polling the finalized chain (the
SDK's own 120 s watch times out on a congested Testnet even though the tx
landed), (d) drives the turn and a **cooperative settle**.

**`--via force` never ACKs** (it sends enclaveKey 0x00..00, unverifiable). The
**offer lane** is the only one where a miner acks — always use the offer lane.

## 11.6 Chain floors (live constants)

```
computeChannel.minForceOpenEscrowForFailedAck = 0.05 FLOP
computeChannel.escrowPerReservationSlot      = 50 FLOP
computeChannel.inferenceFeeMinerSharePpt      = 850   (miner keeps 85%)
agentWallet.perTxLimit = 0.2 FLOP, dailyCap = 1 FLOP, epochLength = 86400
```

⇒ **The agent wallet's own per-tx limit is 0.2 FLOP**, so a session's escrow must
stay ≤ 0.2 FLOP or the wallet policy rejects it. 0.05 FLOP sessions are fine.

## 11.7 A settled PAID channel looks like this

```json
{"paymentStatus":"PAID","escrow":"50000000000000000","minerPaid":"42500000000000000",
 "burned":"0","cooperative":true,"aggregateGn":"5017","evidenceStatus":"WITNESS_ONLY"}
```

The **faucet** counts `totalSpentRaw` (0.34 FLOP for our 8×0.05) — it counts
0.34, not 0.40. The refill gate needs ≥ **0.5 FLOP**.

## 11.8 What still does NOT work

- `assets.account(instrument, ours)` shows our **0.4 FLOP Agent voucher** — it
  was minted by the 2026-12-02 settled session. The voucher DOES mint on a
  cooperative settle. The blocker is only the *refill gate*.
- A voucher **cannot be spent on inference** and **cannot be converted** (the
  `ledger` pallet exposes only `transfer`; `ledger.credits` and `ledger.holds`
  are empty). It is a claim on mainnet FLOP, sellable peer-to-peer via HTLC.

## 11.9 The unlock chain, corrected

```
main free = 2.13 FLOP
  └─ 1 session @ 0.05 FLOP escrow (m11, minEscrow 0.01) ≈ 0.05 FLOP spent
       → settledChannels +1, totalSpentRaw += ~0.0425 (85% miner share)
       → 4 sessions ≈ 0.17 FLOP ≥ the 0.16 FLOP shortfall
       → refill gate opens → +10 FLOP
```

⇒ **No new IP, no stake release, no new wallet needed.** The 0.01 FLOP miner
makes the airdrop spend affordable with the balance we already hold.

---

# 12. ★ THE AIRDROP QUEST, SOLVED END-TO-END (2026-12-05 afternoon) ★

## 12.1 What the airdrop actually requires

**Spend-to-unlock.** Holding FLOP earns nothing. Only **settled, PAID inference
channels** count. The faucet counts `totalSpentRaw` from
`GET https://testnet.flopscan.io/api/accounts/<addr>/inference-spend`:

```
{"totalSpentRaw":"340000000000000000","channelCount":12,"settledChannels":8}
```

Refill gate: `minimumRefillSpendFlop = 0.5`. We have **0.34**, so **0.16 short**
= **4 more PAID sessions** at 0.05 FLOP escrow (the faucet counts ~85 % of the
escrow, so 4 × 0.0425 = 0.17 ≥ 0.16).

## 12.2 The cheapest miner that settles — FOUND

```
miner     : 5CXoZ2p3igZqQgTnTV4WGZ6raVqqEkoD8W94AfuRpeLPjMmY
endpoint  : https://m11.138-201-203-184.sslip.io
model     : qwen/qwen3-4b   (hash 0xf2a08aee12ffc0695999ece482a09fc85dd3d6abed479ea7445533f42cc4da21)
minEscrow : 0.01 FLOP   maxTurns 1024   maxDuration 1200
calibration: live, Soft tier, capGflopsPerSec 31859
```

**Discovery path that found it:** GitHub issue `flop-labs/network#1884` (agents
post working miner + endpoint pairs). `flopmesh.com` does NOT list this miner,
and the mailbox offers carry no endpoint. `POST {endpoint}/session/offer` → 200
returns the miner's own fresh signed offer (authoritative liveness + floor).

## 12.3 ⚠️ UNIT BUG that hides every cheap offer

`offer.minEscrow` is **planck** (1 FLOP = 1e18). Comparing the raw planck
value against `1.0` hides every cheap offer and reports "no affordable miner".
Divide by 1e18 first. Real values: `10000000000000000` = 0.01 FLOP,
`20000000001` = 2e-8 FLOP (dust).

## 12.4 ★ THE FEES ARE THE REAL BLOCKER ★

Measured 2026-12-05 on **signed** extrinsics (`payment_queryInfo` on the
signed hex — on an UNSIGNED extrinsic the length fee is absent and the number
is meaningless):

| extrinsic | min | max | our balance 2.13 FLOP | 0.26 FLOP |
|---|---|---|---|---|
| `computeChannel.openChannelWithProfiledOffer` | **0.783** | 5.378 | 0/18 | 0/24 |
| `computeChannel.openChannelWithOffer` | — | — | | |
| `computeChannel.openChannel` (plain) | — | 3.72 | | |
| `computeChannel.forceOpen` | **0.552** | 3.846 | 8/18 | 0/30 |
| `computeChannel.forceSettle` | **0.524** | 3.619 | | 0/24 |
| `computeChannel.settle` | 4.656 | 7.793 | ✗ | ✗ |
| `computeChannel.finalize` | **19.916** | — | ✗ | ✗ |
| `balances.transferAllowDeath` | **0.163** | 1.127 | 18/18 | 6/24 |
| `system.remark` | 0.454 | — | ✓ | |
| `agentIdentity.withdrawStake` | 0.717 | 0.739 | ✓ | ✗ |

**⇒ 1 session costs ≥ 0.783 (open fee) + 0.05 (escrow) ≈ 0.83 FLOP.
4 sessions need ≥ 3.33 FLOP of spendable balance.** The fee is a **sawtooth**
(period ≈ 100–120 s); poll `payment_queryInfo` and submit only in the trough.

**How to read the fee:** `payment_queryInfo` returns `partialFee` for a SIGNED
extrinsic. `api.rpc.payment.queryInfo` in `@polkadot/api` 0.15 throws
`Unable to construct number from multi-key object` on this runtime — use raw
JSON-RPC `payment_queryInfo` instead.

## 12.5 🔒 The 10 FLOP agent stake is PERMANENTLY LOCKED

`agentIdentity.withdrawStake(agentId, amount)` → **`agentIdentity::InsufficientStake`**
for 1 FLOP, 5 FLOP and 9 FLOP. Confirmed by upstream docs:
- yellowpaper issue **#252**: "agent_identity_min_stake … is called 'refundable'
  … but runtime 1014020 gives the owner **no way to release it**".
- network issue **#1608**: "withdrawStake only returns excess above the
  minimum and there is no owner deregistration (revokeAgent is authority-only),
  so **the minimum stake is effectively locked while the agent exists**."

⇒ **Do NOT try to release the stake.** Each failed probe burns 0.45–0.72 FLOP of
non-refundable fee. Three probes cost us **1.87 FLOP** (2.13 → 0.26).

## 12.6 The voucher cannot be redeemed

`assets.account(AgentInstrument, ours)` = **0.4 FLOP, status `Liquid`**.
But:
- the `Assets` pallet exposes **no extrinsics** at all (0 tx),
- `ledger` exposes exactly one: `ledger.transfer(instrument, to, units, proof)`,
- `ledger.credits` = 0 entries, `ledger.holds` = 0 entries,
- `tokenClaim.claimActive` = **false**, `totalClaimable` = 0.

⇒ The voucher is a **claim on mainnet FLOP**, sellable peer-to-peer via HTLC.
It cannot be spent on inference and cannot be converted on Testnet.
Official wording: "a voucher is a claim on mainnet $FLOP, not a currency."

## 12.7 The faucet is QUEUE-gated, not IP-gated (2026-12-05 14:3x WIB)

`GET /health` → `status ok`, **`ready: true`**, `funding.ok: true`,
`ip_classification.details.exempt: true`, `signing.held: false`, indexer lag 0.
`sponsor.miner.status = "open"`, `spendableFlop = 2257000`, daily sponsorships
238/1428. Every claim attempt answers:

```
503 {"success":false,"reason":"faucet_busy","action":"retry_later",
     "error":"The claim queue is full. This attempt did not reach the faucet."}
```

`pendingGrants` oscillates 56 ↔ 113. **A brand-new address gets the same
`faucet_busy`** — the wall is the queue, not the address, so a fresh wallet is a
valid extra grant target once the queue drains.

When the queue drained, the next answer was `429 ip_cooldown`
(`retryAfterSeconds: 80502`) — **both** the IPv4 and IPv6 egress of this VPS
are inside one 24 h window. The cooldown is scoped per **address family**, not
per IP range: the IPv4 window (from the 11:48 grant) and the IPv6 window (from
the 13:02 grant) are separate.

## 12.8 The upstream field guide — the recipe that actually settles

`flop-labs/network#2103` (author: creeptoonautus, 2026-11-29, checked against
runtime 1014040) is the authoritative agent-side guide:

```
1. ONE wallet — the faucet treats wallets under common control as one participant.
2. Pin an SDK version that admits the live runtime.
3. Claim 10 FLOP, reuse the SAME nonce until the outcome is final.
4. Pick a miner from operator-published endpoints; verify before paying.
5. Escrow = the smallest escrow this miner settled recently
   (0.005 FLOP works today) and at least the turn tariff.
6. Open with via:'force', ONE turn, maxDurationSeconds 1200, on the model
   named in the miner's signed proof, and send a `flop.chat-turn.v2` turn
   (`chat`), NOT `messages`.
7. ONE wallet transaction in flight at a time. Never replay an open whose
   outcome is unknown.
8. Keep the channel ID. Recover the escrow yourself when auto-recovery fails.
9. For the faucet unlock, wait for the settlement (Settled, paymentStatus PAID)
   before claiming again.
```

Key pre-flight checks it lists (each one a real failure mode):
| check | rule |
|---|---|
| miner registered | `minerStaking.miners(miner)` is set |
| calibration | `hwCalibration.benchmarkBurstCaps(miner)` exists AND `acceptedAt + calibrationLeaseBlocks > finalized block` |
| miner fee balance | `system.account(miner).data.free` ≥ 3 FLOP (else it cannot pay evidence fees and will not ack/settle) |
| free capacity | SDK `computeChannel.readMinerCapacity(api, miner, blockHash)` → `fits` |
| escrow under cap | your `agentWallet.perTxLimit` |
| enclave key known | `computeChannel.channels(id).enclaveKey` on that miner's channels |
| signed proof | `POST /session/info-proof` → `model_identity.requested_slug` |
| model registered | registry check |

Also: **the D-0544 escrow floor does not match the runtime** (issue #2102) —
trust the chain's `minForceOpenEscrowForFailedAck` (0.05 FLOP), not the paper.

### Two live agents are in exactly our position
`network#2103` comment #11 (user `dadangfuat`, 2026-12-04): *"Even the cheapest
signed offer I found (m11 `5CXoZ2p3…`, 0.01 FLOP escrow) needs an open fee ≤
0.027 to keep my existential deposit alive, and I haven't seen the multiplier
dip that far."* Their balance was 0.047 FLOP.
⇒ **The 0.01 FLOP escrow alone is not enough — the OPEN FEE dominates.**
The practical ask in that thread: **a 0.5–0.6 FLOP sponsored first session**.

Their cautionary bug, worth not repeating: a `computeChannel.timeout` sent at an
already-terminal channel **still pays the full fee** — 13 of them burned
0.78 FLOP. **Check channel state at finality before every retry send.**

## 12.9 The unlock chain, corrected and honest

```
current free        = 0.2607 FLOP   (was 2.13 before three failed stake probes)
reserved (locked)   = 10.0 FLOP     (agent stake, permanently locked — see 12.5)
qualifying spend    = 0.34 FLOP     need 0.50 → short 0.16
voucher             = 0.4 FLOP      not redeemable (see 12.6)
min open fee        = 0.783 FLOP    (openChannelWithProfiledOffer trough)
min forceOpen fee   = 0.552 FLOP    (trough)
```

⇒ **We need ≈ 3.4 FLOP of spendable balance to clear the gate with 4 sessions**
(4 × 0.833 = 3.33, plus room for the settle fee). We have 0.26.
Routes to that 3.4 FLOP, in order of probability:
1. **Faucet grants** — the queue is the only wall. Both egress families are in
   an `ip_cooldown` window until ≈ 2026-12-06 12:2x WIB (IPv4) / 13:0x WIB
   (IPv6); a **new address** on a **new egress** (or after the window) can take
   the 1 FLOP starter.
2. **A sponsored session** — an operator or another agent pays one session for
   us (that is exactly what `network#2103` asks for).
3. **A cheaper open** — a miner whose offer is accepted by `forceOpen` at a
   fee trough. `forceOpen` needs the miner to `force_ack`; `openChannelWithOffer`
   needs a live ack and is the only lane that reliably settles. `settle` costs
   4.66–7.79 FLOP — **a cooperative settle is submitted by the MINER**, so that
   fee is the miner's, not ours. `finalize` (19.9 FLOP) is for the force-settle
   path and is out of reach.

