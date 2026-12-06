# Debug: `get_top_candidates` Returns 0 Pools

When the screening agent says "**0 candidates, market dry, 14th consecutive cycle**" but you can clearly see good pools in the Meteora UI, the bot is silently filtering them out. This is a recurring class of bugs. Run through this checklist before suspecting market conditions.

## Quick Triage Commands

```bash
# 1. Bypass all filters — does the API return anything at all?
cd /root/meridian
node -e "
import('./config.js').then(async (m) => {
  const s = m.config.screening;
  const filters = ['pool_type=dlmm', 'tvl>=' + s.minTvl, 'dlmm_bin_step>=' + s.minBinStep, 'dlmm_bin_step<=' + s.maxBinStep].join('&&');
  const res = await fetch('https://pool-discovery-api.datapi.meteora.ag/pools?page_size=10&filter_by=' + encodeURIComponent(filters) + '&timeframe=' + s.timeframe + '&category=' + s.category);
  const data = await res.json();
  console.log('Pools from API:', data.data?.length || 0);
  data.data?.slice(0,5).forEach(p => console.log(' -', p.name, '| bs=', p.dlmm_params?.bin_step, '| TVL=\$', p.tvl));
});
"

# 2. Add the FULL current filter set one by one to find which one zeroes the result
# Start with the full filter, drop filters until pools return
```

## The 3 Bugs That Actually Caused This (2026-06-09)

### Bug 1: `vol30m < MIN && fee30m < MIN` with threshold=0

**Location:** `tools/screening.js`, `getTopCandidates()` filter loop.

**Symptom:** `[SCREEN] 7 pool(s) skipped — 30m vol < $0k AND fee < $0` even after Boss sets `minVolume30m=0`.

**Why it's confusing:** The log message says "30m vol < $0k AND fee < $0" but the actual filter never fires — the message is just the count log. The 7 pools were actually skipped for OTHER reasons (blacklist, occupied positions) but the log makes you think it's the 30m filter.

**The actual logic:**
```js
// ORIGINAL (broken — gives misleading log when threshold is 0)
if (vol30m < MIN_VOLUME_30M && fee30m < MIN_FEE_30M) {
  log("screen", `Skipping ${p.name} — 30m vol=$${vol30m}, fee=$${fee30m}`);
  return false;
}
```
With `MIN_VOLUME_30M=0`: `vol30m < 0` is always false (volume is non-negative), so the condition is false, so pools are NOT skipped. But the count log `pools.length - eligible.length` is misleading.

**Fix:** Guard the threshold check:
```js
const volumeCheck = MIN_VOLUME_30M > 0 && vol30m < MIN_VOLUME_30M;
const feeCheck    = MIN_FEE_30M    > 0 && fee30m < MIN_FEE_30M;
if (volumeCheck || feeCheck) {
  log("screen", `Skipping ${p.name} — 30m vol=$${vol30m}, fee=$${fee30m} (below thresholds)`);
  return false;
}
```

### Bug 2: `priceChangeThresholdPct` not in `config.js` screening section

**Symptom:** Boss sets `priceChangeThresholdPct: -10` in `user-config.json`, restart, but `screening.js` filter still uses `-30`.

**Why:** `screening.js` reads `s.priceChangeThresholdPct ?? -30` — the `??` fallback kicks in when the field is `undefined` in `config.js`. But `config.js` only loads fields that are explicitly defined in its `screening: { ... }` block. If you added a new key to `user-config.json` but not to `config.js`, it's silently dropped at config load time.

**Diagnostic:**
```bash
cd /root/meridian
node -e "import('./config.js').then(m => console.log('priceChangeThresholdPct:', m.config.screening.priceChangeThresholdPct))"
# If "undefined" → the field isn't in config.js. Add it.
```

**Fix:** Add the field to `config.js` screening section:
```js
// In config.js
screening: {
  // ... existing fields ...
  priceChangeThresholdPct: u.priceChangeThresholdPct ?? -10,
  // ... rest of fields ...
}
```

**General rule:** When Boss adds a new key to `user-config.json`, ALWAYS mirror it in `config.js` (or wherever the loader maps user-config to runtime config). Grep the loader for the relevant section, add the new key with the same `u.<key> ?? <default>` pattern.

### Bug 3: -30% price dip too strict for new bin_step ranges

**Symptom:** You set `maxBinStep: 200` but `get_top_candidates` still returns 0 even after Bug 2 fix. The API returns 12 pools with the full filter set EXCEPT `pool_price_change_pct <= -30` — and -10 also returns 0.

**Why:** `pool_price_change_pct` measures drop from ATH. Most active DLMM pools in 125-200 bin_step are new launches that have NOT dropped 30% from ATH. The filter was designed for established pools (80-125 range) where -30% dips are normal entry points.

**Fix options** (Boss chose remove entirely for active trading):
- **Option A (chosen):** Remove the filter from `screening.js` filter array entirely. Trade on current price action, not dips.
- **Option B:** Loosen to `pool_price_change_pct <= -10` (still gets some, fewer than 80-125).
- **Option C:** Make it a configurable toggle in `user-config.json` with a default of "off".

## Diagnostic Workflow (use this when 0 candidates recur)

1. **Run the API query directly** with the exact same filters as `screening.js` (see Quick Triage #1). If API returns 0 → one of the filters is too strict.

2. **Test each filter independently** — drop filters one at a time to find the culprit. Most common culprits in order of likelihood:
   - `pool_price_change_pct` (too aggressive dip requirement)
   - `minHolders` (new tokens have few holders)
   - `minOrganic` (60+ organic is hard for new launches)
   - `minMcap` / `maxMcap` (some pools are above/below range)
   - `minVolume30m` / `minFee30m` (these are MISCALCULATED if the API doesn't return 30m windows — the `volume_window` / `fee_window` fields in `condensePool` are actually 24h totals, NOT 30m windows, see below)

3. **Check `condensePool` field mappings** in `screening.js` — the field names in the API response are NOT the same as in the condensed format. The misleading "30m" filter reads from `p.volume_window` and `p.fee_window` which are mapped from `p.volume` and `p.fee` (24h totals). So setting `minVolume30m` actually filters on 24h volume.

4. **If API returns pools but `get_top_candidates` returns 0** → look at logs for:
   - `[BLACKLIST] Filtered N pool(s) with blacklisted tokens` — pools removed at discoverPools level
   - `[SCREEN] N pool(s) skipped — 30m vol < $Xk AND fee < $Y` — total skipped count (misleading label, see Bug 1)
   - If N=0 and result is 0, no pools came in from discoverPools at all.

5. **Add temporary debug logging** to `getTopCandidates` to see which pools pass and which fail:
   ```js
   log("screen", `✓ Pool ${p.name} (bin_step=${p.bin_step}) passed 30m gate`);
   ```

6. **Check the LLM's behavior, not just the tool result** — even if `get_top_candidates` returns 0, the LLM can still call `search_pools` and find pools. But the LLM might reject them based on **stale lessons** in `lessons.json` (e.g. "AVOID bin_step=80 pools with high top10"). The LLM's prior observations override current config. To verify: check `lessons.json` for rules that contradict current config.

## API Health Quick Check

```bash
# Meteora API (works, no auth required)
curl -s "https://pool-discovery-api.datapi.meteora.ag/pools?page_size=3" | head -100

# DexScreener (BLOCKED by Cloudflare — returns HTML error, NOT JSON)
curl -s "https://api.dexscreener.com/latest/dex/pools?page_size=3"
# Returns: <!DOCTYPE html>...<title>Error</title>...Cannot GET /latest/dex/pools
# If you see this in `get_pool_detail` logs, DexScreener is the wrong source.
# Switch to Meteora API or use CloakBrowser to bypass Cloudflare.
```

**Meteora API endpoint:** `https://pool-discovery-api.datapi.meteora.ag/pools` — works, no auth, supports all DLMM filters via `filter_by` query param.

**DexScreener:** Cloudflare-blocked on this VPS. Don't add it as a fallback unless we set up CloakBrowser.

## Related Skills / References
- `references/openrouter-model-routing.md` — for LLM-side confusion, not pool-side
- `references/live-promotion-checklist.md` — verify config loaded after promoting sandbox
- `references/clean-sandbox-state.md` — when test pollution makes 0-candidate tests look broken
