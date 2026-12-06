---
name: 9router
description: "9Router — self-hosted AI infrastructure manager. OpenAI/Anthropic/Gemini proxy with PM2 daemon, secure exposure, and reusable setup."
version: 1.1.0
author: hermes-agent
license: MIT
platforms: [linux]
prerequisites:
  commands: [node, npm, pm2, 9router]
metadata:
  hermes:
    tags: [9router, ai-proxy, openai, anthropic, llm-routing, self-hosted, pm2]
    upstream: https://github.com/decolua/9router
    npm: 9router
---

# 9Router — Self-Hosted AI Infrastructure

A Next.js dashboard + OpenAI-compatible proxy that lets you centralize API keys for multiple AI providers (OpenAI, Anthropic, Gemini, Groq, etc.), monitor usage, and load-balance/failover between them.

## When to use

- You want **one endpoint** for multiple LLM providers instead of wiring each separately
- You want a **dashboard** for usage/cost monitoring
- You want **load balancing + auto-failover** between providers
- You want a **self-hosted alternative** to OpenRouter
- You want **MITM proxy logs** to debug provider API calls

## Install

```bash
npm install -g 9router
9router --version   # should print 0.5.x or higher
```

## Quick run (no daemon, no auth setup)

```bash
# Bind to localhost only — never expose to internet without auth
9router --host 127.0.0.1 -p 20128 --no-browser
```

Auto-opens `http://127.0.0.1:20128` in browser. Skip `--no-browser` if you're on a desktop.

## Production setup (PM2 daemon, auto-restart on reboot)

1. **Create ecosystem file** at `~/.9router/ecosystem.config.cjs`:

   ```js
   module.exports = {
     apps: [{
       name: '9router',
       script: '/usr/bin/9router',
       args: '--host 127.0.0.1 -p 20128 --no-browser --skip-update',
       cwd: '/root',
       out_file: '/root/.9router/logs/pm2-out.log',
       error_file: '/root/.9router/logs/pm2-error.log',
       merge_logs: true,
       time: true,
       autorestart: true,
       restart_delay: 5000,
       max_restarts: 10,
       min_uptime: '30s',
       max_memory_restart: '1G',
       watch: false,
       env: { NODE_ENV: 'production' },
     }],
   };
   ```

2. **Start + enable auto-boot:**

   ```bash
   cd ~/.9router
   pm2 start ecosystem.config.cjs
   pm2 save                    # save process list
   pm2 startup systemd         # create systemd unit
   # execute the systemctl command pm2 prints (needs sudo)
   ```

3. **Verify:**

   ```bash
   pm2 status                          # 9router online
   ss -tlnp | grep 20128               # listening on 127.0.0.1
   curl -sI http://127.0.0.1:20128/api/health  # 200 OK
   ```

## Data layout (auto-created on first run)

| Path | Contents |
| --- | --- |
| `~/.9router/db/data.sqlite` | Main DB — API keys, settings, sessions, usage logs |
| `~/.9router/auth/` | Secret keys (cli-secret) |
| `~/.9router/jwt-secret` | JWT signing secret (per install) |
| `~/.9router/machine-id` | Device fingerprint |
| `~/.9router/logs/mitm/` | MITM proxy traffic logs (debug API calls) |
| `~/.9router/runtime/` | Internal node_modules + MITM proxy server.js |

## Common commands

```bash
# Status
pm2 status
pm2 logs 9router
pm2 logs 9router --lines 100 --nostream

# Restart / stop / start
pm2 restart 9router
pm2 stop 9router
pm2 start 9router

# Update
npm update -g 9router
pm2 restart 9router

# Wipe everything (factory reset)
pm2 stop 9router
rm -rf ~/.9router
```

## OpenAI-compatible endpoints

After adding API keys via dashboard:

```bash
# List available models (merged across all configured providers)
curl http://127.0.0.1:20128/v1/models

# Chat completions (auto-routed to cheapest available provider)
curl -X POST http://127.0.0.1:20128/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"auto","messages":[{"role":"user","content":"hi"}]}'

# Embeddings
curl -X POST http://127.0.0.1:20128/v1/embeddings \
  -H "Content-Type: application/json" \
  -d '{"input":"hello world","model":"text-embedding-3-small"}'
```

Any OpenAI SDK works — just change the `base_url` to `http://127.0.0.1:20128/v1`.

## Expose to internet (for accessing from phone or other devices)

and visit `http://127.0.0.1:20129/dashboard` instead.

### Option B: Cloudflare Tunnel (permanent, free, with auth)
The 9Router dashboard is the *only* safe place to paste provider API keys
(OpenAI, Anthropic, OpenRouter, Gemini, etc.). Agent cannot do it for you
because the key would flow through chat history / tool logs. Procedure:

1. On your laptop, open a tunnel to the VPS:
   ```bash
   ssh -L 20128:127.0.0.1:20128 root@<vps-ip>
   ```
2. Keep that terminal open. Open browser to `http://127.0.0.1:20128/dashboard`.
3. Login → Providers → Add → pick provider → paste key directly in the form.
4. From the VPS, verify the key took effect:
   ```bash
   curl -s http://127.0.0.1:20128/v1/models | python3 -m json.tool | head -30
   ```
   You should see the provider's models in the `owned_by` field.

If `Address already in use` on the laptop, swap to `-L 20129:127.0.0.1:20128`
and visit `http://127.0.0.1:20129/dashboard` instead.

### Option B: Cloudflare Tunnel (permanent, free, with auth)
# From your laptop:
ssh -L 20128:127.0.0.1:20128 user@vps-ip
# Then open http://localhost:20128 on your laptop
```

### Option B: Cloudflare Tunnel (permanent, free, with auth)

```bash
# Install cloudflared
curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg | gpg --dearmor -o /usr/share/keyrings/cloudflare.gpg
echo "deb [signed-by=/usr/share/keyrings/cloudflare.gpg] https://pkg.cloudflare.com/cloudflared bookworm main" > /etc/apt/sources.list.d/cloudflared.list
apt update && apt install -y cloudflared
cloudflared tunnel login
cloudflared tunnel create 9router
cloudflared tunnel route dns 9router 9router.yourdomain.com

# Create config
mkdir -p /etc/cloudflared
cat > /etc/cloudflared/config.yml <<EOF
tunnel: TUNNEL_ID
credentials-file: /root/.cloudflared/TUNNEL_ID.json
ingress:
  - hostname: 9router.yourdomain.com
    service: http://127.0.0.1:20128
  - service: http_status:404
EOF

cloudflared service install
systemctl start cloudflared
```

Now dashboard is reachable at `https://9router.yourdomain.com` — Cloudflare handles HTTPS + DDoS + you can add Cloudflare Access for SSO.

### Option C: nginx + basic auth (self-managed)

```bash
apt install -y nginx apache2-utils
htpasswd -c /etc/nginx/.htpasswd boss    # set username/password
cat > /etc/nginx/sites-available/9router <<'EOF'
server {
  listen 80;
  server_name 9router.yourdomain.com;
  auth_basic "9Router Admin";
  auth_basic_user_file /etc/nginx/.htpasswd;
  location / {
    proxy_pass http://127.0.0.1:20128;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
  }
}
EOF
ln -s /etc/nginx/sites-available/9router /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx
```

Then add HTTPS via `certbot --nginx`.

## Pitfalls

- **Never accept an API key in chat.** Boss will sometimes paste OpenRouter / OpenAI / Anthropic keys directly and ask you to "langsung aja" set them up. REFUSE every time. The dashboard at `http://127.0.0.1:20128/dashboard` is the only safe ingress point. Keys in chat history are considered compromised — tell Boss to revoke + regenerate before they re-enter it. Then offer to set up the SSH tunnel so they can paste it themselves.
- **No built-in auth for the API** — the dashboard has login, but the `/v1/*` endpoints trust whatever caller reaches the port. **Never expose 20128 directly to the internet without a reverse proxy that gates it.**
- **No built-in auth for the API** — the dashboard has login, but the `/v1/*` endpoints trust whatever caller reaches the port. **Never expose 20128 directly to the internet without a reverse proxy that gates it.**
- **Memory grows under load** — Next.js + 10 providers + usage logs can balloon to 500MB+. The PM2 config sets `max_memory_restart: 1G` to recycle if it grows too much.
- **First boot is slow** — Next.js dev server takes 5-10 seconds to compile on first request. The `--skip-update` flag prevents it from checking npm registry on every start (saves ~3s).
- **CLI secret in `~/.9router/auth/cli-secret`** — never share this; it gates the local CLI.
- **DB is SQLite, not Postgres** — fine for single-user, but if you have multiple users hitting the dashboard heavily, migrate to Postgres (check 9Router docs).
- **MITM proxy logs at `~/.9router/logs/mitm/`** — these contain request/response bodies including your prompts and provider responses. Sensitive data! Add this dir to your backup exclusion or encrypt at rest.

## Health checks

```bash
# Quick check (returns 200 JSON)
curl -sI http://127.0.0.1:20128/api/health

# Full dashboard reachable
curl -sI http://127.0.0.1:20128/dashboard

# Process check
pm2 status | grep 9router
```

If `pm2 status` shows `errored` or `stopped`, check `pm2 logs 9router --lines 100`.

---

## 🔑 Adding API keys from chat (security pattern)

**Trigger:** Boss says "tolong input API key X" or "isi OpenRouter / Anthropic / Gemini key" while chatting. Boss has the key, but is on phone / not at laptop.

**Why the agent must refuse direct input:** API keys are passwords. Chat history is persisted to the Hermes session DB and possibly to logs/tool output. Once typed in chat, the key is compromised even if the agent "doesn't store it" — revoke is mandatory.

**Correct workflow — 4 steps:**

1. **Refuse to receive the key in chat** (politely, with reason). Don't moralize — just say "gak bisa terima key langsung di chat, paste di dashboard aja."
2. **Set up safe channel for Boss to input it** — usually the dashboard web UI. If dashboard isn't reachable from Boss's device, set up an SSH tunnel (see "Expose to internet" above) or Cloudflare Tunnel.
3. **Tell Boss the exact form field** — "Providers → Add → OpenRouter → paste di field API key → Save". Don't assume they know the dashboard layout.
4. **Verify from VPS** after Boss says "udah gw add" — run `curl http://127.0.0.1:20128/v1/models` and check that new models appear, then do a tiny `chat/completions` POST to confirm the key works end-to-end.

**Always remind Boss to revoke the key** they typed in chat, even if the agent never wrote it to a file. The damage is in the chat history, not in any tool output.

---

## 💸 Auto-failover: when Boss asks "kalau [provider] limit, auto pindah ke [provider lain]?"

Short answer: **only if both providers are configured as separate 9Router providers AND routing rules are set.**

**What actually happens by default:**

- 9Router exposes one OpenAI-compatible endpoint at `http://127.0.0.1:20128/v1`
- Each configured provider (OpenRouter, minimax, Gemini, etc.) appears in `/v1/models` with a `<provider>/<model>` namespace
- For failover, Boss needs to: (a) add BOTH providers via dashboard, (b) configure priority list in routing settings, (c) request with a model name that maps to both

**Test failover from VPS:**

```bash
# Simulate provider A down by deleting its key in dashboard
# Then:
curl -X POST http://127.0.0.1:20128/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"minimax/minimax-M3","messages":[{"role":"user","content":"ping"}]}' \
  -i 2>&1 | head -20
# Should auto-retry with next provider in priority list and return 200
```

**OpenRouter-specific notes** (most common provider Boss uses):

- Free tier: model id `openrouter/openrouter/free` — auto-routes to cheapest available free model (often `liquid/lfm-*` or `:free` models)
- Paid tier: any model on openrouter.ai — needs Boss's account to have credits
- Rate limits are per OpenRouter account, not per request — when "limit", it means credit exhaustion or RPM cap, not Hermes-side
- The `/v1/models` endpoint will show only what OpenRouter lets the account see — Gemini models appear with `gemini/*` namespace (OpenRouter proxies them)

**Hermes itself can also be pointed at 9Router** as a single OpenAI-compatible endpoint — see the `hermes-llm-provider-config` skill for the `model.base_url` swap.

## Live Reference

For observed behavior — exact CLI flags, data layout (`~/.9router/` subdirectory tree), endpoint map (status codes probed live), npm package metadata, and boot timing on Boss's VPS — see `references/9router-reference.md`. The main SKILL.md covers the how-to; the reference is the "what does it actually look like on disk" snapshot.

## When to upgrade

9Router is updated frequently (last release 2026-06-17). To upgrade safely:

```bash
pm2 stop 9router
npm update -g 9router
# backup DB first if you want to roll back
cp ~/.9router/db/data.sqlite ~/.9router/db/data.sqlite.bak.$(date +%s)
pm2 start ~/.9router/ecosystem.config.cjs
```

The DB schema is forward-compatible across minor versions — your API keys survive upgrades.