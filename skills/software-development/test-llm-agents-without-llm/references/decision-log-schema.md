# Decision Log Schema — LLM Agent Audit Trail

Use this schema when adding an audit trail to an LLM agent system that
makes decisions over time (deploys, closes, skips, rebalances). The
schema was battle-tested on the meridian bot (Action I, 2026-06-09)
where it serves the dual purpose of:

1. **Post-hoc explainability** — when Boss asks "why did you close X?",
   the agent reads the most recent decision entries and answers.
2. **Pre-hoc context for the LLM** — the latest N decisions are injected
   into the next agent cycle's system prompt so it has continuity
   ("3 cycles ago I closed ABC because... now I'm avoiding DEF because...").

## Schema

```ts
type Decision = {
  id: string;         // "dec_<timestamp>_<6 random base36>" — unique, sortable
  ts: string;         // ISO 8601 — when the decision was made
  type: string;       // "deploy" | "close" | "skip" | "rebalance" | "note" | ...
  actor: string;      // "SCREENER" | "MANAGER" | "GENERAL" — which agent role
  pool: string | null;
  pool_name: string | null;  // human-readable, sanitized
  position: string | null;   // on-chain position address if applicable
  summary: string | null;    // 1-line "what happened" (≤ 280 chars)
  reason: string | null;     // "why" (≤ 500 chars)
  risks: string[];           // up to 6, each ≤ 140 chars
  metrics: object;           // free-form {key: number/string}
  rejected: string[];        // up to 8, each ≤ 180 chars
};
```

## Field design notes

- **`id` format** — `dec_<unix-ms>_<6-base36>` gives time-ordered ID, human-
  readable, collision-resistant in a single-process context. Use UUID if
  you need cross-process uniqueness.
- **`type` is open vocabulary** — don't enum it. New action types appear
  as the agent evolves. The LLM uses it as a category hint, not a strict
  discriminator.
- **`actor` matters more than it seems** — the LLM uses this to know
  "was this MY decision or did another role do it?" Meridian: SCREENER
  picks pools, MANAGER closes, GENERAL is chat. When injecting into the
  prompt, filter by role relevance.
- **`summary` vs `reason`** — summary is "what", reason is "why". Keep
  them short and let `metrics` carry the numbers. The LLM prompt
  summary only includes summary + reason + risks, NOT metrics (too
  noisy for the prompt).
- **`risks` is array, not string** — lets the LLM pick and choose
  which risks to weight. Joining with ", " in the prompt summary.
- **`rejected` is the gold** — what the agent CONSIDERED but did not
  do. This is the most valuable for explainability. "Why didn't you
  pick pool X?" → "see decision 42's rejected list".
- **`metrics` is freeform** — don't constrain. Each decision type can
  add its own metrics. `pnl_pct`, `fee_tvl_ratio`, `organic_score`,
  `deploy_sol`, `duration_held` — whatever matters for that type.
  Filters/sorts can use this.

## Storage rules

- **Append-only** — never mutate past entries. New entries are added;
  old ones stay as historical record.
- **Cap at 100 entries** — older entries are evicted (FIFO). 100 is
  enough for the LLM context window; older decisions go to lessons.json
  (long-term learnings).
- **One JSON file** — `decision-log.json` at project root. Schema:
  `{decisions: Decision[]}` with newest first (`unshift` not `push`).
- **Sanitize on write** — long strings truncated, null on empty
  whitespace. Don't let untrusted LLM output fill disk.

## LLM prompt injection block

When the agent boots for a new cycle, prepend this to the system prompt
(only if there are entries):

```
═══════════════════════════════════════════
 RECENT DECISIONS
═══════════════════════════════════════════
1. [SCREENER] DEPLOY ABC/XYZ | summary: Deployed 0.5 SOL | reason: High organic + low bot holders
2. [MANAGER] CLOSE ABC/XYZ | summary: Closed for trailing TP | reason: Drop 1.6% from peak 5%
3. [SCREENER] SKIP DEF/XYZ | summary: Skipped — high bot % | risks: 45% bot holders | rejected: DEF/XYZ

Refer back to these when explaining your current actions to the user
(e.g. "why did you deploy that pool?")
```

Show only the latest 6 (configurable). Newest first. Pipe-separated
risks/rejected. Strip the JSON object-ness — render as text.

## Sanitization reference

```js
function sanitize(value, maxLen = 280) {
  if (value == null) return null;
  return String(value).replace(/\s+/g, " ").trim().slice(0, maxLen) || null;
}

// Risks: 6 entries, each ≤ 140 chars
risks: Array.isArray(entry.risks)
  ? entry.risks.map(r => sanitize(r, 140)).filter(Boolean).slice(0, 6)
  : [],

// Rejected: 8 entries, each ≤ 180 chars
rejected: Array.isArray(entry.rejected)
  ? entry.rejected.map(r => sanitize(r, 180)).filter(Boolean).slice(0, 8)
  : [],
```

## When to append

Append at every agent action site. Common sites:
- After `closePosition` succeeds → log close
- After `deployPosition` succeeds → log deploy
- When screening rejects a candidate → log skip
- When LLM explicitly decides to HOLD → log note (optional but useful)

Don't append for tool calls that are pure reads (`get_my_positions`,
`get_pool_detail`) — those aren't decisions.

## When NOT to use this pattern

- If your agent has < 10 actions/day — a simple log file is enough
- If decisions are stateless and ephemeral (e.g. one-shot Q&A bot)
- If you need cryptographic non-repudiation (use a real audit log
  service instead)
- If prompt context window is the bottleneck (the 100-entry cap helps,
  but if every cycle reads all 100 and you have 200+ cycles/day, the
  inject cost adds up)

## Real example from meridian (2026-06-09)

Boss asked "kenapa kamu close pool itu?" after a trailing TP fire. The
agent loopped:
1. Read `decision-log.json` via `get_recent_decisions` tool
2. Found the close entry with reason "trailing_tp (peak 4.00% → 2.00%, drop ≥ 1.5%)"
3. Cross-referenced with the prior deploy decision (organic_score 0.9, fees 168 SOL)
4. Answered Boss in Bahasa Indonesia with full context

No external state, no log diving — just a structured query.
