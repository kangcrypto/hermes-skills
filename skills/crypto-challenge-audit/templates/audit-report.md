# Crypto Challenge Audit Report Template

Copy and fill in for each challenge. Send to Boss in the format that fits Telegram.

---

## 🎯 Verdict: BREAKABLE / HARD / LIKELY UNBREAKABLE

**One-liner:** <what the challenge is + feasibility in 1 sentence>

---

## 📋 Challenge Structure

| Field | Value |
|---|---|
| Repo | `github.com/<owner>/<repo>` |
| Commit SHA | `<sha>` |
| Prize | `<amount> <token>` (funded wallet: `<addr>`) |
| Target | `<what you need to recover/submit>` |
| Crypto library | `<lib name>` |
| Library version | `<commit sha or version>` |
| Pinned via | `<manifest.json / commit file / docs>` |

### Ciphertext layout

```
seed.ct (or equivalent):
  cipher 0 (length): slots=1, layers=2, edges=N      # from enc_value split
  cipher 1 (block):  slots=1, layers=1, edges=N      # from enc_fp_depth
  cipher 2 (block):  ...
  ...
  total: <N> ciphers, <M> edges
```

### Public key structure

```
pk.bin (compressed: <X> KB; uncompressed: <Y> KB):
  - canon_tag: 0x<hex>
  - H matrix: <N> bitvecs × <M> bits each
  - powg_B: <B> Fp elements (generator table)
  - H_digest: 0x<hex> (32 bytes)
  - ubk: permutation of <m> elements
```

---

## 🔍 Audit History (from git log)

| Date | Commit | Message | Bug class | Fixed in our commit? |
|---|---|---|---|---|
| <date> | <sha> | <msg> | <class> | yes/no |
| ... | ... | ... | ... | ... |

If "no" appears → challenge still vulnerable to that historical bug.

---

## 🎯 Realistic Attack Vectors (ranked)

| # | Vector | Difficulty | Pre-req | Notes |
|---|---|---|---|---|
| 1 | <vector name> | Low/Med/High | <what you need> | <specific notes> |
| 2 | ... | ... | ... | ... |
| 3 | ... | ... | ... | ... |

For each high-feasibility vector:
- **What to code:** <which file/function to write>
- **Expected runtime:** <hours/days on VPS>
- **Expected success rate:** <percentage>

---

## 🛠️ Setup Notes

```bash
# Clone challenge
mkdir -p /root/<name> && cd /root/<name>
git clone https://github.com/<owner>/<challenge>.git

# Clone crypto library at pinned commit
cd ..
git clone https://github.com/<owner>/<lib>.git
cd <lib>
git checkout <pinned-sha>     # DETACHED

# Build (note: most FHE libs need -march=native + AES-NI)
make build/<test_binary>      # or g++ -std=c++17 -O2 -march=native -I./include
```

**Common environment requirements:**
- `<X>` CPU flag (e.g. PCLMULQDQ for AES-NI)
- `<Y>` env var (e.g. OMP_NUM_THREADS=1 to avoid hangs)
- Compile timeout: <N> minutes (initial keygen is slow)

---

## ⚠️ Verdict Detail

### Why this might be breakable
- <reason 1>
- <reason 2>

### Why this might not be breakable
- <reason 1>
- <reason 2>

### Confidence
- Breakable: <low / med / high>%
- Time estimate to break: <hours/days/weeks>

---

## 🚀 Next steps (only if Boss wants to attempt)

1. <step 1 — e.g. clone + compile>
2. <step 2 — e.g. run attack tests>
3. <step 3 — e.g. enumerate remaining vectors>