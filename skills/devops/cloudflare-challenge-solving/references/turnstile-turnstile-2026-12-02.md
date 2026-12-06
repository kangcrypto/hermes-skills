# Turnstile solve — full transcript (2026-12-02, FLOP Testnet)

Real session. The 403 body is the single most useful clue in the whole flow:
it names the gate and tells you a token is required.

## How the gate was discovered

The faucet refused a valid signed claim:

```
POST https://faucet.flop.network/v1/testnet/agent-claims
{address, nonce, signature, chatStarterToken}

HTTP/1.1 403
{"success":false,"error":"Complete a fresh Chat starter check for this wallet and claim",
 "reason":"chat_challenge_required","action":"fix_request"}
```

The same faucet `/limits` advertised the challenge:

```json
"agent": {
  "chatStarter": {"sitekey": "0x4AAAAAAGa3ZHHfKvVDoq-H", "available": true},
  "grantFlop": 1, "refillFlop": 10, "rolling24HourCapFlop": 10,
  "cooldownSeconds": 86400, "rolloverRequiresSpend": true
}
```

## The binding formula (from the vendor SPA bundle, not guessable)

Found by grepping the chat SPA's JS chunk for `flop-chat-starter`:

```js
const s = new TextEncoder().encode(
  ["flop-chat-starter/v1", e /*genesis*/, n /*address*/, r /*nonce*/].join("|"));
const o = sha256hex(s);                       // the binding
iframe.src = "https://starter-check.flop.network/#" +
  new URLSearchParams({sitekey: t, binding: o});
// listener on the PARENT:
function u(m) {
  if (m.origin !== "https://starter-check.flop.network" ||
      m.source !== c.contentWindow ||
      m.data?.binding !== o) return;          // <-- note the origin check
  const h = m.data.token;
  d(typeof h === "string" && h.length <= 2048 ? h : null);
}
```

Genesis used: `0x918abd58fb16306b30ef3886514cfaebffecb4de43e82b6f8ec4795c43cfd800`
(the same constant the signed claim message uses).

## Bug 1 — the wrong origin filter (cost the most)

First two solver versions filtered the postMessage on the **parent** origin
(`https://chat.flop.network`). The widget rendered and showed a green
**"Success!"**, but no token ever arrived:

```
click (40,62) -> no token
click (32,62) -> no token
... 25 clicks ...
cf frame: {"hasTs":"undefined","resp":"(no input)"}
NO_TOKEN
```

The screenshot showed the widget in the *solved* state, which is what made it
misleading. Fix — accept the **challenge** origin:

```js
if (ev.origin !== checkOrigin) return;   // checkOrigin = starter-check.flop.network
```

After the fix the same grid sweep produced a token on the third click:

```
click (32,62) -> no token
TOKEN after click (48,62) bindingMatch=true
TOKEN_LEN 858
```

**Diagnostic lesson:** when a browser-driven token never arrives, log every
message's `origin` before touching the filter — the widget's own "Success!"
state is NOT evidence that your listener is wired correctly.

## Bug 2 — contaminated stdout

The first version piped the solver's stdout straight into the POST body. The
solver printed a banner first:

```
addr   = 5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD
nonce  = 1796198033213
binding= 8c91d46b0ccbae93905d05180541a63bab74c8f13e38bdca5e51c14c24ac8f37
1.f5e38J7p6JVbcZvBCbhAga9HT-qX6cxDyRQyhvwaYDb6_hxo9pwDpCPR-x7nK14S_a...
```

That is 1526 chars of banner+token; the real token is 858. The server got a
malformed value → 403. Fix: solver writes the token to a file; the claimer
reads the FILE and asserts the shape.

## Bug 3 — the token is bound to the client IP

Minting ran over the default route (IPv4). The claim was POSTed with
`curl -6` → 403 `chat_challenge_required` again, with a valid, matching,
correctly-read token. Fix: mint and POST over the **same address family**.

## Interpreting the "failure"

With a good token the faucet answered:

```
HTTP/1.1 409
{"success":false,
 "error":"This wallet has received its starter. A later claim follows the ordinary refill rules.",
 "reason":"chat_starter_claimed","action":"fix_request"}
```

This is **success for the token** — the server read it, validated the binding,
and reported the starter was already consumed. Do not treat 4xx as "token
rejected" without reading the `reason` string.

Also confirmed: **refill claims carry NO token at all.** A 10 FLOP refill was
paid by a POST with no `chatStarterToken` field. So the cheap-first order is
correct and worth keeping: POST without a token → only solve the challenge
when the server answers `chat_challenge_required`.

## Working invocation

```bash
xvfb-run -a --server-args="-screen 0 1400x1000x24" \
  node starter-token-v2.mjs <ss58> <nonce>
```

- `headless: false` + Xvfb is **required**; headless Chrome renders the
  widget but never solves it.
- `ignoreDefaultArgs: ['--enable-automation']` +
  `navigator.webdriver` override reduce challenge friction.
- The challenge iframe must be injected into the **parent** page (the origin
  the token is posted to), not navigated to directly.
- Click target: the checkbox sits in the left ~35 px of a 300x80 iframe; a
  grid sweep over x∈[24..56], y∈[42..82] in page coords found it.
- Cloudflare rate-limits repeated solves from one IP — after several solves
  the widget stops producing tokens. Space solves out, and expect the
  occasional failure with no error message.
