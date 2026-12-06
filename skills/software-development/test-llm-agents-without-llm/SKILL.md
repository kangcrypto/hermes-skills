---
name: test-llm-agents-without-llm
description: >
  Test LLM-surrounded code (agent loops, RAG pipelines, AI tool calls) by
  extracting pure helpers and verifying them with zero-cost unit tests, then
  doing a single boot smoke test. The pattern: separate deterministic logic
  from LLM call sites, write tests against the deterministic side, leave
  one boot smoke test for end-to-end sanity. Use this when: (1) Boss has
  a usage-cost cap and stacking multiple sub-tasks; (2) the LLM call is
  triggered by a deterministic upstream event (PnL tick, scheduled job, user
  message) and the rule logic is the value-add; (3) you need confidence the
  code works BEFORE paying for an LLM call. Triggers: "token murah", "hemat
  token", "gimana test tanpa LLM", "test helper doang", "auto-approve when
  done", "pake yang 3 juga", "yang tersisa", or any session where Boss
  stacks 2+ sub-tasks. Companion to systematic-debugging and test-driven-
  development, but specific to LLM-surrounded code.
tags: [testing, llm, agent, cost-optimization]
---

# Test LLM Agents Without Burning LLM Tokens

## When to use

You have an LLM-surrounded system (agent loop, RAG pipeline, AI tool router)
and need to verify new logic. Boss is on a token budget. Use this pattern
when the LLM call is **wrapping** a deterministic rule — the value of the
system is in the rule, not the LLM's prompt interpretation.

**Don't** use this when:
- The LLM's reasoning IS the value (creative writing, conversation, code gen)
- You genuinely need to verify LLM behavior (prompt regression tests)
- Boss explicitly asks you to run the full agent

## The pattern in 4 steps

### Step 1: Identify the LLM-bypass seam

Look at the code path. There is almost always a deterministic gate BEFORE
or AFTER the LLM call:

```
fetch inputs ──→ [deterministic rule?] ──→ LLM call ──→ [deterministic action?]
```

Example seams in the meridian bot (used as the canonical reference):
- `runManagementCycle` fetches positions + PnL, then calls `agentLoop` for
  the LLM to decide. The trailing TP rule could be checked BEFORE the LLM.
- `runScreeningCycle` queries pools, then LLM picks winner. The cooldown
  rules already filter pools BEFORE the LLM.
- `recordPerformance` records a closed position, then LLM derives a lesson.
  The Darwinian weight recalc could happen WITHOUT the LLM.

**Question to ask yourself:** "Could this rule fire correctly if I just
called it directly, without the LLM?" If yes, you have a seam.

### Step 2: Extract the seam into a pure helper

If the rule logic is currently inline in the LLM prompt, extract it:

```js
// BEFORE (in LLM prompt, can only be tested via LLM call):
"Rule 5: pnl_pct >= 5% → CLOSE (take profit)"

// AFTER (pure helper, testable without LLM):
export function shouldCloseTrailing(pos, pnlPct, dropPct) {
  if (!pos || pos.closed) return false;
  if (!pos.trailing_active) return false;
  if (pnlPct == null || !Number.isFinite(pnlPct)) return false;
  const peak = pos.peak_pnl_pct ?? 0;
  return (peak - pnlPct) >= dropPct;
}
```

Three-way split (best practice, from meridian F):
- **Pure decision fn** — returns boolean/value, no I/O. Trivially testable.
- **Side-effecting update fn** — writes to state.json only when value moves.
  Idempotent. Safe to call every tick.
- **Idempotent flag fn** — sets `trailing_active` once. Returns true on
  the activation tick, false otherwise.

### Step 3: Write the unit test (no LLM cost)

Use Node's `--input-type=module -e` for inline tests, or create
`test/test-<feature>.mjs` for full coverage. Template:

```js
// test/test-rule.mjs
import { shouldClose, updatePeak, activateIfReady } from "../<file>.js";

let passed = 0, failed = 0;
function assert(cond, msg) {
  if (cond) { console.log(`  ✓ ${msg}`); passed++; }
  else { console.error(`  ✗ FAIL: ${msg}`); failed++; }
}

// Mock state — NEVER use a real wallet
const FAKE_POS = "FakePos111111111111111111111111111111111111";
import { trackPosition, getTrackedPosition } from "../state.js";
trackPosition({ position: FAKE_POS, pool: "F", pool_name: "F/USDC",
  strategy: "test", amount_sol: 0.1, active_bin: 100, bin_step: 10,
  initial_value_usd: 100 });

// Scenario 1: arming
updatePeak(FAKE_POS, 1.0);
updatePeak(FAKE_POS, 4.0);
assert(activateIfReady(FAKE_POS, 4.0, 3.0) === true, "Armed at 4%");
assert(activateIfReady(FAKE_POS, 4.0, 3.0) === false, "Re-arm is no-op (idempotent)");

// Scenario 2: drop closes
const t = getTrackedPosition(FAKE_POS);
assert(shouldClose(t, 2.0, 1.5) === true, "Drop 2% ≥ 1.5% threshold → close");
assert(shouldClose(t, 2.8, 1.5) === false, "Drop 1.2% < 1.5% threshold → no close");

// Scenario 3: config hot-reload
// ... etc

console.log(`Passed: ${passed}, Failed: ${failed}`);
process.exit(failed > 0 ? 1 : 0);
```

Aim for 25-40 assertions covering: happy path, edge cases, null safety,
config thresholds, hot-reload behavior, idempotency. Meridian action H/I/J
produced 151 assertions across 5 test files in one session, 0 LLM tokens.

**Test environment tips:**
- Use fake Base58-ish addresses (e.g. `"TestA" + "X".repeat(35)`) — 44 chars
- Back up and restore `state.json` / `pool-memory.json` around test runs
  (see meridian-porting skill's `references/clean-sandbox-state.md`)
- Mock external network calls (don't hit real RPC, real APIs)
- Use `Number.isFinite()` to gate against `NaN` / `Infinity` from bad data

### Step 4: One boot smoke test, then report

The boot smoke test catches what unit tests can't — module load order,
import errors, cron registration, SIGTERM handling:

```bash
cd /root/<project>-port
DRY_RUN=true timeout 8 node index.js 2>&1 | head -20
# One LLM call may start; SIGTERM kills it. That's fine — we got the
# module-load and cron-startup signal we needed.
```

Then report test counts: "151/151 pass across 5 test files" is the
credible signal. Don't bury it in verbose output.

## Anti-patterns to avoid

1. **Don't run the LLM agent loop "just to be safe"** — that's the
   point. The smoke test catches load errors; the unit tests catch
   logic errors. Running the LLM catches nothing new and costs tokens.

2. **Don't skip the syntax check.** `node --check <file>` is 0.2s and
   catches every typo. Run it after every patch.

3. **Don't test pure functions via a test framework if --check + --e is
   enough.** A 200-line test file with `assert()` calls is fine. No
   need for Jest/Vitest for a few helpers.

4. **Don't share state between test files without cleanup.** Tests that
   touch `state.json` and `pool-memory.json` will pollute each other.
   Backup → reset → test → restore recipe lives in the meridian
   skill's `references/clean-sandbox-state.md`.

## When to fall back to running the real LLM

- Boss is doing prompt engineering and wants to see LLM output
- You're verifying that a tool definition is wired correctly through
  the LLM (not just imported into the function list)
- Boss asks to test the LLM end-to-end as a sanity check
- The seam doesn't exist (the value is in the LLM reasoning itself)

When you DO run the real LLM, kill it fast — `timeout 60` is plenty.
If the LLM call hangs or misbehaves, that's information; report it.

## Real-world savings

From meridian Actions H/I/J (2026-06-09, 3 ports, ~700 lines new code):
- 3 new files ported (signal-weights.js, decision-log.js, chart-indicators.js)
- 1 config block added (darwin)
- 2 prompt extensions
- 1 hook in lessons.js
- 151 unit test assertions across 5 test files
- 1 boot smoke test (LLM call started, killed via SIGTERM)
- **Total LLM tokens burned: ~0** (one partial call before SIGTERM)
- Time: ~40 minutes for all 3 ports

Boss explicitly confirmed this pattern in plain language: "boleh tuh biar token spend nya murah" (yes, that way the token spend is cheap). When Boss stacks 2+ sub-tasks, default to this pattern and cite the 0-token number in the report.

## Related skills

- `meridian-upstream-porting` — class-level skill for that specific bot.
  Contains the concrete code patterns (state.js field split, pre-LLM
  pre-check loop, hot-reload fields, etc.) that this testing pattern
  applies to. Read it together with this skill. Also has a
  `references/llm-env-swap-ritual.md` for when Boss asks to swap models
  (which is sometimes a precondition for "kena limit nih" prompts that
  come up during a 0-token test session).
- `test-driven-development` — generic TDD pattern. Use for non-LLM code.
  This skill is the LLM-surrounded variant.
- `systematic-debugging` — when tests fail, debug with this. Same root
  cause analysis applies.
- `writing-plans` — for the broader "port these N features" planning.

## Reference implementations

The meridian bot's `test/test-e2e.mjs` (33/33 across 5 scenarios) is the
canonical reference impl for "test a pre-LLM pre-check rule end-to-end
without LLM tokens". Read it as a template:

- Mock `closePosition` (just record what was called)
- Replicate the pre-check loop inline
- Drive it with synthetic PnL sequences (rises, drops, peak rebases)
- Assert the right positions were closed and the right ones weren't

The `test/test-darwin.mjs` (27/27) is the canonical reference for "test
a learning algorithm with mock perf data" — the algorithm rebalances
weights based on win/loss outcomes, the test injects synthetic winners
and losers and verifies the weight delta.

## Support files
- `references/decision-log-schema.md` — the `{id, ts, type, actor, pool, summary, reason, risks, metrics, rejected}` audit-trail schema used by meridian (and reusable for any LLM agent system that needs explainability). Covers field design, sanitization, storage rules, prompt-injection rendering, and a real example of the schema in use.
- `templates/test-rule-template.mjs` — copy-and-adapt unit test template. 5 canonical scenarios scaffolded: happy path, boundary, null safety, idempotency, config hot-reload. Import your pure helpers, write assertions, run with `DRY_RUN=true node test-rule-template.mjs`. Zero LLM tokens.
