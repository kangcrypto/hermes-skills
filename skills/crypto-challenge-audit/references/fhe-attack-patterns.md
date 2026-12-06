# FHE / LPN Crypto Challenge Attack Patterns

Patterns specific to LPN/FHE-style challenges (PVAC, similar schemes). When auditing a published crypto challenge that uses homomorphic encryption, these are the structural attack patterns to look for.

## Decryption Formula (the foundation)

Most LPN-style FHE schemes follow the same decrypt formula:

```
plaintext = (c0 + Σ ±e.w[j] * g_B[e.idx] / R_layer[j])
```

where:
- `c0` = ciphertext zero term (in field Fp)
- `e.w[j]` = edge weight for slot j (in Fp)
- `g_B[e.idx]` = public generator table (g^k for k ∈ [0, B))
- `R_layer[j]` = secret-derived randomness per layer per slot

**Recovery requires knowing `R_layer`**, which is computed via `prf_R(sk.prf_k, seed)` — needs the secret key.

## Attack Pattern 1: PRF delta correlation

**Vulnerability signature:** `prf_R_noise` is computed by tweaking a base seed with `XOR` of linear combinations of `(group_id, kind)`:

```cpp
// VULNERABLE — linear XOR
s.nonce.lo ^= 0x9e3779b97f4a7c15ull * (uint64_t)group_id ^ (uint64_t)kind;
s.nonce.hi ^= 0x94d049bb133111ebull * (uint64_t)group_id ^ ((uint64_t)kind << 32);
s.ztag ^= 0x517cc1b727220a95ull * (uint64_t)group_id ^ ((uint64_t)kind << 48);
```

The `^` (XOR) of `kind` into the mix means that for `kind=0` vs `kind=1`, the resulting seeds differ only by a known XOR mask. PRF outputs become correlated.

**Fix pattern:** Multiply by `(group_id + 1)` and add `(kind + 1)`, then XOR (non-linear):

```cpp
// FIXED — non-linear
uint64_t g = (uint64_t)group_id + 1;
uint64_t k = (uint64_t)kind + 1;
s.nonce.lo ^= 0x9e3779b97f4a7c15ull * g;
s.nonce.hi ^= 0x94d049bb133111ebull * g;
s.ztag ^= 0x517cc1b727220a95ull * g;
s.nonce.lo ^= k;
s.nonce.hi ^= (k << 32);
s.ztag ^= (k << 48);
```

## Attack Pattern 2: Signal-layer linear algebra

**Vulnerability signature:** the signal-edge coefficients in `synth` are computed via two linear equations:

```cpp
// VULNERABLE
Fp sum1 = Σ ±r[j];   // <-- linear sum of random r[]
Fp sumg = Σ ±r[j] * g_B[idx[j]];
// r[S-2], r[S-1] solved from:
rb = (-sum1 * g_a - V) / (g_a - g_b);
ra = -sum1 - sb * rb;
```

Attacker who knows `v` can compute `sum1` from the public edge weights, recovering `v` from the system without the secret key.

**Fix:** drop `sum1` entirely; only solve one coefficient `r[S-1] = (v - sumg) / g_last`:

```cpp
// FIXED
Fp sumg = Σ ±r[j] * g_B[idx[j]];
Fp r_last = (v - sumg) / g_B[idx[S-1]];
r[S-1] = sign_adjusted(r_last);
```

## Attack Pattern 3: Multi-slot ratio attack (SIMD only)

When ciphertext has `slots > 1` (SIMD/batched), `e.w[j]` is a vector. The ratio `e.w[0] / e.w[1]` is public. If `R_layer[0] / R_layer[1]` is constant across many edges, the ratio clusters reveal information.

```cpp
// Attack code (single-slot invariant)
std::map<uint64_t, int> ratio_count;
for (const auto& e : ct.E) {
    if (e.w.size() < 2 || !ct::fp_is_nonzero(e.w[1])) continue;
    Fp ratio = fp_mul(e.w[0], fp_inv(e.w[1]));
    ratio_count[ratio.lo ^ (ratio.hi << 32)]++;
}
```

**Critical caveat:** this only works for `slots > 1`. Single-slot ciphertexts (`slots=1`) have no cross-slot ratio to exploit.

## Attack Pattern 4: R² leak on product layers

For multiplication of two ciphertexts, the product layer's R value is `R_product = R_a * R_b`. The attack:

```cpp
// For every pair of edges e1, e2 in product layer with opposite signs:
Fp t1 = e1.w[slot] * pk.powg_B[e1.idx] * sign(e1);
Fp t2 = e2.w[slot] * pk.powg_B[e2.idx] * sign(e2);
Fp cand = t1 + t2;
// If cand == R² (R_product squared), the leak is exposed
```

`R²` attacks target multiplication ciphertexts. For single-value encryption (`enc_fp_depth`), there's no product layer and this doesn't apply.

## Attack Pattern 5: gsum_layer0 ratio

Without the secret key, attacker computes:

```
gsum[layer] = c0 + Σ ±e.w[slot] * g_B[e.idx]    // missing /R step
```

This equals `plaintext * R_layer[slot]`. If multiple ciphertexts share an R or if R is constant across slots, ratio attacks become possible.

```cpp
Fp gsum_layer0(const PubKey& pk, const Cipher& ct, size_t slot) {
    Fp acc = fp_from_u64(0);
    for (const auto& e : ct.E) {
        if (e.layer_id != 0) continue;  // skip product layers
        Fp term = fp_mul(e.w[slot], pk.powg_B[e.idx]);
        if (sgn_val(e.ch) < 0) term = fp_neg(term);
        acc = fp_add(acc, term);
    }
    return acc;
}
```

## Attack Pattern 6: Compression/decompression inversion

If `pk.bin` or `seed.ct` is stored compressed (`pvac-v2-compressed`), check the compress/unpack path:

- Are PRNG bytes deterministic from the file contents?
- Does unpack discard bits that were "random"?
- Is the compression a known format (LZMA/zstd) with known dictionary?

For PVAC specifically, the compression is custom and not bit-equivalent to uncompressed storage.

## Attack Pattern 7: Plaintext space exhaustion

For BIP-39 mnemonics (12 words × 2048-word dictionary), plaintext space = `2048^12 = 2^132`. Infeasible without partial plaintext.

For shorter plaintexts (e.g. 12-char hex strings), space = `16^12 = 2^48` — feasible with GPU brute if you have any verification oracle.

**Watch for partial leak:** if `enc_text` produces 6-7 cipher blocks and one block is at low index, the plaintext often starts with predictable bytes (e.g. "mnemonic: " prefix).

## Attack Pattern 8: Algebraic identity check (sanity test, NOT an attack)

For any candidate attack, **always verify the decryption formula first** with a known sk to confirm your test harness reads ciphertext correctly. Useful identity for single-slot single-layer ciphers:

```
total_wgB = Σ ±e.w[0] * g_B[e.idx]    (sum over all edges in the cipher)
         = R * v                       (mod p, where R = prf_R(sk, seed), v = plaintext)
```

Confirmed in Octra hfhe-challenge session — `total_wgB / R == v` exactly across 5 different plaintexts. This is **NOT a vulnerability** (R is also secret), but it's the cleanest way to verify your decoder. If you build an attack and your "known plaintext" doesn't match `total_wgB / R`, your code is wrong somewhere — not the cipher.

```cpp
// Verify identity with known sk (single-slot, single-layer):
Fp total = fp_from_u64(0);
for (const auto& e : ct.E) {
    Fp term = fp_mul(e.w[0], pk.powg_B[e.idx]);
    if (sgn_val(e.ch) < 0) term = fp_neg(term);
    total = fp_add(total, term);
}
Fp R = prf_R_slots(pk, sk, ct.L[0].seed, 1)[0];
Fp recovered_v = fp_mul(total, fp_inv(R));
assert(recovered_v.lo == known_v);
```

For multi-layer ciphers (e.g. `enc_value` fused): each layer has its own `R`; sum per layer, then divide each by its `R`, then add results. The total identity still holds across layers but is more involved.

## Attack Pattern 9: `hash_to_fp_nonzero` is identity, not a hash

PVAC-style schemes often label a function `hash_to_fp_nonzero` but it actually does:

```cpp
inline Fp hash_to_fp_nonzero(uint64_t lo, uint64_t hi) {
    Fp r = fp_from_words(lo, hi & MASK63);  // direct reinterpret, NOT a hash
    if (r.lo == 0 && r.hi == 0) return fp_from_u64(1);
    return r;
}
```

So `hash_to_fp_nonzero` is **identity modulo 2^127-1** except for zero. The actual security comes from upstream (LPN + Toeplitz convolution), not from this function. **Don't expect SHA256-level collision resistance here** — and don't blame the function if your algebraic shortcut doesn't work; the security is one layer up.

This is also relevant context for the bounty1 README that mentions "small security gap (prf_delta)": the gap is that the PRF outputs are *not* SHA-derived, they're bit-domain pseudo-random from a one-way Toeplitz+LPN construction. Calling this `hash_to_fp_nonzero` is a misnomer, not a vulnerability.

## Attack Pattern 10: Edge collision in `reduction::merge`

`reduction::merge` collapses edges with the same `(layer_id, idx, ch)` by adding their `w` weights. In single-slot encryption, edge idx selection has a known collision risk:

- `SigEdge::build` uses `Selector::fresh()` which marks idx as taken (8 unique sig edges)
- `N2Edge::build` / `N3Edge::build` use `csprng_u64() % B` for `a`, `sel_.avoid(a)` for `b` — these do **NOT** check `taken_[]`
- Result: N2/N3 edges can land on the same idx as a sig edge → weight summed in merge

Observed in Octra hfhe-challenge: ~22 unique edges from 8 sig + 2×5 N2 + 3×2 N3 = 24 generated, because 2 random collisions collapsed pairs. **Not exploitable** (the collision is random per-ciphertext; attacker can't predict it without knowing the global `csprng_u64()` state), but it explains why `edge_count` doesn't match the formula. If your analysis assumes N edges and you see N-2, this is why.

## Red Flags That The Challenge Is Unsolved For A Reason

1. **`fixed: ...` commits in git log** after the challenge commit → challenge is post-fix, more secure
2. **Multiple bounties over time** with growing prize → earlier bounties exposed-and-patched attack surface
3. **Bounty README mentions "at least N points" or "small gap"** → explicit hints to attack vector
4. **PRF / crypto lib has known security proofs in published papers** → not a toy scheme
5. **Published parameters match production-grade (n=4096, t=16384, τ=1/8)** → cryptographically solid LPN

## Real example — Octra HFHE Challenge (7 Jul 2026)

Pattern observed in actual session:

- Maintainer shipped `test_simd_attack.cpp` with 25 attack tests — `attack_full_plaintext_recovery`, `attack_R_recovery_product`, etc.
- Git log showed two fix commits after earlier bounties: `9ef1a99 prf fix` (linear XOR correlation) and `cea26ce signal-layer hardening` (linear sum1 system).
- Both fixes landed in the challenge's pinned commit `e2835df`.
- Challenge ciphertext structure: 7 ciphers, all `slots=1` — multi-slot attacks don't apply.
- Verdict: LIKELY UNBREAKABLE in current form without finding a new bug in the post-fix code or a deep algebraic shortcut.

Key takeaway: **the maintainer's own attack test files are the entry point** — they document what they considered vulnerable and what they fixed. Read them before reading the implementation.