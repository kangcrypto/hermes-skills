---
name: vps-github-push
description: "Use when pushing to GitHub from this VPS, or exporting a skill library for cloning elsewhere. Token locations, classic-PAT pitfall, 401-vs-403 diagnosis, and the non-destructive installer workflow."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [GitHub, VPS, Git, Push, PAT, Token, Troubleshooting]
---

# VPS GitHub Push

Push repos from this VPS to GitHub without losing an afternoon to 401s.

## Where the credentials live

| Location | What |
|:--|:--|
| `/root/JPN TOKEN/token github.txt` | Active classic PAT (`ghp_*`), mode 0600. **Primary.** |
| `git remote -v` of existing repos | Older tokens, sometimes embedded in the URL |
| `~/.git-credentials`, `~/.netrc`, `gh auth` | Usually absent on this box — do not assume |

SSH is **not** set up: `ssh -T git@github.com` → `Permission denied (publickey)`.
Always use HTTPS + PAT.

## THE pitfall: classic PAT vs fine-grained

**Use a classic PAT (`ghp_*`).** Fine-grained PATs (`github_pat_*`) authenticate
fine for reads but frequently fail with 403 on push from a fresh shell — the
per-repo permission set and the `workflow` scope are easy to miss.

Classic PAT scopes needed: **`repo`** (+ `workflow` if the repo carries
`.github/workflows/`).

Verify the token before doing anything else:

```bash
TOKEN=$(cat "/root/JPN TOKEN/token github.txt")
curl -sS -H "Authorization: Bearer $TOKEN" https://api.github.com/user | python3 -m json.tool | head -20
```

Look at `X-OAuth-Scopes` to confirm `repo` is granted:

```bash
curl -sSI -H "Authorization: Bearer $TOKEN" https://api.github.com/user | grep -i oauth-scopes
```

## Diagnosing 401 vs 403 — don't trust `git ls-remote`

**`git ls-remote` on a PUBLIC repo succeeds even with a dead token** (anonymous
read). It is NOT a credential test. Verified on this box: a masked/expired token
still returned `rc=0` against a public repo.

Real credential tests, in order of strength:

1. **API `GET /user`** — definitive. 401 = token invalid/expired/revoked.
2. **`git push --dry-run` to a repo you own** — definitive for write access.
   A dead token fails with:
   `fatal: could not read Password for 'https://***@github.com'`
3. `ls-remote` on a PRIVATE repo — only meaningful if the repo is private.

## The 401-trap: `Bearer` vs `token`

For the REST API, `Authorization: Bearer <PAT>` works on current GitHub, but if
you get 401 with a token you *know* is good, retry with the older scheme:

```bash
-H "Authorization: token $TOKEN"     # older scheme
-H "Authorization: Bearer $TOKEN"    # current scheme
```

A masked token file (e.g. the file literally contains `ghp_58...OOaW`) is
**not** a token — it was redacted when saved. 401 is expected. Ask the user for a
fresh one rather than debugging the file.

## Creating the repo (API, without gh CLI)

`gh` is not installed. Use the REST API:

```bash
TOKEN=$(cat "/root/JPN TOKEN/token github.txt")
curl -sS -X POST https://api.github.com/user/repos \
  -H "Authorization: Bearer $TOKEN" \
  -H "Accept: application/vnd.github+json" \
  -d '{"name":"my-repo","description":"...","private":false,"auto_init":false}'
```

## Push, then scrub the token from git config

Embedding the token in the remote URL makes `git remote -v` leak it into any
log, screenshot, or `git config` dump:

```bash
git remote add origin "https://$TOKEN@github.com/user/repo.git"
git push -u origin main
# scrub it back out immediately:
git remote set-url origin "https://github.com/user/repo.git"
```

Verify no leak survived:

```bash
grep -c "ghp_" .git/config     # must print 0
```

## Packaging a skill library for GitHub (the "export my skills" request)

When the user asks to "upload all your skills so I can clone them elsewhere"
(Hermes Desktop, another machine, a teammate), the deliverable is a **git repo
with a non-destructive installer** — not a tarball dump.

### 1. Inventory across ALL profiles, not just the default

Skills live in the default profile *and* in per-profile directories:

```bash
find /root/.hermes/skills /root/.hermes/profiles/*/skills \
  -name SKILL.md -not -path "*/.archive/*" -not -path "*/.curator_backups/*" \
  -not -path "*/.hub/*" | wc -l
```

The profiles hold skills the default profile lacks (measured: default 86,
crypto-expert-analyst 161, japanese-sensei 177 — 188 unique after merge).
**Skipping the profiles silently drops a third of the library.**

### 2. Merge with a deliberate precedence

Default profile wins on path collisions — it is the live one carrying the
user's edits (e.g. a reference file written hours earlier). Profile copies
only fill in paths the default lacks. Implement as: collect candidates per
relative path, sort by precedence, take the first.

```python
candidates[rel].append((prio, label, path))   # prio 0 = default
candidates[rel].sort(key=lambda x: x[0])
winner = candidates[rel][0]
```

⚠️ Getting this backwards (profile wins) silently overwrites the user's live
work with a staler copy. Verify after the merge that a file you just wrote
still has your content — compare hashes against the source tree.

### 3. Separate "bundled" from "custom" — but VERIFY, don't assume

`~/.hermes/skills/.bundled_manifest` lists skills that ship with Hermes
(`name:md5hash`). A name in the manifest does **not** mean the local copy is
identical — the user may have edited it. Compare the local md5 against the
manifest hash; if they differ, the local version still needs exporting.

```python
import hashlib
local = hashlib.md5(open(p,'rb').read()).hexdigest()
if local != manifest.get(name):
    export_it()   # locally modified -> export
```

### 4. Validate before publishing

| Check | Command / method |
|:--|:--|
| Frontmatter present | regex `^---\n(.*?)\n---\n` per SKILL.md |
| `name:` + `description:` present | both required for the skill to load |
| Duplicate names across dirs | would collide on import — must be 0 |
| Secrets | scan for `gh[pousr]_…`, `sk-…`, `AKIA…`, `BEGIN PRIVATE KEY`, `xox[baprs]-…` |
| Repo size | `du` — GitHub rejects files >100 MB; use LFS |

**Placeholders are fine.** `ghp_xx...xxxx` in a doc example is not a leak;
`ghp_<36 real chars>` is. Distinguish by pattern length before reporting a hit.

### 5. Installer must be non-destructive by default

Users have their own local edits. Default = skip what exists; `--force`
overwrites; `--dry-run` previews; `--to DIR` targets a custom path.

**Test it with a 5-case matrix** before publishing (same discipline as the
cron watchdog): fresh install → N installed; second run → N skipped, 0
installed; `--force` → N overwritten; `--dry-run` → 0 changes; `--to DIR` →
lands in the custom dir.

### 6. Verify the PUBLIC clone end-to-end

The strongest possible proof, and it catches mistakes no local test will:

```bash
git clone --depth 1 https://github.com/<user>/<repo>.git /tmp/clone-test
bash /tmp/clone-test/install.sh --to /tmp/clone-install
find /tmp/clone-install -name SKILL.md | wc -l     # must equal N
```

Clone **anonymously** (no token) to prove the repo is genuinely public and
readable by the user's other machine.

### 7. Repo hygiene

- `.gitignore`: `.env`, `.env.*`, `*.local`, `__pycache__/`, `tmp/`
- `LICENSE` (MIT) + a `README.md` with a per-category index and the exact
  clone+install commands
- A tarball alongside (`tar.gz`) as a fallback for users who can't use git
- **Never** commit the PAT — scrub it from the remote URL after pushing and
  verify with `grep -c "ghp_" .git/config` (must be 0)

### 8. Report to the user with proof, not adjectives

State the counts (skills, files, MB), the validation results table
(✓/✗ per check), the public clone URL, and the exact clone+install commands.
Say plainly which checks passed rather than "everything looks good".

## Pitfalls

1. **Never treat `ls-remote` on a public repo as an auth test** — it passes
   anonymously.
2. **Never commit the token.** `.gitignore` must cover `.env`, `*.local`.
3. **Always scrub the token out of the remote URL** after pushing.
4. **`git push` needs `git config user.name` / `user.email`** set, else the
   commit fails before the push.
5. **A repo that does not exist yet gives `fatal: 'origin' does not appear to be
   a git repository`** — that is a missing-repo error, not an auth error. Don't
   misdiagnose it as a bad token.
6. **Check disk before big pushes** — a 100 MB file breaks GitHub; use
   `git lfs` for those.

## Verified on this box (2026-12-06)

Repo `kangcrypto/hermes-skills` created and pushed: 188 skills, 1380 tree
entries, anonymous clone verified, installer run from the clone installed all
188. Token scopes `repo, workflow`.
