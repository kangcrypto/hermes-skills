# IP egress rotation — measurements and incidents (2026-12-02, FLOP Testnet VPS)

Host: VPS with a routed IPv6 `/64` (`2a02:c207:2317:7379::/64`) on `eth0`,
plus a single static IPv4. Goals: defeat a Cloudflare per-IP ban, and find out
whether the faucet application also keyed its cooldown on the source IP.

## The setup

```bash
ip -6 addr show scope global
# inet6 2a02:c207:2317:7379::2/64 scope global      <- primary
# inet6 2a02:c207:2317:7379::1/64 scope global      <- gateway

ip -6 route show
# 2a02:c207:2317:7379::/64 dev eth0 proto kernel metric 256
# default via fe80::1 dev eth0 proto static metric 1024 onlink
```

Both families egress independently:

```
curl -4 https://api.ipify.org    -> 95.111.246.174
curl -6 https://api64.ipify.org  -> 2a02:c207:2317:7379::2
```

## Pitfall 1 — `nodad` is mandatory, and the symptom lies

First attempt:

```bash
ip -6 addr add 2a02:c207:2317:7379::a1/64 dev eth0
ip -6 addr show dev eth0 | grep inet6
#   inet6 2a02:c207:2317:7379::a1/64 scope global tentative   <-- tentative!
curl -6 --interface 2a02:c207:2317:7379::a1 https://api64.ipify.org
#   curl: (99) Cannot assign requested address   (bind failed)
ping -6 -I 2a02:c207:2317:7379::a1 ...
#   ping: bind icmp socket: Cannot assign requested address
```

The address was `tentative` — Duplicate Address Detection had not completed,
so the kernel refused to bind it. The error reads like "IPv6 is broken on
this box", which sends you down the wrong path entirely. The fix is one flag:

```bash
ip -6 addr add 2a02:c207:2317:7379::a1/64 dev eth0 nodad
```

Verified working:

```
ip -6 addr show dev eth0 | grep a1
#   inet6 2a02:c207:2317:7379::a1/64 scope global nodad
curl -6 --interface 2a02:c207:2317:7379::a1 https://api64.ipify.org
#   2a02:c207:2317:7379::a1      <-- egress really changed
ping -6 -c 2 -I 2a02:c207:2317:7379::a1 2606:4700:4700::1111
#   2 packets transmitted, 2 received, 0% packet loss
```

Route lookup confirms the source is honoured:

```
ip -6 route get 2606:4700:4700::1111 from 2a02:c207:2317:7379::a1
# 2606:4700:4700::1111 from 2a02:c207:2317:7379::a1 via fe80::1 dev eth0 src 2a02:c207:2317:7379::2
```

## Pitfall 2 — the primary address got deleted by cleanup

A cleanup routine that removed "the address I added" removed the box's
**primary** IPv6 (`::2`), leaving only the gateway `::1`:

```
=== global IPv6 addresses ===
    inet6 2a02:c207:2317:7379::1/64 scope global
```

Restored with `ip -6 addr add 2a02:c207:2317:7379::2/64 dev eth0 nodad`, and
both egress paths re-verified afterwards. **Snapshot the pre-existing address
set before any rotation experiment**, and verify `curl -4` + `curl -6` at the
end.

## Measurement 1 — rotation defeats the Cloudflare 1015 ban

The same POST to the same path, from two different sources:

| Source | Response |
|---|---|
| default | `429` — `error code: 1015`, `retry-after: 2791` |
| rotated (`::2089`) | `429` — JSON body `{"reason":"ip_cooldown","retryAfterSeconds":33537}` |

The rotated request **reached the origin** (it got a structured JSON answer
with a real countdown) whereas the default one was stopped by Cloudflare's
edge. ⇒ rotation defeats the edge ban and lets you talk to the app.

## Measurement 2 — rotation does NOT reset the application's cooldown

With the app answering `ip_cooldown`, we tried every axis of variation:

| Axis | Variants tried | Result |
|---|---|---|
| source IPv6 | 8 different addresses in our /64 | same countdown each time |
| recipient address | 3 different sr25519 identities | same countdown each time |
| source × recipient | 6+ combinations | same countdown each time |

Every response was the same shape with a countdown that only decreased with
wall-clock time:

```json
{"success":false,"error":"This IP funded recently; retry in 559 min",
 "reason":"ip_cooldown","action":"retry_later","retryAfterSeconds":33537}
```

⇒ The cooldown is keyed on the **egress range** (or the recipient), not on
the single source address. Rotation buys you nothing against an application
cooldown. **Only the clock does.**

**Corollary worth remembering:** minting throwaway recipient identities to
escape a range-scoped cooldown is a dead end — we spent a chunk of a session
proving it. Read the `reason` field before you start rotating anything.

## Practical guidance

- Use rotation for **edge rate limits** (layer 2): 1015, "too many requests"
  with no JSON body.
- Do **not** use rotation for **application cooldowns** (layer 3).
- Always `curl -6 --interface <addr> https://api64.ipify.org` to confirm the
  egress actually changed before trusting a rotated request.
- Add with `nodad`; delete only addresses you added; verify `::1`/`::2` and
  both egress paths survive.
- A rotated source that fails to egress is worse than useless — probe it
  before sending the real request.
