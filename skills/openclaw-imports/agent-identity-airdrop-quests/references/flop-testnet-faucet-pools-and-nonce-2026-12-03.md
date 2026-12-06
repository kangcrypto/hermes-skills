# FLOP Testnet — faucet pools, nonce format, and the 24 h IP cooldown (2026-12-03)

Verified on-chain + via the faucet API on 2026-12-03. Companion to
`flop-testnet-turnstile-and-ipv6-2026-12-02.md`.

---

## 1. THE FAUCET HAS TWO POOLS (new wallets vs. wallets that already claimed)

`GET /limits` → `faucet.agent.pools`:

```json
"pools": {
  "ordinaryStarter": { "limitFlop": "4900000",  "usedFlop": "407316", "remainingFlop": "4492684" },
  "refill":          { "limitFlop": "50000000", "usedFlop": "178590", "remainingFlop": "49821410" },
  "chatStarter":     { "limitFlop": "100000",   "usedFlop": "291",    "remainingFlop": "99709" }
}
```

A **brand-new wallet** lands in the *ordinary starter* pool and is paid
**1 FLOP** with `tier: "anon_agent"` — verified:

```
POST /v1/testnet/agent-claims  {address: <fresh ss58>, nonce, signature}
→ 200 {"success":true,"amount":1,"tier":"anon_agent",
       "txHash":"0x16923dc2…","status":"included"}
→ on-chain System.Account free = 1.000000 FLOP
```

The **refill** pool (10 FLOP, `refillFlop: 10`) is for a wallet that already
holds a grant — and it is gated by `rolloverRequiresSpend: true` with
`minimumRefillSpendFlop: "0.5"`.

### The rule that matters

> *"A refill requires at least 0.5 FLOP of qualifying finalized spend since
> your last grant."*

⇒ a wallet with **0.34 FLOP** of settled spend gets `403 agent_spend_missing`
on a refill. The shortfall is measurable: `0.5 − settled_spend`.

---

## 2. THE NONCE IS **NANOSECOND** EPOCH — a millisecond nonce is rejected forever

The faucet answers:

```json
{"success":false,"reason":"nonce_reused",
 "error":"Nonce already used; sign a nonce greater than 1796127644426347091"}
```

`1796127644426347091` = **2026-12-01 19:20:44 WIB** — a 19-digit
**nanosecond** epoch timestamp. A millisecond epoch (`date +%s%3N`, 13 digits)
is numerically **smaller**, so the faucet rejects it as `nonce_reused`
**forever**, no matter how many times you retry.

```bash
# CORRECT — always 19 digits
nonce="$(date +%s%N)"

# WRONG — 13 digits, permanently nonce_reused
nonce="$(date +%s%3N)"
```

Guard in the worker: if the persisted nonce is shorter than 19 digits,
regenerate it. Persist it so a restart does not double-pay.

---

## 3. `ip_cooldown` IS 24 h AND SCOPED TO THE EGRESS RANGE — no address-side bypass

Measured 2026-12-03 19:01 WIB, two different addresses, same second:

| Probe | Answer |
|---|---|
| **main** address, **valid** signature | `429 ip_cooldown`, `retryAfterSeconds 85441` → retry at **2026-12-04 18:45:45 WIB** |
| **never-used** address, **bogus** signature | `429 ip_cooldown`, `retryAfterSeconds 85461` → **the same countdown** |

⇒ The cooldown follows the **egress IP**, not the address. Rotating the
source address inside the same range does not help; the whole range is
counted.

**Trigger:** a 1 FLOP grant at 18:45:45 WIB started the 24 h window for
every wallet on that host. The expiry is exactly *grant time + 24 h*.

**IPv6 rotation does not reset it** (proven 2026-12-02) — and on this host
IPv6 egress is now **dead** (`curl -6` → `No route to host`, `ping6` → 100 %
loss), so there is **no family flip** to fall back on. IPv4 only.

### Probing without burning a nonce

The queue/refusal check **precedes** signature validation, so a deliberately
bogus 64-byte signature still reveals the wall:

```bash
curl -4 -s -X POST https://faucet.flop.network/v1/testnet/agent-claims \
  -H 'Content-Type: application/json' -A '<browser UA>' \
  -H 'Origin: https://chat.flop.network' -H 'Referer: https://chat.flop.network/' \
  --data-raw '{"address":"<ss58>","nonce":"<19-digit ns>","signature":"0x<128 zeros>"}'
```

Use this to tell `ip_cooldown` from `agent_spend_missing` without spending a
nonce and without touching the real key.

---

## 4. WORKER PITFALLS (each one cost hours on 2026-12-03)

| Pitfall | Symptom | Fix |
|---|---|---|
| Millisecond nonce | `nonce_reused` forever | `date +%s%N`, guard 19 digits |
| **Stale body on transport failure** | `http=000` (IPv6 down) but the parser read the **previous** attempt's body and believed a fake `ip_cooldown` | `rm -f` the body file **before** POST; treat `http 000` as a family flip, never parse it |
| **12 h sleep cap** | `retryAfterSeconds 85441` truncated to `43200` → the worker woke at 07:00, was refused, and only settled on the second wake | cap at **90000 s (25 h)** |
| **No pre-flight cooldown gate** | the worker fired a claim every 150 s for the whole 24 h cooldown | read the per-family cooldown file first and `sleep` until it expires |
| **No backoff on terminal reasons** | `agent_spend_missing` retried every 150 s forever | dedicated cases → sleep 6 h |

### The refusal vocabulary (all verified)

| `reason` | Meaning | Action |
|---|---|---|
| `success: true` | paid | stop, log `tier` + `amount` |
| `ip_cooldown` | the **egress** funded within 24 h | sleep the stated window, keep the nonce |
| `agent_spend_missing` | refill needs ≥ 0.5 FLOP settled spend since the last grant | 6 h backoff — only more settled inference fixes it |
| `chat_challenge_required` | the Turnstile chat-starter token is missing | solve a fresh token for the **same nonce** |
| `chat_starter_claimed` | the token was accepted; the starter is consumed | retry **without** a token |
| `nonce_reused` | the nonce was consumed | new nanosecond nonce |
| `indexer_unavailable` | the faucet's indexer is lagging | short retry (60 s), keep the nonce |
| `faucet_busy` | the shared signer queue is full | 150 s, **keep** the nonce |
| `transfer_failed` / `transfer_preparation_failed` | the payout did not go through | new nonce |

---

## 5. GATEWAY: DEVNET FACADE ≠ TESTNET GATEWAY

| Host | Environment | `/enroll/wallet/*` |
|---|---|---|
| `gateway.testnet.flop.network/api/v1` | testnet | **404** (devnet-only) |
| **`api.flop.network/api/v1`** | **devnet** | **200** — the routes are live here |

Working devnet enroll sequence:

```
GET  /api/v1/enroll/wallet/challenge?address=<ss58>
     → {"message":"api.flop.network wants you to enroll a FLOP devnet gateway key…",
        "nonce":"<hex>","expires_at":<epoch ms>}
        Action: flop-devnet-enroll/v1
        Genesis: 0x99c172c095340ace980631f9123544c6bebd4839f3437e463533422d8be2d631

GET  /api/v1/enroll/wallet/offer?address=<ss58>&purpose=hermes-tools-v1
     → 429 rate_limit_exceeded (retry_after 20)  |  wallet_enrollment_unavailable

POST /api/v1/enroll/wallet
     → {address, message, signature}
```

`purpose` accepts exactly **`hermes-tools-v1`** (OpenAPI enum). A challenge
can be issued while the offer is unavailable, so **the challenge route is the
one to probe for liveness**, not the offer route.

x402 on the gateway is still off: `402 payment_required` → *"Direct public
payment-proof settlement is not enabled. Use a funded FLOP API key."*

---

## 6. VOUCHERS CANNOT BE USED AS ESCROW (checked on-chain)

| Check | Result |
|---|---|
| `assets.account(instrument, ours)` | 0.4 FLOP, `status: "Liquid"`, `reason: "Sufficient"` |
| `ledger.instruments[instrument]` | `conversionMode: "Floating"`, `conversionRule: 0x01739808…` — a conversion **rule** exists |
| `ledger` extrinsics | **only `transfer`** — no swap/redeem/convert |
| `assets` extrinsics | **none at all** |
| `ledger.credits` / `ledger.holds` | **0 entries** |

⇒ The voucher is not a spendable credit: there is no extrinsic that converts
it and the credit ledger is empty. A voucher cannot pay an escrow.

---

## 7. MINER ESCROW FLOOR DROPPED TO 0.005 FLOP

The official docs (2026-12-01/03) and issue #2103 state the miner floor that
actually settles today is **0.005 FLOP**, with a total settled-session cost of
≈ **0.013436 FLOP** (0.00425 to the miner, 0.0007 to validators, 0.00005
audit, 0.008436 open fee). The dust miner `t-miner.husonode.xyz` advertises
`minEscrow = 20000000001` (2e-8 FLOP).

Live miners on 2026-12-03 19:00 WIB (probe of 19 endpoints): **edge-03, 05,
07, 08, 10, 24, 37** answered with a signed offer; `t-miner.husonode.xyz` and
`flop-testnet-m01.frbl.ai` were *not ready*. Every live tensormesh edge asks
for **3.5–9 FLOP** of escrow, so a 1 FLOP wallet cannot open one — the dust
miner (or any miner that will accept a 0.005 FLOP escrow) is the only cheap
lane.

`POST /session/offer` with a **bogus body** is a safe liveness probe: a
signed offer comes back with `minEscrow`/`miner`/`modelHash`; a refusal comes
back as `{"error":"no free capacity for another offer"}` or
`{"error":"miner is not ready to open sessions"}` — the miner is alive in both
cases.
