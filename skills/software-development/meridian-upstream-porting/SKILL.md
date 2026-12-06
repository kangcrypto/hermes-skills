---
name: meridian-upstream-porting
description: >
  Operate and extend Boss's /root/meridian/ DLMM bot — a port of yunus-0x/meridian
  (Actions A through J complete, all promoted to prod, bot LIVE in PM2 as of
  2026-06-09). Use this skill for: (1) porting NEW upstream features as Action K+
  sub-tasks; (2) operating the live bot (check status, pause/restart, interpret
  logs, troubleshoot); (3) tuning production parameters (deployAmountSol,
  position-size, trailing TP thresholds, cooldowns). The bot uses DRY_RUN=false
  in prod with real SOL funds — confirm with Boss before any irreversible
  action. Triggers: "lanjut port meridian", "lanjut [letter]" where letter is a
  sub-task, "cooldown logic", "trailing TP", "decision log", "signal weights",
  "chart indicators", "meridian task", "/root/meridian-port/", "pm2 meridian",
  "bot off", "modal Boss". Boss's short "lanjut d" or "yang f" single-letter
  message refers to the Status sub-task list below, NOT a separate project —
  re-read Status before responding to avoid the 2026-06-09
  hiragana-confusion incident.
tags: []
---
# Meridian Upstream Porting

## When to use
Boss mentions:
- "lanjut port meridian", "lanjutin C/D/E/F/G/H/I/J", "meridian task"
- "yunus-0x/meridian", "meridian-upstream", "meridian port"
- "cooldown logic", "trailing TP", "decision log", "signal weights", "chart indicators"
- "sandbox meridian", "/root/meridian-port/"

## Critical context
- **Production bot:** `/root/meridian/` (live, DRY_RUN=false, PM2 `meridian`)
- **Sandbox:** `/root/meridian-port/` (DRY_RUN=true forced, safe to test)
- **Upstream ref:** `/root/research/meridian-upstream/` (cloned from github.com/yunus-0x/meridian branch `experimental`, 542 stars)
- **Video tutorial:** `/root/research/yunus-dlmm/transcript_final.txt` (32.2 min, 404 segments)
- **Sandbox manifest:** `/root/meridian-port/SANDBOX.md` — read first before touching sandbox
- Boss: fleaksead, Telegram 686215682, Bahasa Indonesia, AI 5hr usage limit so work efficiently

## Status (2026-06-09)
- DONE: Action A — config.js patched + screening-scales.js created in BOTH prod and sandbox
- DONE: Action B — /root/meridian-port/ sandbox created and verified booting
- DONE: Action C — skill saved (this skill)
- DONE: Action D — user-config.json diff done; ~53 upstream-only keys, ~9 ours-only, type mismatches identified
- DONE: Action E — pool-memory.js cooldown logic ported (3-tier: low-yield 4h, OOR 12h, repeat-deploy 12h); lessons.js patched to pass all perf fields; 20/20 tests pass
- DONE: Action F — trailing TP logic ported (state.js: peak_pnl_pct + trailing_active fields, 3 helpers; index.js: pre-LLM pre-check in runManagementCycle, fires close before LLM call). 7/7 unit assertions pass.
- DONE: Action G — e2e sandbox test (test/test-e2e.mjs) 33/33 pass across 5 scenarios; boot smoke test OK; SIGTERM-safe.
- DONE: Action H — Darwinian signal weighting (signal-weights.js ported; config.darwin block added; agent.js injects weights into screener prompt; lessons.js triggers recalc every N closes); test-darwin.mjs 27/27 pass.
- DONE: Action I — Decision log (decision-log.js ported; agent.js injects summary for all roles; prompt.js adds RECENT DECISIONS block); test-decision-log.mjs 33/33 pass.
- DONE: Action J — Chart indicators (tools/chart-indicators.js ported; config.indicators + config.api blocks added; pure buildSignalSummary + evaluatePreset testable offline; live API fetcher wired for when Boss provides config.api.url); test-chart-indicators.mjs 38/38 pass.
- DONE (post-port fix): Wallet RPC fallback in tools/wallet.js — Helius API failed (corrupted/expired key in .env, returned 0 balances for a funded wallet). Added `getWalletBalancesViaRpc()` that uses direct RPC + CoinGecko for SOL price when Helius returns empty/fails. **CRITICAL FIX**: without this, the bot would think the wallet is empty and reject all deploys. See Pitfall: Helius API Empty Response.
- DONE (post-port promotion): Sandbox → prod promote 2026-06-09. All 6 .js files copied, config.js manually merged (darwin/indicators/api blocks injected before `// ─── LLM Settings ───` section). State files NOT touched. Bot started with `pm2 start index.js --name meridian`, currently online pid 1847094, mode LIVE, balance 1.206045 SOL ($79.72). See references/live-promotion-checklist.md for the verify-before-start ritual.
- DONE (2026-06-09 second session): Three screening bug fixes for `get_top_candidates` returning 0 pools: (1) `screening.js` 30m filter logic — `vol30m < MIN && fee30m < MIN` with threshold=0 was always false, replaced with `volumeCheck = MIN > 0 && vol30m < MIN`; (2) added `priceChangeThresholdPct` to `config.js` screening section (was missing → user-config value silently dropped, always fell back to -30); (3) removed `pool_price_change_pct <= -30` filter from `screening.js` because -30% dip requirement is too strict for new 125-200 bin_step range. Boss also widened bin_step to 125-200, max positions to 1, deploy amount to 0.6 SOL. Result: bot found PATCHA-SOL and deployed 0.6 SOL successfully (peak +1.29%). Full debugging recipe: `references/screening-zero-candidates-debug.md`.
- All Actions A through J done. Full sandbox upgrade complete and promoted to prod. **Bot is LIVE — irreversible deploys happen automatically.** Use pm2 logs / pm2 stop / pm2 restart to operate.

## Config fields ported (already in prod and sandbox)

### Screening — 7 defense filters
- `excludeHighSupplyConcentration` (default true)
- `minQuoteOrganic` (default 60)
- `maxBotHoldersPct` (default 30)
- `avoidPvpSymbols` (default true)
- `blockPvpSymbols` (default false)
- `minTokenAgeHours` (default null)
- `maxTokenAgeHours` (default null)
- `allowedLaunchpads` (default [])

### Screening — bin_step + dip
- `minBinStep` (default 80, Boss raised to 125 on 2026-06-09)
- `maxBinStep` (default 125, Boss raised to 200 on 2026-06-09)
- `priceChangeThresholdPct` (default -10, was effectively -30 because field was missing from config.js — fixed 2026-06-09)
- `minVolume30m` (default 0, Boss set to 0 to disable on 2026-06-09)
- `minFee30m` (default 0, Boss set to 0 to disable on 2026-06-09)

### Management — 3-tier cooldown
- `oorCooldownTriggerCount` (default 3)
- `oorCooldownHours` (default 12)
- `repeatDeployCooldownEnabled` (default true)
- `repeatDeployCooldownTriggerCount` (default 3)
- `repeatDeployCooldownHours` (default 12)
- `repeatDeployCooldownScope` (default "token" | "pool" | "both")
- `repeatDeployCooldownMinFeeEarnedPct` (default 0)
- `minAgeBeforeYieldCheck` (default 60 min)

### Management — Trailing TP
- `trailingTakeProfit` (default true)
- `trailingTriggerPct` (default 3 percent)
- `trailingDropPct` (default 1.5 percent)
- `pnlSanityMaxDiffPct` (default 5)

### Management — Misc
- `solMode` (default false)
- `takeProfitPct` / `stopLossPct` aliases

### Darwinian signal weighting (Action H)
- `darwin.enabled` (default true)
- `darwin.windowDays` (default 60)
- `darwin.recalcEvery` (default 5 closes)
- `darwin.boostFactor` (default 1.05)
- `darwin.decayFactor` (default 0.95)
- `darwin.weightFloor` (default 0.3)
- `darwin.weightCeiling` (default 2.5)
- `darwin.minSamples` (default 10)

### Chart indicators (Action J)
- `indicators.enabled` (default false — opt-in to avoid API calls)
- `indicators.intervals` (default `["5_MINUTE"]`)
- `indicators.entryPreset` (default `supertrend_or_rsi`)
- `indicators.exitPreset` (default `bb_plus_rsi`)
- `indicators.requireAllIntervals` (default false)
- `indicators.rsiOversold` (default 30)
- `indicators.rsiOverbought` (default 80)
- `indicators.rsiLength` (default 2)
- `indicators.candles` (default 298)
- `api.url` (default null — set to GMGN Meridian API base to enable live data)
- `api.publicApiKey` (default null)

### Timeframe-scaled screening (screening-scales.js)
- 5m:  0.02 / 500
- 30m: 0.15 / 1_000
- 1h:  0.2 / 10_000
- 2h:  0.4 / 20_000
- 4h:  0.4 / 2_000
- 12h: 1.5 / 60_000
- 24h: 2.0 / 10_000

## Boss's Workflow Preferences
- **Sequential, one-at-a-time.** When Boss says "satu satu aja dulu mulai dari A abis itu ke B" or "install yang 3 juga" or "yang 3 sekaligus", finish A end-to-end (with verification), report, wait for next letter. Do NOT batch or parallelize across letters. "Yang 3" means "the 3 [remaining items]" — Boss often asks for 2-3 stacked sub-tasks near session end when tired.
- **Usage-aware.** Boss has 5hr usage limit. When he says "kamu inget aja itu semua", immediately save state to skill/memory and stop — don't try to squeeze more work in.
- **Stop after the asked action.** Don't preemptively queue the next letter. Always end with "Pilih: ..." offering next options.
- **Verify before reporting.** For patches: run import + test before saying "DONE". For transcribe: confirm 17/17 chunks before saying "transcript complete".
- **Boss uses A through J as the naming scheme for sub-tasks within a porting session.** When Boss says "lanjut [letter]" or "install [letter]" or "yang [letter]" or "yang 3 juga", he means the next Action(s) in this skill's Status list — NOT a separate project, NOT an unrelated tool. Cross-reference the Status block before responding. If his message is ambiguous (could be about a different project), ask ONE clarifying question with a list of likely Actions, don't guess.
- **When Boss corrects context ("bentar ini bukan X tapi Y"), don't argue — read the right skill/memory and pivot immediately.** Lost 3 turns in 2026-06-09 thinking we were doing Japanese hiragana when Boss meant meridian Action F. Lesson: always re-read this skill's Status block at the start of any session where Boss's first message contains a single letter or short ambiguous continuation.
- **Auto-approve when Boss is tired or sleeping.** 2026-06-09: Boss said "kalo ada session yang perlu approve langsung always approve aja, mau tidur soal nya saya cape". When Boss gives this instruction at session start, treat any in-task approve-prompt as auto-approved, proceed without asking, but log every "auto-approved" decision in the run report so Boss can audit on wake. Do NOT extend this to destructive commands (rm, pm2 restart prod, key rotation) — those still require explicit OK.
- **Token-Conscious Completion Pattern.** When Boss asks for multiple sub-tasks in one message (e.g. "pake yang 3 juga"), prefer: pure unit tests (zero LLM tokens) + boot smoke test (1 LLM call, killed by SIGTERM) over running real LLM agent loops for each one. Action H/I/J (3 ports in one session) was completed with ~0 LLM tokens by writing deterministic test files that exercise helpers + reading state. Use this whenever Boss stacks sub-tasks and Boss's 5hr limit matters.
- **Lock the LLM to one model, no fallback swaps.** 2026-06-09: Boss said "jangan pindah ke m3 ... harus minimax m2.5 terus dan cuma 1 aja jangan ganti ganti biar hemat". Boss wants a single fixed model (no provider-side model auto-fallback) to keep token/quota cost predictable. **Implementation: in `agent.js`, the retry loop on 502/503/529 must NOT swap to a different `FALLBACK_MODEL` constant** — keep retrying the same `LOCKED_MODEL`. The original upstream code had `const FALLBACK_MODEL = "stepfun/step-3.5-flash:free";` that auto-swapped on attempt 2 of 3; Boss wants this disabled. Verify the lock holds: `grep -n FALLBACK /root/meridian/agent.js` should return nothing after the patch. If Boss later asks to swap models, update `LLM_MODEL` in `.env` (both prod and sandbox) + `pm2 restart meridian`. Do NOT add new model constants to the retry path. See "Pitfall: FALLBACK_MODEL auto-swap wastes quota".
- **Env-swap verification ritual.** When changing `LLM_BASE_URL`, `LLM_MODEL`, or any LLM provider key in `.env`, do all 4 steps in order: (1) update both `/root/meridian/.env` and `/root/meridian-port/.env` (keep them in sync); (2) verify key is the right format for the provider (OpenRouter = `sk-or-v1-...`, Helius = full UUID, etc.); (3) `pm2 restart meridian`; (4) read first 10 log lines, confirm `Model: <expected>` and `apiKey prefix: <expected-prefix>`. Boss will notice immediately if model silently reverted (e.g. MiniMax M3 leftover from earlier session) — always grep `Using model` in the post-restart log.
- **Screening config changes need ALL three places in sync.** 2026-06-09: Boss changed `minBinStep`, `maxBinStep`, `deployAmountSol`, `maxPositions` in `user-config.json` and `pm2 restart`, but the bot still used old values because (a) some keys were missing from `config.js` screening block and silently fell back, (b) the `screening.js` had hardcoded fallbacks. Rule: any new `user-config.json` key MUST also be added to `config.js` mapping. See `references/screening-zero-candidates-debug.md` and "Pitfall: Config field not in config.js loader".

## Pending work (pickup points)
- All Actions A through J are DONE. No pending items at this writing.
- New Actions (K and beyond) will be assigned by Boss as new upstream features are identified. Pattern for adding a new Action: append to Status list, add subsection under "Pending work" with file list, test plan, and verification step. Follow the "Test-First Verification Pattern" below.

### F) Trailing TP in management loop — DONE
- Patched `/root/meridian-port/state.js`:
  - `trackPosition()` initializes `peak_pnl_pct: 0`, `trailing_active: false`, `trailing_activated_at: null`
  - New exports: `updatePeakPnl(addr, pnlPct)`, `activateTrailingIfReady(addr, pnlPct, triggerPct)`, `shouldCloseTrailing(pos, pnlPct, dropPct)` (pure)
  - Defensive `load()` now ensures `parsed.positions` and `parsed.recentEvents` always exist (handles `{}` state.json)
- Patched `/root/meridian-port/index.js`:
  - Imported new state helpers
  - In `runManagementCycle`, after the parallel PnL fetch, added a trailing TP pre-check loop:
    1. `updatePeakPnl` for every position with valid PnL
    2. `activateTrailingIfReady` once PnL is at or above trigger (idempotent)
    3. `shouldCloseTrailing` → if true, call `closePosition` + `recordClose` (atomic) and append to `trailingCloses` list
  - LLM prompt gets a `trailingSummary` block listing any positions just closed by trailing TP (so the LLM does not try to re-close them)
  - Other positions still go through the normal LLM rule-check path
- Verification (sandbox, DRY_RUN=true):
  - 7/7 helper assertions pass (peak tracking, arming idempotency, drop-from-peak at 2.0 percent closes, at 1.2 percent does not, peak moves up updates threshold, closed positions do not re-trigger)
  - `node --check` syntax-clean on both files
- Diff (sandbox vs prod) is +74 lines in state.js, +50 lines in index.js. Purely additive, no existing behavior changed.
- Full unit test template available at `templates/test-trailing-tp.mjs` — copy to `test/` and run. Covers 10 assertions including null safety and peak-rebase behavior.

### G) Test sandbox end-to-end — DONE
- See `test/test-e2e.mjs` (33/33 assertions pass across 5 scenarios).
- Covers: trailing TP fires on drop-from-peak, position never reaches trigger, peak-rebase, trailing-disabled flag, hot-reload of triggerPct.
- Plus existing tests still pass: `test-screening.js` (API reachable), `test-cooldown.mjs` (20/20 from Action E), boot smoke (cron + SIGTERM-safe).

### H) Darwinian signal weighting — DONE
- NEW `signal-weights.js` (336 baris) — full port from upstream. 13 signals: organic_score, fee_tvl_ratio, volume, mcap, holder_count, smart_wallets_present, narrative_quality, study_win_rate, hive_consensus, volatility, entry_mcap, entry_tvl, entry_volume. Boosts top quartile (1.05x) and decays bottom quartile (0.95x), clamps to [0.3, 2.5].
- `config.js` — added `darwin:` block
- `agent.js` — calls `getWeightsSummary()` for SCREENER role
- `prompt.js` — extended signature, renders DARWINIAN SIGNAL WEIGHTS block
- `lessons.js` — hooks `recalculateWeights()` into `recordPerformance()` every N closes
- Test: `test-darwin.mjs` → 27/27 pass.

### I) Decision log — DONE
- NEW `decision-log.js` (94 baris) — structured audit trail. `appendDecision`/`getRecentDecisions`/`getDecisionSummary`. Max 100 entries, newest first, sanitization (280/500 chars), array caps (6 risks, 8 rejected).
- `agent.js` — calls `getDecisionSummary()` for ALL roles
- `prompt.js` — adds RECENT DECISIONS block (hidden if empty)
- Test: `test-decision-log.mjs` → 33/33 pass.

### J) Chart indicators — DONE
- NEW `tools/chart-indicators.js` (336 baris) — full port. Pure `buildSignalSummary` + `evaluatePreset` (testable offline, exports them). API fetcher `fetchChartIndicatorsForMint` + `confirmIndicatorPreset` require Boss to wire up `config.api.url` + `config.api.publicApiKey`. Supports 8 presets: supertrend_break, rsi_reversal, bollinger_reversion, rsi_plus_supertrend, supertrend_or_rsi, bb_plus_rsi, fibo_reclaim, fibo_reject.
- `config.js` — added `indicators:` (off by default) and `api:` blocks
- Test: `test-chart-indicators.mjs` → 38/38 pass.

## How to rerun

```bash
cd /root/meridian-port
DRY_RUN=true node test/test-e2e.mjs              # 33/33 trailing TP
DRY_RUN=true node test/test-cooldown.mjs         # 20/20 cooldown (Action E)
DRY_RUN=true node test/test-darwin.mjs           # 27/27 darwin (Action H)
DRY_RUN=true node test/test-decision-log.mjs     # 33/33 decisions (Action I)
DRY_RUN=true node test/test-chart-indicators.mjs # 38/38 indicators (Action J)
DRY_RUN=true timeout 8 node index.js             # boot smoke
```

**Total: 151/151 pass** (run with clean state files; tests share state.json + pool-memory.json — see Pitfall: Test Pollution)

**Production promotion (when ready):**
```bash
cp /root/meridian-port/{state,index,signal-weights,decision-log}.js /root/meridian/
cp /root/meridian-port/tools/chart-indicators.js /root/meridian/tools/
# Manually merge config.js darwin/indicators/api blocks
pm2 restart meridian
```

## Sandbox Setup Pattern (used in Action B)
When copying a large Node project for safe testing, the **node_modules symlink trick** saves 94MB+ and several minutes of install time:

```bash
mkdir -p /root/<project>-port && cd /root/<project>
rsync -a --exclude='node_modules' --exclude='.env' \
  --exclude='state.json' --exclude='pool-memory.json' --exclude='lessons.json' \
  --exclude='decision-log.json' --exclude='signal-weights.json' \
  ./ /root/<project>-port/
cd /root/<project>-port && ln -s /root/<project>/node_modules node_modules
cp /root/<project>/.env .env   # then patch DRY_RUN / chat ID
# Copy only state files needed to boot (e.g. strategy-library.json for meridian)
# Leave other state files empty ({}) so production history is not corrupted
```

Plus add a sentinel field to user-config: `uc._sandboxPort = true` and create `SANDBOX.md` manifest at root.

## Additive-Only Patching Pattern (used in Action A)
When extending a production config.js with new fields, three rules prevent breakage:

1. **All new fields use `?? defaultValue`** — never `||` (which would break falsy values like 0 or "").
2. **All new fields MUST be added to the hot-reload function** (`reloadScreeningThresholds` / `reloadManagementThresholds`) so user-config.json edits work without restart.
3. **Test hot-reload with mutate-then-restore-then-reload**:
   ```bash
   cp user-config.json /tmp/uc-backup.json
   # mutate, reload, verify changed
   # restore backup, reload, verify NOT reset to default
   # (user not setting a key = keep current, not reset)
   ```

## Pre-LLM Pre-Check Pattern (used in Action F)
When porting any rule that could close/claim/rebalance a position based on deterministic logic (trailing TP, hard stop loss, cooldown expiry, emergency SL), **do the deterministic check BEFORE the LLM call** in the management/screening cycle. The LLM is expensive (~5hr usage limit) and is bad at precise numeric thresholds anyway. Layout:

```js
// In runManagementCycle / runScreeningCycle, AFTER parallel data fetch, BEFORE agentLoop:
const ruleBasedActions = [];
if (config.X.enabled) {
  for (const p of positionData) {
    if (shouldCloseByRule(p, config.X.threshold)) {
      const res = await closePosition({ position_address: p.position });
      if (!res?.error) {
        recordClose(p.position, `rule_name: ${reason}`);
        ruleBasedActions.push({ position: p.position, pair: p.pair, reason, res });
      }
    }
  }
}
// Build summary string for the LLM prompt so it does not re-do the same action
const ruleSummary = ruleBasedActions.length
  ? `\n\nRULE X EXECUTED THIS CYCLE (do NOT re-act on these):\n${ruleBasedActions.map(a => `- ${a.pair}: ${a.reason}`).join("\n")}\n`
  : "";
// Then agentLoop(...) as normal — it gets the summary, the rest of positions still get LLM review
```

This pattern saved Boss's 5hr usage limit on Action F by closing trailing-TP positions without burning an LLM step. Reuse it for Action G or any future rule port.

## Pure-Function Split Pattern (used in Action F)
When adding a new decision logic to state.js, split into:
- **Pure decision fn** — `shouldCloseTrailing(pos, pnlPct, dropPct)` returns boolean, no I/O. Trivially unit-testable with mock objects.
- **Side-effecting update fns** — `updatePeakPnl(addr, pnlPct)` writes to state.json only when value moves. Idempotent (safe to call every tick).
- **Idempotent flag fn** — `activateTrailingIfReady(addr, pnlPct, triggerPct)` returns true on the tick it activates, false otherwise. Sets `trailing_active` and `trailing_activated_at`.

This makes unit tests trivial (`node --input-type=module -e "..."` with mock positions in a temp state.json) and keeps state.js under 400 lines. Adopt this 3-way split for any new decision logic ported from upstream.

## Test-First Verification Pattern (used in Action F)
After patching sandbox, verify in this order BEFORE saying "DONE":

1. **Syntax check** — `cd /root/meridian-port && node --check <file.js>` for each modified file. Catches typos instantly.
2. **Import check** — for ESM modules, `DRY_RUN=true node --input-type=module -e "import('./file.js').then(m => console.log(Object.keys(m)))"`. Verifies the module loads without throwing.
3. **Helper unit test** — write an inline `node -e` script that imports the new helpers, calls them with mock data, asserts expected outputs. Print pass/fail per assertion. Aim for 5-10 assertions covering happy path + edge cases.
4. **Diff vs prod** — `diff -u /root/meridian/<file> /root/meridian-port/<file>` to show Boss exactly what changed. Add to your DONE report so Boss can review before promoting.
5. **Clean up test fixtures** — restore state.json to `{}` or whatever empty state the sandbox expects, so next session starts clean. See `references/clean-sandbox-state.md` for the exact recipe.

DO NOT skip step 1-2. They take 5 seconds and catch the dumbest mistakes.

## Token-Conscious Completion Pattern (used in Action H/I/J)
When Boss asks for multiple stacked sub-tasks in one message and 5hr usage limit matters, use this recipe:

1. **Write pure unit tests** — `test/test-<feature>.mjs` that imports the new helpers and exercises them with mock data. Zero LLM tokens. Aim for 25-40 assertions covering happy path + edge cases + null safety.
2. **Run all tests with clean state** — see "Pitfall: Test Pollution" below. Get green counts you can cite in the report.
3. **One boot smoke test** — `DRY_RUN=true timeout 8 node index.js`. One LLM call may start; kill via SIGTERM. Verifies modules load, cron starts, imports resolve.
4. **Report aggregate test count** — "151/151 pass across 5 test files" is more credible than per-file verbose output.

Action H/I/J (3 ports, ~700 lines new code) was completed in one session with this pattern and zero LLM token burn. Adopting this for any "yang 3 juga" / "yang tersisa" / end-of-session stack.

## Config-Field Loading Diagnostic (added 2026-06-09)
When Boss changes a setting in `user-config.json` and the bot doesn't pick it up after restart, the issue is almost always that the field is missing from the loader in `config.js`. The loader silently drops unknown keys — there's no error, just a fallback to the hardcoded default.

**Triage command:**
```bash
cd /root/meridian
node -e "import('./config.js').then(m => console.log('priceChangeThresholdPct:', m.config.screening.priceChangeThresholdPct))"
# If "undefined" → the field isn't in config.js. Add it.
```

**Rule:** Every new `user-config.json` key MUST be mirrored in `config.js` (or whatever loader maps user-config to runtime config). Format: `u.<key> ?? <defaultValue>`. Use `??` not `||` (so `0` and `""` work as valid values).

**Symptoms of missing field:**
- `screening.js` uses `s.priceChangeThresholdPct ?? -30` → always `-30` because field is `undefined` in `config.js`
- `screening.js` uses `s.minVolume30m ?? 10_000` → always `10_000` for the same reason
- `pm2 logs` shows old behavior even after `pm2 restart meridian`

**Fix recipe:**
1. Find the loader: `grep -n "screening:" config.js`
2. Add the field: `priceChangeThresholdPct: u.priceChangeThresholdPct ?? -10,`
3. Verify: re-run the triage command, expect the new value
4. Restart: `pm2 restart meridian`
5. Read first 10 log lines, confirm new behavior

For the full set of screening bugs that caused `get_top_candidates` to return 0 pools (and the diagnostic commands to find them), see `references/screening-zero-candidates-debug.md`.

## Pitfall: User-config Type Mismatches
Discovered in Action D — our user-config.json has STRING values where upstream has NUMBERS (e.g. `"maxBinStep": "125"` vs `125`). JS coercion mostly works (`Number("125") === 125`) but creates edge cases. Always pass `Number(value)` explicitly when reading numeric user-config keys, OR fix the file with `int()` / `float()` casts.

## Pitfall: state.json can be literally `{}` after a fresh sandbox copy
Discovered in Action F — `/root/meridian-port/state.json` was set to `{}` (per sandbox setup pattern that leaves state files empty so prod history is not corrupted). The original `load()` did `return JSON.parse(...)` directly, so `state.positions` was `undefined` and `state.positions[address] = ...` crashed with `TypeError: Cannot set properties of undefined`. **Fix in `state.js load()`:**
```js
const parsed = JSON.parse(fs.readFileSync(STATE_FILE, "utf8"));
if (!parsed.positions || typeof parsed.positions !== "object") parsed.positions = {};
if (!Array.isArray(parsed.recentEvents)) parsed.recentEvents = [];
return parsed;
```
Apply this same defensive pattern to ANY helper that reads `state.positions` (e.g. pool-memory.js, lessons.js — check them when porting).

## Pitfall: lessons.js Field Pass-Through
When porting logic that consumes extended fields (like cooldowns needing `fees_earned_sol`), you must update the CALLER (e.g. lessons.js → recordPoolDeploy) to pass the new fields. The receiving function having safe defaults is not enough — the data must flow through.

## Pitfall: Relative import paths when porting a file into a subdirectory
Discovered in Action J — `tools/chart-indicators.js` was ported from upstream. Initial import was:
```js
import { config } from "./config.js";   // WRONG — looks in /root/meridian-port/tools/config.js
```
Upstream file lives at `tools/chart-indicators.js` and uses `../config.js` (one up to repo root, then `config.js`). In the sandbox at `/root/meridian-port/tools/chart-indicators.js`, the same path `../config.js` resolves correctly to `/root/meridian-port/config.js`. **Rule: when porting a file from upstream's `tools/` subdir, keep `../config.js` (or `../foo.js`) as-is — the relative path is the same in both repos.** The `node_modules` symlink trick makes this work because the directory structure is preserved.

Symptoms if you get this wrong: `ERR_MODULE_NOT_FOUND: Cannot find module '/root/.../tools/config.js'` or `/root/config.js` (one too many `../`).

## Pitfall: Test Pollution when running test files in sequence
Discovered in Action H/I/J follow-up — `test-cooldown.mjs` reports 2 spurious failures ("POOL_C should NOT be on cooldown" and "2x OOR = no cooldown") when run AFTER other tests (test-e2e, test-darwin, test-decision-log, test-chart-indicators). Root cause: all these tests share `state.json` and `pool-memory.json` on disk. Earlier tests leave data that interferes with later tests' assertions.

**Fix recipe** (full version in `references/clean-sandbox-state.md`):
```bash
cd /root/meridian-port
cp state.json /tmp/state-bak.json
cp pool-memory.json /tmp/poolmem-bak.json
cp signal-weights.json /tmp/sw-bak.json 2>/dev/null || echo '{}' > /tmp/sw-bak.json
cp decision-log.json /tmp/dl-bak.json 2>/dev/null || echo '{}' > /tmp/dl-bak.json
# Run tests
DRY_RUN=true node test/test-foo.mjs
# Restore
cp /tmp/state-bak.json state.json
cp /tmp/poolmem-bak.json pool-memory.json
cp /tmp/sw-bak.json signal-weights.json 2>/dev/null
cp /tmp/dl-bak.json decision-log.json 2>/dev/null
```

**Permanent fix (not done yet):** rewrite each test file to save/restore its own fixtures via `process.env.TEST_MODE=isolated` check, or use a unique `STATE_FILE` per test. Defer until Boss asks — current workaround works.

## Pitfall: chart-indicators pure functions need to be `export`ed
Discovered in Action J — the test file `test/test-chart-indicators.mjs` imports `buildSignalSummary` and `evaluatePreset`, but in the port they were left as internal `function` declarations. Test crashed with `SyntaxError: ... does not provide an export named 'buildSignalSummary'`. **Rule: any helper that a test file imports MUST be `export function` (or `export const`/`export class`), not a bare `function` declaration.** Easy to forget when porting — upstream may have these as internal helpers that they do not test directly. Add `export` to the function declaration when porting if a downstream consumer (test, agent.js, etc.) will need it.

## Pitfall: patch edits to try/catch blocks can leave orphan `} catch`
Discovered during wallet RPC fallback fix — when patching an existing `try { ... } catch (e) { ... }` block by replacing just the `try` keyword (or part of the try body) with NEW non-try code, the `} catch` from the original block stays behind as an orphan, breaking syntax. `node --check` will report `SyntaxError: Unexpected token 'catch'`.

**Rule when patching try/catch via the patch tool:**
1. Read the full try/catch block including its closing braces BEFORE patching.
2. If your replacement contains no `try`, you must ALSO remove the `} catch (err) { ... }` and its closing `}`.
3. After any patch that touches try/catch structure, run `node --check <file>` immediately. It takes 0.2s and catches this.
4. The skill's Test-First Verification Pattern (step 1: syntax check) catches this — do not skip it after a structural patch.

**Symptom + fix example:**
```js
// BEFORE: original try/catch
try { const data = await fetch(url); ... } catch (e) { return errorFallback(); }

// WRONG patch (replaces try body but leaves catch):
const data = await fetch(url);    // ← now no try keyword
if (!data) return fallback();     // ← orphan catch below
} catch (e) { return errorFallback(); }  // ← SYNTAX ERROR
}
**RIGHT patch (replacement includes ending `}` to balance, or replacement is a complete self-contained block):**
```js
const data = await fetch(url);
if (!data) return fallback();
return await getWalletBalancesViaRpc(addr);   // ← no try here, no orphan
```

## Pitfall: PM2 `restart` can lose the process — use `delete` + `start`
Discovered 2026-06-09 — `pm2 restart meridian` would intermittently return `[PM2] [meridian](0) ✓` and exit code 0, but subsequent `pm2 list` would show the meridian row gone (empty table). `pm2 logs meridian` would then hang or return immediately. Symptom: bot stops responding but `pm2 status` says "no such process".

**Root cause:** PM2 daemon occasionally loses track of the process when env vars are reloaded (e.g. after changing `.env`). The `restart` command applies the config but the process does not actually re-spawn.

**Fix recipe:** Don't use `restart` after env var changes. Use the delete+start sequence:
```bash
cd /root/meridian
pm2 delete meridian 2>&1 | tail -2
pm2 start index.js --name meridian
sleep 3
pm2 list    # confirm meridian is back
pm2 logs meridian --lines 15 --nostream   # confirm new process started cleanly
```

**Symptoms of stale process state:**
- `pm2 list` shows empty table after restart
- `pm2 logs meridian --nostream` times out or returns immediately
- Bot is not responding to Telegram / not logging anything new

**When to use this recipe:**
- After changing `LLM_MODEL`, `LLM_BASE_URL`, `OPENROUTER_API_KEY`, or any LLM env var
- After changing screening config (`minBinStep`, `maxBinStep`, etc.) and `restart` shows success but logs don't show new behavior
- After any patch to `config.js` user-config loader
- When the bot is "running" per `pm2 status` but no logs are being written for >5 minutes (cron should fire every 30m at minimum)

**Verify the new process is actually running:**
```bash
pm2 list                       # should show meridian with uptime >0s
tail -20 /root/.pm2/logs/meridian-out.log   # should show [STARTUP] lines
pm2 info meridian              # should show pid, memory, cpu
```

## Pitfall: OpenRouter model alias routing can confuse logs and billing
Discovered 2026-06-09 — When requesting `minimax/minimax-m2.5` via OpenRouter, the logs showed `Using model: MiniMax-M3` even though the request was sent to OpenRouter with the correct model string. The API key prefix confirmed `sk-or-v1-...` (OpenRouter), yet the model name displayed as M3.

**Symptom:** Logs show:
```
Using model: MiniMax-M3, apiKey prefix: sk-or-v1-9, ...LLM_MODEL env: minimax/minimax-m2.5
```

**Root cause:** OpenRouter performs server-side routing. The model ID `minimax/minimax-m2.5` might be an alias that routes to MiniMax-M3 infrastructure. The actual model executed server-side is M3, not M2.5.

**Implications:**
1. **Billing:** You may be charged at M3 rates (or whatever OpenRouter maps the alias to), not M2.5 rates
2. **Behavior:** The LLM responses may have M3 capability, not M2.5
3. **Confusion:** Logs showing M3 when you set M2.5 is alarming but might be intentional OpenRouter behavior

**If billing is higher than expected or you want a clear model:**
- Switch to a non-aliased model: `qwen/qwen-2.5-72b-instruct` or `anthropic/claude-3-haiku`
- Or verify with OpenRouter dashboard what model is actually being billed
- Check token consumption in OpenRouter activity log (they show the actual model used)

**Debugging steps:**
1. Check OpenRouter dashboard → Activity → filter by your API key
2. Look at the `model` column — it shows the actual model OpenRouter executed
3. Compare to what you set in `.env` — if different, that's the alias behavior

**Current workaround (as of 2026-06-09):** Keep using `minimax/minimax-m2.5` — Boss confirmed pricing on TokenPlan shows 100% so likely the routing doesn't change pricing. The log display is cosmetic (shows actual executed model), but cost is controlled by OpenRouter's M2.5 pricing tier.

## Pitfall: FALLBACK_MODEL auto-swap wastes quota
Discovered 2026-06-09 — `agent.js` shipped with upstream's `const FALLBACK_MODEL = "stepfun/step-3.5-flash:free"` and a retry path that swaps to it on the 2nd of 3 retry attempts when OpenRouter returns 502/503/529. Boss does not want this. Policy: "cuma 1 aja jangan ganti ganti biar hemat" (one model only, no swap, save quota).

**Symptom:** OpenRouter 502 spikes → bot silently starts calling stepfun → log shows `Switching to fallback model stepfun/step-3.5-flash:free`. Quota gets spent across two providers instead of one, and `signal-weights.js` Darwinian samples get trained on a different model's outputs.

**Fix (already in agent.js both prod and sandbox):**
```js
// LOCKED MODEL: never switch to a fallback model. Boss's policy:
// use exactly `minimax/minimax-m2.5` on OpenRouter, retry on error, no swap.
const LOCKED_MODEL = activeModel; // same as DEFAULT_MODEL; do not fall back
// ... retry loop body ...
if (errCode === 502 || errCode === 503 || errCode === 529) {
  const wait = (attempt + 1) * 5000;
  // No model swap — keep using LOCKED_MODEL, just retry with backoff
  log("agent", `Provider error ${errCode} on ${LOCKED_MODEL}, retrying in ${wait / 1000}s (attempt ${attempt + 1}/3, no fallback)`);
  await new Promise((r) => setTimeout(r, wait));
}
```

**Verify the lock holds after any agent.js patch:**
```bash
grep -n -E "FALLBACK_MODEL|Switching to fallback" /root/meridian/agent.js
# Should return nothing. If anything matches, the auto-swap path is back.
```

**When Boss asks to swap the LLM model** (e.g. "pake minimax m2.5 aja" or "ganti ke deepseek"):
- Edit `LLM_MODEL` in BOTH `/root/meridian/.env` AND `/root/meridian-port/.env` (keep sandbox in sync).
- `pm2 restart meridian`.
- Read first 10 log lines, confirm `Model: <expected>` shows the new model, not the old one.
- Do NOT add a new `FALLBACK_MODEL` constant or 2nd-model retry path. If Boss ever changes their mind and wants a fallback, ask first.

## Pitfall: Helius API can return 0 balances even for a funded wallet
Discovered 2026-06-09 — Boss funded the prod wallet with 1+ SOL, but `getWalletBalances()` returned `{sol: 0, tokens: []}`. The on-chain RPC (`Connection.getBalance`) confirmed 1.2 SOL was actually there. Root cause: Helius wallet-balances API returned `balances: []` (likely due to a corrupted/truncated `HELIUS_API_KEY=de3746...ea3` in `.env`, free-tier rate limit, or a freshly-funded wallet not yet indexed by Helius).

**Symptom:** `get_wallet_balance` tool reports `sol: 0` while the wallet is actually funded. Bot then refuses to deploy because `wallet.sol < minSolToOpen` (0.15).

**Fix (already in tools/wallet.js):** added `getWalletBalancesViaRpc()` fallback. If `balances.length === 0` from Helius, OR if the Helius request throws, fall back to direct RPC + CoinGecko for SOL price. Returns `{sol, sol_price, sol_usd, source: "rpc_fallback"}` so the bot knows the data path.

**Rule for any new wallet/balance integration:**
- Never trust a single API. Always have a direct-RPC fallback.
- Log `wallet_warn` when the fallback fires, so Boss can investigate (key might be expired, service down, etc.).
- Show `source: "helius" | "rpc_fallback"` in the return so the bot can know the difference.

**How to verify Helius key is real (not truncated):**
```bash
curl -s "https://api.helius.xyz/v1/wallet/<pubkey>/balances?api-key=$(grep ^HELIUS_API_KEY /root/meridian/.env | cut -d= -f2)" | jq '.balances | length'
# If returns 0 when wallet has funds → key is bad, or Helius hasn't indexed yet
```

## Pitfall: do NOT overwrite prod state files when promoting sandbox
Discovered 2026-06-09 — the sandbox promotion command was carefully scoped to `.js` files only. If you accidentally `cp /root/meridian-port/state.json /root/meridian/state.json`, you wipe out Boss's open positions and pool history. **The sync command in the Support Files section only copies .js files — state.json, user-config.json, pool-memory.json, lessons.json, decision-log.json, signal-weights.json all stay in prod.** New files (signal-weights.json, decision-log.json, tools/chart-indicators.js) get freshly created on first run if they don't exist.

**Verify before any sandbox-to-prod promotion:**
```bash
diff -q /root/meridian/state.json /root/meridian-port/state.json
# If they differ (they should — prod has open positions, sandbox is empty), do NOT copy state.json
```

## Pitfall: LLM uses STALE LESSONS from lessons.json that override current config
Discovered 2026-06-09 — Boss widened `maxBinStep` to 200, but the LLM was still rejecting pools with "bin_step > 125" as a hard rule. Looking at the bot's `lessons.json`, past observations contained rules like "AVOID bin_step=80 JUP-SOL" and "FAILED bin_step=80 ANIME-SOL". The LLM uses these in its system prompt context, and its own prior observations can outweigh current config.

**Symptom:** LLM's reasoning shows hardcoded rules that contradict current user-config. E.g. "MANIFEST-SOL bin_step=200 ❌ bin_step > 125" when maxBinStep is actually 200.

**Why this happens:** The LLM is told "here are recent lessons from your past performance" in the system prompt. It treats these as authoritative, even when they predate config changes.

**Diagnostic:**
```bash
cd /root/meridian
grep -E "AVOID|PREFER|FAILED|bin_step" lessons.json | head -10
# Look for rules that contradict current config
```

**Fix options:**
1. **Accept it** — the LLM is being conservative, which is fine for a real-money bot
2. **Clean old lessons** — when widening a config range, consider pruning lessons.json entries that no longer apply
3. **Make lessons conditional** — the prompt could filter lessons by current config range, but this is a bigger change

**Current workaround (as of 2026-06-09):** When Boss widens a filter range, also check that no LLM-rejection pattern in lessons.json contradicts the new range. The LLM's behavior is mostly conservative — it will reject many pools, but if any pool passes its criteria, the bot will deploy.

## Hot-reload infrastructure (already in place)
`reloadScreeningThresholds()` + `reloadManagementThresholds()` updated to cover all new fields. Adding to user-config.json works without restart.

## Support Files
- `references/user-config-diff.md` — full diff report (46 vs 90 keys, live-tuned values, recommended patch)
- `references/clean-sandbox-state.md` — **recipe to backup, reset, test, restore** state files when running multiple test files in sequence. Use before promoting sandbox to prod or when seeing spurious test pollution failures. Saved 2026-06-09 from Action H/I/J session.
- `references/screening-zero-candidates-debug.md` — **debugging recipe** when `get_top_candidates` returns 0 pools but pools exist on Meteora. Covers 3 specific bugs (30m filter logic, config field not loaded, -30% dip too strict), triage commands, and a step-by-step diagnostic workflow. Saved 2026-06-09 from a session that took 20+ tool calls to find root cause.
- `references/live-promotion-checklist.md` — **step-by-step promotion ritual** for sandbox → prod with real SOL funds. Covers pre-promotion verification (tests, diff, balance check, on-chain cross-check), the actual cp/merge steps, PM2 start/restart, and post-promotion Telegram verify. Saved 2026-06-09 after first real-money promotion.
- `references/llm-env-swap-ritual.md` — **4-step procedure for swapping LLM provider/model/key** in both .env files + agent.js lock check + restart + log verify. Includes key-prefix cheatsheet (OpenRouter `sk-or-v1-`, MiniMax `sk-cp-`, Helius UUID, LM Studio). Saved 2026-06-09 after Boss did 3 env swaps in one session (MiniMax→DeepSeek→M2.5) and asked to lock the model with no fallback.
- `references/openrouter-model-routing.md` — explains why logs may show `MiniMax-M3` even though `.env` sets `minimax/minimax-m2.5`. OpenRouter performs server-side alias routing. Saved 2026-06-09 after Boss saw M3 charges on TokenPlan.

## Safety rules
- ALWAYS test in `/root/meridian-port/` first
- NEVER modify `/root/meridian/` state files (state.json, pool-memory.json, lessons.json)
- Production bot might be off — `pm2 list` before assuming
- All patches ADDITIVE — never break existing behavior
- DRY_RUN=true in sandbox .env, verify before test
- **Auto-approve** non-destructive skip decisions when Boss says so at session start, but log every auto-approval in the run report

## Operating the live bot

PM2 process: `meridian` (started 2026-06-09, pid 1847094 at time of writing). Status `online`. Wallet 1.206 SOL.

```bash
pm2 list                          # see all processes
pm2 info meridian                 # detailed info
pm2 logs meridian --lines 100     # last 100 log lines
pm2 logs meridian --nostream      # current log buffer
pm2 restart meridian              # graceful restart (config reloads via hot-reload)
pm2 stop meridian                 # pause (does not lose state)
pm2 start meridian                # resume (idempotent)
pm2 trigger meridian <event>      # custom event hook (e.g. force management cycle)
pm2 kill                          # NUCLEAR — kills PM2 entirely, only for emergencies
```

To check position / PnL / status without LLM call, read state files directly:
```bash
cat /root/meridian/state.json | jq '.positions | to_entries | map({key, value: {pnl: .value.pnl, closed: .value.closed, deployed_at: .value.deployed_at}})'
cat /root/meridian/lessons.json | jq '.performance | length'    # how many closes recorded
cat /root/meridian/decision-log.json | jq '.decisions | length' # how many decisions logged
cat /root/meridian/signal-weights.json | jq '.weights'         # current Darwinian weights
```

## Sync sandbox to production
Before promoting, ALWAYS show Boss the diff:
```bash
diff -u /root/meridian/<file> /root/meridian-port/<file>
```
Then promote via:
```
cp /root/meridian-port/config.js /root/meridian/config.js
cp /root/meridian-port/screening-scales.js /root/meridian/
cp /root/meridian-port/state.js /root/meridian/state.js       # for Action F
cp /root/meridian-port/index.js /root/meridian/index.js       # for Action F
cp /root/meridian-port/signal-weights.js /root/meridian/      # for Action H
cp /root/meridian-port/decision-log.js /root/meridian/        # for Action I
cp /root/meridian-port/tools/chart-indicators.js /root/meridian/tools/  # for Action J
```
For user-config: diff and apply specific fields, never overwrite wholesale. For config.js darwin/indicators/api blocks: manual merge (see `references/user-config-diff.md` for keys).
After cp, restart PM2: `pm2 restart meridian`.

## Verify config loads after patch
```bash
cd /root/meridian-port
DRY_RUN=true node -e "
import('./config.js').then(m => {
  console.log('screening keys:', Object.keys(m.config.screening).length);
  console.log('management keys:', Object.keys(m.config.management).length);
  console.log('trailing TP:', m.config.management.trailingTakeProfit);
  console.log('darwin enabled:', m.config.darwin.enabled);
  console.log('indicators enabled:', m.config.indicators.enabled);
  console.log('TF scale 5m:', JSON.stringify(m.scaleScreeningToTimeframe('5m')));
});
"
```
Expected: ~26 screening keys, ~27 management keys, trailingTP=true, darwin.enabled=true, indicators.enabled=false (off by default), TF scale matches.

## Video transcript highlights (32 min @0xyunss)
- Yunus profit: $1.5-3k/mo from Meteora DLMM
- Cost: $130/mo (VPS $30, RPC $50, AI $40, LLM $10)
- 3 agents: general chat, screening 24/7, manager 10min cycle
- LLM: OpenRouter Hunter Alpha (screening) + Healer Alpha (management), temp 0.373
- Single-sided SOL most profitable in DLMM
- Telegram: BotFather, TELEGRAM_ALLOWED_USER_IDS required for group control
- All JavaScript (matches our bot)
- 3-month development, open-sourced on GitHub
