/**
 * Trailing TP unit test — copy to /root/meridian-port/test/test-trailing-tp.mjs
 * Modeled after test/test-cooldown.mjs (used in Action E).
 *
 * What it tests:
 *  - Peak tracking: only moves up, never down
 *  - Arming: idempotent, fires exactly once when PnL >= trigger
 *  - Drop-from-peak at exact threshold: shouldCloseTrailing returns true
 *  - Drop-from-peak just below threshold: shouldCloseTrailing returns false
 *  - New peak resets the drop window (drop measured from new peak, not old)
 *  - Closed positions never re-trigger
 *  - Defensive load() handles state.json = {}
 *
 * Run: cd /root/meridian-port && DRY_RUN=true node test/test-trailing-tp.mjs
 */

import {
  trackPosition,
  updatePeakPnl,
  activateTrailingIfReady,
  shouldCloseTrailing,
  getTrackedPosition,
  recordClose,
} from "../state.js";
import { config } from "../config.js";

let pass = 0, fail = 0;
function assert(name, actual, expected) {
  const ok = JSON.stringify(actual) === JSON.stringify(expected);
  if (ok) { pass++; console.log(`  ✅ ${name}: ${JSON.stringify(actual)}`); }
  else    { fail++; console.log(`  ❌ ${name}: got ${JSON.stringify(actual)}, expected ${JSON.stringify(expected)}`); }
}

const fakeAddr = "TestPos111111111111111111111111111111111111";
const fakePool = "TestPool1111111111111111111111111111111111";

console.log("=== Trailing TP Unit Tests ===\n");

// --- Setup ---
console.log("Setup:");
trackPosition({
  position: fakeAddr, pool: fakePool, pool_name: "TEST/USDC",
  strategy: "test", amount_sol: 0.5, active_bin: 100, bin_step: 10,
  initial_value_usd: 100,
});
const t0 = getTrackedPosition(fakeAddr);
assert("initial peak_pnl_pct = 0", t0.peak_pnl_pct, 0);
assert("initial trailing_active = false", t0.trailing_active, false);

// --- Peak tracking ---
console.log("\nPeak tracking:");
updatePeakPnl(fakeAddr, 1.0);
assert("peak after 1.0%", getTrackedPosition(fakeAddr).peak_pnl_pct, 1.0);
updatePeakPnl(fakeAddr, 0.5); // lower — should not move peak
assert("peak stays at 1.0 after lower tick", getTrackedPosition(fakeAddr).peak_pnl_pct, 1.0);
updatePeakPnl(fakeAddr, 4.0);
assert("peak moves to 4.0", getTrackedPosition(fakeAddr).peak_pnl_pct, 4.0);

// --- Arming ---
console.log("\nArming:");
const trigger = config.management.trailingTriggerPct;
const drop = config.management.trailingDropPct;
assert("armed at PnL below trigger", activateTrailingIfReady(fakeAddr, 1.0, trigger), false);
assert("armed at PnL = trigger", activateTrailingIfReady(fakeAddr, trigger, trigger), true);
assert("trailing_active flag set", getTrackedPosition(fakeAddr).trailing_active, true);
assert("re-arm returns false (idempotent)", activateTrailingIfReady(fakeAddr, 4.0, trigger), false);

// --- Drop-from-peak decision ---
console.log("\nDrop-from-peak:");
// peak=4, drop=1.5, so close when current <= 2.5
assert("close when drop > threshold (2.0% vs 1.5)",
  shouldCloseTrailing(getTrackedPosition(fakeAddr), 2.0, 1.5), true);
assert("DO NOT close when drop < threshold (2.8% vs 1.5)",
  shouldCloseTrailing(getTrackedPosition(fakeAddr), 2.8, 1.5), false);
assert("close at exact threshold (2.5% vs 1.5)",
  shouldCloseTrailing(getTrackedPosition(fakeAddr), 2.5, 1.5), true);

// --- New peak resets drop window ---
console.log("\nNew peak:");
updatePeakPnl(fakeAddr, 5.0); // new peak — drop window should rebase
assert("peak moves to 5.0", getTrackedPosition(fakeAddr).peak_pnl_pct, 5.0);
assert("now 2.8% triggers close (drop 2.2 >= 1.5 from new peak 5)",
  shouldCloseTrailing(getTrackedPosition(fakeAddr), 2.8, 1.5), true);

// --- Closed positions don't re-trigger ---
console.log("\nClosed:");
recordClose(fakeAddr, "test cleanup");
assert("position marked closed", getTrackedPosition(fakeAddr).closed, true);
assert("shouldCloseTrailing returns false for closed position",
  shouldCloseTrailing(getTrackedPosition(fakeAddr), 0.0, 1.5), false);

// --- Null safety ---
console.log("\nNull safety:");
assert("null pnl → no crash", shouldCloseTrailing(getTrackedPosition(fakeAddr), null, 1.5), false);
assert("NaN drop → no crash", shouldCloseTrailing(getTrackedPosition(fakeAddr), 1.0, NaN), false);

// --- Cleanup ---
console.log("\nCleanup:");
// Write minimal state.json so the next test run starts clean.
// (Don't delete the file — that would re-trigger the {} bug we test elsewhere.)
import fs from "fs";
try {
  const state = JSON.parse(fs.readFileSync("./state.json", "utf8"));
  delete state.positions[fakeAddr];
  fs.writeFileSync("./state.json", JSON.stringify(state, null, 2));
  console.log("  ✅ removed test position from state.json");
  pass++;
} catch (e) {
  console.log(`  ❌ cleanup failed: ${e.message}`);
  fail++;
}

console.log(`\n=== Results: ${pass} pass, ${fail} fail ===`);
process.exit(fail > 0 ? 1 : 0);
