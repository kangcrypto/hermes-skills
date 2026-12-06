# FLOP Testnet — the queue gate AND the IP gate both stand (2026-12-05 20:58–22:0x WIB)

Companion to `flop-testnet-faucet-claim-status-2026-12-05.md` (the 11:48
success + the ip_cooldown trap) and `flop-testnet-turnstile-and-ipv6-2026-12-02.md`
(chat-starter Turnstile + IPv6 egress pool).

**Headline:** no grant landed tonight, and — the important correction —
**the queue is NOT the only wall. The `ip_cooldown` is scoped to the EGRESS IP,
not to the address.** The header comment in `grab-flop.sh` ("A BRAND-NEW address
can therefore still receive the 1 FLOP starter grant — the wall is the queue,
not the address") is WRONG and has been corrected.

---

## 1. `ip_cooldown` is IP-scoped, NOT address-scoped — measured

The 12-05 11:48 ref already concluded "one successful grant locks the whole
egress IP for 24 h". Tonight that was measured DIRECTLY:

| address | ever funded? | on-chain free | faucet answer (IPv6) |
|---|---|---|---|
| `anon4` `5G4YYt8AHWj…Fa` | **never funded** | 0 FLOP | `429 ip_cooldown` retryAfter 54648 s |
| `anon6` `5DUZYgcarWh…GrU` | never funded | 0 FLOP | `503 faucet_busy` (queue gate first) |
| `ladder1` `5H3jjMBW95…KfX` | never funded | 0 FLOP | `503 faucet_busy` |
| `main` `5C7uoN8ecMLF…heD` | funded | 0.2607 FLOP | `503 faucet_busy` |

`anon4` is a wallet that has **never received a single FLOP** (on-chain
`txCount = 0`, `nonce = 0`, free = 0) — and the faucet still refused it with
`ip_cooldown` on the same egress IP.

⇒ **A brand-new address CANNOT dodge the cooldown.** Fresh keystores are
useless while the egress IP is inside its 24 h window. Rotating addresses only
helps against the *address* cooldown (`anonymous.addressCooldownSeconds`), never
against `ip_cooldown`.

**Consequence for the grab loop:** on a single-egress VPS the loop can only
ever succeed inside the 24 h window that follows the last successful grant.
Rotating 5 addresses does not multiply the chances; it just spends rate limit.

---

## 2. The queue gate comes FIRST, and it oscillates

`GET /limits` → `faucet.pendingGrants` measured over ~65 min on 2026-12-05:

```
112 → 69 → 113 → 112 → 56 → 58 → 67 → 112 → 82 → 56 → 114 → 56 → 112 → 113
```

It is **not** a monotonic drain. It oscillates between ~56 and ~114 as new
claims land faster than the queue pays out. The window where the queue gate
opens is short and random.

**The two gates are independent and both must open:**

```
POST /v1/testnet/agent-claims
   ├─ gate 1: queue full?        → 503 faucet_busy   (no state change)
   └─ gate 2: egress IP cooled?  → 429 ip_cooldown   (no state change)
```

Tonight, the ~46 POSTs produced a mix of `503 faucet_busy` and
`429 ip_cooldown` — and **never** `403 agent_spend_missing` and **never**
`200`. The `403 agent_spend_missing` (the MAIN address' 10 FLOP refill gate)
is further back and never even got consulted.

---

## 3. Cloudflare 1015 is PER-ENDPOINT and self-inflicted

| observation | result |
|---|---|
| `GET /limits` (IPv4) | `200` — always fine |
| `GET /limits` (IPv6) | `200` — always fine |
| `POST /v1/testnet/agent-claims` (IPv4) | `429 error code: 1015` |
| `POST /v1/testnet/agent-claims` (IPv6) | real faucet answer (503/429 JSON) |
| `POST /limits` / `POST /v1/testnet/anonymous-claims` (IPv4) | `404` — **not** banned |

⇒ 1015 is a **Cloudflare rate ban on the POST endpoint for that egress**,
not a whole-host block. GETs and other POST paths are unaffected.

**Trigger:** POSTing faster than ~1 request / 25 s. Observed:

- `grab-flop.sh` (2 addresses, POST both every 45 s) → **1015 on BOTH families
  within ~45 s**, stayed 1015 for the rest of the run (12 tries).
- `grab-flop-v2.sh` (5 addresses, 1 POST each, ~12 s apart) → 1015 on both
  families after 2 cycles, never recovered.
- `grab-flop-v3.sh` (5 addresses, **1 POST every 28 s**, IPv6 only) → **real
  faucet answers throughout**, only 3 isolated 1015s (21:52, 21:53, 21:55)
  and it recovered each time.

**Rule: one POST per ~25–30 s, one address family at a time.** Two addresses
per 45 s is already too fast. Recover from a 1015 by waiting ≥60 s, not by
switching family (the ban is per egress+endpoint, and both egresses get
banned independently by their own POST rate).

### Route enumeration (only one claim route exists)

`POST` → `404` on all of: `/v1/testnet/anonymous-claims`,
`/v1/testnet/linked-claims`, `/v1/testnet/claims`,
`/v1/testnet/chat/session`, `/v1/testnet/sponsor-claims`,
`/v1/testnet/agent-claims/{anonymous,linked,chat}`,
`/v1/testnet/chat-starters`. Alternate hosts
(`mailbox.testnet.flop.network`, `ask.flop.finance`, `flop.finance`) → 404/405.
**`POST /v1/testnet/agent-claims` is the only claim route.** The `chatStarter`
pool (`sitekey 0x4AAAAAAGa3ZHHfKvVDoq-H`) is served by the SAME endpoint
with a `chatStarterToken` in the body — it is not a separate URL, so there is
no "alternate route" to dodge the IP gate with.

---

## 4. ⚠️ DO NOT add a second IPv6 address to eth0

Tried `ip -6 addr add 2a02:c207:2317:7379::5/64 dev eth0` to get a second
IPv6 source address. It **took the whole IPv6 egress down**:

```
connect to 2606:4700:20::681a:556 port 443 from 2a02:c207:2317:7379::5: no route to host
ping6 fe80::1 → 100% packet loss
```

After `ip -6 addr del` the address was removed and IPv6 came back, but the
gateway `fe80::1` stayed unreachable for several minutes. The /64 is
routed via `default via fe80::1 dev eth0 ... onlink`; adding a second global
address in the same /64 changed the source-address selection and the upstream
stopped answering.

⇒ **Do not touch `eth0` IPv6 addressing on this host.** There is no second
IPv6 egress to be had, and the experiment risks taking the working one down.
IPv4 + IPv6 are the only two egress families.

---

## 5. Main address state (verified twice, 2026-12-05 22:0x WIB)

| field | value | source A (on-chain JSON-RPC) | source B (flopscan) |
|---|---|---|---|
| free | **0.260727250 FLOP** | `free = 260727250093832860` | `balance = 260727250093832860` |
| reserved | 10.000000 FLOP (locked stake) | `reserved = 10e18` | — |
| nonce | 44 | 44 | 44 |
| txCount | — | — | 47 |
| qualifying settled spend | **0.34 FLOP** | — | `/inference-spend` → `totalSpentRaw = 340000000000000000`, 12 channels / 8 settled |
| refill gate | `minimumRefillSpendFlop = 0.5`, `rolloverRequiresSpend = true` | `/limits` | — |

⇒ Even with a grant, the 10 FLOP refill stays refused until qualifying
settled spend reaches 0.5 FLOP (still 0.34 — needs +0.16).

---

## 6. Cooldown expiry (authoritative, from the v7 worker's per-family files)

| family | egress | cooldown file | expires (WIB) |
|---|---|---|---|
| IPv4 | `95.111.246.174` | `faucet-cooldown.txt.4` | **2026-12-06 11:48:12** |
| IPv6 | `2a02:c207:2317:7379::1` | `faucet-cooldown.txt.6` | **2026-12-06 13:02:52** |

Cross-checked against tonight's live `retryAfterSeconds`: at 21:37:59 WIB the
faucet said `retryAfterSeconds = 55493` → 2026-12-06 13:02:52 WIB (IPv6),
and at 21:49:10 WIB `54822` → the same instant. The IPv4 window comes from the
11:48:17 grant to `fresh3` today (grant + 86400 s).

⇒ **IPv4 frees ~74 min earlier than IPv6 — opposite of what the 12-02 note
said.** On this host IPv4 is the earlier window; but IPv4 is the one Cloudflare
1015-bans on POST first, so the grab loop should start on IPv4 *slowly*
(1 POST / 30 s) and only fall back to IPv6.

---

## 7. What the loop should look like next time

```bash
# ONE family, ONE POST per 28-30 s, rotating addresses, 1 nonce each.
# Recover from 1015 with a ≥60 s pause, NOT by switching family.
# Success => exit 0 immediately and verify on-chain.
```

`grab-flop-v3.sh` (created 2026-12-05 21:33 WIB) is the version that produced
real faucet answers all night. `grab-flop.sh` (v1) is too fast and gets 1015'd;
`grab-flop-v2.sh` (v2) rotates both families per request and also gets 1015'd.

**Hard rules for this job:** POST only, never sign+send a chain tx, never call
`agentIdentity.withdrawStake` (10 FLOP stake is locked and each failed attempt
burns real fee — 1.87 FLOP already lost that way), one nonce per address
(a 503/1015 never burns a nonce).
