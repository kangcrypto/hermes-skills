/**
 * E2E test template for the pre-LLM pre-check pattern (Action G+).
 *
 * Use this pattern to verify any deterministic-close/claim/rebalance rule
 * (trailing TP, hard stop loss, cooldown expiry, emergency SL) WITHOUT
 * burning LLM tokens. The trick: replicate the pre-check loop from the
 * main cycle function in this test file, with a mocked closePosition,
 * and drive it through realistic PnL scenarios.
 *
 * Usage:
 *   1. Copy this file to /root/<project>-port/test/test-<your-rule>.mjs
 *   2. Replace yourRulePreCheck() body with your rule's logic
 *   3. Adjust the 5 scenarios to your rule's edge cases
 *   4. Run: DRY_RUN=true node test/test-<your-rule>.mjs
 *   5. Aim for 30+ assertions across the 5 scenarios
 *
 * Why this works: the pre-check loop in runManagementCycle/runScreeningCycle
 * is plain async JS that calls state.js helpers + closePosition. By mocking
 * closePosition with a simple array push, you can drive any PnL sequence
 * and assert state mutations deterministically. No wallet, no LLM, no RPC.
 *
 * 5 canonical scenarios to cover for any new rule:
 *   1. Rule fires on threshold (happy path)
 *   2. Rule never fires (PnL stays below threshold)
 *   3. Threshold moves mid-flight (peak/age/cooldown evolution)
 *   4. Rule disabled by config (no fires even in extreme)
 *   5. Hot-reload of config applies immediately
 *
 * Reference implementation: /root/meridian-port/test/test-e2e.mjs
 * (the trailing TP version, 33/33 assertions pass).
 */

import {
  trackPosition,
  getTrackedPosition,
  recordClose,
  // ← import your rule's pure helpers here
} from "../state.js";
import { config } from "../config.js";

let passed = 0;
let failed = 0;
function assert(cond, msg) {
  if (cond) { console.log(`  ✓ ${msg}`); passed++; }
  else { console.error(`  ✗ FAIL: ${msg}`); failed++; }
}

// ─── Mocks ─────────────────────────────────────────────────────
const closedPositions = [];
async function mockClosePosition({ position_address, reason }) {
  closedPositions.push({ position_address, reason });
  return { dry_run: true, would_close: position_address };
}

// ─── Replicate pre-check loop from main cycle function ────────
// PASTE YOUR RULE'S PRE-CHECK LOOP HERE. Pattern:
//   for each position with valid PnL:
//     a. update internal state (peak/cooldown/elapsed)
//     b. check if rule threshold met
//     c. if yes, mockClosePosition + recordClose
//   return list of closes
async function yourRulePreCheck(positionData) {
  const closes = [];
  for (const p of positionData) {
    const pnlPct = p.pnl?.pnl_pct;
    if (pnlPct == null || !Number.isFinite(pnlPct)) continue;
    const tracked = getTrackedPosition(p.position);
    if (!tracked || tracked.closed) continue;
    // ← your rule decision logic here
    // const shouldClose = yourRule(tracked, pnlPct, config);
    // if (shouldClose) {
    //   const reason = `your_rule: ${detail}`;
    //   const closeRes = await mockClosePosition({ position_address: p.position, reason });
    //   if (!closeRes?.error) {
    //     recordClose(p.position, reason);
    //     closes.push({ position: p.position, pnl: pnlPct, reason });
    //   }
    // }
  }
  return closes;
}

// ─── SCENARIO 1: Rule fires when threshold crossed ─────────────
console.log("=== SCENARIO 1: Rule fires when threshold crossed ===");
const POS1 = "PosRule1111111111111111111111111111111111111";
const POOL1 = "PoolRule11111111111111111111111111111111111";
trackPosition({
  position: POS1, pool: POOL1, pool_name: "TEST/USDC",
  strategy: "test", amount_sol: 0.5, active_bin: 100, bin_step: 10, initial_value_usd: 100,
});
// Drive PnL sequence that crosses threshold — replace with your rule's sequence
const seq1 = [/* your PnL values, e.g. [0.5, 1.0, 4.0, 2.0] for trailing TP */];
for (const pnlPct of seq1) {
  const c = await yourRulePreCheck([{
    position: POS1, pair: "TEST/USDC", pool: POOL1,
    pnl: { pnl_pct: pnlPct, pnl_usd: pnlPct, unclaimed_fee_usd: 0.1 },
  }]);
  // assert per-step behavior — at minimum, on the final step the close should fire
}
// assert(/* final expected state */);

// ─── SCENARIO 2: PnL stays below threshold — no fires ──────────
console.log("\n=== SCENARIO 2: PnL oscillates below threshold — no fires ===");
const POS2 = "PosRule2222222222222222222222222222222222222";
trackPosition({
  position: POS2, pool: "PoolRule2", pool_name: "B/USDC",
  strategy: "test", amount_sol: 0.5, active_bin: 100, bin_step: 10, initial_value_usd: 100,
});
for (const pnlPct of [0.5, 1.0, 1.5, 2.0, 1.8, 0.5]) {
  const c = await yourRulePreCheck([{
    position: POS2, pair: "B/USDC", pool: "PoolRule2",
    pnl: { pnl_pct: pnlPct, pnl_usd: pnlPct, unclaimed_fee_usd: 0.1 },
  }]);
  assert(c.length === 0, `PnL ${pnlPct}%: no close`);
}

// ─── SCENARIO 3: Threshold moves mid-flight ────────────────────
console.log("\n=== SCENARIO 3: Threshold updates mid-flight ===");
const POS3 = "PosRule3333333333333333333333333333333333333";
trackPosition({
  position: POS3, pool: "PoolRule3", pool_name: "C/USDC",
  strategy: "test", amount_sol: 0.5, active_bin: 100, bin_step: 10, initial_value_usd: 100,
});
// PnL rises, threshold rises, then PnL drops — verify NEW threshold is used
// (e.g. trailing TP peak, escalating SL, time-based cooldown)
// See /root/meridian-port/test/test-e2e.mjs SCENARIO 3 for the exact pattern.

// ─── SCENARIO 4: Rule disabled by config ──────────────────────
console.log("\n=== SCENARIO 4: Rule disabled — no fires even in extreme ===");
const originalFlag = config.<yourRule>.enabled;  // ← adjust key name
config.<yourRule>.enabled = false;
const POS4 = "PosRule4444444444444444444444444444444444444";
trackPosition({
  position: POS4, pool: "PoolRule4", pool_name: "D/USDC",
  strategy: "test", amount_sol: 0.5, active_bin: 100, bin_step: 10, initial_value_usd: 100,
});
const c4 = await yourRulePreCheck([{
  position: POS4, pair: "D/USDC", pool: "PoolRule4",
  pnl: { pnl_pct: -999, pnl_usd: -999, unclaimed_fee_usd: 0.1 },
}]);
assert(c4.length === 0, "Rule disabled: no fires even with extreme PnL");
config.<yourRule>.enabled = originalFlag;

// ─── SCENARIO 5: Hot-reload of config applies immediately ─────
console.log("\n=== SCENARIO 5: Config change applies on next cycle ===");
const POS5 = "PosRule5555555555555555555555555555555555555";
trackPosition({
  position: POS5, pool: "PoolRule5", pool_name: "E/USDC",
  strategy: "test", amount_sol: 0.5, active_bin: 100, bin_step: 10, initial_value_usd: 100,
});
// Default threshold: no fire at PnL=2
await yourRulePreCheck([{
  position: POS5, pair: "E/USDC", pool: "PoolRule5",
  pnl: { pnl_pct: 2.0, pnl_usd: 2, unclaimed_fee_usd: 0.1 },
}]);
assert(/* default threshold = no fire */);
// Lower threshold in config — fires immediately
config.<yourRule>.threshold = 1.5;  // ← adjust key name
await yourRulePreCheck([{
  position: POS5, pair: "E/USDC", pool: "PoolRule5",
  pnl: { pnl_pct: 2.0, pnl_usd: 2, unclaimed_fee_usd: 0.1 },
}]);
assert(/* lowered threshold = fires */);
config.<yourRule>.threshold = /* restore default */;

console.log(`\n=== RESULTS ===`);
console.log(`  Passed: ${passed}`);
console.log(`  Failed: ${failed}`);
process.exit(failed > 0 ? 1 : 0);
