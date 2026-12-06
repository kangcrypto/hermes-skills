#!/usr/bin/env node
/**
 * Sandbox health check — run BEFORE promoting sandbox→prod.
 *
 * Verifies the sandbox is in a clean, safe-to-promote state:
 *   1. state.json has no test pollution (0 positions expected for fresh sandbox)
 *   2. pool-memory.json test pools are warned but not blocking
 *   3. DRY_RUN=true is set in .env
 *   4. node_modules is a symlink (saves 94MB+, proves the sandbox-setup pattern worked)
 *   5. SANDBOX.md manifest exists
 *   6. user-config.json has the _sandboxPort sentinel
 *   7. Production /root/meridian/ is UNTOUCHED since the last sync
 *
 * Exit code 0 = safe to promote, 1 = needs cleanup first.
 *
 * Usage:
 *   cd /root/meridian-port
 *   node /root/.hermes/skills/software-development/meridian-upstream-porting/scripts/check_sandbox_state.mjs
 *
 * Override paths via env:
 *   SANDBOX=/path/to/sandbox PROD=/path/to/prod node check_sandbox_state.mjs
 */

import fs from "fs";
import path from "path";

const SANDBOX = process.env.SANDBOX || "/root/meridian-port";
const PROD    = process.env.PROD    || "/root/meridian";

let passed = 0;
let failed = 0;
function check(cond, msg) {
  if (cond) { console.log(`  PASS  ${msg}`); passed++; }
  else { console.error(`  FAIL  ${msg}`); failed++; }
}

console.log(`=== SANDBOX HEALTH CHECK ===`);
console.log(`  Sandbox: ${SANDBOX}`);
console.log(`  Prod:    ${PROD}`);
console.log("");

// 1. state.json clean
console.log("[1] state.json pollution check");
try {
  const state = JSON.parse(fs.readFileSync(path.join(SANDBOX, "state.json"), "utf8"));
  const posKeys = Object.keys(state.positions || {});
  const testPositions = posKeys.filter(k =>
    k.startsWith("Pos") && (k.includes("Fake") || k.includes("Test") || k.includes("Rule"))
  );
  check(posKeys.length === 0, `state.json has 0 positions (found ${posKeys.length})`);
  check(testPositions.length === 0,
    `state.json has no test positions (found ${testPositions.length}${testPositions.length ? ": " + testPositions.join(",") : ""})`);
} catch (e) {
  check(false, `state.json readable: ${e.message}`);
}

// 2. pool-memory.json — warn-only, not blocking
console.log("\n[2] pool-memory.json test pollution check (warning only)");
try {
  const pm = JSON.parse(fs.readFileSync(path.join(SANDBOX, "pool-memory.json"), "utf8"));
  const testPools = Object.keys(pm).filter(k =>
    k.startsWith("Pool") && (
      k.includes("Fake") || k.includes("Test") ||
      /Pool[A-J]\d/.test(k) ||
      /PosRule/.test(k)
    )
  );
  if (testPools.length > 0) {
    console.log(`  WARN  ${testPools.length} test pool(s) in pool-memory.json (not a blocker for prod promote)`);
    console.log(`        first 3: ${testPools.slice(0, 3).join(", ")}...`);
  } else {
    check(true, "pool-memory.json has no test pools");
  }
} catch (e) {
  check(false, `pool-memory.json readable: ${e.message}`);
}

// 3. DRY_RUN=true in .env
console.log("\n[3] .env safety check");
try {
  const env = fs.readFileSync(path.join(SANDBOX, ".env"), "utf8");
  check(/^DRY_RUN=true/m.test(env) || /DRY_RUN="true"/m.test(env), ".env has DRY_RUN=true");
} catch (e) {
  check(false, `.env readable: ${e.message}`);
}

// 4. node_modules is a symlink
console.log("\n[4] node_modules symlink check");
try {
  const nm = fs.lstatSync(path.join(SANDBOX, "node_modules"));
  check(nm.isSymbolicLink(), `node_modules is a symlink`);
  if (nm.isSymbolicLink()) {
    const target = fs.readlinkSync(path.join(SANDBOX, "node_modules"));
    check(target.startsWith("/") || target.startsWith("../"),
      `node_modules -> ${target}`);
  }
} catch (e) {
  check(false, `node_modules check failed: ${e.message}`);
}

// 5. SANDBOX.md exists
console.log("\n[5] SANDBOX.md manifest check");
check(fs.existsSync(path.join(SANDBOX, "SANDBOX.md")), "SANDBOX.md exists at sandbox root");

// 6. user-config.json has _sandboxPort sentinel
console.log("\n[6] user-config.json sentinel check");
try {
  const uc = JSON.parse(fs.readFileSync(path.join(SANDBOX, "user-config.json"), "utf8"));
  check(uc._sandboxPort === true, "user-config.json has _sandboxPort: true sentinel");
} catch (e) {
  check(false, `user-config.json readable: ${e.message}`);
}

// 7. Production untouched (sandbox should be newer than prod on patched files)
console.log("\n[7] Production untouched check");
try {
  const sandboxState = fs.statSync(path.join(SANDBOX, "state.js"));
  const prodState    = fs.statSync(path.join(PROD, "state.js"));
  check(sandboxState.mtimeMs >= prodState.mtimeMs,
    `sandbox state.js (${sandboxState.mtime.toISOString()}) >= prod state.js (${prodState.mtime.toISOString()})`);
} catch (e) {
  check(false, `prod comparison failed: ${e.message}`);
}

console.log(`\n=== RESULTS ===`);
console.log(`  Passed: ${passed}`);
console.log(`  Failed: ${failed}`);

if (failed === 0) {
  console.log(`\n  [OK] Sandbox is clean and safe to promote to prod.`);
  console.log(`  Next: diff sandbox vs prod, then cp + pm2 restart.`);
} else {
  console.log(`\n  [X] ${failed} issue(s) need fixing before promote.`);
}

process.exit(failed > 0 ? 1 : 0);
