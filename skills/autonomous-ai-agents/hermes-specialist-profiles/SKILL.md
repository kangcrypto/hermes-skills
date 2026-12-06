---
name: hermes-specialist-profiles
description: "Design, build, and operate Hermes Agent 'specialist' profiles — isolated Hermes instances (config, skills, memory, sessions all separate) that handle a single vertical of work (crypto analyst, anime editor, dev, etc.) on Boss Adam's VPS. Covers the full lifecycle: deciding when a specialist is worth the overhead, the post-clone ritual (SOUL.md, profile.yaml, MEMORY.md, reasoning_effort), the 3 routing patterns (delegate, kanban, direct tmux), the '1 gateway = 1 profile' constraint, and the security/memory-isolation properties. Triggers: 'bikin profile baru', 'specialist agent', 'agent company', 'profile untuk X', 'bikin profile crypto/anime/dev', 'pisahin kerja per profile', 'delegate ke specialist', 'multi-agent', 'agent profiles'."
version: 1.0.0
author: Hermes Agent (auto-generated for Boss Adam / fleaksead)
license: MIT
platforms: [linux, macos]
---

# Hermes Specialist Profiles

Hermes supports multiple independent **profiles** — each is a fully isolated Hermes instance with its own `~/.hermes/profiles/<name>/` directory containing `config.yaml`, `.env`, `SOUL.md`, `skills/`, `memory/`, `sessions/`, and `cron/`. This skill covers the **design + build + operate** workflow for creating specialist profiles that focus on one vertical of work, and routing requests to them from the default Telegram-bound profile.

## When to Use a Specialist Profile

Create a specialist when **all four** are true:

1. **Distinct vertical** — work doesn't overlap with default (e.g. crypto analysis vs. anime editing)
2. **Distinct skill set** — needs different tools (Meteora DLMM, FFmpeg, Claude for code, etc.)
3. **Distinct context** — separate memory space prevents token pollution (Boss's 141-skill default is too noisy for focused work)
4. **Repeated use** — Boss hits this vertical often enough to justify the overhead

**Skip a specialist** for one-off tasks. Just delegate to a subagent or do it inline.

## The 3 Routing Patterns (Pick One Per Specialist)

| Pattern | Tool/Command | Use when |
|---------|--------------|----------|
| **Delegate** | `delegate_task(goal=..., profile="X")` from default | Boss stays in Telegram chat, default routes intelligently |
| **Kanban** | `hermes kanban create ...` then worker profiles claim tasks | Long-running async work, multiple specialists in parallel |
| **Direct tmux** | `tmux new-session -d -s X -x 120 -y 40 '<profile-alias>'` | Boss wants hands-on control, or specialist needs full toolset + interactive session |

**Default recommendation for Boss Adam:** use **delegate** for everything initially. Add kanban later if a specialist saturates with cron/async work. Add direct tmux only when Boss explicitly asks.

## The "1 Gateway = 1 Profile" Constraint

Only **one profile can be bound to Telegram** at a time per gateway. A specialist cannot receive Telegram messages directly. To route Boss's chat to a specialist, use one of:

- **Delegate** (best): default profile stays on Telegram, transparently forwards to specialist
- **Second gateway**: install a second gateway process bound to the specialist (rarely needed; doubles resource use)
- **Sticky switch**: `hermes profile use X` (Telegram switches to specialist, but loses default context)

## Post-Clone Ritual (After `hermes profile create X --clone`)

`--clone` copies config + .env + SOUL.md from default. For a real specialist, **always complete these 4 steps** before first use:

1. **Rewrite `SOUL.md`** — define the specialist's persona, tone, response format, what Boss cares about for this vertical. Re-reading Boss's MEMORY.md first to embed relevant context (name, trading style, watchlist, etc.).
2. **Write `profile.yaml`** — `name`, `description` (used by kanban decomposer to route tasks), `tags`, `model_lock` (optional but recommended for stability), `created_by`, `version`.
3. **Write `memory/MEMORY.md`** — only loaded in main sessions, so safe for personal context. Include Boss's preferences specific to this vertical (watchlist, exit strategy, etc.) and known blockers.
4. **Bump `reasoning_effort` in `config.yaml`** — for analysis-heavy specialists (crypto, dev), set `reasoning_effort: high`. For latency-sensitive ones (alerts), keep `medium`.

**Then test with a ping:** `<profile-alias> chat -q "halo, identitas lo siapa dan apa yg lo bisa bantuin buat Boss Adam?"` to verify wiring (SOUL + MEMORY both load correctly).

## Cost / Resource Notes

- **Each profile = 1 Hermes process** if running. Idle profiles cost ~0 RAM.
- **VPS with 7.8GB RAM** can comfortably run 2-3 active profiles simultaneously.
- **Skills update globally** — `hermes skills update` syncs to all profiles.
- **Memory is per-profile** — never leaks across (security property, intentional).
- **Cron jobs are per-profile** — useful for specialists to have their own scheduled work (whale watch 1H, etc.).

## Files Touched (per specialist build)

```
~/.hermes/profiles/<name>/
├── SOUL.md               # persona + tone
├── profile.yaml          # metadata for kanban router
├── config.yaml           # model, toolsets, reasoning_effort
├── .env                  # API keys (clone from default unless different)
├── memory/
│   └── MEMORY.md         # main-session-only context
├── skills/               # usually clone from default
├── sessions/             # isolated state.db
└── cron/                 # isolated cron jobs
```

## Verified Recipe (worked end-to-end on Boss's VPS, 2026-06-12)

`hermes profile create crypto-expert-analyst --clone --description "..."` then the 4-step post-clone ritual. Wrapper alias auto-created at `/root/.local/bin/crypto-expert-analyst`. Ping test took 23s and confirmed SOUL + MEMORY loaded correctly.

## Verify State After Build

Always run **all three** to confirm the new profile is wired correctly:

```bash
# 1. Profile registered + wrapper alias present
hermes profile list                           # shows alias + model + gateway status
ls /root/.local/bin/<profile-alias>           # should exist as executable

# 2. Persona + memory load correctly
<profile-alias> chat -q "Identitas lo siapa dan apa yg lo bisa bantuin buat Boss Adam?"
#   → should reference the SOUL.md tone and MEMORY.md watchlist/style

# 3. Skills are inherited (no need to reinstall)
ls ~/.hermes/profiles/<name>/skills/browser/  # cloakbrowser, obscura etc. should be there
```

**Important:** because `--clone` copies the skills/ tree, every global skill
(CloakBrowser, agent-reach, etc.) is available to the new profile
**without reinstallation**. Boss asked "emang harus install ulang?" after the
build — the answer is no. The only exception is profiles created with
`--no-skills`, which deliberately skip the sync.

## Common Pitfalls

- **Don't skip SOUL.md rewrite** — cloned SOUL.md is the default generic persona, useless for a specialist.
- **Don't put personal context in SOUL.md** — only the persona/tone. Personal stuff goes in MEMORY.md (main-session-only).
- **Don't bind specialist to Telegram** — gateway limit. Use delegate instead.
- **Don't use `hermes profile use X` as a workaround** — it switches the default, doesn't add a second channel.
- **Don't create specialist for one-off task** — delegate_task is cheaper.
- **Test with the wrapper alias, not `hermes chat -p X`** — alias auto-points cwd and is shorter to type.
- **`execute_code` is BLOCKED when running in cron-mode profiles** — error: "execute_code runs arbitrary local Python (including subprocess calls that bypass shell-string approval checks). Cron jobs run without a user present to approve it." Pivot to `terminal` immediately. This is a settings-gated safety, not a bug — set `approvals.cron_mode: approve` if you really want it in cron, but for the specialist build/test flow just use terminal.
- **PEP 668 on this VPS blocks `pip install <pkg>` system-wide.** `uv pip install --system` also fails without `--break-system-packages`. Reliable pattern: `uv venv /tmp/xxx && uv pip install --python /tmp/xxx/bin/python <pkg>`, then `/tmp/xxx/bin/python script.py`. Don't waste 4-5 tool calls rediscovering this.

## Related Skills

- `hermes-agent` — bundled core skill with full CLI reference and concepts (read this first; this skill extends it)
- `hermes-llm-provider-config` — when specialist needs different LLM provider than default
- `agent-reach` — for fetching URLs Boss shares (instead of browser_navigate)
- `kanban-codex-lane` — when specialist is part of a multi-profile kanban board
- `solana-wallet-token-monitoring` — example downstream task a crypto specialist would run

## Example: Full Build (Crypto Specialist, validated)

```bash
# 1. Create + clone
hermes profile create crypto-expert-analyst --clone --description "Crypto analyst: HYPE/PATCHA, Meteora DLMM, whale alerts, TA"

# 2. Rewrite SOUL.md (persona, tone, response format, what Boss cares about)
# 3. Write profile.yaml (name, description, tags, model_lock)
# 4. Write memory/MEMORY.md (Boss name, trading style, watchlist, known blockers)
# 5. Bump reasoning_effort: high in config.yaml
# 6. Test
crypto-expert-analyst chat -q "halo, identitas lo siapa?"
```

Then route from default: `delegate_task(goal="cek HYPE", profile="crypto-expert-analyst")`.

## FAQ (Boss's questions, captured for next session)

### "Maksudnya 1 gateway = 1 profile itu gimana?"

The messaging gateway is the process that ties one platform (Telegram,
Discord, etc.) to **one** profile. A second specialist cannot receive
messages on the same bot/account.

Three workarounds:
1. **Delegate** (default answer): Telegram stays on default, default
   transparently forwards to specialist via `delegate_task(..., profile=X)`.
   Boss keeps the natural chat UX.
2. **Second gateway** (rare): install a second gateway process bound to
   the specialist. Needs a separate Telegram bot token. Doubles the
   resource use — only do this if Boss actually wants two distinct
   Telegram bots to talk to two different profiles.
3. **Sticky switch**: `hermes profile use X` rebinds the existing
   Telegram to the specialist, but kills the default's chat access.
   Don't use this as a workaround for "Boss wants specialist to receive
   messages" — it just swaps, it doesn't add capacity.

### "Emang kalo beda profile gitu harus install [skill] juga?"

No. `hermes profile create X --clone` copies the entire `skills/` tree
from default. Every globally-installed skill (CloakBrowser, agent-reach,
all 141 in default) is inherited automatically. Verify with `ls
~/.hermes/profiles/X/skills/<category>/`. Only profiles created with
`--no-skills` skip this.

### "Stop dong alert $HYPE nya" (pause a cron job)

```bash
cronjob action="list"            # find job_id (never guess — pattern: d61d8e714848)
cronjob action="pause" job_id=<id>    # job stays defined, just stops ticking
# or
cronjob action="remove" job_id=<id>   # deletes entirely
```

Pause keeps the script + state file so you can `action="resume"` later.
Remove is permanent. For a multi-day pause (Boss going on holiday) prefer
pause over remove — re-creating requires rebuilding the script + state.
