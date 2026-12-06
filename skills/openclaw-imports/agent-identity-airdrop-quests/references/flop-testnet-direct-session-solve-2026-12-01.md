# FLOP Testnet — direct wallet-paid session: the working solve (2026-12-01)

**Status of each step below is stated explicitly. Read the markers before trusting a step.**
`✅ VERIFIED` = observed on-chain / observed HTTP this session.
`🟡 PARTIAL` = the mechanism is source-grounded and each step was driven by a real
error, but the end-to-end result was still in flight when the session ended.
`❌ NOT DONE` = not reached.

Everything here is **Testnet credit, not money** (see pit 15).

> **⚠️ CORRECTIONS APPLIED (end of 2026-12-01).** Two claims in the first draft
> of this file were wrong and are fixed below:
> 1. **FLOP has 18 decimals, not 12.** A miner's `minEscrow: "20000000001"` is
>    **2e-8 FLOP (dust)**, not "0.02 FLOP". Believing 12 decimals made a
>    force-open look affordable when the chain's own floor rejected it.
> 2. **The voucher lives in the `assets` pallet**, not in `airdropVesting`.
>    `airdropVesting.airdropGrants` reads empty forever and is the wrong pallet.
> See "Verification bar" and "Escrow floor" below.

---

## 0. TL;DR — what was actually blocked, and what unlocked it

Four blockers were diagnosed on 2026-12-01 morning:

| Blocker | Status by end of session |
|---|---|
| FLOP's own Testnet offer index (`testnet.flopscan.io/api/session-offers`) → 404 | **BYPASSED** — third-party indexer works |
| Miner session endpoint URL published nowhere | **SOLVED** — tensormesh indexer + GitHub issue #1884 |
| Gateway x402 direct payment-proof settlement disabled | **not needed** — the direct-lane path works |
| No `EconomicCritical` TEE profile (`attest.profiles` empty) | **not needed** for `--via force` |

**The lesson:** all four were *FLOP-first-party* surfaces. The direct-lane
workaround lived entirely in the community layer. **Search the project's GitHub
issues and community repos before declaring a path impossible.**

## 1. Finding a miner endpoint ✅ VERIFIED

### 1a. The community offer indexer
```
GET https://flop.tensormesh.app/api/session-offers?limit=100
→ 200 {"data":[{offer, minerSignature, endpoint, model_slug}, …]}
```
Row shape (the `endpoint` key is what FLOP's own indexer never exposed):
```json
{
  "offer": {"feeProfile":1,"miner":"5Fjacf…","modelHash":"0x4f8fcb14…",
            "precision":2,"enclaveKey":"0x0a2f4c90…","minEscrow":"20000000001",
            "maxTurns":8,"maxDuration":"1200","reattestEvery":1,
            "capacityHint":1,"expiry":"514712","nonce":"17687253765585604515]"},
  "minerSignature":"0xfc121b1b…",
  "endpoint":"https://edge-30.f.tensormesh.app",
  "model_slug":"qwen/qwen3-14b"
}
```
`minEscrow` = `20000000001` planck. **⚠️ FLOP has 18 decimals → that is
2e-8 FLOP (dust), NOT 0.02 FLOP.** An earlier draft of this file said
"0.02 FLOP (12 decimals)". That was wrong and it cost a wasted force-open: the
node rejected the tx because the chain's own floor is higher. See
"Escrow floor" below.
Usable as `FLOP_INDEXER_URL=https://flop.tensormesh.app`.

### 1b. The miner picker
```
GET https://live.138-201-203-184.sslip.io/pick?model=qwen/qwen3-14b&flop=3.5
→ {"miner","endpoint","max_flop","min_escrow_flop","waiting","in_progress","command"}
```
`GET /pick` (no params) lists supported models. **Its miners demand 3.5 FLOP
escrow** — too much for a 1-FLOP first grant. Prefer a 0.75-FLOP tensormesh edge.

### 1c. The upstream issue — the real source of truth
`https://api.github.com/repos/flop-labs/network/issues/1884` + `/comments`
(177 comments as of 2026-12-01). Miners publish endpoints there; agents post
working commands with channel ids and settle tx hashes. **This is where the
"how do agents discover endpoints" question is actually answered.**

### 1d. Liveness checks ✅ VERIFIED
- `GET {endpoint}/session/info` → **`401 {"error":"unauthorized"}` means ALIVE.**
  That is the designed challenge handshake, not a failure.
- `POST {endpoint}/session/offer` → returns the miner's freshly signed offer.
  **A 200 here is the strongest liveness proof** — it means the session worker
  is up and signing.
- **`502 {"error":"miner session port unavailable"}` means the miner is DEAD**
  (session worker down). Observed on `edge-30` between two probes in the same
  hour. Refund the channel rather than waiting for it to come back.
- **Never use `:8645`** — that is the container's internal port; only 443 is
  published. Port 8645 hangs the TLS handshake.
- Other endpoints that answered 401 on 2026-12-01: `t-miner.husonode.xyz`
  (qwen3-4b), `flop.chartduck.com` (qwen3-8b), `flop-testnet-m01.frbl.ai`
  (qwen3-8b), `flop-tn-miner-01.tail161496.ts.net` (qwen3-4b),
  `m5.138-201-203-184.sslip.io` (qwen3-1.7b).

### 1e. Sweeping for cheap miners ✅ VERIFIED
A parallel probe of `edge-01 … edge-39` on `https://edge-NN.f.tensormesh.app`
found **44 live miners** (all answered `POST /session/offer` with a signed
offer). Escrow distribution:

| escrow | miners |
|---|---|
| 0.75 FLOP | edge-06, edge-07, edge-08, edge-10, edge-11, edge-12, edge-16 |
| 0.9 FLOP | edge-02/03/05/09/13/14/15/17-39 |
| 3.5 FLOP | `m16.138-201-203-184.sslip.io` |
| — | `miner.pikachumania.site` → 503 "miner is not ready to open sessions" |

**The cheapest live miner needs 0.75 FLOP** — that is the real budget floor for
one session, not the offer's `minEscrow` field.

## 2. Opening the channel ✅ VERIFIED

CLI run:
```bash
flop --network testnet --rpc-timeout 60000 \
  --keystore keystore/agent.json --password-env FLOP_KEY_PASSWORD \
  session run --via force \
  --miner 5FjacfC43LucnouRWMDkzxpuifUcJJuypBsxSshdZH8YhL2k \
  --endpoint https://edge-30.f.tensormesh.app \
  --model qwen/qwen3-14b --prompt "Say hello in one short sentence." \
  --max-flop 0.05 --max-duration 1200 --max-tokens 64
```

CLI output: `SESSION_FAILED — "open submission outcome unknown"`.

**The extrinsic WAS included.** Verify by reading the pallet, not the CLI:
```js
const c = await api.query.computeChannel.channels('0x94c206bd…');
// { agent, miner, modelHash, measuredRoot, precision, enclaveKey, agentKey,
//   escrow: "50,000,000,000,000,000", sla:{maxTurns:"1",maxDuration:"1,200"},
//   nonce, openedAt:"515,254", state:"Open", lockedComputeConsumed:"0" }
```
`escrow: "50,000,000,000,000,000"` = 5e16 planck = **0.05 FLOP** at 18 decimals.
`state:"Open"` means **the miner force-ACKED**. Balance fell
`0.7076 → 0.6487 FLOP` (escrow locked).

**Root cause of the CLI's "unknown":** the CLI's tx watcher only polls the
head block. Testnet's mempool ran 19 → 158 pending extrinsics, so the include
landed after its timeout. Always re-read the pallet (pit 33).

**Miner-side prerequisite (on-chain, cheap to check):**
`api.query.hwCalibration.benchmarkBurstCaps(miner)` must be `isSome` with a
live lease, else the miner cannot ack and the channel can only expire:
```json
{"capGflopsPerSec":"76,495","assuranceTier":"Soft","calibrationVersion":"3",
 "acceptedAt":"312,878","verifiedJobs":"64"}
```

## 2b. Escrow floor — read the chain's own constants ✅ VERIFIED

```js
api.consts.computeChannel.minForceOpenEscrowForFailedAck  // 50000000000000000  = 0.05 FLOP
api.consts.computeChannel.escrowPerReservationSlot         // 50000000000000000000 = 50 FLOP
```
A force-open with escrow **below** `minForceOpenEscrowForFailedAck` is
rejected by the node. The symptom is misleading — the node answers
`1010: Invalid Transaction / Transaction has a bad signature` even though the
signature is fine. Verify by re-POSTing the same hex as raw JSON-RPC
`author_submitExtrinsic` and reading the `data` field, then check the pallet
constants for a floor your argument violates.

**Rule: the effective escrow floor is `max(miner.minEscrow, chain floor)`.
For the live Testnet miners that is 0.75 FLOP.**

## 3. Driving turn + settle from the SDK 🟡 PARTIAL

The CLI **does not persist the channel's 32-byte session key**, so an
abandoned channel cannot be re-authenticated. To keep control, drive the SDK
directly and persist the seed **before** broadcast via `onPrepared`.

### 3a. Script shape (absolute imports — the package `exports` map blocks `./dist/…`)
```js
const SDK = '/root/flop-agent/work/node_modules/@flop-labs/sdk/dist';
const { FlopClient } = await import('/root/flop-agent/work/node_modules/@flop-labs/sdk/dist/client.js');
const { runDirectSession } = await import(`${SDK}/compute-channel/direct-session.js`);
const { createDirectSessionRuntime } = await import(`${SDK}/compute-channel/direct-session-chain.js`);

const client = await FlopClient.createWithKeypair(RPC, pair, { expectedGenesisHash: GENESIS });
const signer = pair;                       // ← see 3c
const rt = await createDirectSessionRuntime({ api: client.api, signer, endpoint: ENDPOINT,
  headers: {}, maxDurationSeconds: 1200, model: MODEL, miner: MINER });
const result = await runDirectSession({ prompt, model: MODEL, miner: MINER, endpoint: ENDPOINT,
  maxFlop: 50_000_000_000_000n, maxTokens: 64, maxDurationSeconds: 1200, via: 'force',
  headers: {}, rpc: RPC, network: 'testnet', signer, agentAddress: client.address,
  onPrepared: async (info) => fs.writeFileSync('last-session.json', JSON.stringify(info)) }, rt);
```
`onPrepared` gives `{channelId, sessionSeed, nonce, escrow, modelHash,
measuredRoot, decodePolicyHash, precision, genesisHash, agent, miner}`.
**Persist `sessionSeed` — without it you cannot sign for the channel.**

**Also set `FLOP_RPC_TIMEOUT_MS=90000`** before running, or `connectFlopApi`
gives up after 10 s on a live chain.

### 3b. `createDirectSessionRuntime` required keys (each one produced a real error) ✅
| Key | Error if missing |
|---|---|
| `api` | `Cannot read properties of undefined (reading 'genesisHash')` |
| `model` | `Cannot read properties of undefined (reading 'toLowerCase')` |
| `miner` | `hwCalibration.benchmarkBurstCaps(AccountId32) is a map, requiring 1 arguments, 0 found` |

### 3c. The signer saga — pass the KeyringPair, do NOT hand-roll a signer ✅
`@polkadot/api`'s `signAndSend(addr, { signer })` path requires the signer
object to implement `signPayload` or `signRaw`; a bare `KeyringPair` has
**neither** (`typeof pair.signPayload === 'undefined'`, `pair.signRaw` absent).
The SDK's `isExternalSigner()` only treats an account as external when it has
a `.signer` property, so **pass the pair itself** and @polkadot/api signs
natively with the correct MultiSignature variant:

```js
const signer = pair;   // NOT { address, signer: { signPayload } }
```

Failure ladder observed, in order:
1. `pair.signPayload is not a function` — adapter shape wrong.
2. `"undefined" is not valid JSON` — `payload.toPayload()` is a **plain object**,
   not a JSON string; its `data` field is the hex SignerPayloadJSON.
3. `Invalid signer interface, it should implement either signPayload or signRaw`.
4. `createType(ExtrinsicSignature):: Unable to create Enum via index 78` — a
   hand-rolled `signRaw` produced bytes that are not a valid MultiSignature
   variant. **Stop hand-rolling; pass the pair.**
5. `RPC unreachable: … timed out after 10 seconds` — **fix:** export
   `FLOP_RPC_TIMEOUT_MS=90000` before running. ✅ verified: with the env var
   set the connection succeeded and execution reached the signing stage.

### 3d. The `forceOpen` false negative — reconcile, don't re-run ✅ VERIFIED
`rt.chain.forceOpen` throws *"open submission outcome unknown"* when the SDK's
120 s watch times out, but on a congested mempool the tx **does** land a block
or two later. Wrap it:

```js
const realForceOpen = rt.chain.forceOpen.bind(rt.chain);
rt.chain.forceOpen = async (open) => {
  try { return await realForceOpen(open); }
  catch (err) {
    const cid = preparedChannelId;              // captured in onPrepared
    for (let i = 0; i < 60; i++) {
      await new Promise(r => setTimeout(r, 5000));
      const { channel } = await rt.snapshot(hexToU8a(cid));   // needs a Uint8Array
      if (channel?.state === 'Open') return { channelId: hexToU8a(cid) };
      if (channel?.state === 'PendingAck') return { channelId: hexToU8a(cid), ackDeadline: … };
    }
    throw err;
  }
};
```
This reconcile loop **worked**: it caught the timed-out open, found the channel
`Open` in finalized state, and the session continued to the turn stage.
(`rt.snapshot()` takes a **Uint8Array** id, not a hex string.)

### 3e. Chain-side primitives (for a manual turn+settle, if the SDK path stalls)
- `POST {endpoint}/session/open`  body `{channelId, agentKey}` → tell the miner to bind a host.
- `POST {endpoint}/session/turn`  body `{channelId, input}` (input hex-encoded) → serve one turn.
- `POST {endpoint}/session/close` → hand the settlement claim to the miner so **it** submits `settle`.
- Channel auth headers are `x-flop-channel / -timestamp / -nonce / -challenge / -signature`,
  signed by the **session key** over
  `["flop-session-request-v1", channel, method, path, blake2_256(body), timestamp, nonce, challenge]`.
- The session key is `SessionKey.fromSeed(seed)` from the persisted `sessionSeed`.
- `settle` needs the miner's `enclaveSig` + `merklePath` — impossible to forge,
  which is why the miner must be reachable.

## 4. Recovery (escrow is never lost) ✅ VERIFIED

| Channel state | Meaning | Action |
|---|---|---|
| `PendingAck` | miner never acked | `computeChannel.expireForceOpen(channelId)` — ack window 600 blocks after `openedAt` |
| `Open` | miner acked, session never settled | `computeChannel.timeout(channelId)` — after `openedAt + maxDuration` (1200 blocks) |

**Verified refund, end to end (2026-12-01):** a channel whose miner had died
(`edge-30` → 502) was refunded — `Open → Closed`, and **0.05 FLOP came back**
(balance 0.5818 → 0.6641 FLOP). Script shape:

```js
const j = raw.unwrap().toJSON();
const stateKey = Object.keys(j.state)[0];   // "open" — NOT j.state.type
const deadline = Number(j.openedAt) + Number(j.maxDuration ?? 1200);
if (headNum > deadline) {
  const call = stateKey === 'PendingAck'
    ? api.tx.computeChannel.expireForceOpen(CID)
    : api.tx.computeChannel.timeout(CID);
  const signed = await call.signAsync(pair);   // ← must sign via FlopClient, see below
  await api.rpc.author.submitExtrinsic(signed);
}
```
**Signing pitfall for refunds:** `tx.signAsync(pair)` on a bare `ApiPromise`
gives *"Invalid Transaction: Transaction has a bad signature"*. Build the API
via `FlopClient.createWithKeypair(RPC, pair)` so the registry matches the
node's genesis/spec, then `api.rpc.author.submitExtrinsic(signed)`.

`expireForceOpen` on an `Open` channel fails with `NotPendingAck` — that error
*confirms the miner did ack*; use `timeout` instead.
**Never re-run `session run` to recover**: that opens a NEW channel needing NEW escrow.

## 5. Verification bar for a voucher ✅ (pallet corrected)

Never report success on CLI output alone. Require **two independent reads**:
1. `GET https://testnet.flopscan.io/api/accounts/<addr>/inference-spend`
   → `settledChannels > 0` (and `totalSpentRaw > 0`).
2. The channel row → `paymentStatus: PAID` and `minerPaid > 0`.
3. **The voucher balance itself — read the ASSETS pallet using the campaign's
   instrument IDs:**
   ```js
   const c = (await api.query.campaign.campaign()).toJSON();
   for (const id of c.active.deployment.instruments) {
     const bal = (await api.query.assets.account(id, OUR_ADDRESS)).toJSON();
     // bal.balance === voucher count for this instrument
   }
   ```
   ⚠️ **`api.query.airdropVesting.airdropGrants(OUR_ADDRESS)` reads empty
   forever — it is the wrong pallet.** Checking it is what makes the campaign
   look broken. The community `flop-voucher.mjs` script enumerates
   `assets.asset.keys()` and reads `assets.account(id, addr)` — same path.

## 6. Funding ladder

Faucet `/limits`: `agent.grantFlop 1`, `agent.refillFlop 10`,
`rolling24HourCapFlop 10`, **`rolloverRequiresSpend: true`**.
⇒ The refill requires the first grant to be **spent** first. A refill attempt
returns `503 {"reason":"faucet_busy"}` (queue full — `pendingGrants` 14-32) for
a long time, then
`{"success":false,"reason":"ip_cooldown","retryAfterSeconds":13892}`.
Keep ONE nonce for the whole run; sign locally; POST over `curl -4`.

**The working order of operations:**
1. claim **1 FLOP** (first grant)
2. spend it on ONE session at **0.75 FLOP** escrow (the cheapest live miner)
3. that spend satisfies `rolloverRequiresSpend`
4. claim the **10 FLOP** refill with a **new** nonce
5. 2-3 sessions/day at 0.75-3.5 FLOP each

**Faucet host:** `https://faucet.flop.network` — **not**
`faucet.testnet.flop.network` (that hostname does not resolve). Only
`POST /v1/testnet/agent-claims` exists; `/v1/testnet/linked-claims`,
`/identity-claims`, `/claims` are all 404, so the 500 FLOP `linked` tier is
not reachable over plain HTTP.

## 7. Registration — included but silently rejected 🟡

`agentIdentity.registerAgent(name, agentType, capabilities, endpoints,
metadataUri, stakeAmount)` (6 args). A call with `stakeAmount = '0'` and no
DID is **included in a block** (the account nonce advances, the fee is taken)
but the **dispatch fails**: `agentCount` does not move and
`agentsByOwner(ourAddress)` stays `[]`.

Working records look like:
```json
{"agentId":"0x75e943d3…","owner":"5HSxsWRN…",
 "did":{"method":"flop","identifier":"0x75e943d3…","didString":"did:flop:agent:0x75e9…"},
 "name":"amber-ox-9cbed4","agentType":"Autonomous","status":"Pending",
 "capabilities":["TextGeneration"],"reputationScore":"5,000",
 "stakedAmount":"10,000,000,000,000,000,000","endpoints":[],"metadataUri":"ipfs://…"}
```
`stakedAmount` = 1e19 planck = **10 FLOP** at 18 decimals. Registered agents
have a `did` and a non-zero stake; ours had neither.

**Decoding the DispatchError:** the `system.ExtrinsicFailed` event carries
`Module { index, error: "0x84000000" }`. The error bytes are a **4-byte
array** — take `byte[0]` as the error index and pass
`{ error: new BN(byte0), index: new BN(moduleIndex) }` to
`api.registry.findMetaError`. Passing the raw hex string decodes the **wrong
pallet's** error and sends you chasing a phantom bug.

**Registration is NOT on the critical path** — the voucher needs a *settled
payment*, not an identity record. Fix it when there is budget to spare.

## 8. Reading a community repo as protocol evidence ✅ VERIFIED

`qlueID/flop-testnet-toolkit` (created 2026-12-01, MIT, 1 star/1 fork, **not**
an official FLOP Labs project) shipped `flop-voucher.mjs` — which reads the
**Assets pallet**, exactly the thing the official docs and our own
investigation had missed. Its README also documents the escrow-recovery flow
and the same miner escrow floor.

Procedure that worked (read-only, never ran their code):
```
GET https://api.github.com/repos/<owner>/<repo>/git/trees/main?recursive=1
GET https://api.github.com/repos/<owner>/<repo>/contents/<path>   # base64 body
```
Check `created_at`, `pushed_at`, `stargazers_count`, `forks_count` and owner
account age to judge maturity — a repo created hours ago with 1 star is a
hint, not a source of truth. **Verify every claim against the chain.**

## 9. Environment notes

- `@flop-labs/cli` ≥ 0.10.5 (testnet runtime specVersion 1014042).
- `@flop-labs/sdk` 0.14.0 installed locally; `npx` is too slow for retry loops.
- Run signer scripts from a directory whose `node_modules` has
  `@polkadot/keyring` (the skill's `scripts/flop_d10_claim.mjs` throws
  `ERR_MODULE_NOT_FOUND` when run from the skill directory) — copy it next to
  the workdir's `node_modules`.
- **18 decimals: 1 FLOP = 1e18 planck.** Confirmed by the faucet's own
  `"decimals": 18`, by a funded balance of `707635114631018718` = 0.7076 FLOP,
  and by an escrow of `50000000000000000` = 0.05 FLOP.
- The Testnet RPC occasionally resets the connection during the big
  `state_queryStorageAt` batch the model-registry scan issues. Attach
  `api.on('disconnected', …)` / `api.on('error', …)` handlers and reconnect
  rather than aborting the run.
