---
name: crypto-challenge-audit
description: "Analyze a published crypto challenge / CTF / bounty repo (FHE, ZK, custom encryption, signing) to assess breakability and identify attack surface. Triggers: Boss pastes a GitHub link to a challenge with prize money attached and asks 'ini apa?', 'gimana attack-nya?', 'bisa dipecahkan?', 'mau coba break', 'ada bounty crypto', 'CTF challenge', 'wallet challenge', 'mnemonic challenge', 'claim 500k XXX'. Output: ranked attack vectors, known fix history from git log, and verdict on whether the challenge is realistically breakable with the published artifacts only."
category: research
tags: [crypto, ctfs, cryptography, challenge, audit, bounty, fhe, homomorphic, lpn, ctf, security-research]
metadata:
  hermes:
    tags: [crypto, ctfs, cryptography, challenge, audit, bounty, fhe, homomorphic, lpn, ctf, security-research]
    related: [crypto-protocol-due-diligence, web-research-workflow, code-review, github-repo-management, codebase-inspection]
---

# Crypto Challenge Audit

The class of task: **Boss pastes a GitHub URL for a crypto challenge / CTF / bounty repo that promises money (e.g. "claim 500K OCT if you decrypt this seed"), and wants to know what's the attack surface.** This skill is the standard playbook for going from "what is this challenge" to "realistic attack paths and verdict on breakability".

Distinct from `crypto-protocol-due-diligence` (which evaluates investment in a DeFi protocol) and `web-research-workflow` (which describes an entity in 1 page). Here the entity is **a working cryptography system** and the deliverable is **an attack-surface map + verdict on breakability**.

## When to Use

Trigger when Boss asks any of:
- "ini apa?" / "gimana attack-nya?" / "bisa dipecahkan?" / "ada celah?"
- "mau coba break [challenge X]" / "claim bounty crypto"
- Pastes a GitHub link with words like "challenge", "bounty", "reward", "mnemonic", "wallet", "seed.ct"
- Shares a cryptography-related repo and asks for an audit

Don't use for:
- General DeFi protocol evaluation → `crypto-protocol-due-diligence`
- "What is entity X" entity research → `web-research-workflow`
- Generic code review on Boss's own code → `code-review`
- Building/prototyping a new crypto system → `spike`

## The 8-Layer Audit Stack

Run layers **in parallel where possible** where independent. Stop and report when each tier is exhausted; don't grind. Layers 1-6 are core; Layer 8 (external intel) is cheap and high-signal so do it first; Layer 7 (byte-by-byte refactor audit) is for deep-dive when prize justifies.

### Layer 1 — Surface the challenge's own description (3 min)

The challenge README + manifest + params.json are the canonical source.

```bash
curl -sL https://raw.githubusercontent.com/<owner>/<repo>/<branch>/README.md
curl -sL https://api.github.com/repos/<owner>/<repo> | \
  jq '{created: .created_at, pushed: .pushed_at, stars: .stargazers_count,
       forks: .forks_count, size_kb: .size, language: .language, license: .license.spdx_id,
       default_branch: .default_branch}'
```

What to capture:
- **Prize amount + wallet address** (the funded wallet, not yours)
- **Plaintext/ciphertext structure** (file names, sizes, manifest fields)
- **Winning condition** (e.g. "recover mnemonic and submit tx before challenge withdrawn")
- **Pinned dependency versions** (commit SHAs of crypto libraries)

**Red flag:** Challenge is <24h old AND has zero commits beyond initial → likely a low-effort copy of someone else's challenge.

### Layer 2 — Clone the challenge AND the underlying crypto library (5 min)

The challenge is usually a thin wrapper around a published crypto library. **Pin the exact commit** the challenge uses (often in `manifest.json` or `pvac_commit.txt`):

```bash
mkdir -p /root/<challenge-name> && cd /root/<challenge-name>
git clone https://github.com/<owner>/<challenge>.git
cd <challenge>
ls -la
find . -type f \( -name '*.cpp' -o -name '*.hpp' -o -name '*.h' -o -name '*.py' -o -name '*.rs' \)

# Then clone the crypto library at the EXACT pinned commit
cd ..
git clone https://github.com/<owner>/<crypto-lib>.git
cd <crypto-lib>
git checkout <pinned-commit-sha>  # DETACHED — important
git log --oneline -50
```

**Always clone the crypto library at the pinned commit.** The challenge source is a "honest" wrapper; the library is where vulnerabilities live. Read both.

### Layer 3 — Read the attack-test files FIRST (highest signal)

**This is the most important layer.** Crypto challenge maintainers often ship their own attack-test files documenting vulnerabilities they know about. These are gold:

```bash
# Find all test files
find <challenge> -type f -name '*attack*.cpp' -o -name '*attack*.py' -o -name '*_attack*'
find <crypto-lib>/tests -type f | head -30

# Look for files with names like:
#   test_simd_attack.cpp    — SIMD/multi-slot ratio attacks
#   bounty_r2_attack.cpp    — R² leak checks
#   test_lpn.cpp            — LPN structural attacks
#   test_zero_sk.cpp        — secret-key cross-validation
#   test_cross_cipher_correlation
```

Read every `*attack*` file completely. The maintainers are telling you what attacks they've already considered, which fixes landed, and what attack vectors remain.

**Historical vulnerability pattern:** maintainers write fix commits with messages like `prf fix`, `signal-layer hardening`, `fix public native recrypt`. Always `git log --oneline` and `git show <fix-commit>` to read the diff and learn what was vulnerable BEFORE the fix.

### Layer 4 — Git archaeology for fix history (5 min)

```bash
cd <crypto-lib>
git log --oneline -50            # find commits with "fix", "hardening", "secure"
git log --oneline --all          # see branches, might be unmerged fixes

# For each suspicious fix commit:
git show <commit> --stat
git show <commit> -- <file>      # the actual diff
```

What to extract from each fix commit:
- **What bug was fixed** (the `-` lines, deleted code = the vulnerability)
- **What date** (helps date attack feasibility — was this fix BEFORE or AFTER our challenge commit?)
- **What crypto primitive** (PRF correlation, signal layer linear algebra, etc.)

**Critical date check:** `<challenge-commit>..<fix-commit>` — does our challenge include the fix? If the fix is AFTER the challenge commit, the challenge is still vulnerable.

### Layer 5 — Map the cipher/plaintext structure (10 min)

Decode the published ciphertext using the challenge's own decoder code. Most challenges ship a `decode_ct.cpp` or `bounty_test.cpp` that demonstrates how the ciphertext was generated. Adapt it to read the published files:

```cpp
// Pattern: deserialize pk.bin + seed.ct, print structure
// Look for: slots per cipher, layers per cipher, edges per cipher, plaintext encoding
```

What to map:
- **Cipher count** = number of separate Cipher objects (often 1 length + N data blocks for text encoding)
- **Slots per cipher** = single-slot (1) vs multi-slot (64+) — many attacks only work on multi-slot
- **Layers per cipher** = 1 (single enc) vs 2+ (fused from `enc_value` or `ct_mul`)
- **Plaintext encoding** = length-prefix + N-byte blocks (e.g. 79 bytes = 1 length + 5×15 + 1×4)
- **PRF usage** = which PRF (`prf_R` for R-layer blinding, `prf_R_noise` for delta)
- **Public key contents** = what's published, what's withheld (sk, eval key, R_ku, reset material)

**Single-slot vs multi-slot is the key discriminator.** Many documented ratio attacks (cross-slot ratios, R² leaks, signal layer correlation) work only on multi-slot SIMD ciphers. Single-slot ciphers are usually harder to attack without deeper algebraic insight.

### Layer 6 — Enumerate realistic attack paths (10 min)

Build the attack-vector matrix. For each vector, give it a feasibility rating:

| Attack vector | Pre-req | Difficulty | Notes |
|---|---|---|---|
| Published multi-slot ratio attack | needs multi-slot | Low-Med | Check `*attack*.cpp` tests for applicable variants |
| PRF correlation (linear-XOR) | PRF uses linear mix | Medium | Look for `xor` of constant × index (vs multiplication) |
| Signal-layer linear algebra | linear `sum1 = Σ ±r[j]` | High | Solved for `v` via system of equations |
| LPN cryptanalysis (n=4096, τ=1/8) | standard | Hard | Use BKW / covering codes; only feasible if n small |
| Side channel in generation | test code reuse | Variable | Maybe the challenge re-uses an obvious mnemonic |
| Deterministic keygen from weak seed | `keygen_from_seed(<weak_seed>)` | Variable | Brute force only if seed space tiny |
| Compression/decompression quirk | ciphertext compressed | Medium | The compress/unpack path may lose info |
| Plaintext space brute | 79 bytes, low entropy | Variable | 12 BIP-39 words = 2^132, infeasible without partial plaintext |
| `hash_to_fp_nonzero` = identity | label says "hash", code is `fp_from_words` | Check, not attack | Don't expect SHA256-level collision resistance; security is upstream (LPN+Toeplitz) |
| Edge collision in `reduction::merge` | N2/N3 idx not tracked by `Selector::taken_` | Cosmetic, not attack | Explains why `edge_count` < N sig + 2×N2 + 3×N3 — random collisions collapse pairs |

**Output format:** Ranked table of attack vectors, with a clear verdict on which (if any) is realistically feasible.

### Layer 8 (often skipped, high signal) — External intel: deleted issues, sister repos, social (10 min)

**The cheapest attack surface you didn't know existed.** Many crypto bounty maintainers publish attack reports as GitHub issues, then delete them after the bounty is paid (to keep the method private). But search engines cache titles + snippets, and Wayback Machine sometimes has full pages.

```bash
# 1. Direct API — usually returns 410 for deleted issues
curl -s https://api.github.com/repos/<owner>/<lib>/issues/<n>
# → {"message": "This issue was deleted", "status": 410}

# 2. BUT search engines still have the title + snippet
curl -sL "https://search.brave.com/search?q=%22<lib>%22+attack+OR+exploit" \
  -A "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0.0.0"
# Parse HTML for href links to issues/<N>; each will show title + first ~500 chars

# 3. Wayback Machine API — usually empty for bounty deletions
curl -s "https://archive.org/wayback/available?url=github.com/<owner>/<lib>/issues/<n>"
# → {"archived_snapshots": {}} means no cache

# 4. Sister repos in same org — /orgs/<owner>/repos
curl -s "https://api.github.com/orgs/<owner>/repos?per_page=100" | jq '.[].name'
# Check each for issues/PRs related to the crypto lib (often maintainer reveals attacks there)

# 5. Social — Nitter alternative frontends (nitter.net is dead; try these)
for host in nitter.poast.org nitter.privacydev.net nitter.1d4.us; do
  curl -sL --max-time 10 "https://$host/search?q=<lib>+attack&f=tweets"
done
# Zero hits = "no public discussion" (often the case for new challenges)
```

**Real example (Octra hfhe-challenge, 7 Jul 2026):** Brave search revealed 4 DELETED attack issues in `pvac_hfhe_cpp` (#101 "Plaintext Leak via Ciphertext Metadata (Nonce Correlation)", #110 "Plaintext leakage via linear homomorphic addition", #155 "R² Information Leak in Z2 Noise Tuple Generation"). All bounty 2 winners from Dec 2025. The maintainer deleted the issues after paying winners, but the search snippet revealed the **attack vector name** — which tells you exactly what weakness class to check in the current code.

**Critical insight from this layer:** if you see attack issues with names like "Nonce Correlation", "R² Leak in Z2", "Linear ciphertext construction", those are **specific code paths** in the crypto library to audit. Even if the snippet is just 100 chars, you get the attack class for free.

**Pitfall:** Not all deleted issues are attack reports — could be spam, off-topic, or maintainer cleanup. Filter by date (challenge creation date range) and by title keywords ("attack", "leak", "exploit", "decrypt", "solution", "bounty").

### Layer 7 (optional, deep dive) — Byte-by-byte diff audit of recent refactors (30+ min)

If Layers 1-6 and Layer 8 say "LIKELY UNBREAKABLE" but the prize justifies more time, do a **focused byte-by-byte diff audit** of recent large commits to the encryption path. Crypto libraries that fix N vulnerabilities tend to accumulate code via refactors — any new refactor can accidentally re-introduce the old bug.

```bash
# Find the major refactor after the last security fix
git log --oneline <last-fix-commit>..<challenge-commit> -- include/pvac/ops/encrypt.hpp

# For each suspicious large refactor (e.g. "encryption update", "batching"):
git show <refactor-commit> --stat   # how big?
git show <refactor-commit> -- include/pvac/ops/encrypt.hpp > /tmp/refactor.diff

# Use Python to extract ONLY logical additions (skip template/refactor noise)
```

**Python trick to focus on math changes:**

```python
import subprocess
# Group add lines by function, skip template definitions and namespace opens
keep = []
for line in diff.split('\n'):
    if line.startswith('@@'):
        keep.append(line)
    elif line.startswith('+inline ') and ('Cipher' in line or 'Fp' in line):
        keep.append(line)  # likely new function
    elif line.startswith('+') and ('std::vector<Fp>' in line or 'fp_' in line or 'prf_' in line):
        keep.append(line)  # math operations
```

**What to look for in a refactor diff:**

1. **Signature changes** — `realize(em, Fp R, N2)` vs `realize(em, vector<Fp>, N2)` — type system break indicates API confusion
2. **Single-slot vs multi-slot paths** — if a refactor drops SIMD support and adds it back later, the period in between may have leaked the single-slot code path
3. **New PRF usage** — any new PRF function that's *not* paired with another PRF (like `prf_R` and `prf_R_noise` are paired)
4. **Removed `sum1`-style accumulators** — if a sum/sigma is removed without replacement, the security property it provided may be lost
5. **New `rand_fp_nonzero()` calls in encryption** — should be paired with secret-key-derived randomness, not CSPRNG global

**Real example (Octra hfhe-challenge session, 7 Jul 2026):** The `d555b2c` refactor (25 Jan 2026, 1041 lines) briefly dropped SIMD support — single-slot became the only path. The follow-up `728397c simd N2 update` (5 Feb 2026) restored it via `delta::Gen::per_slot` with an XofShake branch for `S>1`. This pattern (drop SIMD → restore SIMD with a new branch) is worth checking whenever a refactor changes type signatures from vector → scalar or vice versa.

## Output Template (Telegram-friendly)

```
## 🎯 Verdict: <BREAKABLE / HARD / LIKELY UNBREAKABLE>
1-line summary: <what the challenge is + feasibility>

## 📋 Challenge Structure
- Repo, commit SHA, prize, target plaintext
- Pinned crypto lib + version
- Cipher structure (slots, layers, edges, plaintext encoding)

## 🔍 Audit History
- <N> known vulnerabilities found in git log
- <List each with date + brief>
- All known vulns FIXED in current challenge? <yes/no>

## 🎯 Realistic Attack Vectors (ranked)
| # | Vector | Difficulty | Notes |
|---|--------|-----------|-------|
| 1 | ... | ... | ... |

## 🛠️ Setup Notes
- Build commands (cmake / make)
- Critical environment vars (AES-NI, PCLMUL, threading)
- Expected runtime per attack

## ⚠️ Verdict Detail
- Best-case scenario: <X% confidence of breaking in <time>
- Why unlikely: <cryptographic barriers>
- Why maybe possible: <residual attack surface>
```

## Pitfalls

### "Read the attack tests first" — really, FIRST

Most challenge repos ship `*attack*.cpp` files in `tests/` or `bounty_data/` that enumerate the maintainer's known attack surface. Reading the crypto source code without reading these is wasted effort. The maintainers are giving you the playbook.

**Real example (Octra hfhe-challenge, 7 Jul 2026):** Maintainer shipped `test_simd_attack.cpp` with 25 named attacks. The fix commits `9ef1a99 prf fix` and `cea26ce signal-layer hardening` referenced in that file documented TWO prior vulnerabilities. Reading these files revealed the entire historical attack surface in one sitting.

### Check the pinned commit SHA, not just "latest"

The challenge usually references the crypto library by exact commit SHA in `manifest.json` or a `*commit.txt` file. Use that commit, not `HEAD`. The maintainer chose that commit specifically.

```bash
grep -i commit manifest.json  # or *_commit.txt
```

### Single-slot vs multi-slot determines most attacks

Many ratio-based attacks (`gsum_layer0` ratio, cross-slot correlation, R² leak) only work on SIMD multi-slot ciphers. Before deep-diving into an attack, decode `slots` per cipher. `slots=1` means those attacks don't apply.

### Don't run the test files expecting success

`make test_simd_attack` may pass or fail at the maintainer's parameter choice — but for YOUR challenge's parameter set, the same attack may or may not work. Re-run the attack logic against the challenge's specific ciphertext.

### Cryptographic challenge time is real money

If the prize is N tokens and the challenge has been open for D days:
- If `N × token_price >> estimated_break_time × hourly_rate`, pursue seriously.
- If break time looks >1 month of GPU/CPU work, the expected value is negative.

### Don't trust "the secret is recoverable" / "guaranteed solvable"

Crypto challenges are often positioned as "if you find the bug, you win" — but many turn out to be properly secured with only marginal improvements available. Always give a verdict: `BREAKABLE / HARD / LIKELY UNBREAKABLE`, not a confident "yes" or "no".

### Build system quirks

PVAC / FHE / ZK libraries often need:
- `-march=native` for AES-NI / PCLMUL (VPS x86_64 yes; ARM no)
- `-O2` (not `-O0` — too slow; not `-O3` — sometimes breaks constexpr)
- Specific AES-NI detection via `PVAC_USE_AESNI` macro
- Long timeouts (`make test_*` can take 5-10 minutes on first build)

## Reference Files

- `references/fhe-attack-patterns.md` — patterns specific to LPN/FHE challenges (PRF delta correlation, R² leak, signal-layer algebra, multi-slot ratio, algebraic identity sanity check, `hash_to_fp_nonzero` = identity, edge collision in `reduction::merge`)
- `references/external-intel-gathering.md` — Layer 8 intel: GitHub 410 vs Brave cached snippets, Wayback Machine, sister repos, Nitter alternative frontends, search query patterns. The cheapest attack surface you didn't know existed.
- `templates/audit-report.md` — output template for the Telegram-friendly briefing
- `scripts/check_pinned_commit.sh` — quick script: read manifest.json, fetch the pinned crypto lib commit, diff against HEAD to enumerate unmerged fixes