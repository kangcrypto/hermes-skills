# 9Router on Boss's VPS (95.111.246.174)

Stable environment facts as of 2026-06-19. Update when any of these change.

## Network

| Item | Value |
| --- | --- |
| Public IPv4 | `95.111.246.174` |
| Public IPv6 | `2a02:c207:2317:7379::1` |
| SSH port | `22` (open, password auth, root login allowed) |
| 9Router bind | `127.0.0.1:20128` (localhost only) |
| Firewall | Default `iptables` — SSH 22 + outbound only |

## Process

- **PM2 name:** `9router`
- **PID:** 2212019 (was 22h uptime as of 2026-06-19)
- **Working dir:** `/root`
- **Ecosystem config:** `~/.9router/ecosystem.config.cjs`
- **Logs:** `~/.9router/logs/pm2-out.log`, `pm2-error.log`
- **Memory baseline:** ~70 MB idle

## Providers configured (as of 2026-06-19)

| Provider | Status | Notes |
| --- | --- | --- |
| OpenRouter | ✅ live, key added via dashboard | `openrouter/openrouter/free` wildcard routes to free upstream (e.g. `liquid/lfm-2.5-1.2b-thinking`) |
| Gemini (direct) | ✅ live | Direct API key, models `gemini-3.1-pro-preview`, `gemini-3.1-flash-lite-preview`, `gemini-3-flash-preview`, `gemma-4-31b-it` |

## Verification commands

```bash
# List merged models
curl -s http://127.0.0.1:20128/v1/models | python3 -m json.tool

# Test inference (OpenRouter free)
curl -s -X POST http://127.0.0.1:20128/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"openrouter/openrouter/free","messages":[{"role":"user","content":"ping"}],"max_tokens":5}'

# Health
curl -sI http://127.0.0.1:20128/api/health
```

## Access pattern

- **From laptop:** `ssh -L 20128:127.0.0.1:20128 root@95.111.246.174` → browse `http://127.0.0.1:20128/dashboard`
- **From phone:** not yet exposed — use Cloudflare Tunnel (Option B in SKILL.md) or SSH client app
- **No public dashboard yet** — Boss prefers not to expose 20128 to the internet
