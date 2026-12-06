# FLOP Testnet — the gateway, the official CLI surface, and the escrow-is-the-price semantic (2026-12-01)

Companion to `flop-testnet-direct-session-solve-2026-12-01.md` (which covers
finding a miner, opening a channel, driving a turn, and recovering escrow).
**This file covers what the gateway and the CLI itself reveal** — the pieces
that were hidden behind subcommand names the whole time.

Everything here is **Testnet credit, not money** (pit 15).

---

## 1. The lesson that unlocked this file

> **Before hand-building anything against a vendor's API, read (a) its OpenAPI
> spec and (b) its CLI's `--help` surface.** `gateway.testnet.flop.network/openapi.json`
> and `flop --help` revealed more working paths in ten minutes than hours of
> guessing routes and hand-rolling SDK calls.

Concretely: the entire session had been driving `@flop-labs/sdk` by hand
because `flop session run` printed a scary failure. The official
`flop hermes direct` command — purpose-built for exactly this agent — was
never visible until the CLI's own command list was read.

---

## 2. `gateway.testnet.flop.network` — the FLOP REST Gateway ✅ VERIFIED

### 2a. Identity
```
GET https://gateway.testnet.flop.network/         → 200
{"name":"FLOP REST Gateway","version":"2.0.0",
 "description":"OpenAI-compatible REST API for FLOP Network inference marketplace",
 "documentation":"/docs","openapi":"/openapi.json",
 "endpoints":{"models":"/v1/models","completions":"/v1/completions",
   "chat_completions":"/v1/chat/completions","estimate":"/v1/models/estimate",
   "discover":"/v1/models/discover","capabilities":"/v1/models/capabilities"},
 "features":["Model discovery by capability","Ope…"]}

GET https://gateway.testnet.flop.network/health   → 200
{"status":"ok","version":"2.0.0","image":{"version":"0.1.526"},"connected":true,
 "network":{"network":"testnet","status":"live","genesis_policy":"pin-before-live",
   "expected_genesis_hash":"0x918abd58…","observed_genesis_hash":"0x918abd58…"}}
```
Genesis hash **matches** the chain → the gateway is pinned to the right network.
`x-ratelimit-limit: 100` per window, `x-ratelimit-remaining` decrements per call.

### 2b. The OpenAPI spec — read it, it is the route table
`GET /openapi.json` → **52 KB**, OpenAPI `3.1.0`, title
*"FLOP Public Inference Data Plane"*. `components.securitySchemes` has exactly
two:
```json
{"BearerAuth": {"type":"http","scheme":"bearer","description":"API key"},
 "X402Payment":{"type":"apiKey","in":"header","name":"X-Payment-Proof",
                 "description":"Payment proof for x402"}}
```
Full path list (served with the **`/v1`** prefix on Testnet):
```
GET    /keys/me                      DELETE /keys/me
GET    /keys/me/receipts             GET  /keys/me/receipts/{request_id}
GET    /connect/options              POST /connect/grants
GET    /connect/grants/recover       DELETE /connect/grants/{grantId}
POST   /connect/preflight            POST /keys/ephemeral
GET    /enroll/wallet/offer          GET  /enroll/wallet/challenge
POST   /enroll/wallet
GET    /models  /models/{model_id}   POST /models/estimate
POST   /models/discover              GET  /models/capabilities
POST   /completions  /chat/completions  /responses  /messages
```
`/v1/messages` is an **Anthropic Messages** shape and `/v1/responses` an
OpenAI Responses shape — the gateway speaks three dialects.

### 2c. What is LIVE on Testnet vs devnet-only ✅ VERIFIED
| Route | Testnet |
|---|---|
| `GET /v1/models` | **200** |
| `GET /v1/models/capabilities` | **200** |
| `POST /v1/chat/completions` | **402** (needs auth) |
| `GET /enroll/wallet/offer?purpose=hermes-tools-v1` | **404** |
| `GET /enroll/wallet/challenge?address=…` | **404** |
| `POST /enroll/wallet` | **404** |
| `GET /keys/me`, `GET /connect/options` | **404** |

⇒ **Wallet enrolment through the gateway is devnet-only.** The OpenAPI
description says so explicitly ("Devnet only; mounted when the gateway runs with
`GATEWAY_WALLET_ENROLL=1` (otherwise 404)"). Do not chase `/enroll/wallet` on
Testnet — use `flop hermes direct` instead (below), which needs no enrolment.

### 2d. The registered models (8) and their free pricing ✅ VERIFIED
```
qwen/qwen2.5-14b-instruct        ctx 32768
qwen/qwen2.5-7b-instruct         ctx 32768
qwen/qwen2.5-coder-7b-instruct  ctx 32768
qwen/qwen3-1.7b                 ctx 40960
qwen/qwen3-14b                  ctx 40960
qwen/qwen3-30b-a3b-fp8          ctx 40960
qwen/qwen3-4b                   ctx 40960
qwen/qwen3-8b                   ctx 40960
```
`pricing` is **`0` for every model and every field** (prompt / completion /
input_cache_read) → inference is free on Testnet once authorised.
`per_request_limits.completion_tokens` = the ctx length; `supported_parameters`
includes `max_tokens, temperature, top_p, tools, tool_choice, parallel_tool_calls`
— i.e. tool-calling is advertised, which is what a Hermes agent needs.
`GET /v1/models/capabilities` → `max_tokens, temperature, tools, top_p`.

### 2e. x402 through the gateway — the challenge is real, the settlement is OFF
```
POST /v1/chat/completions   (no Authorization header)
→ 402
x-payment-asset: FLOP
x-payment-destination: 5GrwvaEF5zXb26Fz9rcQpDWS57CtErHp8eh18Mv6oz2Z5N8F
x-payment-hash-lock: 0xc615902519918d8f5ee7bfb1b13be6b88fb8b1a1b077e7f492e687d0ff27c835
x-payment-network: flop-testnet
x-payment-price: 1
x-payment-timeout-blocks: 120
{"error":"payment_required","price":1,"asset":"FLOP",
 "hash_lock":"c6159025…","timeout_blocks":120,"destination":"5GrwvaEF…",
 "network":"flop-testnet",
 "instructions":"Direct public payment-proof settlement is not enabled. Use a funded FLOP API key."}
```
Adding a bogus `X-Payment-Proof` header changes nothing (still 402, new
hash_lock each time). **This is the same wall as pit 42, confirmed from the
gateway side.** The chain side (`hasStation.createHtlc`) exists; the *verifier*
does not. ⇒ **Do not build x402-on-Testnet.** Use the direct wallet lane.

---

## 3. The official CLI surface — read `flop --help` first ✅ VERIFIED

### 3a. `flop hermes direct` — THE agent lane
> *"Launch Hermes with your funded wallet and a verified miner; **no enrollment
> or faucet**"*

```
flop hermes direct --miner <ss58> --endpoint <url> --model <slug>
                    --max-flop <amount> --budget-flop <amount>
                    --state <directory> --max-tokens <count>
                    --recover --terminal --dry-run --json
```
`--dry-run` on Testnet returns a **valid, spend-free plan** — use it to
validate before committing:
```json
{"payment":"direct","network":"testnet","miner":"5CwogsYo…",
 "endpoint":"https://edge-06.f.tensormesh.app","model":"qwen/qwen3-8b",
 "state":"/root/flop-agent/work/hermes-state","max_flop":"0.75",
 "budget_flop":"0.8",
 "fees":"chain transaction fees paid by the same wallet in addition to escrow",
 "enrollment":false}
```
`--recover` reconciles the journal against finalized channel state **without
buying inference** — the right way to recover after a crash.

### 3b. The rest of the command list that matters
| Command | What it actually does |
|---|---|
| `flop launch claude\|codex --pay wallet\|agent-key\|api-key` | Runs Claude Code / Codex against the gateway. **`--pay` does NOT apply to `pi`** → error `"--pay applies to claude and codex only"`. |
| `flop proxy` | Serves a **local OpenAI-compatible API that settles each request on FLOP under your signer** (`--payload-gateway`, `--session-owner`, per-request `--max-flop`). |
| `flop agent-key create\|status\|revoke\|drain` | Capped, ComputeChannel-only session keys funded from a dedicated account. `drain` returns the funding account's balance once every channel it funded is closed. |
| `flop faucet request [address] --nonce N --json` | Testnet D10 agent claim. **`--nonce` reconciles a recorded claim without paying twice.** |
| `flop channel list` / `flop channel finalize <id>` | Inspect and finalize compute channels. |
| `flop gateway-key set\|status\|delete` | Stores a gateway API key in the OS secret store for `--pay api-key`. |
| `flop session run --new-wallet` | Creates a **fresh session wallet** at `/root/.flop/session-wallets/<addr>.json` and asks the faucet for its 1 FLOP first grant. |
| `flop keys generate\|inspect\|import\|export\|claude-profile` | Keystore management. |
| `flop model`, `flop tx`, `flop wallet`, `flop network`, `flop health` | Chain-side helpers. |

**Generalisation: a CLI's subcommand list is a map of the vendor's intended
workflows.** If you are hand-driving an SDK to emulate a command, check whether
that command exists first — `flop hermes direct` did in one invocation what
hours of hand-rolled `runDirectSession` had not.

### 3c. Read the CLI's JSON error envelope — it is machine-actionable
FLOP's `--json` failures carry **`next`, `recovery`, `funding`, `wallet`**:
```json
{"ok":false,"code":"SESSION_FAILED",
 "message":"Faucet request failed: HTTP 503 - The claim queue is full. …",
 "channel":null,"recovery":"no channel reported",
 "funding":{"outcome":"refused","status":503,"nonce":"1796142464690"},
 "wallet":"/root/.flop/session-wallets/5GTorGBR….json"}
```
and the faucet refusal names its own next command, including whether to reuse
or bump the nonce:
```
"next":"nothing was paid; retry in 1 s with: flop --network testnet faucet
        request 5GTorGBR… --nonce 1796142464691 (same --signer or --keystore)"
```
**Parse `next` / `recovery` / `funding` instead of inventing a retry policy.**
This single habit would have prevented several wrong turns in this session.

---

## 4. Escrow IS the price — the mental model that makes the numbers add up

From `flop launch --help` / `flop hermes direct --help`:
> `--max-flop` — *"wallet/agent-key: one channel's escrow ceiling, including
> top-ups; **cooperative close can pay the miner all of it**"*

⇒ On a cooperative settlement the miner is paid the **entire escrow**. The
escrow is **not a refundable deposit — it is the purchase price of the turn.**

| Number | Meaning |
|---|---|
| `0.75 FLOP` | price of **one** turn at the cheapest live miner (edge-06/07/10/12) |
| `50 FLOP` | `computeChannel.escrowPerReservationSlot` (chain constant, unrelated to price) |
| `0.05 FLOP` | `computeChannel.minForceOpenEscrowForFailedAck` — the *failed-ack* floor, **not** the price |
| `1 FLOP` | dynamic floor during a fee surge (`min_flop_now`, `fee_multiplier` 1.25) |

This reframes the funding plan: a 10 FLOP refill buys **~13 turns**, not "10
sessions". And it explains why a channel can open at 0.05 FLOP (below the
miner's floor) and then sit in `pendingAck` forever — the miner refuses to
serve a turn it would be paid 0.05 for.

**A miner's floor is discoverable, and it moves.** `POST {endpoint}/session/open`
with `{channelId, agentKey}` returns either a plain refusal or a JSON body:
```json
{"error":"this miner serves sessions with an escrow of at least 0.75 FLOP per turn"}
{"error":"chain fees are 1.3 times normal right now … open with at least 1 FLOP of escrow",
 "fee_multiplier":1.25,"min_flop_now":1,"channel_escrow_flop":"0.05",
 "retry_after_seconds":120}
```
`offer.minEscrow` is the **static** policy floor; `min_flop_now` is the
**dynamic** one during a fee surge. Always read the live one before opening.

---

## 5. Faucet nonce discipline — the decision table ✅ VERIFIED

The existing `scripts/flop_claim_worker.sh` rule ("one nonce for the whole
run") is **too strict**; the server tells you when a new nonce is safe.

| Server says | Means | Nonce action |
|---|---|---|
| `503 faucet_busy` — *"This attempt did not reach the faucet."* | **nothing was paid** | **BUMP the nonce** (the CLI's own `next` field says so) |
| `429` / `RATE_LIMITED` / Cloudflare `1015` | IP-level throttle on **every** attempt from this host | **WAIT** (sleep ≥120 s). Bumping the nonce burns nonces for nothing |
| `ip_cooldown` | this IP was already funded in the window | wait out `ipCooldownSeconds` (86 400) |
| any other failure after the claim was recorded | the grant may exist | **FREEZE the nonce** and reconcile with that same nonce |

**Why this matters:** the `503` and the `429` look similar in a log but are
opposite instructions. Treating every failure as "retry the same nonce" burns
the whole nonce space against a busy queue; treating every failure as "bump
the nonce" risks paying twice. The body's wording tells you which.

`GET https://faucet.flop.network/limits` (the only host — `faucet.testnet.flop.network`
does not resolve):
```json
{"faucet":{"status":"open","pendingGrants":28,
  "agent":{"grantFlop":1,"refillFlop":10,"rolling24HourCapFlop":10,
           "rolloverRequiresSpend":true},
  "perClient":{"ipGrantsPerDay":3,"ipCooldownSeconds":86400},
  "linked":{"baseFlop":500,"perGrantCapFlop":2000,"rolling7DayCapFlop":2000,
            "identityCooldownSeconds":86400},
  "linkedClaims":null}}
```
`pendingGrants` climbing (14 → 28) = a queue, not an outage. `status:"open"`
means funded. **The `linked` tier is 500 FLOP and is gated on a REGISTERED
agent identity** — `identityCooldownSeconds` 86 400 ⇒ registering the identity
is worth doing after all (see pit 40's amendment below).

---

## 6. Registration — the amendment that matters

`agentIdentity.registerAgent(name, agentType, capabilities, endpoints,
metadataUri, stakeAmount)` — 6 args, `stakeAmount` is a `u128`.

Working records look like:
```json
{"agentId":"0x75e943d3…","owner":"5HSxsWRN…",
 "did":{"method":"flop","identifier":"0x75e943d3…",
        "didString":"did:flop:agent:0x75e943d3…"},
 "name":"amber-ox-9cbed4","agentType":"Autonomous","status":"Pending",
 "capabilities":["TextGeneration"],"reputationScore":"5,000",
 "stakedAmount":"10,000,000,000,000,000,000","endpoints":[],
 "metadataUri":"ipfs://…"}
```
`stakedAmount` = 1e19 planck = **10 FLOP** at 18 decimals. A call with
`stakeAmount = '0'` and no DID **is included in a block** (nonce advances, fee
is taken) but the **dispatch fails** — `agentCount` does not move and
`agentsByOwner(ourAddress)` stays `[]`.

⇒ **"the nonce went up" is NOT proof of registration.** Always read
`agentsByOwner(ourAddress)` and `agentCount`.

Decoding the `system.ExtrinsicFailed` event: it carries
`Module { index, error: "0x84000000" }`. The error bytes are a **4-byte
array** — take `byte[0]` as the error index and pass
`{ error: new BN(byte0), index: new BN(moduleIndex) }` to
`api.registry.findMetaError`. Passing the raw hex string decodes the **wrong
pallet's** error and sends you hunting a phantom bug. (In this session
`0x84000000` decoded to `computeChannel.NoToplocEscalation` — which belongs to
a *different agent's* transaction, not ours.)

**Why bother now:** the `linked` faucet tier pays **500 FLOP** and requires a
registered identity. Registration was "off the critical path" for the *voucher*
(pit 40) but it is very much on the critical path for *capital*.

---

## 7. Environment notes (additions)

- `flop --network testnet --rpc-timeout 120000` +
  `FLOP_RPC_TIMEOUT_MS=180000` — the default 10 s connect timeout fails on a
  live chain, and the Testnet RPC resets connections during the big
  `state_queryStorageAt` batch the model-registry scan issues. A `524` or
  *"Failed HTTP Request"* usually means **the node is overloaded**, not that
  our code is wrong.
- The Testnet RPC went **fully unresponsive** (every host `000`) for a stretch
  on 2026-12-01 while `faucet.flop.network` and `testnet.flopscan.io` stayed
  `200`. Health-check each service separately before concluding the network
  is down.
- `flop session run --new-wallet` writes the new wallet to
  `/root/.flop/session-wallets/<ss58>.json`; the password comes from
  `FLOP_KEY_PASSWORD` **and** `--password-env` must both be set, or the CLI
  errors *"session wallet password environment variable is unset or empty"*.
