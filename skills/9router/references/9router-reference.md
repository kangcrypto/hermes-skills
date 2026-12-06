---
name: 9router-reference
description: "9Router — observed behavior, CLI flags, data layout, and dashboard endpoints from a live install (v0.5.2, June 2026)."
version: 1.0.0
author: hermes-agent
license: MIT
---

# 9Router — Live Reference (v0.5.2)

Captured during a real install on Boss Adam's VPS (June 2026). Use as a sanity check against the SKILL.md.

## CLI flags (from `9router --help`)

```
Usage: 9router [options]

Options:
  -p, --port <port>   Port to run the server (default: 20128)
  -H, --host <host>   Host to bind (default: 0.0.0.0)
  -n, --no-browser    Don't open browser automatically
  -l, --log           Show server logs (default: hidden)
  -t, --tray          Run in system tray mode (background)
  --skip-update       Skip auto-update check
  -h, --help          Show help message
  -v, --version       Show version
```

**Subcommands:** none. `9router` is purely a server launcher; all config lives in the web dashboard.

## Data layout (auto-created on first run)

Verified by inspecting `~/.9router/` after boot:

```
~/.9router/
├── auth/
│   └── cli-secret              # 64-byte secret for local CLI gating
├── db/
│   ├── data.sqlite             # Main DB — settings, API keys, sessions, usage logs
│   ├── data.sqlite-shm         # WAL shared memory
│   ├── data.sqlite-wal         # Write-ahead log (~200KB after first run)
│   └── backups/                # (empty by default)
├── logs/
│   ├── mitm/                   # MITM proxy traffic logs (request/response bodies)
│   └── pm2-*.log               # PM2 stdout/stderr (if running under PM2)
├── runtime/
│   ├── mitm/
│   │   └── server.js           # 319KB — bundled MITM proxy server (Playwright-style)
│   ├── node_modules/           # debug, fs-extra, graceful-fs, jsonfile, ms, systray2, universalify
│   └── package.json
├── jwt-secret                  # 64-byte JWT signing secret (per install)
└── machine-id                  # 64-byte device fingerprint
```

## Live startup output (verbatim)

```
🚀 9router v0.5.2
Server: http://127.0.0.1:20128

💡 Router is now running in system tray. Close this terminal if you want.
   Right-click tray icon to open dashboard or quit.
```

## Endpoint map (probed live)

| Endpoint | Status | Notes |
| --- | --- | --- |
| `/` | 200 | Landing / redirect |
| `/dashboard` | 200 | Dashboard (requires login) |
| `/login` | 200 | Next.js SSR login page |
| `/api/health` | 200 | `{"success":true}` JSON, no auth needed |
| `/v1/models` | 200 | OpenAI-compatible models list |
| `/v1/chat/completions` | 405 on GET | POST works, OpenAI-compatible |
| `/api/v1/*` | 404 | (404 is correct — no /api/v1 prefix) |

## Page metadata

```html
<title>9Router - AI Infrastructure Management</title>
<meta name="description" content="One endpoint for all your AI providers. Manage keys, monitor usage, and scale effortlessly."/>
```

## npm package info

```json
{
  "name": "9router",
  "latest": "0.5.2",
  "license": "MIT",
  "maintainer": "decolua <decoluadt@gmail.com>",
  "created": "2026-01-03",
  "keywords": ["9router", "cli", "proxy", "ai", "api"]
}
```

Note: npm has **many** 9router packages — most are forks/unofficial. Stick with the bare `9router` package unless you have a specific reason.

## Related ecosystem packages (also on npm)

| Package | Use case |
| --- | --- |
| `firecrawl-cli` | (Different — web scraper) |
| `exa` (via `mcporter`) | Web search MCP server |
| `@mendable/firecrawl-js` | Firecrawl JS SDK (also npm) |

## Boot timing on Boss Adam's VPS (AMD EPYC, 4 core)

- Server boot → port listening: ~5 seconds
- First HTTP request → first response: ~3 seconds (Next.js dev compile)
- Subsequent requests: <100ms
- Idle memory: ~60MB
- After dashboard load: ~100MB

## ⚠️ Gotcha: `--host 0.0.0.0` is the DEFAULT

The CLI default binds to `0.0.0.0` (all interfaces, publicly accessible). The dashboard warning when you forget `--host 127.0.0.1`:

```
⚠ Network-exposed: reachable at http://95.111.246.174:20128 (bound 0.0.0.0).
  Use --host 127.0.0.1 for local-only.
```

**Always pass `--host 127.0.0.1` in production.** Tunnel out via Cloudflare Tunnel or SSH — never expose the port directly.
