# Crypto Bot API Debugging Reference

## DexScreener API Blocked by Cloudflare

### Symptom
- `get_top_candidates` returns 0 pools consistently
- All other screening logic works, but no pools are ever returned
- Code looks correct, config is valid, but data source returns nothing

### Root Cause
DexScreener API (`api.dexscreener.com/latest/dex/pools`) is frequently blocked by Cloudflare protection. Instead of returning JSON data, the API returns HTML error page:
```
<!DOCTYPE html>
<html>
<body>
<pre>Cannot GET /latest/dex/pools</pre>
</body>
</html>
```

### Debugging Steps
1. Test API directly with curl:
   ```bash
   curl -s "https://api.dexscreener.com/latest/dex/pools?page_size=5"
   ```
2. If HTML is returned instead of JSON → Cloudflare is blocking
3. Check the `get_top_candidates` logs for "0 pools returned" as early indicator

### Solutions
1. **Use CloakBrowser + xvfb-run** (see `cloakbrowser-xvfb-cloudflare-bypass` skill)
2. **Switch data source** to Raydium SDK, Meteora direct API, or Solana RPC
3. **Add API fallback** in screening.js to try alternative sources when primary fails

### Prevention
- Add health check for external APIs at startup
- Log API response status codes, not just data presence
- Consider API response validation (expect JSON, reject HTML)