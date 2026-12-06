---
name: firecrawl-free
description: "Use Firecrawl's free no-auth tier — scrape, search, and parse PDFs/web with no API key, 1,000 credits/month free via cloud or unlimited via self-host."
version: 1.0.0
author: hermes-agent
license: MIT
platforms: [linux, macos]
prerequisites:
  commands: [curl, node, npm, firecrawl]
metadata:
  hermes:
    tags: [firecrawl, scraper, search, pdf, web, free, no-auth, agent]
    upstream: https://github.com/firecrawl/firecrawl
---

# Firecrawl — Free Tier (No API Key)

Firecrawl's hosted API serves unauthenticated `scrape` and `search` calls directly since June 2026. You don't need to sign up for anything to start. Free quota is **1,000 credits/month per IP** (per the tweet that announced this on 16 Jun 2026). For unlimited usage, self-host the OSS version.

## When to use

- You need **any URL → clean Markdown** (HTML, JS pages, dynamic content all handled)
- You need **web search** that returns full page content (not just snippets like DDG)
- You need to **parse PDFs/DOCX/XLSX** to Markdown
- You want to drive an AI agent on top of scraped content

## Three ways to call it (all no-auth)

### 1. CLI (recommended — simplest)

```bash
# Install once
npm install -g firecrawl-cli

# Scrape
firecrawl scrape "https://example.com" --only-main-content

# Search (returns full markdown of top results)
firecrawl search "anime sad moments" --limit 3

# Parse local PDF/DOCX/XLSX
firecrawl parse ./whitepaper.pdf

# Crawl (still requires auth for cloud — falls back to self-hosted)
firecrawl crawl "https://docs.example.com"
```

CLI auto-caches to `.firecrawl/` (add to `.gitignore`).

### 2. curl — direct API calls

```bash
# Scrape
curl -X POST "https://api.firecrawl.dev/v2/scrape" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com","formats":["markdown"],"onlyMainContent":true}'

# Search
curl -X POST "https://api.firecrawl.dev/v2/search" \
  -H "Content-Type: application/json" \
  -d '{"query":"manchester united news","limit":3}'

# Parse PDF (POST the file as multipart, or URL)
curl -X POST "https://api.firecrawl.dev/v2/parse" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com/file.pdf"}'
```

### 3. Python SDK

```bash
pip install firecrawl-py
```

```python
from firecrawl import Firecrawl
# No api_key arg needed — uses anonymous free tier
app = Firecrawl()
result = app.scrape("https://example.com", formats=["markdown"])
print(result.markdown)
```

## What works without auth vs what needs login

| Endpoint | No-auth (free) | Notes |
| --- | --- | --- |
| `POST /v2/scrape` | ✅ 1 credit/page | JS rendering works, returns markdown/HTML/screenshot |
| `POST /v2/search` | ✅ 2 credits/query | Returns top-N results + full page markdown |
| `POST /v2/parse` | ✅ 1 credit/file | PDF, DOCX, XLSX, RTF, ODT → markdown |
| `POST /v2/crawl` | ❌ needs auth | Async job; requires free signup |
| `POST /v2/map` | ❌ needs auth | URL discovery; requires signup |
| `POST /v2/agent` | ❌ needs auth | AI agent extraction |
| `interact` (browser) | ❌ needs auth | Live browser session |

## Free tier limits (cloud)

- **1,000 credits/month per IP** (no signup needed — just by calling the endpoint)
- Each scrape = 1 credit, search = 2 credits, parse = 1 credit
- For unlimited: sign up for free account → 500 credits/month free, or self-host

## Verification

```bash
firecrawl --version        # should print 1.19.13 or higher
firecrawl scrape "https://example.com" --only-main-content
# expect: "# Example Domain\n\nThis domain is for use in documentation examples..."
```

If you get a 401, the endpoint silently fell back to requiring auth — re-check the URL is `api.firecrawl.dev/v2/` (v1 is deprecated).

## Pitfalls

- **Cache hit** — repeated scrapes of the same URL return `cacheState: "hit"` and DON'T count against your credits. Good for dev/testing.
- **`proxyUsed: "basic"`** — means no JS rendering, simple proxy. For JS-heavy pages (SPAs), you may need `--stealth-proxy` (requires auth).
- **Rate limits** — anonymous tier is rate-limited per IP, around 10 req/min. If you hit 429, wait 60s or sign up for free account to get higher limits.
- **Don't add `--api-key` for free use** — passing an empty/key env var forces auth flow and breaks the anonymous tier.
- **Twitter/Facebook scrapes** — login-walled content returns empty markdown even with `--stealth-proxy`. Use the `xurl` skill for tweets instead.
- **MAL pages** — work but include a LOT of nav cruft; pair with `--only-main-content` and a tight URL.
- **NPM package name confusion** — there are several Firecrawl packages on npm and the wrong one silently 404s. Always search first:
  - ✅ **`firecrawl-cli`** (the official CLI, `firecrawl` binary) — what you want for ad-hoc CLI use
  - ✅ **`firecrawl-mcp`** (MCP server, NOT `firecrawl-mcp-server`) — if wiring into Claude/Cursor
  - ❌ `firecrawl-mcp-server` — 404, doesn't exist
  - ❌ `9router-mcp`, `@yina-npm/openrouterx` — lookalike typo-squat packages, avoid
  - Verify with `curl -sL "https://registry.npmjs.org/-/v1/search?text=firecrawl&size=10"` before `npm install` if unsure.

## Self-hosting (for unlimited usage)

If you outgrow 1,000 credits/month, run Firecrawl locally with Docker — same API surface, unlimited credits, your own infrastructure.

```bash
git clone https://github.com/firecrawl/firecrawl.git
cd firecrawl
cp apps/api/.env.example apps/api/.env
# Edit .env — set SELF_HOSTED=true, add DB/Redis creds
docker compose up -d
# Now point CLI at your instance:
export FIRECRAWL_API_URL=http://localhost:3002
firecrawl scrape "https://example.com"
```

Requirements: Docker, ~4GB RAM, Postgres + Redis (compose handles it).

## Cost if you DO upgrade later

| Plan | Credits/mo | Price | Notes |
| --- | --- | --- | --- |
| Free | 500 | $0 | Needs signup, lower per-IP limit |
| Hobby | 3,000 | $19/mo | |
| Standard | 100,000 | $99/mo | |
| Growth | 500,000 | $449/mo | |

For Boss's scale (anime content + Meridian bot), 1,000 free credits/mo is plenty. Sign up only if you start crawling more than ~3 anime review sites/day.