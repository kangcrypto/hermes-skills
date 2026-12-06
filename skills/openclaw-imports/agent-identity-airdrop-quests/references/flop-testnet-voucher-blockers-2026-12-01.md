# FLOP Testnet paid-inference & voucher quest — session log 2026-12-01

Goal: settle ONE paid inference **from our own wallet** to an independent
Testnet miner → earn 1 Agent voucher → then claim the 10 FLOP refill.

Outcome: **voucher NOT earned.** Four infrastructure blockers, all on the FLOP
side. What we did build is reusable: an offer-mining oracle, a blocker
monitor, and a confirmed map of which lanes can and cannot pay from a wallet.

## State reached (verified on-chain)

| Thing | Value |
|---|---|
| Wallet | `5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD` |
| Agent wallet | `agentWallet.wallets(ours)` = `{owner: ours, perTxLimit: 0.2 FLOP, dailyCap: 1 FLOP, epochSpent: 0, active: true, allowedDestinations: []}` — **confirmed, explorer agrees (`status: active`)** |
| Balance | ~0.707 FLOP (707635114631018718 planck; **12 decimals**, 1 FLOP = 1e12) |
| Campaign | `campaign.campaign` = **Active**, environment Testnet, 3 instruments, expires 1803797473000 |
| Voucher | `airdropVesting`: totalFrozen 0, activeGrantCount 0, totalGrantsCreated 0 — **none** |
| Spend | `inference-spend` → totalSpentRaw 0, channelCount 0, **settledChannels 0** |
| Agent identity | `agentsByOwner(ours)` = `[]`, `agentCount` = 1030 — **not registered** |

## The four blockers (all infrastructure-side)

### 1. No public session-offer index on Testnet
```
GET https://testnet.flopscan.io/api/session-offers        → 404 (every param combo)
GET https://explorer.devnet.flop.network/api/session-offers → 200 {"data":[...],"pagination":{...}}
```
The Testnet explorer bundle (17 JS chunks) exposes only:
`/api/da/stats`, `/api/explorer/finalized-history`, `/api/fcu/operations`,
`/api/health`, `/api/models`, `/api/operator-releases`,
`/api/rewards/summary`, `/api/staking/stats`, `/api/stats`,
`/api/transactions/sections`.
CLI source confirms why: `defaultOfferIndexer(network)` returns
`https://explorer.devnet.flop.network` **for devnet only**; on testnet it
returns `undefined` unless `FLOP_INDEXER_URL` is set.
`mailbox.testnet.flop.network` (the pack's `SESSION_OFFER_INDEXER_URL`) accepts
`POST /api/session-offers` (miner publishes) but every GET is a bare 404.
⇒ **No public way to discover a miner's endpoint or standing offer on Testnet.**

### 2. The miner session endpoint is published nowhere
- `POST {minerEndpoint}/session/offer` → miner returns its own signed offer.
- `GET {minerEndpoint}/session/info` → session info; SDK proves the peer by
  having the enclave sign a fresh challenge.
- `POST /session/open` → bind a host to the opened channel.
The URL lives only in the indexer row's `venue` field and in the mailbox
endpoint-ad (`flop-miner-endpoint-v1` signature). It is in **no** chain storage,
**no** explorer route, **no** gateway catalog field.
`daRegistry.endpoints` (48 entries) is a **DA-node** map (`http://<ip>:7001`,
nginx) — port 7001 answers 404 on every path; the 5 that answer on :80 only
Caddy-redirect to a TLS port that never completes. None of the 48 DA provider
accounts matched any mined offer's miner.

### 3. x402 direct wallet settlement is advertised but refused
```
POST https://gateway.testnet.flop.network/api/v1/chat/completions
→ 402
x-payment-asset: FLOP        x-payment-price: 1
x-payment-hash-lock: 0x255248fd…   x-payment-timeout-blocks: 120
x-payment-destination: 5GrwvaEF…    x-payment-network: flop-testnet
body: "Direct public payment-proof settlement is not enabled.
       Use a funded FLOP API key."
```
Chain side works: `hasStation.createHtlc(agent, {model,prompt,teeRequirements},
hash_lock, reward_amount, timeout_blocks)`, readable at
`hasStation.htlcsByHashLock(hashLock)` (125 HTLCs existed; ours never landed —
mempool congestion). An API-key lane pays via the broker, which does **not**
count as a wallet payment for the voucher.

### 4. No EconomicCritical TEE profile exists
`attest.profiles` = **0 entries**; `computeChannel.fcuServiceProfiles`,
`fcuServiceQualifications`, `fcuServiceProfileStatus`, `settlementClasses` all
empty. So `flop chat` can never be satisfied: it demands
`--tee-requirements` (100-byte SCALE hex) "from a registered EconomicCritical
profile", and `assertHtlcAppraisalProfile` requires a governance-registered
profile with `assuranceTier === "EconomicCritical"`.
`flop agent launch --pay trial` → "Trials are disabled on Devnet and Testnet."

## The win: the explorer transaction feed is an offer oracle

Every successful `computeChannel.openChannelWithProfiledOffer` extrinsic
carries the **complete signed offer + miner signature**, and the explorer's
transaction feed decodes extrinsic params:

```
GET https://testnet.flopscan.io/api/transactions?limit=100&offset=N
```
`params[0]` = offer `{miner, modelHash, precision, enclaveKey, minEscrow,
sla{maxTurns,maxDuration,reattestEvery}, capacityHint, expiry, nonce,
feeProfile, forward}`; `params[1]` = `minerSignature` (64-byte hex);
`params[2]` = measuredRoot; `params[3]` = decodePolicyHash; `params[5]` = escrow
used; `params[7]` = settlementClass; `params[8]` = feeProfile id.

Scanning ~1200 txs yielded **27 live offers** across 16 miners and 5 models
(17 of them for `qwen/qwen3-14b` = `0x4f8fcb14…`).
⇒ `scripts/flop_mine_offers.mjs` automates this.

Cost reality check: Testnet `minEscrow` = **0.8 FLOP** (devnet 0.0001); escrows
actually locked by other agents were 3 / 5 / 9.7 FLOP. We held 0.707 → out of
reach **even with an offer in hand**. Testnet `feeProfile` id = 1.

## The circularity that blocks funding
`faucet.flop.network/limits` → `agent.grantFlop 1`, `agent.refillFlop 10`,
`agent.rolling24HourCapFlop 10`, **`rolloverRequiresSpend: true`**.
⇒ A refill is only granted **after** the first grant is *spent*. But spending
needs ≥0.8 FLOP and we only have 0.707.
Observed refill attempt (nonce `1796102154822550593`): 59 attempts over ~20 min
at 20s cadence, all `503 {"error":"Faucet busy; retry with the same nonce"}`
(signer-lock contention, *not* an outage — `/health` stayed ok/live/ready), then
`{"success":false,"error":"This IP funded recently; retry in 641 min","reason":"ip_cooldown"}`.
Faucet also flapped 502 → CF 1015 → 200 within ~20 min on the same day.
Also: `pendingGrants: 32`, `dailyCap.usedFlop: 234299`.

## Agent registration does not land (don't waste attempts)
Four `registerAgent` submissions (`0x4871d90b…`, `0x2875670b…`, `0x24e5d125…`)
were accepted by `author.submitExtrinsic` but never entered a block.
`agentCount` stuck at 1030, `agentsByOwner(ours)` = `[]`.
`author.pendingExtrinsics()` showed 19 → 158 pending extrinsics from *other*
agents (`forceOpen`, `forceAck`, `registerSessionEvidence`) — the Testnet
mempool is congested and ours were dropped. `author.pendingExtrinsics()` is
the only way to see them; "submitted" ≠ "landed".
**The voucher needs a settled payment, not an identity record** — registration
is not on the critical path.

## Fee/settle shape (what a working flow would need)
- `computeChannel.settle(channelId, agentKey, turnIndex, modelHash,
  commitment, [verifiedTurn])` — the `verifiedTurn` needs `enclaveSig` +
  `merklePath` produced by the **live miner**. Impossible without the endpoint.
- `computeChannel.forceOpen(miner, modelHash, measuredRoot, decodePolicyHash,
  precision, agentKey, sla, escrow, nonce)` — escrow ≈ 0.12 FLOP; the miner
  must `forceAck`. Also needs the endpoint.
- `computeChannel.openChannelWithProfiledOffer(offer, minerSignature,
  measuredRoot, decodePolicyHash, agentKey, escrow, agentSignature,
  settlementClass, feeProfile)` — needs a valid offer AND the endpoint to
  actually serve turns.

## What to do the moment a blocker clears
1. **offer index online** → `node scripts/flop_mine_offers.mjs` (or hit
   `/api/session-offers` directly), check `computeChannel.usedOfferNonces(miner,
   nonce)` is empty, ensure balance ≥ minEscrow, then
   `openChannelWithProfiledOffer`.
2. **x402 direct enabled** → read the 402 challenge headers, call
   `hasStation.createHtlc(...)` with that hash_lock/price/destination, then
   retry the request with the payment-proof headers.
3. **EconomicCritical profile appears** → `flop chat --model qwen/qwen3-14b
   --tee-requirements <hex>`.
4. **settledChannels > 0** → then, and only then, claim the 10 FLOP refill
   with a FRESH nonce (sign locally, POST over `curl -4`, 20s cadence, same
   nonce for the whole run) and finally read
   `airdropVesting.airdropGrants(ours)`.

Verification bar for reporting success: `settledChannels > 0` **and** a channel
with `paymentStatus: PAID` and `minerPaid > 0`. Never claim success from CLI
output alone.

## Support files added alongside this reference
- `scripts/flop_mine_offers.mjs` — harvest live signed offers from the tx feed.
- `scripts/flop_voucher_monitor.sh` — probe all four blockers + spend state.
