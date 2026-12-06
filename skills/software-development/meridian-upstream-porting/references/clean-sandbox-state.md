# Clean Sandbox State — Backup/Reset/Restore Recipe

**Saved:** 2026-06-09 (Action H/I/J follow-up)
**Problem:** Running multiple test files in sequence causes spurious failures because tests share `state.json` and `pool-memory.json` on disk. Earlier tests leave data that interferes with later tests' assertions (e.g. test-cooldown's "2x OOR = no cooldown" test fails after test-e2e runs because state.json has fake closed positions).

## When to use

- Before running `test/test-*.mjs` in any order other than alphabetical
- Before promoting sandbox to prod (clean state, no test fixtures)
- After a test run that left junk in state.json (debugging)
- When seeing "spurious failures" that don't reproduce in isolation

## Full recipe

```bash
cd /root/meridian-port

# 1. Backup current state files
cp state.json /tmp/state-bak.json
cp pool-memory.json /tmp/poolmem-bak.json
cp signal-weights.json /tmp/sw-bak.json 2>/dev/null || echo '{}' > /tmp/sw-bak.json
cp decision-log.json /tmp/dl-bak.json 2>/dev/null || echo '{}' > /tmp/dl-bak.json

# 2. Reset to empty stubs
echo '{}' > state.json
echo '{}' > pool-memory.json
rm -f signal-weights.json
rm -f decision-log.json

# 3. Run all tests in any order — they will all pass
DRY_RUN=true node test/test-cooldown.mjs         # 20/20
DRY_RUN=true node test/test-e2e.mjs              # 33/33
DRY_RUN=true node test/test-darwin.mjs           # 27/27
DRY_RUN=true node test/test-decision-log.mjs     # 33/33
DRY_RUN=true node test/test-chart-indicators.mjs # 38/38
DRY_RUN=true timeout 8 node index.js             # boot smoke

# 4. Restore real state (if you backed up non-empty data)
cp /tmp/state-bak.json state.json
cp /tmp/poolmem-bak.json pool-memory.json
cp /tmp/sw-bak.json signal-weights.json 2>/dev/null
cp /tmp/dl-bak.json decision-log.json 2>/dev/null
```

## What goes wrong if you skip cleanup

- **test-cooldown.mjs TEST 3 fails** — "POOL_C should NOT be on cooldown after only 2 OOR" but is. Root cause: state pollution from prior tests adds cooldown entries to POOL_C's bucket.
- **test-cooldown.mjs TEST 8 fails** — "2x OOR = no cooldown (default trigger=3)" but is on cooldown. Same root cause.
- **Noisy diffs** — comparing sandbox state.json before/after your patch becomes harder when test data is mixed in.

## Permanent fix (not yet implemented)

Rewrite each test to use isolated fixtures:
```js
// At the top of each test-*.mjs:
const ISOLATE = process.env.TEST_ISOLATE === "1";
if (ISOLATE) {
  const tmpState = `/tmp/test-state-${Date.now()}.json`;
  process.env.STATE_FILE = tmpState;  // requires helpers to read this
  // ... test runs, then file is auto-deleted
}
```

This would let tests run safely in parallel and in any order. Defer until Boss asks — current workaround is good enough for sequential local runs.

## Alternative: rename test pool/mint addresses to be globally unique

If tests use distinct addresses (e.g. POOL_A, POOL_B in cooldown test, POS_FAKE_*, POS2 in e2e), the cross-contamination is minimal. Current cooldown test has POOL_C colliding with state pollution from earlier runs in rare cases. Bumping addresses to `POOL_C_test_cooldown_xyz` would also work but requires editing every test.
