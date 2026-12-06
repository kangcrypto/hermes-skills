/**
 * Test template for meridian port cooldowns.
 * Copy to test/test-<feature>.mjs and adapt the recordPoolDeploy() calls.
 *
 * Pattern: 10 numbered tests covering:
 *   1. Single low-yield close → 4h cooldown
 *   2. 3x OOR close → 12h cooldown (pool + base mint)
 *   3. Below-threshold (2x OOR) → NO cooldown
 *   4. 3x fee-generating redeploy → 12h cooldown
 *   5. Adjusted win rate excludes OOR
 *   6. recallForPool includes cooldown line
 *   7. Clean pool has no cooldown status
 *   8. Hot-reload: changing oorCooldownTriggerCount changes behavior mid-run
 *   9. repeatDeployCooldownEnabled toggle works
 *   10. Scope=pool does NOT cooldown base mint (only pool)
 *
 * Each test:
 *   - Calls recordPoolDeploy with synthetic data
 *   - Asserts isPoolOnCooldown / isBaseMintOnCooldown / getPoolMemory
 *   - Logs ✓ or ✗
 * Exit code 0 if all pass, 1 if any fail.
 */

import { config } from "../config.js";
import {
  recordPoolDeploy,
  isPoolOnCooldown,
  isBaseMintOnCooldown,
  getCooldownStatus,
  getPoolMemory,
  recallForPool,
} from "../pool-memory.js";

let passed = 0, failed = 0;
function assert(cond, msg) {
  if (cond) { console.log(`  ✓ ${msg}`); passed++; }
  else { console.error(`  ✗ FAIL: ${msg}`); failed++; }
}

// Use unique base58-ish pool addresses per test run to avoid cross-test pollution
const ts = Date.now();
const PA = `PoolA${ts.toString().padStart(40, '1')}`;
const PB = `PoolB${ts.toString().padStart(40, '2')}`;
const PC = `PoolC${ts.toString().padStart(40, '3')}`;
const PD = `PoolD${ts.toString().padStart(40, '4')}`;
const PE = `PoolE${ts.toString().padStart(40, '5')}`;
// ... add more pool addresses as needed

const MINT_X = `BaseX${ts.toString().padStart(40, '6')}`;
const MINT_Y = `BaseY${ts.toString().padStart(40, '7')}`;

// TEST 1: Low-yield cooldown
recordPoolDeploy(PA, {
  pool_name: "TestPool-A",
  base_mint: MINT_X,
  pnl_pct: 5,
  pnl_usd: 0.5,
  close_reason: "low yield",
  minutes_held: 120,
});
assert(isPoolOnCooldown(PA) === true, "Low-yield close triggers cooldown");
const memA = getPoolMemory({ pool_address: PA });
assert(memA.cooldown_active === true, "getPoolMemory.cooldown_active=true");
assert(memA.cooldown_reason === "low yield", "Reason = 'low yield'");

// TEST 2: 3x OOR
for (let i = 0; i < 3; i++) {
  recordPoolDeploy(PB, {
    base_mint: MINT_Y,
    pnl_pct: -2,
    pnl_usd: -0.1,
    close_reason: "out of range",
    minutes_held: 30,
  });
}
assert(isPoolOnCooldown(PB) === true, "3x OOR triggers cooldown");
assert(isBaseMintOnCooldown(MINT_Y) === true, "Base mint also on cooldown");

// ... etc

console.log(`\n=== RESULTS ===`);
console.log(`  Passed: ${passed}`);
console.log(`  Failed: ${failed}`);
process.exit(failed > 0 ? 1 : 0);
