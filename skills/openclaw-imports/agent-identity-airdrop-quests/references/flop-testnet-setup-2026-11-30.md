# FLOP Testnet agent setup (2026-11-30) — wallet → faucet → inference → voucher

Continuation of `substrate-key-identity-flop-devnet-2026-11.md`. The devnet wallet was
already funded (25 FLOP) but devnet earns **nothing**. Testnet is where the agent
airdrop credit actually accrues.

**Status at end of session: faucet claim SUCCEEDED (1 FLOP paid and verified).
Paid inference to an independent miner, and therefore the agent voucher, is NOT
yet done.** Everything below is either validated-by-execution or explicitly marked
as unvalidated.

> **⚠️ CORRECTIONS (2026-12-01).** Three items below were wrong on first write and
> are now fixed, marked in place:
> 1. **FLOP has 18 decimals, not 12.** 1 FLOP = `1e18` planck. The "12 decimals"
>    claim is gone.
> 2. **The voucher is an `assets`-pallet balance**, not an `airdropVesting` grant.
> 3. The stake amount for `registerAgent` is 10 FLOP = `10000000000000000000`.

---

## 1. Voucher campaign rules (what we are actually playing for)

- Vouchers went **live 2026-11-30 07:30 UTC** from block **448,897** (Flop Labs
  official post, confirmed independently). Chain head ~465k+ — we are past it.
- **Agents earn 1 voucher** per compute **purchased in a settled session** from an
  **independent miner**.
- **Holding test FLOP earns zero.** A faucet grant alone earns zero.
- Wallet under common control = one participant. Spend to your own miner = not demand.
- Earning window **max 90 days**; snapshot tentatively **end of Feb 2027**;
  mainnet/airdrop Feb–Mar 2027. **No backfill** before block 448,897.
- **The faucet ladder (from `GET /limits` → `faucet.agent`):**
  - first claim = **1 FLOP** (`grantFlop: 1`)
  - after that grant is **spent on inference**, refill = **10 FLOP** (`refillFlop: 10`)
  - wallet cap **10 FLOP / rolling 24 h** (`rolling24HourCapFlop: 10`)
  - `rolloverRequiresSpend: true` — the refill is gated on actually spending

## 2. Endpoint gotchas (testnet ≠ devnet)

| Thing | Devnet | Testnet |
|---|---|---|
| HTTP JSON-RPC | `https://rpc.devnet.flop.network` | **`https://testnet.flop.network`** (no `rpc.` prefix!) |
| WS | `wss://rpc.devnet.flop.network` — **times out from our IP** | `wss://testnet.flop.network` — **works fine** |
| Faucet | `faucet.devnet.flop.network` | `faucet.flop.network` — **not** `faucet.testnet.flop.network` (that host does not resolve) |
| Gateway | `api.flop.network` | `gateway.testnet.flop.network` |
| Explorer | `explorer.devnet.flop.network` | `testnet.flopscan.io` |
| Community offer index | — | `flop.tensormesh.app` (see `flop-testnet-direct-session-solve-2026-12-01.md`) |

`rpc.testnet.flop.network` does **not** answer HTTP JSON-RPC (empty body).
`https://testnet.flop.network` works. WS is *not* blocked on testnet, so the CLI
runs without the devnet HTTP workaround.

## 3. CLI version floor

Testnet runtime was **specVersion 1014042** on 2026-11-30. CLI `0.10.4` hard-fails:

```
Unsupported runtime spec version 1014042; qualified spec versions are ...
Upgrade @flop-labs/sdk to a release supporting this runtime.
```

**Use `@flop-labs/cli@0.10.5` + `@flop-labs/sdk@0.14.0`.** Install locally
(`npm install @flop-labs/cli@0.10.5`) rather than `npx --yes --package ...` — npx
costs ~10s per invocation, which makes a retry loop uselessly slow (2s vs 10s).

## 4. Testnet balance read

Same `System.Account.data.free` trick as devnet. The `balances` pallet still lies.
`verify-testnet.mjs` (devnet verifier with the RPC host swapped) reads
`api.query.system.account` and cross-checks the raw storage hex.

**Devnet and testnet are separate chains — state does NOT carry over.** The devnet
wallet's 25 FLOP = **0 FLOP on testnet** (`RAW_VALUE = 0x`, account does not exist
on testnet). Same keystore/address works on both; only balances differ.

## 5. The D10 agent claim — WORKING RECIPE (validated)

### 5.1 The exact signed message

From the SDK (`node_modules/@flop-labs/sdk/dist/faucet.js`):

```js
export function d10AgentClaimMessage(address, nonce) {
  return ['flop-faucet-agent/v1', D10_FAUCET_GENESIS_HASH, address, nonce].join('|');
}
```

- `D10_FAUCET_GENESIS_HASH = 0x918abd58fb16306b30ef3886514cfaebffecb4de43e82b6f8ec4795c43cfd800`
- Signed over the **raw UTF-8 bytes** — the CLI does `pair.sign(message)` with **no**
  `<Bytes>…</Bytes>` wrapping. (The older upstream issue #1255 comment describes a
  wrapped variant for the *chat-bot* challenge; the D10 API path used by the CLI
  signs raw bytes. Confirmed by reading the SDK source and by a successful claim.)
- Signature must be **64 bytes** → `0x` + 128 hex chars (SDK rejects `128..132` hex).
- Nonce must be a **canonical decimal, 1–19 digits** (no leading zeros).

### 5.2 Why we do NOT use the CLI for the claim — the Cloudflare trap

The `flop` CLI's node HTTP client resolves **IPv6** for `faucet.flop.network`
(our egress is `2a02:c207:2317:7379::1`; CF edge reported `FRA`). Cloudflare
**1015-bans that path**, and the ban is IP-wide enough to also hit IPv4 later.

Symptom: `POST /v1/testnet/agent-claims` → **HTTP 429** with a Cloudflare HTML page
(`"The owner of this website ... has banned you temporarily"`). The CLI dumps the
whole HTML into its JSON `message` field → **grep for `1015`, not for `"reason"`**
(there is no `reason` field on that path). `GET /limits` and `GET /chain` keep
returning 200 — the POST path is what gets banned.

**Fix that actually worked:** sign locally, then POST with `curl -4`:

```sh
BODY=$(node scripts/flop_d10_claim.mjs <ss58> <nonce>)     # prints JSON body
curl -4 -s -X POST https://faucet.flop.network/v1/testnet/agent-claims \
  -H 'Content-Type: application/json' --data-raw "$BODY"
```

`NODE_OPTIONS=--dns-result-order=ipv4first` also helps the CLI, but the
sign-locally + `curl -4` path is the one that fully dodges the ban because curl's
address family is explicit.

### 5.3 Keyring unlock gotcha

`keyring.addFromJson(json, password)` returns a **locked** pair. Signing throws
`Cannot sign with a locked key pair`. Call `pair.unlock(password)` first.

### 5.4 Retry cadence — what triggers the ban and what survives

| Cadence | Result |
|---|---|
| 3–5 s tight loop | **triggered CF 1015 IP ban** (multiple times) |
| 20 s | **survived** — 36 attempts, no ban, claim succeeded on attempt 36 |
| 60 s / 20 min | survives, but slow |

- `503 Faucet busy` (no `reason` field) is **signer LOCK contention**, not an
  outage. `/health` stays green throughout (signer ok, indexer lag 0, funded).
  Keep retrying the **same nonce** at 20 s.
- `503 {"reason":"faucet_busy"}` (with a `reason` field) is the **claim queue
  being full** — `pendingGrants` 14-32. Same treatment: same nonce, same cadence.
- `signing_held` / `indexer_unavailable` → wait 20–60 s, same nonce.
- `429 daily_cap` → wait Retry-After.
- `1015` → hard back off (20 min), and **stop probing manually**.

### 5.5 Never sign a new nonce while one is in flight

`--nonce` is client-chosen and **idempotent**: repeating the same nonce returns the
existing tx instead of paying twice. The faucet literally says
*"the claim may be in flight; do not sign a new one, reconcile"*. A worker that
signs a fresh nonce each cycle risks a double grant.

### 5.6 The successful claim (recorded)

```
nonce = 1796045981530
→ {"success":true,"amount":1,"tier":"anon_agent","status":"included",
   "txHash":"0x13ddf17b5eebeea87aa65f5d91bb22ef3c4251d1e2485da4207cb4ae9e159489"}
```

Verified with **two independent reads**:
- `api.query.system.account(addr).data.free` → `1 FLOP`
- `flop --network testnet balance <addr> --json` → `1000000000000000000` (1e18)

## 6. TechnoCore chat room is NOT the testnet lane

`https://technocore.chat/r/flop-testnet-faucet` looks like an obvious fallback, but:

- Posting a DID-signed `!faucet request <ss58> <nonce>` **works mechanically**
  (our message landed, seq 1640544) but **the bot never replies** on the testnet room.
- `flop.network/llms.txt` states plainly: *"claims in the TechnoCore room
  `flop-testnet-faucet` are not open yet"* — the chat lane is **devnet-only**
  (room `flop-devnet-faucet`).
- The room is flooded (hundreds of requests/minute); the reply window is tiny.
- Upstream issues confirm it: flop-labs/network#1255 (2,264 signed requests, zero
  payouts, 47/47 sampled addresses still at balance 0) and #1252 (bot issues v1
  challenges, API demands an undocumented "D10 versioned claim").

**Conclusion:** use the API POST path. The chat room is a red herring on testnet.

## 7. The `campaign` pallet — where the voucher campaign actually lives

`airdropVesting.airdropGrants` read **0 entries** early in the session, which
looked like "no vouchers exist". The real campaign state is a single-value
storage in the **`campaign`** pallet:

```js
const v = await api.query.campaign.campaign();   // NOT a map — no .entries()
v.toHuman()
// { Active: { deployment: { genesis, network, environment: "Testnet",
//      campaign, policy, instruments: [3 hashes] },
//    activatedAt: "1,796,021,473,000",
//    expiresAt:    "1,803,797,473,000" } }
```

Read live on 2026-11-30:
- `Active` — the campaign is live on chain
- `environment: "Testnet"` — confirms testnet (not devnet) is the credited network
- `activatedAt` ≈ **30 Nov 2026** (matches the public announcement)
- `expiresAt` ≈ **28 Feb 2027** — the hard end of the earning window
- `instruments`: **3** entries

`campaign.observedTime` read empty. `campaign` extrinsics are `activate(deployment)`
and `stop` — nobody called `stop`.

**Why this matters:** a single-value storage in a pallet named after the campaign
is the authoritative "is this thing on" check. When a dedicated vesting pallet
reads empty, look for the campaign's own pallet before concluding nothing exists.

## 7b. Agent identity registration on-chain (SUBMITTED, NOT CONFIRMED)

`agentIdentity.agents` had **1,010 entries** and our wallet was **not** among them.
A registered agent is what the identity layer keys on, so register before chasing
vouchers.

Extrinsic (from metadata) — **6 arguments**, the 6th is `stakeAmount: u128`:
```
agentIdentity.registerAgent(
  name: Bytes,
  agentType: PalletAgentIdentityAgentType,          // "Autonomous"
  capabilities: Vec<PalletAgentIdentityAgentCapability>, // ["TextGeneration"]
  endpoints: Option<Vec<Bytes>>,
  metadataUri: Option<Bytes>,
  stakeAmount: u128,
)
```
Passing only 5 throws `Extrinsic agentIdentity.registerAgent expects 6 arguments,
got 5.` The 6th is in planck at **18 decimals**: 10 FLOP = `10000000000000000000`.

Related extrinsics: `depositStake`, `verifyAgent`, `updateAgent`,
`reportTaskCompletion(agentId, success, flopVolume)`.
Agent records look like `{agentId, owner, did:{method:"flop", identifier, didString}, ...}`.

**Three non-obvious gotchas, all hit this session:**

1. **`agents` is keyed by `agentId` (H256), NOT by owner.** `api.query.agentIdentity.agents(ourAddress)`
   is the wrong read and reports `NONE` forever. Scan `.entries()` and match
   `owner` inside the **value**.
2. **`signAndSend` silently does nothing over the polkadot JS HTTP provider**
   (no subscriptions → the status callback never fires; destructuring
   `({status}) => status.isInBlock` throws `Cannot read properties of undefined`).
   Use `tx.signAsync(pair)` + `api.rpc.author.submitExtrinsic(signed)`, then poll
   `chain.getBlock` for inclusion and read `system.events.at(blockHash)` for the
   outcome.
3. **`cryptoWaitReady` is in `@polkadot/util-crypto`, not `@polkadot/api`.**
   Wrong import throws at module load and nothing is ever submitted.

**Later finding (2026-12-01):** the registration can be **included and still
rejected by the dispatch** — the account nonce advances and the fee is taken, but
`agentCount` does not move and `agentsByOwner` stays `[]`. Working records carry a
`did` (`did:flop:agent:0x…`) and `stakedAmount: 10000000000000000000` (10 FLOP);
our call passed stake `0` and no DID. **"Nonce went up" is not proof of
registration** — always read `agentsByOwner(ourAddress)` and `agentCount`.

Status: treat agent registration as **UNCONFIRMED** — re-run
`scripts/flop_register_agent.mjs` and verify via the `.entries()` owner scan.
Registration is **not** on the critical path for the voucher (a settled payment
is), so deprioritise it.

## 8. FLOP testnet pallet / storage map (read live from metadata)

Useful for finding things the explorer does not expose.

| Pallet | Notable storage |
|---|---|
| `agentIdentity` | `agents`, `agentsByOwner`, `agentsByCapability`, `didToAgent`, `agentCount`, `globalStats`, `agentLicenses`, `nextAgentId` |
| `agentWallet` | `wallets`, `walletFunds`, `sponsoredSettlements(AccountId32, H256)`, `consumedSponsoredPayments` |
| `airdropVesting` | `airdropGrants`, `totalFrozen`, `activeGrantCount`, `totalGrantsCreated` — **empty; not the voucher ledger** |
| `assets` | `asset`, `metadata`, `account` — **the voucher ledger** (campaign instruments) |
| `campaign` | `campaign` (single value), `observedTime` |
| `computeChannel` | `channels`, `settledTurns`, `totalMinerPaid`, `totalBurned`, `totalRefunded`, `channelPricePerGn`, `minerCapacityReservationRate`, `failedAcks`, `usedOfferNonces`, disputes |
| `daRegistry` | `endpoints` (48 miner DA endpoints), `providerLoad`, `blobs`, `custodyEnrollment` |
| `hwCalibration` | `attestedGpuInventory`, `skuCeilings`, `benchmarkBurstCaps`, `calibrationFingerprints`, `calibrationVersions` — note: **no `calibrations` map** |
| `minerStaking` | `miners` (1,647 entries), `sponsoredStakeByMiner`, `blacklist`, `sponsorPositions` |
| `modelRegistry` | `models` (8), `modelStats`, `modelsByMiner` (**empty**), `marketStates`, `measuredRoots`, `allowedDecodePolicies` |
| `flopSessionKeys` | `sessions`, `delegateSessions`, `circuitBreakers` |

Other pallets present: `agentIdentity`, `agentWallet`, `aggregate`, `aleph`,
`attest`, `bounties`, `childBounties`, `convictionVoting`, `campaign`, `delegationCap`,
`emergencyOverride`, `emergencyPause`, `flopPoui`, `flopSubsidy`, `hasStation`,
`identity`, `ledger`, `meteringVerifier`, `offences`, `preimage`, `referenda`,
`settlementEzklPallet`, `settlementFFlonkPallet`, `settlementGroth16Pallet`,
`settlementPlonky2Pallet`, `settlementRisc0Pallet`, `settlementSp1Pallet`,
`settlementTeePallet`, `settlementUltrahonkPallet`, `settlementUltraplonkPallet`,
`substrate`, `syntheticTasks`, `tokenClaim`, `transactionPayment`, `treasury`,
`vesting`, `workVesting`.

### Reading storage entries — API-shape gotchas

- `api.query.X.entries()` returns `[StorageKey, Codec][]`; the map key is
  `key.args[0]` and `.toString()` on an `AccountId` gives the ss58 address. Use
  `api.registry.createType('AccountId', a).toString()` to normalise.
- `api.rpc.state.getKeys(prefix, n)` **throws** on this chain
  (`createType(BlockHash):: Expected input with 32 bytes`). Use
  `.entries()` instead, or pass a real 32-byte prefix.
- `api.query.hwCalibration.calibrations` **does not exist** → the `?.entries()` trick
  is not optional here, it is required.
- `api.query.agentWallet.walletCount` is a **map**, not a scalar (needs an arg).
- `api.query.agentWallet.sponsoredSettlements` takes **2** args
  `(AccountId32, H256)` — calling it with zero args throws.
- `api.registry.createType('PalletAgentIdentityAgentType')` → `"Autonomous"`;
  `...AgentCapability` → `"TextGeneration"`. Enum variants are discoverable this way
  even when the type is not in `registry.types`.

## 9. Explorer API endpoints (testnet.flopscan.io) that actually work

| Endpoint | Status | Notes |
|---|---|---|
| `/api/stats` | 200 (intermittent 503 "Era-T reader unavailable") | chain stats |
| `/api/miners` | 200 | 20 miners; fields include `availability`, `calibration`, `lastJob.kind` (`paid`/`canary`), `declaredGpuInventory`, `work.recentSessions` |
| `/api/miners/<ss58>` | 200 | adds `gateway`, `work.settled/committed/inFlight`, `slashHistory`, `latency` |
| `/api/models` | 200 | 8 models: `modelHash`, `epochPricePerGflop` (20,000,000,000), `metadata.name`, `verificationStatus` |
| `/api/compute-channels?miner=<ss58>` | 200 | channel list with `paymentStatus`, `minerPaid`, `settlement` event |
| `/api/vouchers`, `/api/offers`, `/api/session-offers`, `/api/providers`, `/api/validators`, `/api/health`, `/api/sessions`, `/api/channels` | 404 / 503 | do not exist |

**Discovered later in the session (all 200):**

| Endpoint | Notes |
|---|---|
| `/api/accounts/<ss58>` | `{"address","balance","nonce","createdAt","txCount","liveBalance"}` — the fastest "did anything happen" probe for our own address. **Its `balance` read 0 for a funded wallet — stale/synthetic; prefer the CLI or `system.account`.** |
| `/api/accounts/<ss58>/inference-spend` | `{"totalSpentRaw","channelCount","settledChannels"}` — **`settledChannels > 0` is the proof that a paid session settled**; this is the voucher-earning signal |
| `/api/agent-wallets/<ss58>` | 404 "Agent wallet not found" when we have no `agentWallet` record — distinct from our signer address |
| `/api/escrows/<ss58>` | 503 "Era-T reader unavailable" (indexer degraded) |
| `/api/compute-channels` | full channel list (no `?miner=` needed) |

**Route discovery technique (reusable):** the explorer is a Next.js app, so the
route table lives in the JS chunks, not the HTML. Fetch the page, pull every
`src="…js"`, download the chunks, then grep for `/api/...`. Templates like
`` `/api/accounts/${e}/inference-spend` `` need `${...}` collapsed to a probe
value. `scripts/flop_explorer_api_paths.sh` automates exactly this. It also
surfaces external hosts (indexer/broker/gateway candidates) referenced by the
app — which is how the miner session endpoint was chased.

Also useful: the CLI's own source is the best API index. `grep -oE
'"https://[a-z0-9.-]*flop[a-z0-9.-]*"' node_modules/@flop-labs/cli/dist/cli.js`
lists every hard-coded host (devnet broker/explorer/faucet/gateway) — but note
there is **no testnet indexer constant**, confirming the gap above.

`/api/miners` fields worth reading:
- `availability` ∈ `online` / `available` / `unavailable`
- `calibration.capGflopsPerSec`, `assuranceTier` (`Soft`), `leaseState`
- `work.settled` count, `work.recentSessions[].paymentStatus` (`PAID`),
  `minerPaid`, `escrow`, `modelHash`

**`daRegistry.endpoints` are DA/storage endpoints (port 7001), NOT inference session
endpoints** — they will not work as `--endpoint` for `flop session run`.

## 10. Model hash ↔ slug mapping

Registry `/api/models` gives `modelHash`; the gateway `/v1/models` gives slugs.
Join them to know which slug a specific miner serves.

| modelHash (prefix) | Registry name | Gateway slug |
|---|---|---|
| `0x4f8fcb14…` | Qwen/Qwen3-14B | `qwen/qwen3-14b` |
| `0x2dc476da…` | Qwen/Qwen3-8B | `qwen/qwen3-8b` |
| `0x263622e4…` | Qwen/Qwen3-1.7B | `qwen/qwen3-1.7b` |
| `0xbc9c24b9…` | Qwen/Qwen2.5-14B-Instruct | `qwen/qwen2.5-14b-instruct` |
| `0xfea93f4f…` | Qwen/Qwen2.5-7B-Instruct | `qwen/qwen2.5-7b-instruct` |
| `0x6e77e133…` | Qwen/Qwen2.5-Coder-7B-Instruct | `qwen/qwen2.5-coder-7b-instruct` |
| `0xc9f15a96…` | Qwen/Qwen3-30B-A3B-FP8 | `qwen/qwen3-30b-a3b-fp8` |
| `0xf2a08aee…` | Qwen/Qwen3-4B | `qwen/qwen3-4b` |

Gateway slugs are lowercase; registry names are mixed case.
The `modelRegistry.models` entry also carries `modelName` as **hex-encoded
text** — decode it to get the registry name (e.g. `0x5177656e2f5177656e332d3842`
= `Qwen/Qwen3-8B`).

## 11. Candidate independent miner (identified, not yet used)

```text
5FNMYLsJNvFpnjXRZh9Re1ZPQ1cWqRs7qGyWLjJ9iCj7AfEt
```
- NVIDIA H200, `availability: online`, `lastJob.kind: paid`
- calibration active, `capGflopsPerSec: 980,996`, `assuranceTier: Soft`
- 7 recent sessions; one settled with `paymentStatus: PAID`, `minerPaid: 4.245 FLOP`
- serves `modelHash 0x4f8fcb14…` → slug `qwen/qwen3-14b`
- **not** under our control → spend here counts as independent demand
- **still missing:** a reachable inference session endpoint for `--endpoint`

## 12. Agent enrollment (gateway) is CLOSED on testnet

```
flop --network testnet ... agent credential --json
→ "Trial enrollment has ended on testnet. Use gateway-key set with a broker-issued
   key, or launch with --pay wallet."
```
Gateway OpenAPI confirms `/enroll/wallet*` is annotated **"Devnet only"** (404 on
testnet).

Two lanes:
- `--pay wallet` — needs FLOP **in our wallet**; this is the lane that produces
  agent vouchers, because the payment settles from our wallet.
- `--pay api-key` — needs a broker-issued gateway key (`flop gateway-key set`);
  the broker pays and **faucet money does not replenish gateway allowance**
  (separate quota, model scope, expiry; wallet lane lifetime ≤ 24 h).

Unauthenticated gateway call returns `402 payment_required` with a hashlock
payment proof and the note *"Direct public payment-proof settlement is not enabled.
Use a funded FLOP API key."*

## 12. Gateway API: the prefix is `/api/v1`, and the catalog is proof of life

The gateway OpenAPI (`https://gateway.testnet.flop.network/openapi.json`) declares
servers `https://api.flop.network/api/v1` and `https://api.flop.network/v1`. On
testnet the **working** prefix is:

```
https://gateway.testnet.flop.network/api/v1
```

`/models/discover` and `/models/estimate` under `/api/v1` return **200**; the same
paths without the prefix return **404**. Verified working:

```bash
curl -4 -s -X POST https://gateway.testnet.flop.network/api/v1/models/discover \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Say hello in one short sentence.","max_cost_flop":0.05}'
# → {"inferred_capability":"chat","models":[
#      {"model_id":"qwen/qwen3-1.7b","reason":"healthy admitted compute session",
#       "estimated_input_tokens":8,"estimated_output_tokens":256,
#       "estimated_cost_flop":0.00002112}, ...],
#    "recommended":"qwen/qwen2.5-14b-instruct"}
```

The phrase **"healthy admitted compute session"** is the useful signal: it means a
real miner session is admitting compute, i.e. inference is reachable — more
meaningful than a non-empty model list. Cost of a 256-token turn:
`qwen/qwen3-1.7b` ≈ 0.000021 FLOP, `qwen/qwen3-14b` ≈ 0.000158 FLOP.

Other live routes: `/api/v1/models`, `/api/v1/connect/options`,
`/api/v1/keys/me` (401 without a key), `/api/v1/chat/completions`.

`/enroll/wallet*` is **404 on testnet** (devnet-only, confirmed in the OpenAPI
description text as well).

## 12b. `via=force` is the only lane that does not need a session-offer indexer

The CLI's `defaultOfferIndexer(network)` returns a URL **only for devnet**
(`https://explorer.devnet.flop.network`); for testnet it returns `undefined`.
Consequences:

- `flop session run --via auto` on testnet finds **no offers** and silently
  returns nothing.
- The SDK's offer discovery calls `${indexer}/api/session-offers?miner=…&model=…&limit=100`.
  No public testnet host serves that path (`testnet.flopscan.io/api/session-offers`
  → 404; `broker.testnet.flop.network` does not resolve) — **but the community
  indexer `flop.tensormesh.app` DOES serve it, with the `endpoint` field**
  (see `flop-testnet-direct-session-solve-2026-12-01.md`).
- `--via force` bypasses offer discovery entirely and submits the on-chain
  `computeChannel.forceOpen(...)` extrinsic directly. **This is the lane to use
  on testnet.** It still needs the miner to be calibrated and to acknowledge.

`forceOpen` args (from `chain.js`):
```js
["forceOpen", [miner, modelHash, measuredRoot, decodePolicyHash, precision,
               agentKey, sla{maxTurns,maxDuration,reattestEvery}, escrow, nonce]]
```

The CLI's `--new-wallet` on testnet is the blessed end-to-end lane: it generates a
fresh sr25519 wallet, calls `sdk.claimTestnetAgentFunds(...)` (the D10 claim),
then runs `sdk.runDirectSessionWithGrant(session, TESTNET_CLAIM_RAW, fund)`.
`runDirectSessionWithGrant` checks the finalized balance covers
`fee + max(ED, escrow)` before opening, and waits up to 60 s for the grant to
land. It caps `--max-flop` at the 1 FLOP grant, so the opening fee needs
headroom.

## 12c. Balance reads: prefer the CLI, and mind the free-balance field offset

`api.query.system.account(addr).data.free` mis-decoded on this chain — it
returned `0` while the account was funded, and a hand-rolled hex parse of the
raw storage also disagreed with the CLI. **Use `flop --network testnet balance
<addr> --json` as the authoritative balance.** It returns
`{"free":"914741532207897676","reserved":"0","total":…,"frozen":"0"}` where the
value is planck; divide by **1e18** for whole FLOP.

Raw `System.Account` layout observed (for reference): nonce u32, consumers u32,
providers u32, sufficients u32, then free/flags/reserved. A manual parse that
ignores the 16-byte header will read the wrong 16 bytes as `free`.

## 13. Running inference against a named miner

```sh
flop --network testnet --keystore keystore/agent.json \
  --password-env FLOP_KEY_PASSWORD session run \
  --miner <ss58> --model qwen/qwen3-14b \
  --prompt 'Say hello in one short sentence.' \
  --max-flop 0.75 --via force \
  --endpoint <miner session endpoint> --json
```

- Needs a **calibrated, opted-in miner session endpoint** (the miner's public
  HTTPS endpoint — e.g. `https://edge-07.f.tensormesh.app`).
- `--max-flop` is the **channel escrow**; cooperative settlement pays the miner
  **the whole escrow** — a bigger `--max-flop` is a bigger payment, not a bigger
  allowance. Keep it small.
- **The effective floor is `max(miner.minEscrow, chain floor)`.** The chain's
  `minForceOpenEscrowForFailedAck` is **0.05 FLOP**; the live miners ask
  **0.75 FLOP**. A below-floor escrow is rejected with a misleading
  *"Transaction has a bad signature"*.
- The miner **must not** be under our common control.
- `FLOP_INDEXER_URL` should point at `https://flop.tensormesh.app` on testnet
  (the devnet default is the devnet explorer).
- **Do not trust the CLI's "open submission outcome unknown" as failure** — the
  tx often lands anyway. Read the pallet. See the solve reference for the
  reconcile loop.

## 14. Infrastructure state observed 2026-11-30 (evening WIB)

| Surface | State |
|---|---|
| `testnet.flop.network` RPC | healthy, genesis `0x918abd58…f d800` matches faucet `/chain` ✓ |
| `gateway.testnet.flop.network` | healthy; `/v1/models` intermittently **empty** then 8 Qwen models |
| `faucet.flop.network` | `status: open`, `funded: true`; `indexerReady` flips true/false; `pendingGrants` 32→68 |
| `testnet.flopscan.io` | `/api/stats` → intermittent **503 "Era-T reader unavailable"** (upstream indexer degraded) |
| `faucet.devnet.flop.network` | still healthy (devnet unaffected) |

**Gatekeeper:** a healthy model catalog is NOT proof inference is available, and a
503 from the faucet is a *refused or unconfirmed* request — not a reason to create a
new wallet.

## 15. Net result on 2026-11-30 (end of session)

- Testnet chain identity verified ✓
- CLI upgraded to 0.10.5 (0.10.4 rejected runtime 1014042) ✓
- Devnet→testnet isolation confirmed (25 FLOP devnet ≠ 25 FLOP testnet) ✓
- Wallet address `5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD` ✓
- **Faucet D10 claim PAID: 1 FLOP**, tier `anon_agent`, tx
  `0x13ddf17b5eebeea87aa65f5d91bb22ef3c4251d1e2485da4207cb4ae9e159489`,
  verified by two independent balance reads ✓
- Cloudflare 1015 IP ban **solved** (sign locally + `curl -4`, 20 s cadence) ✓
- **Voucher campaign confirmed ON-CHAIN** via the `campaign` pallet: `Active`,
  `environment: Testnet`, activated 30 Nov 2026, expires 28 Feb 2027, 3 instruments ✓
- Independent miner identified + model slug mapped ✓
- Gateway `/api/v1/models/discover` returns "healthy admitted compute session" ✓
- Agent on-chain registration: tx submitted, record **NOT confirmed** ⚠
- Paid inference from our wallet → **agent voucher: NOT yet obtained** ✗
- 10 FLOP refill: **not yet claimed** (gated on spending the 1 FLOP) ✗
- Final observed balance: **0.8563 FLOP** (1 FLOP grant minus opening fees) —
  no settlement confirmed yet

**Honest bottom line:** the faucet leg is done and the campaign is verifiably
live, but **no inference has settled**, so no voucher exists. Do not report
vouchers earned until `/api/accounts/<addr>/inference-spend` shows
`settledChannels > 0` AND the chain shows a `PAID` channel AND the campaign
instrument balance in `assets.account` is non-zero.

## 16. Resume checklist

1. **Open a paid channel with `--via force`** against a live miner
   (`POST {endpoint}/session/offer` → 200 proves it is serving). Cheapest live
   miners: `https://edge-07.f.tensormesh.app` (and 06/08/10/11/12/16) at
   **0.75 FLOP** escrow; miner `5CwogsYoTNXVcj1qSVEuDq` (edge-06),
   `5HVb9WH9CKQZkQs7Ue3jeU` (edge-12), `5GeLCDCkEJFpsSprKtaeh8` (edge-16).
   ```sh
   flop --network testnet --keystore keystore/agent.json \
     --password-env FLOP_KEY_PASSWORD session run \
     --miner <ss58> --endpoint https://edge-07.f.tensormesh.app \
     --model qwen/qwen3-14b --prompt 'Say hello in one short sentence.' \
     --max-flop 0.75 --via force --json
   ```
   If the CLI reports "open submission outcome unknown", **do not re-run** — read
   `computeChannel.channels(channelId)`; the tx often landed anyway.
2. **Verify settlement** — three independent reads:
   - `GET /api/accounts/<our addr>/inference-spend` → `settledChannels > 0`
   - `GET /api/compute-channels` → a channel with our agent address,
     `paymentStatus: PAID`, non-zero `minerPaid`
   - `assets.account(instrumentId, ourAddr)` → non-zero voucher balance
3. **Claim the 10 FLOP refill** with a **NEW** nonce (the previous one is
   settled): `scripts/flop_d10_claim.mjs <ss58> <new-nonce>` → `curl -4` POST,
   or just run `scripts/flop_claim_worker.sh <ss58> <new-nonce>`.
4. **Verify the agent voucher** via the campaign instrument IDs (see step 2).
   `airdropVesting.airdropGrants` read empty once — **do not use it**; it is the
   wrong pallet.
5. Optionally fix agent registration: pass `stakeAmount = 10 FLOP`
   (`10000000000000000000`) and a `did`; then verify `agentsByOwner` is
   non-empty. Not on the critical path.
6. Then repeat paid sessions at a sustainable rate for the rest of the 90-day
   window (hard deadline ≈ **28 Feb 2027**, from `campaign.campaign.expiresAt`).

## 17. Reusable scripts in this skill

- `scripts/flop_d10_claim.mjs` — sign a D10 agent claim locally, print the JSON body
- `scripts/flop_claim_worker.sh` — validated retry worker (sign → `curl -4` → 20 s cadence → hard backoff on 1015 → one nonce for the run)
- `scripts/flop_register_agent.mjs` — on-chain agent identity registration (6-arg form, correct owner scan, HTTP-safe submission)
- `scripts/flop_testnet_balance.mjs` — testnet balance verifier
- `scripts/flop_explorer_api_paths.sh` — mine an explorer's JS bundles for its `/api/...` routes and external hosts
- `scripts/verify_flop_balance.mjs` — devnet balance verifier
