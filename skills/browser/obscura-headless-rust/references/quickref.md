# Obscura — Quick Reference

## Install (VPS Linux)

```bash
curl -LO https://github.com/h4ckf0r0day/obscura/releases/latest/download/obscura-x86_64-linux.tar.gz
tar xzf obscura-x86_64-linux.tar.gz
sudo mv obscura /usr/local/bin/
obscura --version
```

## Daily Commands

```bash
# Single page
obscura fetch URL --eval "document.title"
obscura fetch URL --dump html
obscura fetch URL --dump text --output file.txt
obscura fetch URL --stealth   # anti-detect

# Parallel batch
obscura scrape URL1 URL2 URL3 --concurrency 25 --format json

# CDP server (Puppeteer/Playwright connect)
obscura serve --port 9222 --stealth
```

## Flags Cheat Sheet

| Flag | Purpose |
| --- | --- |
| `--eval "JS"` | Run JS in page context |
| `--dump html|text|links|assets|original` | Output format |
| `--output FILE` | Write to file |
| `--stealth` | Anti-detect mode |
| `--proxy URL` | HTTP/SOCKS proxy |
| `--wait-until EVENT` | load / domcontentloaded / networkidle0 |
| `--timeout N` | Navigation timeout (s) |
| `--concurrency N` | Parallel workers (scrape) |
| `--format json` | Output format (scrape) |
| `--quiet` | Suppress progress |

## When to Use

- **Use Obscura** for: bulk scraping, parallel fetches, low-RAM scenarios
- **Use CloakBrowser** for: Cloudflare bypass, Notion, JS-heavy SPA
- **Use Playwright** for: E2E testing, cross-browser, mobile emulation

## Boss's Typical Use Cases

| Scenario | Tool |
| --- | --- |
| Scrape 1000 Meteora pools | Obscura `--concurrency 25` |
| Fetch DexScreener (CF blocked) | Obscura `--stealth` → fallback CloakBrowser |
| Twitter/X timeline | CloakBrowser + xvfb |
| Reddit posts | CloakBrowser + xvfb |
| Token holder distribution | Obscura (no CF, just JSON API) |
| LunarCrush sentiment | Obscura |
