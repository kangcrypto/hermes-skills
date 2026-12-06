# LLM Provider / Model Swap Ritual

When Boss asks to change the LLM provider (OpenRouter ↔ direct API), the
model name, or the API key, follow this 4-step procedure exactly. Skipping
a step is how Boss ends up with the bot silently running on the wrong
model for hours (and the Telegram log proving it).

## When to use

Boss says any of:
- "ganti model ke X"
- "pake openrouter aja"
- "kena limit nih, swap ke Y"
- "pake api key ini" / "pake model ini"
- "cuma 1 aja jangan ganti ganti biar hemat" → set, not swap

## Step-by-step

### 1. Edit BOTH .env files (keep sandbox in sync)

```bash
# Determine new values
NEW_KEY="sk-or-v1-..."   # OpenRouter format
NEW_MODEL="minimax/minimax-m2.5"
NEW_BASE="https://openrouter.ai/api/v1"

# Prod
sed -i "s|^LLM_BASE_URL=.*|LLM_BASE_URL=$NEW_BASE|"   /root/meridian/.env
sed -i "s|^LLM_MODEL=.*|LLM_MODEL=$NEW_MODEL|"       /root/meridian/.env
sed -i "s|^OPENROUTER_API_KEY=.*|OPENROUTER_API_KEY=$NEW_KEY|" /root/meridian/.env

# Sandbox (mirror exactly — sandbox .env is a copy of prod, just with DRY_RUN=true)
cp /root/meridian/.env /root/meridian-port/.env
# Re-set DRY_RUN=true in sandbox (it gets copied as-is from prod which is false)
sed -i "s|^DRY_RUN=.*|DRY_RUN=true|"                 /root/meridian-port/.env
```

### 2. Verify the key is the right format for the provider

Common gotchas:
- **OpenRouter keys** start with `sk-or-v1-` (NOT `sk-cp-`, NOT `sk-proj-`).
  Truncated keys like `sk-or-...fce4` are invalid — get the full one.
- **Helius API keys** are full UUIDs (e.g. `de37468f-10c8-4bd7-b8cc-61ccac4b8ea3`).
  Truncated `de3746...ea3` returns 401.
- **MiniMax** keys start with `sk-cp-` and are valid on the MiniMax endpoint
  (`https://api.minimax.io/v1`), NOT OpenRouter.
- **Custom base URL** (e.g. LM Studio local) → `http://localhost:1234/v1` with
  `LM_API_KEY=lm-studio` and any model name.

### 3. Lock the model: confirm no FALLBACK_MODEL in agent.js

```bash
grep -n -E "FALLBACK_MODEL|Switching to fallback" /root/meridian/agent.js /root/meridian-port/agent.js
# Should return NOTHING. If you see "FALLBACK_MODEL" or "Switching to fallback",
# patch the retry loop to use LOCKED_MODEL only (see Pitfall: FALLBACK_MODEL
# auto-swap wastes quota in SKILL.md).
```

### 4. Restart + verify the post-restart log

```bash
pm2 restart meridian
sleep 6
pm2 logs meridian --lines 10 --nostream 2>&1 | grep -E "Model|Using model|apiKey"
```

**Expected output:**
```
[STARTUP] Model: <expected model>
[AGENT] Using model: <expected>, apiKey prefix: <expected-prefix>
```

If the model line shows the OLD model, the .env didn't reload — check
`pm2 restart` actually ran (`pm2 list` shows new pid) and that .env was
written before restart.

## Mini-cheatsheet: provider → key prefix → base URL

| Provider    | Key prefix    | Base URL                              | Model format        |
|-------------|---------------|---------------------------------------|---------------------|
| OpenRouter  | `sk-or-v1-`   | `https://openrouter.ai/api/v1`        | `vendor/model-name` |
| MiniMax     | `sk-cp-`      | `https://api.minimax.io/v1`           | bare model name     |
| Helius RPC  | full UUID     | (RPC, not LLM)                        | n/a                 |
| LM Studio   | `lm-studio`   | `http://localhost:1234/v1`            | anything            |

## Common failure modes

1. **Wrong key prefix** → 401 Unauthorized, bot retries 3x, then `[error] Bad API response`.
2. **Right key, wrong base URL** → 404 or 405 on the chat completions endpoint.
3. **Right URL, wrong model** → 400 "model not found" on the FIRST call.
4. **Sandbox .env not synced** → sandbox tests pass but prod uses old model.
   Always `cp` after editing prod, then re-apply sandbox-specific overrides.

## After the swap

If Boss only said "swap" without "lock it down", ask:
"Lock to <new model> only, no auto-fallback on errors?" — Boss has answered
"yes" to this consistently (cuma 1 aja biar hemat). Apply the LOCKED_MODEL
patch proactively when in doubt.
