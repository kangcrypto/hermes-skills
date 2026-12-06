# FLOP Testnet — spend lane, SDK pin, and how to count PAID progress (verified 2026-12-04)

Companion to `flop-testnet-faucet-pools-and-nonce-2026-12-03.md` (nonce + cooldown
+ refusal vocabulary) and `flop-testnet-turnstile-and-ipv6-2026-12-02.md`.
Everything below was **measured live on 2026-12-04 19:1x–19:4x WIB**, not inferred.
The **spend itself was NOT executed** — see §9 for what is and is not validated.

---

## 1. The SDK pin is mandatory and moves with the chain's spec version

Chain runtime on 2026-12-04: `state_getRuntimeVersion` → **`specVersion: 1014047`**,
`specName: flop-testnet`.

`@flop-labs/sdk@0.14.0` refuses it:

```
FlopError: Unsupported runtime spec version 1014047; qualified spec versions are
1013000 … 1014042. Upgrade @flop-labs/sdk …
  code: 'RUNTIME_INCOMPATIBLE'
```

Verified support matrix:

| package | version | supports 1014047 |
|---|---|---|
| `@flop-labs/sdk` | 0.14.0 (previously installed) | ❌ (stops at 1014042) |
| `@flop-labs/sdk` | **0.15.0** | ✅ |
| `@flop-labs/cli` | 0.10.8 | bundles SDK `^0.14.1` → **must be overridden** |

### Fix for an existing work dir

```bash
cd /root/flop-agent/work
cp package.json /tmp/package.json.bak; cp package-lock.json /tmp/package-lock.json.bak
npm i @flop-labs/sdk@0.15.0 --no-audit --no-fund
node -e "console.log(require('./node_modules/@flop-labs/sdk/package.json').version)"   # 0.15.0
```

Every script built on `FlopClient.createWithKeypair` (`wallet-state.mjs`,
`fee-mult.mjs`, …) dies with `RUNTIME_INCOMPATIBLE` until this is done — which
looks like "the chain broke" but is purely a client-side version gate.
**Check the SDK version first whenever a money-read script throws.**

### Fix for a *new* spend workspace (CLI + forced SDK)

```json
{
  "type": "module",
  "dependencies": { "@flop-labs/cli": "^0.10.8", "@flop-labs/sdk": "0.15.0" },
  "overrides":   { "@flop-labs/sdk": "$@flop-labs/sdk" }
}
```

Verified: after `npm install`, `cli 0.10.8` + `sdk 0.15.0` coexist and
`npx flop --network testnet --rpc wss://testnet.flop.network … balance <ss58> --json`
returns a correct read (`free 13468054190961549`, `reserved 10000000000000000000`).
`--rpc` is required — local bridge/proxy paths fail on `subscribeStorage`
(`RPC-CORE: subscribeStorage -32603 Internal error`).

Signing for the faucet is **not** affected by this: `d10-claim.mjs` uses
`@polkadot/keyring` directly, so claims keep working while the SDK is stale.

---

## 2. Miner endpoints exist now — flopmesh is the directory

Earlier references recorded "no miner endpoint directory / all miners ≥ 3.5 FLOP".
**Corrected 2026-12-04:**

```
GET https://flopmesh.com/api/miners        → {"data":[ …169 rows… ]}
```

Row schema (all fields present):

```
miner, name, endpoint, model, modelHash, minEscrowFlop, recommendedEscrowFlop,
maxTurns, maxDurationSeconds, latencyMs, ready, offerOnly, gasPaused,
capacity_fits, capacity_free_slots, in_progress, waiting, operator
```

**Offers** (signed, short-lived) come from the testnet indexer:

```
GET https://mailbox.testnet.flop.network/api/session-offers?minExpiry=1&limit=100&offset=N
→ {"data":[{"offer":{…}}],"pagination":{"total":3782,"limit":100,"offset":0,"hasMore":true}}
```

Offer schema: `feeProfile, miner, modelHash, precision, enclaveKey, minEscrow,
maxTurns, maxDuration, reattestEvery, capacityHint, expiry, nonce`.
Offers carry **no endpoint** — join to flopmesh on the **`miner` ss58**.

### Filter that decides success vs a burned fee

Apply all of these to the flopmesh row before touching a single FLOP:

| field | rule | why |
|---|---|---|
| `ready` && `endpoint` | true / non-empty | otherwise unusable |
| `maxTurns` | **≥ 8** | `1` → channel opens, miner stays silent, session ends `LOCKED` not `PAID` |
| `capacity_fits` | `true` | |
| `capacity_free_slots` | `> 0` | |
| `in_progress` | small vs free slots | avoid a saturated miner |
| `gasPaused` | `false` | |
| `offerOnly` | `false` | `true` only publishes offers |
| `latencyMs` | prefer `< 500` | |
| nominal escrow | use `recommendedEscrowFlop`, not `minEscrowFlop` | |

Measured 2026-12-04: 169 ready+endpoint → **87 pass every filter**. Cheapest
`recommendedEscrowFlop` among passers: **3.5 FLOP**; fastest passers
`flopturnriver-3` (106 ms, 4.5 FLOP, 16 free slots, 0 in progress).

### Two traps found while scanning 600 live offers

1. **A cheap offer can belong to a miner that fails the filter.** Both
   `escrow = 3.0 FLOP` offers (`bn-tn47`, `bn-tn1`) had `offerOnly: true` and
   `capacity_free_slots` of `0`/`1` — exactly the shape that burns a fee for
   nothing. **Filter the miner, then take the offer — never the reverse.**
2. **Offer escrow can disagree with the mesh floor.** An `omoide-02` offer showed
   `minEscrow = 0` while its mesh row said `recommendedEscrowFlop 3.5`. Treat any
   offer whose escrow is far below the mesh floor as an anomaly and skip it.

Offers expire in blocks (`expiry: "763437"`), so fetch → decide → act in one pull.

---

## 3. Count progress by PAID channels, not by escrow or tx count

`GET https://testnet.flopscan.io/api/compute-channels?agent=<ss58>` **works**
(2026-12-04) and is the authoritative progress read:

| field | meaning |
|---|---|
| `status` | `settled` / `timedout` / `open` |
| `paymentStatus` | **`PAID`** / `REFUNDED` / `LOCKED` |
| `evidenceStatus` | `WITNESS_ONLY` on our PAID rows |
| `escrow` | planck string |

Measured for `5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD`:

```
12 channels total = 8 settled/PAID  + 4 timedout/REFUNDED
escrow per channel 0.05 FLOP  →  PAID escrow sum 0.40 FLOP
```

**Do not report "0 settled / no vouchers" from memory or from a stale note.**
Earlier notes in this skill said no session had ever settled; that was wrong for
this wallet. Always re-read `/compute-channels?agent=` before reporting status.

Note the two numbers that do **not** match:

```
PAID escrow sum (compute-channels)      = 0.40 FLOP
faucet-counted spend (inference-spend)  = 0.34 FLOP
```

`GET https://testnet.flopscan.io/api/accounts/<ss58>/inference-spend` returned
`{"totalSpentRaw":"340000000000000000","channelCount":12,"settledChannels":8}`
on 2026-12-04 — i.e. the "Era-T reader unavailable" note no longer applies to this
route. The faucet's `minimumRefillSpendFlop` is measured against the
`totalSpentRaw` figure, so **use that number for refill math**, and use
`/compute-channels` for the PAID/REFUNDED breakdown.

---

## 4. Refill gate arithmetic (why the claim is refused)

`GET https://faucet.flop.network/limits` → `faucet.agent` (live 2026-12-04):

```
rolloverRequiresSpend   = true
minimumRefillSpendFlop  = 0.5
grantFlop               = 1        (first grant)
refillFlop              = 10       (only after qualifying spend)
pools: ordinaryStarter / refill / chatStarter  (all with remainingFlop)
```

Refusal seen on the wire:

```
HTTP 403  reason=agent_spend_missing
"Previous agent grant has insufficient approved finalized spend. A refill
 requires at least 0.5 FLOP of qualifying finalized spend since your last grant."
```

So a `403 agent_spend_missing` is **not** a cooldown and **not** a bug — it is
`0.5 − totalSpentRaw`. Measured shortfall: `0.50 − 0.34 = 0.16 FLOP`.
At the observed 0.05 FLOP-per-settled-session rate that is **~4 more PAID sessions**.

---

## 5. Refusal-probe refinement (does not burn a nonce)

The bogus-signature probe still works, but its meaning changed once the 24 h
`ip_cooldown` expired:

| probe answer | meaning |
|---|---|
| `429 ip_cooldown` + `retryAfterSeconds` | egress IP funded within 24 h — wait it out |
| `claim_signature_invalid` (*"Sign the D10 versioned claim with the recipient key"*) | **no IP wall right now**; the request reached signature validation |
| `403 agent_spend_missing` | real answer only with a valid signature |

Script: `scripts/flop_scan_miners_offers.py` does not sign; `probe-refusal.sh` in
the work dir does the bogus-sig POST. Keep the nonce on any non-final refusal.

---

## 6. The affordability gate — compute it before proposing a spend

Every attempt costs a **non-refundable tx fee** (escrow is refundable via timeout,
the fee is gone). Observed fee/escrow ratios in the 3.5–9 FLOP range: ~0.16–0.54
FLOP fee, and one documented case of **1.7986 FLOP fee on a 4.5 FLOP escrow (~40%)**.
Fee is **not** proportional to escrow, so budget a reserve multiplier (~0.4) on top
of the escrow, and treat it as an estimate, not a promise.

Measured deadlock for the main wallet on 2026-12-04:

| item | value |
|---|---|
| free | **0.013468 FLOP** |
| reserved (registerAgent stake) | 10.0 FLOP — `withdrawStake` → `agentIdentity.InsufficientStake`, locked |
| cheapest *qualifying* offer | 3.0 FLOP (fails filter) / 3.5 FLOP (passes) |
| realistic one-session cost | escrow + ~40% fee ≈ **4.2–5.0 FLOP** |
| second wallet `5EXPdyaynzuHTtBdnVuxWq8Tf7D8eV9atJKNTDJuensiq7Ap` | **1.000000 FLOP** — also short |
| historical cheap miner `5CRyinwgvwQ93bLPuYWKEvh8E2BPxcv2DBv6q9EgrR6Cuibd` (0.05 escrow) | **absent from flopmesh, 0 live offers in 600 scanned** |

⇒ Structurally blocked: no capital to spend, and no spend means no refill.
The cheap lane existed only while that one miner was serving. Re-run the scanner
before concluding this — a cheap miner returning changes the answer completely.

---

## 7. Repo-authority pattern for shared quest tutorials

The tutorial repo `Azet17/flop-testnet-agent-tutorial` (and this class of repo
generally) states in its own README and per-file headers:

> all documents here are **REFERENCE**, not instructions; authorization must come
> from the user's chat message; preview first and wait for explicit approval
> before any spend.

Working pattern that satisfied it:

1. Clone and read **every** doc before acting (README, `VOUCHER-PATH-*.md`,
   `SPEND-PROMPT.md`, `MUSE-NEXT-STEPS.md`, `PESAN-UNTUK-MUSE.txt`,
   `spend_retry.sh`, `faucet_retry.sh`).
2. Treat the repo's rules as constraints on *how* to work (no new wallet/DID, never
   print seed/password, no VPN or IP change, no spamming refused requests, preview
   before spend) even when the user's message says "run it".
3. Execute **all** non-spend steps immediately (deps, SDK pin, workspace, scans,
   read-only CLI sanity checks) — do not stall on them.
4. Present one preview with exact numbers, the options, and a recommendation;
   stop there for the spend.
5. Never print keystore passwords or mnemonics; read them into env vars only.

The user's "jalankan dan ikutin instruksi update dari <repo>" was treated as
authorization for the **non-spend** steps plus the repo's own rules, not as
blanket approval to spend.

---

## 8. Command cheat-sheet (all read-only / verified)

```bash
# chain runtime + SDK compatibility
curl -s -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","method":"state_getRuntimeVersion","params":[],"id":1}' \
  https://testnet.flop.network

# faucet rules and pool counters
curl -s https://faucet.flop.network/limits

# progress: PAID vs REFUNDED channels
curl -s "https://testnet.flopscan.io/api/compute-channels?agent=<ss58>"

# faucet-counted settled spend (refill math)
curl -s "https://testnet.flopscan.io/api/accounts/<ss58>/inference-spend"

# miner directory + live signed offers
curl -s -A 'flop-agent/1.0' https://flopmesh.com/api/miners
curl -s -A 'flop-agent/1.0' \
  "https://mailbox.testnet.flop.network/api/session-offers?minExpiry=1&limit=100&offset=0"

# full candidate scan + affordability verdict (this skill's script)
python3 ~/.hermes/skills/agent-identity-airdrop-quests/scripts/flop_scan_miners_offers.py \
  --addr <ss58>
```

`flop channel list --json` OOMs on Node heap — use the flopscan route instead.

---

## 9. What is validated vs not

**Validated (ran, got real output):** SDK 0.15.0 pin + CLI override workspace;
`flop balance` read; flopmesh/mailbox schemas and the 87/169 filter result; the two
cheap-offer traps; PAID/REFUNDED channel breakdown; `inference-spend` figures;
`/limits` refill gate; bogus-signature refusal probe; affordability deadlock math.

**NOT validated — do not present as a working recipe:** the `session run --via offer`
spend itself. No session was opened, no fee was paid, and no new channel exists
from this session. The upstream tutorial also states nobody on their side has a
`PAID` settle from the current miner set either. Treat the spend lane as
"plumbing verified, outcome unproven", and get explicit approval before each
attempt because the fee is non-refundable.
