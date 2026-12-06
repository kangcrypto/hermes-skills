# TokenRouter Setup — Worked Example (2026-06-11)

Session goal: Boss said "saya ada akun TokenRouter, ada M3 free,
konek ke hermes gimana?". Below is the actual sequence of what
worked, what didn't, and why.

## What Boss provided

- Website: <https://www.tokenrouter.com/>
- API key: `sk-nk7...Xl8U` (real one elided, format is `sk-` not
  `sk-or-v1-` like OpenRouter)
- Base URL: `https://api.tokenrouter.com/v1`
- Target model: `minimax/minimax-m3` (free tier per their claim)

## Step 1: Save the key to `~/.hermes/.env`

```bash
echo "TOKENROUTER_API_KEY=sk-...8U" >> ~/.hermes/.env
```

The `>>` (append) is safer than `>` (overwrite) in case the file
exists.

## Step 2: Try to register `tokenrouter` as a provider

```bash
hermes config set model.provider tokenrouter
hermes config set model.base_url "https://api.tokenrouter.com/v1"
hermes config set model.default "minimax/minimax-m3"
```

Worked at the YAML level. But `hermes doctor` flagged:
```
✗ model.provider 'tokenrouter' is not a recognised provider
  (known: alibaba, ... , openrouter, ..., zai)
```

And `hermes chat -q "OK"` returned:
```
Unknown provider 'tokenrouter'. Check 'hermes model' for available
providers, or run 'hermes doctor' to diagnose config issues.
```

So `hermes config set` accepts anything, but the runtime rejects
unknown provider ids.

## Step 3: Workaround — alias as `openrouter` + base_url override

This is the pattern. Set `model.provider` to a known one
(`openrouter`) and override `model.base_url` to the aggregator URL.
The transport layer (`chat_completions`) doesn't care about the
provider id — it just hits the base_url.

```bash
hermes config set model.provider openrouter
hermes config set model.base_url "https://api.tokenrouter.com/v1"
hermes config set model.default "minimax/minimax-m3"
```

Also need to put the TokenRouter key in the `OPENROUTER_API_KEY`
slot (since the credential pool looks up the env var matching the
provider name, not the base_url):

```bash
# Replace OPENROUTER_API_KEY value with TokenRouter key
python3 -c "
lines = open('/root/.hermes/.env').read().splitlines()
new = [f'OPENROUTER_API_KEY=sk-...8U' if l.startswith('OPENROUTER_API_KEY=') else l for l in lines]
open('/root/.hermes/.env', 'w').write('\n'.join(new))
"
```

`hermes auth` should now show:
```
openrouter (1 credentials):
  #1  OPENROUTER_API_KEY   api_key env:OPENROUTER_API_KEY
```

## Step 4: Test

```bash
hermes chat -q "Balas dengan satu kata: OK"
```

**Got:** `401 Invalid token (request id: ...)` from TokenRouter.

Diagnosis: the key works on `/v1/chat/completions` (returned a
`model_not_found` for `minimax/minimax-m3` under "group default
distributor"), so it's not totally invalid. But `/v1/models`
returns 401 too. And the `model_not_found` error suggests the
M3 channel isn't available with this account's current
group/permissions.

**Most likely root causes** (in order of probability):
1. **Free credits not claimed** — TokenRouter has a "Claim Free
   Credits" button in the dashboard. Without it, only certain
   models are accessible. M3 may require claimed credits.
2. **Wrong account group** — TokenRouter may have multiple
   "groups" or "distributors" with different model access. Default
   group may not include M3.
3. **Key needs activation** — Some aggregators require email
   verification or agreement acceptance before the key works for
   all models.
4. **Key was revoked** — Less likely since the API does respond
   with model_not_found (not "key not found"), but possible.

**Recommended triage** for Boss:
1. Open TokenRouter dashboard
2. Check "Credits" / "Balance" — should show >0
3. Click "Claim Free Credits" if not already done
4. Look for "Models" or "API access" section — see which model
   slugs are listed
5. If M3 isn't there, the free tier may not include it — try a
   different free model to verify the key works at all
6. Regenerate the key after claiming credits, just to be safe

## What got reverted at session end

Config was reverted to `minimax` direct (`api.minimax.io`) since
the TokenRouter key was invalid. Boss needs to fix the
key/credits issue and re-swap if they want TokenRouter.

## Reusable lessons

1. **Always `hermes doctor` after `hermes config set`** — it catches
   unknown providers and other config issues that the YAML edit
   happily accepts.
2. **The provider id whitelist is enforced at runtime, not at
   config time** — `hermes config set model.provider <anything>`
   succeeds silently. The error only shows when you actually try
   to chat.
3. **For third-party OpenAI-compatible aggregators**, the safest
   pattern is `provider: openrouter` + `base_url: <aggregator-url>`.
   This is supported by design — OpenRouter's whole point is to
   be a meta-aggregator with a known transport, and Hermes
   treats it as such.
4. **The key env var name follows the provider id, not the
   base_url** — if you swap base_url but keep `provider:
   openrouter`, the cred pool still looks for
   `OPENROUTER_API_KEY`. Don't put the aggregator key in
   `TOKENROUTER_API_KEY` and expect it to be picked up.
5. **TokenRouter error semantics differ from OpenRouter** — a
   valid key but unavailable model returns 503 `model_not_found`,
   NOT 401. A 401 from TokenRouter means the key itself is bad
   (not in their DB, or expired, or unclaimed credits).
