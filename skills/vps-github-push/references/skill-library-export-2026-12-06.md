# Skill library export — verified run (2026-12-06)

Repo: **kangcrypto/hermes-skills** (public, MIT, branch `main`)
Deliverable: 188 skills, 996 files, ~17 MB, + non-destructive `install.sh`.

## What was actually done

1. **Inventory across 3 profiles** — default (86) + crypto-expert-analyst (161)
   + japanese-sensei (177) → **188 unique** after merge. Skipping the profiles
   would have dropped ~2/3 of the library.
2. **Merge precedence: default wins.** The default profile is the live one —
   it carried a reference file written hours earlier (the FLOP cron
   anti-spam notes). Profile copies only filled paths the default lacked.
   Verified by hash after merge.
3. **Bundled vs custom** — `.bundled_manifest` lists 82 shipped skills, but
   4 of them had *locally modified* SKILL.md (md5 ≠ manifest hash) → those
   were exported too.
4. **Validation** — 188/188 frontmatter valid, 0 duplicate skill names,
   secret scan clean (only `ghp_xx...xxxx` placeholders), 12.5 MB total,
   no file >50 MB.
5. **Installer** — `install.sh` with `--force` / `--dry-run` / `--to DIR`,
   default = skip existing. Tested with the 5-case matrix:
   fresh → 188 installed; second run → 188 skipped / 0 installed.
6. **Public clone proof** — anonymous `git clone --depth 1` → 188 SKILL.md;
   running the installer *from the clone* → 188 installed. This is the only
   test that proves the repo is genuinely public and the installer works on
   a clean machine.

## Numbers worth reusing

| Item | Value |
|---|--:|
| Skills | 188 |
| Categories | 33 |
| Files (working tree) | 996 |
| Size | ~17 MB |
| Tarball (`tar.gz`, no `.git`) | 4.57 MB |
| Git tree entries on GitHub | 1380 |

## Merge precedence code

```python
candidates[rel].append((prio, label, path))   # prio 0 = default profile
candidates[rel].sort(key=lambda x: x[0])
winner = candidates[rel][0]
```

## Installer shape

```bash
./install.sh              # safe: skip skills that already exist
./install.sh --force      # overwrite
./install.sh --dry-run    # preview
./install.sh --to DIR     # custom target
```

A skill = any directory containing `SKILL.md`. The installer copies the whole
skill directory (SKILL.md + `references/` + `scripts/` + `templates/` +
`assets/`), not just the markdown.

## Security checklist before publishing

- [ ] No real secrets (distinguish `ghp_xx...xxxx` placeholders from real
      40-char tokens by pattern length)
- [ ] `.gitignore` covers `.env`, `.env.*`, `*.local`, `__pycache__/`, `tmp/`
- [ ] `LICENSE` present (MIT)
- [ ] `README.md` with per-category index + exact clone/install commands
- [ ] PAT scrubbed from the remote URL — `grep -c "ghp_" .git/config` → 0
- [ ] Anonymous clone verified to work

## Pitfalls hit this run

1. **Profiles are easy to miss** — the default profile alone holds only 86 of
   188 skills.
2. **Merge direction matters** — letting a profile win over the default
   overwrote a freshly-written reference file. Verify with hashes.
3. **A name in `.bundled_manifest` does not mean the local copy is
   unmodified** — check the md5 before deciding to skip it.
4. **`git ls-remote` on a public repo is not an auth test** — it succeeds
   anonymously. See the `vps-github-push` SKILL.md.
5. **Long `curl` chains in one terminal call get cancelled wholesale** by the
   approval timeout — the HF API calls for 6 repos ran twice before being
   split into one call per repo.
