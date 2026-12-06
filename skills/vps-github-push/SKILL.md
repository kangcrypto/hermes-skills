---
name: vps-github-push
description: "Use when pushing to GitHub from this VPS. Covers token locations, the classic-PAT-vs-fine-grained pitfall, and the exact 401-vs-403 diagnosis."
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
