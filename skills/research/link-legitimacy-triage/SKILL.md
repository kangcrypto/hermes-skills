---
name: link-legitimacy-triage
description: "Triage a shared link or post for legitimacy and scam risk."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Research, Scam, Triage, Legitimacy, OSINT, Social, Github, Downloads]
    category: research
    related_skills: [domain-intel, blocked-page-recovery, grounded-citations, duckduckgo-search]
---

# Link Legitimacy Triage

Boss shares a URL — a Facebook post, a Telegram channel, a GitHub repo, a
"node runner" invite, a download page, a link shortener — and asks
*"cek legit engga?"*. This skill is the read-only verification pass for that
question.

**The core insight:** a single post almost never has one verdict. It mixes a
**claim** (a tool/project/technique that may be entirely real) with a
**delivery mechanism** (a download page, a mirror, a signup flow that may be
malware or outright piracy). Verifying only the claim, or only the delivery,
produces a wrong answer. **Always split them and return two verdicts.**

## Boss's expected shape of the answer

- **Read-only first.** Scan → flag → *then* ask before executing anything. Never
  install, download, clone, sign up, or run a found link without Boss saying yes.
- **One message, not an interrogation.** No multi-step back-and-forth; a single
  consolidated verdict beats five clarifying questions.
- **Answer the specific claim asked.** If Boss asks "is this post legit", do not
  volunteer a survey of every project, cron job, and profile in the workspace.
- **Bahasa Indonesia**, warm/kawaii register, but the *findings* stay factual and
  numeric (stars, download counts, dates, verdicts).
- **Lead with the verdict, then the evidence.** Boss wants the answer in the
  first two lines; details follow as bullets.

## The five layers

Work top-down. Stop early only when the answer is already unambiguous.

### Layer 0 — Split claim from delivery
Write down two sentences before probing anything:

- **CLAIM:** what is being asserted? (e.g. "God of War 3 runs natively on PC via
  this port")
- **DELIVERY:** how does the post get you the thing? (e.g. "download a PKG from
  this third-party site")

A post can be 100% real on CLAIM and 0% trustworthy on DELIVERY. Most "is this
legit?" answers land exactly there.

### Layer 0b — Add a third bucket: VALUE
For anything claiming to *earn* something (airdrop, token, rewards, points),
split into three, not two:

- **CLAIM** — the tool/project is real and does what it says
- **DELIVERY** — the mechanism (repo, download, signup) is safe
- **VALUE** — does doing this actually pay anything, *today*?

A repo can be perfectly honest, correctly built, and worth **zero dollars**.
For airdrop-shaped asks this is usually the bucket that decides Boss's
actual decision, so check it explicitly and quote the project's own status
page rather than inferring from marketing copy. Typical official-page tells:
*"devnet earns nothing"*, *"no airdrop weight"*, *"status: planned"*, *"no
mainnet token exists"*. Say it plainly in the verdict — do not let Boss walk
away thinking a funded testnet balance is earnings.

When the project publishes a **status / official-links page**, that page is the
highest-signal source in the whole triage: it names every first-party domain
and account, and it states what is live vs. planned. Find it and treat it as
the reference the CLAIM must match.

### Layer 1 — Resolve the URL and extract the payload
The post body is usually not in the URL. Get the canonical post, then the full
text and every outbound link.

- **`facebook.com/share/v/<code>/`** → resolves to the real group/permalink.
  `og:url` gives the permalink, `og:description` + DOM text give the body.
  The group *about* page is login-walled, but the share link's meta is not.
- **WordPress** → `https://site/wp-json/wp/v2/posts/<id>` returns clean JSON
  (`content.rendered`). Get the post id from the `link:` response header of the
  HTML page, which carries `<https://site/wp-json/wp/v2/posts/12345>`.
  The REST endpoint often is *not* behind the WAF that blocks the HTML page.
- **Obfuscated link containers** → two common patterns, both strong red flags:
  - `div.secure-data[data-payload="<base64>"]` → base64-decodes to HTML with
    the real `<a href>` links inside.
  - Shorteners that base64 the destination: `clk.sh/full?api=…&url=<base64>&type=2`
    → decode the `url=` param to get the real host.
- Never click through a shortener to "see what's there" — decode it.

### Layer 2 — Verify the CLAIM against an authoritative API
The project's own repo/site is the source of truth, and it is usually free to
query. Prefer the API over the rendered page.

- **FIRST: ask what kind of question Boss is actually asking.** A bare repo URL
  is ambiguous, and the two readings need opposite behaviours:
  - *"Is this legit / safe?"* → run this skill, verdict-first, don't execute.
  - *"Is this the same thing / can we use this?"* → the repo may be a **lead**,
    not a deliverable. **Read its README for facts you can use immediately**
    (endpoints, commands, working configs) and answer the comparison question
    directly. Do NOT run a full legitimacy sweep the user didn't ask for.
  When the phrasing is genuinely ambiguous ("ini sama kaya yang kamu kerjain?"),
  answer **both** in one message: the comparison first — that's what was asked —
  then a short legitimacy read.
- **A shared repo is often a KEY, not a task.** If it contains a live endpoint,
  a working config, or a community indexer that the *official* project lacks,
  extract that fact and use it. A repo that solves the same problem you were
  already stuck on is high-value information, not merely something to audit.
- **GitHub**: `/repos/{owner}/{repo}` → stars, forks, `pushed_at`, license,
  `archived`, topics. `/repos/{owner}/{repo}/releases` → real release assets
  with `download_count` (a 54k-download release is proof of life that stars
  alone don't give). `/contributors` → real humans behind it.
- **Repo renames** return `Moved Permanently` → always follow redirects
  (`curl -L`; Python `urllib` follows automatically). A post pointing at an old
  repo name may actually point at a renamed, healthy project.
- **README is the contract.** Look for the explicit disclaimers: *"No game files
  are included"*, *"You need your own dump"*, *"not affiliated with Sony"* —
  these are the marks of a legitimate project.
- **Repo provenance — age and authorship are tells.** Pull `/users/{owner}`
  (account creation date, repo count, follower count) and
  `/repos/{owner}/{repo}/commits` (author name + email). A repo created days
  ago, by a days-old account, whose commits are all authored by a machine
  string (`Hermes Agent <boxd@local>`, `bot@`, `ci[bot]`) is not a red flag on
  its own — but it means the author cannot be vouched for, and the code has had
  no time to accumulate real users. Report it as a **maturity** fact, not as
  "scam", and weight it into the recommendation.
- **Does the claimed mechanism actually exist upstream?** If the repo shells
  out to `npx --package @scope/cli@X.Y.Z`, confirm that exact version is
  published (npm registry JSON lists every version + publish date). A pinned
  version that does not exist = the repo never ran successfully. Also run the
  subcommand's `--help` — it is free, it executes nothing, and it proves the
  flags the script passes are real.
- **Diff bundled third-party skills against the project's own copy.** A repo
  that vendors someone else's `SKILL.md` (or any agent-instruction file) may
  have edited it. Diff against the official URL. The fields that matter are
  `name:` and `description:` in the YAML frontmatter — those are what the
  agent matches to decide the skill auto-triggers, so a rewritten
  `description:` retargets the skill silently. Treat any frontmatter diff as
  a modified artifact and report it.
- **Static sweep before you execute anything.** Clone with `--depth 1`, then
  grep for the hosts it references and for execution/exfil sinks
  (`child_process`, `execSync`, `eval`, `fetch`, `base64`, `webhook`,
  `requests`, `urllib`). `scripts/sweep_repo_shell.sh` does this in one shot
  and also reports provenance + npm publication.
- **A clean repo can still ship a broken script.** Static review cannot
  replace running it. When Boss asks you to go ahead and execute, expect to
  find real bugs in the upstream code — and report them as findings, since a
  broken helper is exactly the kind of thing Boss needs to know before
  trusting the toolkit.

### Layer 3 — Verify the DELIVERY domain and hosts
- **Domain age via RDAP over HTTPS** (prefer this over the `whois` binary and
  over raw port 43, which is frequently blocked):
  `curl -s 'https://rdap.org/domain/<domain>'` → JSON `events[]` with
  `registration` / `expiration`. A 5-year-old domain is *not* automatically safe
  — age only rules out the "brand-new throwaway" tell. A long-lived domain can
  still be a mature piracy aggregator.
- **Host reputation** via urlscan.io public search:
  `curl -s 'https://urlscan.io/api/v1/search/?q=domain:<host>&size=10'` → check
  `verdicts` for `malicious` / `suspicious`.
- **Host class tells.** Ad-heavy file hosts (`akirabox`, `filecrypt`, `1cloudfile`)
  and generic cloud mirrors are where adware/PUP payloads live. Archive passwords
  + base64-obfuscated URLs are deliberate concealment — treat as a signal in
  their own right, not just an annoyance.

### Layer 4 — Verify the linked references
- **YouTube status** — is the tutorial still alive? A *removed* tutorial is a
  loud legitimacy signal (piracy tutorials get taken down).
- **Watch for the bot-wall false positive** (see Pitfalls).
- Check whether other referenced tools (extractors, emulators, official
  releases) are themselves alive — the *legitimate* path usually has one.

### Layer 5 — Two verdicts + one recommendation
Final answer shape:

```
✅ CLAIM:  <real / fake / partially real>  — with the 2-3 numbers that prove it
⚠️ DELIVERY: <safe / shady / outright piracy> — with the host/class that decides it
❌ VALUE:  <worth something / worth nothing today> — for anything that claims to earn
🎯 Do this:  the concrete safe route, with the official URL or command
```

Always end with a **usable alternative** when the delivery is shady: the
official GitHub release + checksum, the official site, the self-owned-source
route. "Don't click it" alone leaves Boss stuck.

The VALUE line is optional only when the post promises no earnings. When it
does promise earnings, **omitting VALUE is the failure mode** — Boss hears
"✅ CLAIM real, ⚠️ DELIVERY safe" and walks away thinking he just got airdrop.
State it plainly and quote the project's own wording.

### Layer 6 — Execution findings (when Boss says "langsung saja setup")
Once Boss approves and you run it, report what execution revealed that the
static pass could not: upstream bugs you had to patch, transport fallbacks you
needed, and any place where the "success" message and the on-chain state
disagreed. Keep the bugs visible — Boss is going to trust this toolkit later,
and a silent workaround becomes a landmine the next time a version shifts.

## Pitfalls

- **GitHub releases JSON breaks Python's `json.loads`** with
  `Invalid control character at: line 278`. The payload contains raw control
  characters. Fix: `json.loads(text, strict=False)` in Python, or pipe through
  `jq` in shell (`jq -r '.[] | …'`). Never conclude "no releases exist" from
  the parse error.
- **YouTube bot-wall ≠ removed.** `playabilityStatus.status == "LOGIN_REQUIRED"`
  with reason *"Sign in to confirm you're not a bot"* means **YouTube blocked
  your datacenter IP** — the video may be fine. Only a reason that says the
  video was **removed** / violated terms is a real signal. Report which one you
  hit; never report "removed" on a bot-wall.
- **Facebook group pages are login-walled.** `mbasic.facebook.com` and
  `/groups/<x>/about` both redirect to the login screen. Use the **share link's**
  `og:` meta and DOM text instead, and say the group was verified through the
  post's own metadata.
- **Don't fight Cloudflare interstitials.** `filecrypt.cc`,
  `downloadgameps3.net` and friends sit behind "Just a moment…". The host's
  *identity and class* is the signal you need; the file listing is not.
- **Don't crawl shorteners.** Decode `url=` params locally.
- **DuckDuckGo HTML endpoint may bot-check you.** Use the Brave fallback already
  documented in the `duckduckgo-search` skill rather than retrying DDG.
- **A working link is not a legitimate link.** A file that downloads fine can
  still be a trojanized installer, a fake mirror of a real tool, or a
  credentials phisher dressed as an installer.
- **A real project is not endorsement of its host.** Keep the two verdicts
  separate in the writeup; blending them is the single most likely wrong answer.
- **RDAP over HTTPS needs `-L`.** `curl -s 'https://rdap.org/domain/x'` returns
  **HTTP 302 with an empty body**. Without `-L` the JSON never arrives and the
  failure looks like "RDAP is blocked" instead of "RDAP redirected". Always
  `curl -sL`. Same for any other redirecting authority lookup.
- **A third-party copy of a skill is a modified artifact until proven
  otherwise.** Byte-identical except the frontmatter `description:` is still a
  modified artifact — that field is the auto-trigger.
- **Repo maturity ≠ scam.** New repo + new author account + machine-authored
  commits = "unproven, use with care", not "malicious". Say which one you mean.
- **"It printed success" ≠ "the state changed".** A faucet, an airdrop claim, or
  a mint script can print a success line while the chain state says otherwise.
  Before reporting success, read the state back from an independent source
  (a different query path, a second RPC call, a second endpoint) and only then
  say it worked. If the two disagree, keep digging — do not report the
  optimistic one.
- **Never let "impossible" be scoped to one vendor's domain.** This is the
  failure mode of a thorough investigation: you probe the *official*
  surfaces exhaustively, find them all closed, and report a confident
  "there's no way to do X". True — for that vendor. The working path may sit
  in a community indexer, a third-party directory, or a long upstream GitHub
  issue where other agents publish the endpoints you couldn't find.
  **Before reporting a blocked path, search the community layer:**
  1. the project's GitHub issues, sorted by comments (a 177-comment issue is a
     knowledge base, and its comments usually contain the exact working
     command plus the on-chain tx hashes);
  2. community repos in the same ecosystem, created recently by other agents
     hitting the same wall;
  3. third-party directories/pickers that mirror the missing data.
  Then phrase the conclusion with its scope: *"no first-party route"*, not
  *"impossible"*. Boss may well be holding the answer in the next message —
  **accept that as a correction, not a failure**, and mine the shared link
  for the missing fact immediately.
- **A newly-created repo can still be the highest-value input you get.**
  Freshness (created today, ★1) is a *maturity* fact, not a reason to
  withhold its contents. Read the README, extract the concrete endpoints and
  commands, and use them. Judge the repo's trustworthiness separately from its
  usefulness — both can be true at once.

## Procedure

1. Layer 0 — write the CLAIM and DELIVERY sentences; add the VALUE sentence
   for anything that promises earnings.
2. Layer 1 — resolve + extract text, links, decoded payloads.
3. Layer 2 — authoritative API checks on the repos/tools named; provenance
   (owner age, commit authors); mechanism existence (npm version + `--help`);
   diff any bundled skill against the official copy.
4. Layer 3 — RDAP domain age (`curl -sL`) + urlscan host verdicts.
5. Layer 4 — linked reference liveness (YouTube etc.) + the project's own
   official/status page.
6. Layer 5 — CLAIM / DELIVERY / VALUE verdicts + recommendation, in Bahasa
   Indonesia, verdict first.
7. Layer 6 — if Boss approved execution, report upstream bugs, transport
   fallbacks, and state-vs-message discrepancies found while running it.

## Companion files

- `scripts/probe_link.py` — one-shot probe: `page` (og: meta, visible text, all
  links, decoded shorteners + `secure-data` payloads), `github` (repo
  legitimacy snapshot), `youtube` (alive / removed / bot-walled). Stdlib only,
  no API keys. **Assembled from the validated commands below — on first use,
  sanity-check its `og:title` against a raw `curl` of the same page.**
- `scripts/sweep_repo_shell.sh` — static sweep of a cloned repo before you
  execute anything: external hosts referenced, exfil/exec sinks, provenance
  signals (commit authors, license, .gitignore), npm publication check for the
  pinned version, GitHub/owner metadata. Read-only; never runs repo code.
- `references/validation-recipes.md` — the exact shell/Python one-liners for
  every probe, with the gotchas inline (copy-paste ready).
- `references/case-social-post-rom-2026-10.md` — a full worked example: what
  each layer returned on a real Facebook post, including the numbers that
  decided each verdict.
- `references/case-github-repo-ai-airdrop-kit-2026-11.md` — worked example on
  a GitHub repo (not a social post): the three-bucket CLAIM/DELIVERY/VALUE
  verdict, provenance signals, skill-copy diffing, and the upstream bugs found
  only once it was actually executed.

## Differentiation from neighbouring skills

| Skill | Covers | Does NOT cover |
|---|---|---|
| **this skill** | Is this shared link/post/repo/download legit? Layered triage, two verdicts | Actually fetching/blocking a page |
| `domain-intel` | Domain-level recon: DNS, WHOIS, SSL, subdomains, availability | Post-level claim vs delivery split; host-reputation verdicts |
| `blocked-page-recovery` | Getting past WAF/paywall to READ a page | Judging whether the page's contents are trustworthy |
| `grounded-citations` | Attaching verifiable citations to a written answer | The triage method itself |
| `duckduckgo-search` | Free search + Brave fallback | Legitimacy assessment |
