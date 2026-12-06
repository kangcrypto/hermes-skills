#!/usr/bin/env bash
# sweep_repo_shell.sh — static triage sweep of a cloned GitHub repo.
#
# Usage:
#   sweep_repo_shell.sh /path/to/cloned-repo [owner/repo]
#
# Answers four questions WITHOUT executing any of the repo's code:
#   1. Which external hosts does it talk to?   (are they all first-party?)
#   2. Does it contain exfiltration sinks?     (child_process, remote fetch, webhooks)
#   3. Was it machine-authored?                (commit author strings, license, age)
#   4. Does the claimed mechanism exist?       (npm package + version actually published)
#
# Read-only. Clones with --depth 1, greps, and queries public APIs.
# Never runs the repo's scripts, never installs its dependencies.
#
# Validated 2026-11-24 against onlyjepe/flop-airdrop-kit.

set -uo pipefail

REPO_DIR="${1:-.}"
REPO_SLUG="${2:-}"
WHITELIST=()   # fill in the first-party hosts you independently verified

hr() { printf '\n=== %s ===\n' "$1"; }

hr "0. Target"
echo "dir  : $(cd "$REPO_DIR" 2>/dev/null && pwd || echo "$REPO_DIR")"
echo "slug : ${REPO_SLUG:-<not given>}"

# ---------------------------------------------------------------------------
hr "1. External hosts referenced (code + docs)"
# Strip paths and query strings so only the host survives, then tally.
grep -rhoE "https?://[a-zA-Z0-9._~:/?#@!$&'()*+,;=%-]+" \
  "$REPO_DIR" \
  --include="*.cjs" --include="*.js" --include="*.mjs" --include="*.ts" \
  --include="*.py" --include="*.sh" --include="*.md" --include="*.json" \
  --include="*.yaml" --include="*.yml" --include="*.toml" 2>/dev/null \
  | sed -E 's#(https?://[^/]+).*#\1#' \
  | sort | uniq -c | sort -rn

cat <<'EOF'
Read the list against your independently-verified first-party host list.
Hosts you cannot place on the official links page are the finding — name them.

EOF

# ---------------------------------------------------------------------------
hr "2. Exfiltration / execution sinks"
grep -rniE \
  "curl |wget |base64|child_process|execSync|spawn\(|eval\(|new Function|fetch\(|axios|XMLHttpRequest|requests\.|urllib|webhook|telegram|discord\.com|api\.telegram|process\.env\.[A-Z_]*(TOKEN|KEY|SECRET)" \
  "$REPO_DIR" \
  --include="*.cjs" --include="*.js" --include="*.mjs" --include="*.ts" \
  --include="*.py" --include="*.sh" 2>/dev/null | head -60
echo "(end of sink scan — empty output means no hits in the scanned extensions)"

# ---------------------------------------------------------------------------
hr "3. Provenance signals"
if [ -d "$REPO_DIR/.git" ]; then
  echo "-- commit authors --"
  git -C "$REPO_DIR" log --pretty='%ad | %an <%ae> | %s' --date=iso -n 20 2>/dev/null
  echo
  echo "-- author strings that indicate machine authorship --"
  git -C "$REPO_DIR" log --pretty='%an <%ae>' 2>/dev/null | sort -u \
    | grep -iE "bot|agent|ci\[|bot\[|hermes|chatgpt|claude|copilot|gpt|assistant|noreply" || echo "(none matched)"
  echo
  echo "-- commits / first commit --"
  echo "commits: $(git -C "$REPO_DIR" rev-list --count HEAD 2>/dev/null)"
  git -C "$REPO_DIR" log --reverse --pretty='first commit: %ad | %an' --date=iso 2>/dev/null | head -1
else
  echo "(not a git checkout — skipping git signals)"
fi

echo "-- license file --"
ls "$REPO_DIR" 2>/dev/null | grep -iE '^(licen[cs]e|copying)' || echo "NO LICENSE FILE"

echo "-- .gitignore (secrets should be excluded) --"
[ -f "$REPO_DIR/.gitignore" ] && cat "$REPO_DIR/.gitignore" || echo "(no .gitignore)"

# ---------------------------------------------------------------------------
hr "4. Claimed mechanism exists upstream?"
# Pass the npm package name as $3 if the repo shells out to npx.
NPM_PKG="${3:-}"
if [ -n "$NPM_PKG" ]; then
  ENCODED=$(printf '%s' "$NPM_PKG" | sed 's#/#%2F#')
  echo "-- npm registry: $NPM_PKG --"
  curl -s --max-time 25 "https://registry.npmjs.org/${ENCODED}" -o /tmp/_npm_pkg.json 2>/dev/null
  python3 - <<'PY' 2>/dev/null || echo "(could not parse registry payload)"
import json
d = json.load(open('/tmp/_npm_pkg.json'))
print('latest      :', d.get('dist-tags', {}).get('latest'))
vs = list(d.get('versions', {}).keys())
print('all versions:', vs)
t = d.get('time', {})
for v in vs:
    print('  ', v, t.get(v))
# does the version the repo pins actually exist?
import re, pathlib, sys
print('NOTE: check the repo-pinned version against the list above.')
PY
else
  echo "(no npm package given — pass it as $3 to check publication)"
fi

# ---------------------------------------------------------------------------
hr "5. GitHub repo metadata"
if [ -n "$REPO_SLUG" ]; then
  curl -sL --max-time 25 "https://api.github.com/repos/${REPO_SLUG}" -o /tmp/_gh.json 2>/dev/null
  python3 - <<'PY' 2>/dev/null || echo "(could not parse GitHub payload)"
import json
d = json.load(open('/tmp/_gh.json'))
for k in ('full_name','created_at','updated_at','pushed_at','stargazers_count',
          'forks_count','open_issues_count','archived','size'):
    print(f'{k:18}=', d.get(k))
print(f'{"license":18}=', (d.get('license') or {}).get('spdx_id'))
print(f'{"owner":18}=', (d.get('owner') or {}).get('login'),
      '| created', (d.get('owner') or {}).get('created_at'))
PY
  echo "-- owner account --"
  curl -sL --max-time 25 "https://api.github.com/users/${REPO_SLUG%%/*}" -o /tmp/_ghu.json 2>/dev/null
  python3 - <<'PY' 2>/dev/null || echo "(could not parse owner payload)"
import json
d = json.load(open('/tmp/_ghu.json'))
for k in ('login','name','bio','company','location','twitter_username',
          'created_at','public_repos','followers','following'):
    print(f'{k:18}=', d.get(k))
PY
fi

hr "6. Diff bundled skills against the project's official copy"
cat <<'EOF'
If the repo bundles a SKILL.md that also exists on the project's own site,
diff them. A changed `description:` line in the YAML frontmatter silently
changes WHICH TASKS the skill auto-triggers on — that is the whole trigger
mechanism, and it is the field worth checking first.

  curl -s -o /tmp/official.md 'https://<project>/skills/<name>/SKILL.md'
  diff /tmp/official.md <repo>/skills/<name>/SKILL.md

EOF
