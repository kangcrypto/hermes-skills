# Changelog Summarization Pipeline

`hermes-agent` upstream does **not** ship a `CHANGELOG.md`. The version displayed by `hermes --version` (e.g. `v0.17.0 (2026.6.19)`) is **derived** from `git describe` against the latest release tag — it is not a real git ref you can `git log` against.

The only authoritative source of "what changed" is `git log <last-real-tag>..HEAD`. This file is the exact pipeline to extract a Boss-friendly summary from a large commit log.

## Step 0 — Find the real "last release" tag

```bash
cd /root/.hermes/hermes-agent
git describe --tags --abbrev=0 HEAD
# → v2026.6.19

git tag --sort=-creatordate | head -5
# → v2026.6.19
# → backup/precopystrip-20260616-2058
# → backup/opentui-prestrip-20260616-1950
# → v2026.6.5
# → v2026.5.29.2
```

`git describe --tags --abbrev=0` skips backup/working tags and returns the real release tag. If you skip this and use the displayed version (e.g. `v0.17.0`), git will return `fatal: unknown revision`.

## Step 1 — Total commits

```bash
LAST=$(git describe --tags --abbrev=0 HEAD)
git log --oneline $LAST..HEAD --no-merges | wc -l
# → 431
```

## Step 2 — Count by conventional-commit type

The most useful single summary. Shows what kind of work landed (features, bug fixes, refactors, etc.).

```bash
git log $LAST..HEAD --no-merges --pretty=format:'%s' \
  | grep -oE '^[a-f0-9]+ (feat|fix|chore|docs|refactor|perf|test|build|ci|style|revert|security)\b' \
  | awk '{print $2}' | sort | uniq -c | sort -rn
```

Sample output for a 431-commit upgrade:

```
   227 fix
    46 feat
    39 docs
    26 chore
    25 test
    11 refactor
     5 style
     1 revert
```

**Reading the result:** `227 fix` for 431 commits means ~53% of the work was bug fixes. That's a "stability upgrade" not a "feature upgrade" — frame it that way to Boss.

## Step 3 — Top 20 commit subjects (latest first)

```bash
git log $LAST..HEAD --no-merges --pretty=format:'%s' | head -20
```

Sample output:

```
revert(cron): return cron job storage to per-profile (reverts #32117 + #50993) (#51116)
style(desktop): soften inline code and expanded tool chrome
fix(desktop): toggle preview rail and open in browser
feat(desktop): detect tool previews into composer status stack
fix(desktop): stop auto-opening tool previews
feat(memory): Honcho OAuth connect — desktop and CLI flows + token refresh (#44335)
feat(desktop): add timeline rail for long chat threads
fix(agent): shrink anthropic-native image history
fix(desktop): avoid stack overflow on embedded image replay
fix(computer-use): set stdin=DEVNULL on cua-driver subprocess calls
feat(computer-use): make the preflight cross-platform (win/linux)
fix(computer-use): vision capture returns an image on cua-driver >=0.5.x
feat(computer-use): surface macOS permission preflight in the desktop
feat(background-review): aux-model selector for the self-improvement review (#49252)
fix(cron): scope job execution to its owning profile (#32091 follow-up) (#50993)
fix(file_tools): resolve tilde using profile home for file operations (#48552)
fix(gateway): redact credentials from TUI approval prompts (#48456)
fix(memory): honor configured char limits in the no-agent on-disk store
fix(memory): apply /memory approve against a fresh store when no live agent
fix(security): deny root-level credential stores in media delivery
```

**Reading the result:** Scan for `feat` lines — those are user-visible features. Read the parenthetical area first (`desktop`, `gateway`, `cron`, `cli`) — if the area is irrelevant to Boss (e.g. `desktop` when Boss uses Telegram), skip the details.

## Step 4 — Count by area (parenthetical prefix)

```bash
# By feat area
git log $LAST..HEAD --no-merges --pretty=format:'%s' \
  | grep -E '^feat' | grep -oE '^feat\([^)]+\)' | sort | uniq -c | sort -rn | head -20

# By fix area
git log $LAST..HEAD --no-merges --pretty=format:'%s' \
  | grep -E '^fix' | grep -oE '^fix\([^)]+\)' | sort | uniq -c | sort -rn | head -20
```

Sample `feat` output:

```
   8 feat(desktop)
   5 feat(cli)
   3 feat(computer-use)
   2 feat(relay)
   2 feat(mem0)
   2 feat(goals)
   2 feat(gateway)
   2 feat(dashboard)
   2 feat(computer_use)
   1 feat(titles)
   1 feat(teams)
   1 feat(skills)
   1 feat(setup)
   1 feat(security)
   1 feat(providers)
   1 feat(process)
   1 feat(plugins)
   1 feat(optional-skills/creative-ideation)
   1 feat(memory)
   1 feat(kanban)
```

**Reading the result:** This is the breakdown Boss cares about. Group adjacent areas into Boss-language categories:
- `feat(desktop)` + `feat(dashboard)` + desktop fixes → "Desktop app" (skip if Boss uses Telegram)
- `feat(cli)` + `cli` fixes → "CLI improvements"
- `feat(gateway)` + `gateway` fixes + `fix(telegram)` + `fix(discord)` etc. → "Gateway / platform stability"
- `feat(goals)` → "/goal command"
- `feat(memory)` + `fix(memory)` → "Memory backend"

## Step 5 — Full list of `feat` commits (for "what's new")

```bash
git log $LAST..HEAD --no-merges --pretty=format:'%s' | grep -E '^feat'
```

~50 lines. Scan this to identify the 3-5 features Boss will actually notice, then write a 1-line Boss-language description for each.

## How to present to Boss

Don't show the raw git log. Reorganize into:

1. **"Yang impactful buat daily workflow"** — 3-5 items Boss will notice, with concrete use cases
2. **"Bug fixes yang Boss mungkin notice"** — group by area Boss uses (Telegram, gateway, cron, security)
3. **"Yang Boss mungkin tertarik"** — features that don't affect current workflow but could be useful
4. **"Infra/Build"** — config migration, web UI rebuild, skill manifest changes (terse)

End with "**Mau saya demo salah satunya?**" — Boss picks and you show it.

## Pitfall: Merge commits inflate the count

`git log` without `--no-merges` includes merge commits, which have the merge title but no useful body. Always pass `--no-merges` for the summary commands.

```bash
# Wrong: counts include ~50 merge commits, mostly empty
git log $LAST..HEAD --pretty=format:'%s' | grep -oE '^[a-f0-9]+ feat' | wc -l
# → 60

# Right: feat only
git log $LAST..HEAD --no-merges --pretty=format:'%s' | grep -oE '^[a-f0-9]+ feat' | wc -l
# → 46
```

## Pitfall: backup/ tags confuse `git describe`

If the repo has any tags matching `backup/*` (e.g. from a pre-strip-backup), `git describe --tags` returns them as candidates. Always use `--abbrev=0` to get the most recent *reachable* tag, then `git tag --sort=-creatordate` to see all tags and pick the release-style one manually if needed.

```bash
# If --abbrev=0 picks a backup tag, fall back to:
git tag --sort=-creatordate | grep -E '^v[0-9]' | head -3
# → v2026.6.19
# → v2026.6.5
# → v2026.5.29.2
```
