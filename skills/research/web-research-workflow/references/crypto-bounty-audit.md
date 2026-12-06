# Crypto Bounty / "Crack-Me" Challenge Audit

Use this when Boss shares a crypto challenge repo (FHE, ZK, custom cipher, signature scheme, etc.) and the ask is "apa ini?" → eventually landing on "bisa di-crack ga?" / "audit dulu". Distinct from `crypto-protocol-due-diligence` which assumes a deployed on-chain protocol.

## Trigger pattern

Boss drops a GitHub URL like `github.com/<org>/<challenge>` with a `seed.ct` / `flag.enc` / `cipher.bin` artifact and a bounty in crypto. The README typically says:
- "recover X without Y" (without sk.bin, without the AES key, without the salt)
- "winning condition: <decrypt|forge|recover>"
- Funds held in a wallet; prize to first solver

Examples seen:
- `octra-labs/hfhe-challenge` (FHE/LPN scheme, 500K OCT prize, 7 Jul 2026)
- Older `bounty_data/` / `bounty2_data/` / `bounty3_data/` in same org (predecessor challenges)

## Workflow — 6 phases, run in order

### Phase 1 — Quick orientation (cheap, 2 min)

```bash
# Repo metadata
curl -sS "https://api.github.com/repos/$OWNER/$REPO" | python3 -c "
import json, sys
d = json.load(sys.stdin)
print('created:', d.get('created_at'))
print('stars/forks/size_kb/lang/license:', d.get('stargazers_count'), d.get('forks_count'), d.get('size'), d.get('language'), (d.get('license') or {}).get('spdx_id'))
print('description:', d.get('description'))
"
# Full file listing
curl -sS "https://api.github.com/repos/$OWNER/$REPO/contents/" | python3 -c "import json,sys;[print(x['name'],x['size']) for x in json.load(sys.stdin)]"
```

Boss usually expects a one-line "ini X challenge" answer at this point. Don't deep-dive before confirming.

### Phase 2 — Clone both challenge + crypto library (5 min)

The challenge repo almost always **pins a specific commit** of its crypto library. The library's git history is the gold mine — past bug fixes tell you which attack classes the author already knows about.

```bash
# Clone challenge (tiny, just artifacts + generation source)
git clone https://github.com/$OWNER/$CHALLENGE.git /tmp/ch
cat /tmp/ch/manifest.json   # usually has "commit": "<sha>" of library

# Clone library and checkout pinned commit
git clone https://github.com/$OWNER/$LIB.git /tmp/lib
cd /tmp/lib && git checkout <pinned-sha>
```

**Always look for prior bounties in the library repo.** They're often left in `bounty_data/`, `bounty2_data/`, etc. with README that say things like *"the gen params were made with a small security gap (prf_delta)"* — direct hints about what was attacked.

### Phase 3 — Git archaeology of the library (the core move)

This is the highest-signal step. Library authors commit bug fixes with messages like `fix:`, `hardening`, `prf fix`, `signal-layer hardening`. Each one tells you an attack class that succeeded before.

```bash
# Get full commit history
git log --all --oneline | head -50

# For each suspicious commit message, see what changed
git show <sha> --stat          # files changed
git show <sha> -- <file>       # full diff for that file
```

Pattern: when you see commits with message containing `fix`, `attack`, `harden`, `bounty`, `prf`, `delta` — read them. Example findings from a real session:
- `9ef1a99 prf fix` → previous code had linear-XOR correlation in PRF delta, attacker could distinguish N2 vs N3 noise
- `cea26ce fix: signal-layer hardening` → previous signal-edge formula exposed plaintext via linear algebra over `sum1 = Σ ±r[j]`

After identifying each fix, **check the challenge's pinned commit includes it**. If not, the challenge is using vulnerable older code → likely crackable.

### Phase 4 — Decrypt structure of challenge artifacts (5 min)

Write a small C++/Python deserializer using the **published serialization source**. The challenge repo almost always includes the exact read/write code in `source/` (see pattern in `octra-labs/hfhe-challenge/source/hfhe_seed_artifact.cpp`).

```bash
# Use the challenge's own serialize source as header
g++ -std=c++17 -O2 -march=native \
    -I/tmp/lib/include \
    -I/tmp/ch/source \
    -o /tmp/decode /tmp/decode.cpp
/tmp/decode
```

Confirm:
- Cipher counts match README claims (e.g. "7 cipher objects" → 7 ciphers)
- Each cipher's `slots`, `layers`, `edges` count
- Layer seeds (ztag, nonce.lo/hi) — these are public
- Edge weights (Fp) — public
- Pedersen commitments / signature openings — public but unused for basic decrypt

### Phase 5 — Run the library's own attack regression tests (10 min)

Many crypto libraries ship with `test_<name>_attack.cpp` or `bounty_r2_attack.cpp` files that codify known attacks. **Run them and check they still PASS** on the pinned commit. If they fail → the fix is incomplete or regressed.

```bash
# Build attack regression tests
cd /tmp/lib
g++ -std=c++17 -O2 -march=native -I./include \
    -o /tmp/test_simd_attack tests/test_simd_attack.cpp
g++ -std=c++17 -O2 -march=native -I./include \
    -o /tmp/test_r2_attack tests/bounty_r2_attack.cpp

# Run with timeout — keygen can be slow
timeout 60 /tmp/test_r2_attack
# Expected: PASS, "R^2 leaks found: 0"
```

If a test hangs (>60s), it's not necessarily broken — keygen with m_bits=8192 + LPN t=16384 can take 30s+ even with -O2. Bump timeout to 300s.

### Phase 6 — Targeted cryptographic audit (variable time)

This is the deep work. Walk the encryption path **for the specific slot count and structure of THIS challenge**:

| Question | How to check |
|---|---|
| What's the secret that gates decryption? | Usually `sk.prf_k` (PRF key) + `sk.lpn_s_bits` (LPN secret) — find them in `SecKey` struct |
| How does plaintext enter the ciphertext? | Trace `enc_text` → `enc_value` → `enc_fp_depth` → `core::synth`. Look for blind/mask steps (e.g. `Enc(v+m) + Enc(-m)`). Note which slots/blinds apply |
| Are there single-slot vs multi-slot paths that differ? | Look for `if (S == 1) return { scalar(i,d) };` style fast paths in PRF. Multi-slot test attacks often fail on single-slot challenge |
| Is there a published "identity hash" or weak transform? | Search for `hash_to_fp` / `fp_from_words` / "identity". If a "hash" is actually identity modulo 2^127-1, it doesn't add cryptographic strength |
| What attack surface exists on the `e.s` bitvec? | Confirm `e.s` is published but unused by basic decrypt (only used by commitment/recrypt features) |
| What about `c0`? | `c0` is usually zeros for `enc_fp_depth`; nonzero only for fused (`combine_ciphers`) ciphers |

Write findings as a structured audit report. For each potential attack:
1. Was it fixed? (cite commit SHA)
2. Is it applicable to this challenge's structure (single-slot vs multi-slot, etc.)?
3. Concrete test confirming status

## Output template

```
# Audit Report
**Target**: <challenge name>
**Crypto lib pinned commit**: <sha>

## Confirmed structure
- Artifacts: <list with sizes>
- Decoded structure: <per-cipher slot/layer/edge counts>
- Public-vs-secret division: <what attacker has vs needs>

## Security audit — findings
| # | Component | Status | Notes (cite commit SHA) |

## Attack surface — reality check
| Attack | Feasibility | Why |

## Conclusion
<one paragraph verdict + pointer to remaining angles>
```

## Pitfalls from real sessions

### Don't assume the README is honest about difficulty

Readmes often omit "small gap" notes or bury them in `bounty2_data/README.md`. The archive folders are the real source of truth on what already worked.

### Compiled test suites may take 60-300s

`keygen` with `m_bits=8192` + LPN `t=16384` is slow. Don't kill after 30s — the test eventually prints results. Use `timeout 60 ...; timeout 90 ...; timeout 300 ...` pattern.

### Pinned commits may not match `main`

Always `git checkout <pinned-sha>` and verify the working tree is detached. If the library has hot fixes on `main` not in the pinned commit, the challenge may use the older (vulnerable) code.

### Single-slot ≠ multi-slot attack surface

Most library "attack" tests (e.g. `test_simd_attack.cpp` with 25 attack_* functions) target **multi-slot ciphertext** where slot-ratio analysis works. If the challenge is single-slot, ~all of those attacks are inapplicable. **Always check `S == 1` first.**

### Identical-looking functions with different intent

`prf_R` (for layer blinding) and `prf_R_noise` (for delta noise) often look identical except for a `dom` parameter. Confusing them in a fix is a real historical bug class — git archaeology finds these.

### Don't trust `keygen_from_seed` paths unless challenge docs mention a seed

Many libraries have both `keygen()` (random) and `keygen_from_seed(wallet_privkey[32])` (deterministic). The latter is a foot-gun: if the challenge used it and the seed was low-entropy (e.g. derived from a wallet key), brute-forcing the seed becomes viable. Always grep the challenge source for which `keygen` was used.

### Audit mode ≠ exploit mode

Boss sometimes asks "audit dulu aja" — they want a verdict on whether the challenge is crackable, not a 100-hour exploit attempt. Match the ask. Don't burn 5 hours building an attack that fails. Give the structured report with confirmed-safe findings and one paragraph on remaining angles.

## When to give up the audit and just report

Stop and write the audit when:
- All historical bug-fix commits are accounted for and present in the pinned commit
- All multi-slot test attacks are inapplicable (single-slot) or pass
- The PRF secret cannot be recovered without `sk.prf_k` and `sk.lpn_s_bits` from the public key material
- LPN parameters are within standard security bounds (n≥128-bit equivalent)

That's a complete audit. The remaining "what if there's a new bug in the latest refactor" angle is real but bounded — point at it and let Boss decide whether to chase.