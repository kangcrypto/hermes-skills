# Worked case — Facebook post, God of War 3 native PC port (2026-10-25)

Real session. Boss sent `https://www.facebook.com/share/v/1EBuMF79K5/` with
"cek dong post ini legit engga?". This file records what each layer returned
and — importantly — which single number or signal decided each verdict, so a
future agent can calibrate.

## Layer 0 — the split that made the answer possible

- **CLAIM:** God of War III Remastered (PS4) has an unofficial *native* PC port
  (Windows + Linux) that runs on ASUS ROG Ally.
- **DELIVERY:** the post's third link points at `dlpsgame.com` for the actual
  PS4 PKG game file.

The claim and the delivery had **opposite** verdicts. Answering "legit" or
"scam" as one word would have been wrong in both directions.

## Layer 1 — resolve + extract

Headless Chrome `--dump-dom` on the share link gave:

- `og:title` = "Asus ROG ALLY Indonesia [ARAI] | God Of War 3 Remastered (Native PC Port) | Facebook"
- `og:url` = `https://www.facebook.com/groups/rogally.id/posts/1140394841673212/`
- Group description (mobile UA on `/about`): *"Selamat Datang di Grup ARAI - Asus
  ROG ALLY Indonesia. Grup untuk berbagi informasi seputar handheld console Asus
  ROG ALLY."*
- Author: `Sakurai Yuta`, 14 Oct, 57 reactions, 34 comments, "Shared with Public group"

Post body (verbatim links):

```
1. PC port (Windows&Linux):
   https://github.com/FelipePrado0/gow3_pc
   https://github.com/R-V-L/gow3_pc        (Steamdeck)
2. ShadPS4Pkgeditor:
   https://github.com/AzaharPlus/shadPS4Plus
3. Game & Updates (PKG):
   https://dlpsgame.com/god-war-3-remastered-ps4-pkg/
Tutor
Windows: https://youtu.be/fB4TS-oVIWo
Linux:   https://youtu.be/rszcMaXm_Lo
```

## Layer 2 — the CLAIM is real (numbers that proved it)

`FelipePrado0/gow3_pc` → **301 redirect** to `FelipePrado0/SpartanPort`:

| Signal | Value | Why it matters |
|---|---|---|
| stars | **4,110** | real adoption |
| forks | 270 | real contributors, not a drive-by |
| `pushed_at` | 2026-10-25 (same day) | actively developed |
| license | GPL-2.0 | legitimate open project |
| release `v2.7.0` | `spartanport-windows.zip` **54,383 downloads**, 79MB | **strongest proof of life** — plus `.sha256` published |
| contributors | FelipePrado0 (148), deadinside28 (142), devLucasEmiliano (74), Supermedo (15) | traceable scene developers |
| homepage | `https://spartanport.com/en` → HTTP 200 | real product site |

`R-V-L/gow3_pc` — ⭐109, GPL-2.0, native Linux port, Steam Deck compatible.
`AzaharPlus/shadPS4Plus` — ⭐1,007, GPL-2.0, standalone PKG extractor.

**README as contract** (the legitimacy tell): *"No game files are included. You
need a dump from your own PS4 (CUSA01623, version 01.02). This project is not
affiliated with Sony Interactive Entertainment."* — a legitimate project states
its limits and does not redistribute copyrighted assets.

The legitimate sibling path also checked out: `shadps4-emu/shadPS4` ⭐33,910,
release `v0.20.0` (2026-10-14), `shadps4-win64-sdl-0.20.0.zip` **55,279 downloads**.

## Layer 3 — the DELIVERY is shady

`dlpsgame.com`:

- **RDAP**: registered **2021-01-13**, expires 2027-01-13, Cloudflare NS. Old
  domain — so *not* the "brand-new throwaway" scam. But it is a long-lived
  **piracy aggregator**: urlscan shows Bloodborne, Uncharted, Hello Neighbor,
  PS5 categories. Age ≠ safety.
- **The link hiding was deliberate.** The rendered page showed
  `Đang giải mã nội dung...` ("decoding content") behind `su-spoiler` blocks;
  the real URLs were base64 in `div.secure-data[data-payload=...]` and the
  visible anchors were `clk.sh/full?api=…&url=<base64>&type=2` shorteners.
  Decoding revealed the true host set:
  - `akirabox.com` (ad-heavy, PUP/adware history)
  - `filecrypt.cc` (Cloudflare-walled, ad-heavy)
  - `1fichier.com`, `vikingfile.com`, `1cloudfile.com`
  - `downloadgameps3.net/archives/…` (Cloudflare-walled)
- **Archive passwords**: `DLPSGAME.COM`, `downloadgameps3.com`, `hako` — classic
  pattern of hiding payload inside an archive.
- **Content confirmed pirated**: multiple regional PKG builds
  (`CUSA01715` EUR, `CUSA01716` EUR, `CUSA01623` USA v1.01/v1.02) with credits
  "Thank @Playable & hako", "@Schzone", "@PeepoUK", "@D33j4y" — the scene
  naming convention, and plainly unauthorized distribution of a Sony title.

**Decision rule that came out of this:** *deliberate concealment of the
destination URL + ad-heavy host + pirated asset = treat as hostile regardless of
domain age.*

## Layer 4 — the linked reference was itself a signal

- `https://youtu.be/fB4TS-oVIWo` (Windows tutorial) — **ALIVE**. oembed:
  title "TUTORIAL MAIN GOW 3 REMASTERED VERSI PC NATIVE", author **Buel**
  (`@Buel17`).
- `https://youtu.be/rszcMaXm_Lo` (Linux tutorial) — **REMOVED**:
  `"reason": "This video has been removed for violating YouTube's Terms of Service"`,
  `status: ERROR`. oembed → `Not Found`.

This is the kind of detail that generalizes: a dead tutorial on a piracy-heavy
topic is not a technicality, it is a datapoint about the ecosystem.

⚠️ **Near-miss worth remembering:** the *Windows* video, probed with plain
`curl`, returned `"reason": "Sign in to confirm you're not a bot"`,
`status: LOGIN_REQUIRED`. That is the datacenter-IP bot wall — **not** removal.
Had that been misreported as "removed", the writeup would have inverted the
Linux/Windows contrast. Only the explicit *"removed for violating YouTube's
Terms of Service"* string is a real signal.

## Layer 5 — the delivered verdict

```
✅ CLAIM:   REAL — SpartanPort ⭐4,110 / 270 forks / GPL-2.0 / 54,383 downloads on v2.7.0,
            pushed same day, real contributors, own-site 200, README states "no game files included".
⚠️ DELIVERY: PIRACY + HOST RISK — dlpsgame.com (reg. 2021, mature aggregator), base64-obfuscated
            links behind clk.sh shorteners → akirabox/filecrypt/1fichier, archive-passworded,
            distributing unauthorized Sony PKG builds. Linux tutorial already removed from YouTube.
🎯 DO THIS:  SpartanPort from GitHub Releases (verify .sha256) + shadPS4Plus to extract your own
            PS4 dump (CUSA01623 v1.02); or plain shadPS4 v0.20.0. Never the dlpsgame path.
```

## Timing / effort notes for calibration

~35 tool calls total, heavily parallelised via `execute_code` batches (each
batch ran several independent probes at once). The expensive parts were
repeated Cloudflare-walled renders, which were NOT worth fighting — the host
class alone decided the delivery verdict.

## Generalisable lessons

1. **Split claim from delivery** — this post was half-legit; a single-word
   answer was wrong.
2. **Release `download_count` beats stars.** 54,383 downloads on one asset is
   much stronger liveness evidence than a star count.
3. **Follow the 301.** An old repo name in the post pointed at a renamed,
   healthy project — checking only the URL as written would have produced a
   false "repo doesn't exist".
4. **Decode, never click.** The `secure-data`/shortener decoding revealed the
   entire host set without ever requesting a payload.
5. **Distinguish "removed" from "bot-walled".** Only one of those is a verdict.
6. **Always end with a working alternative** so Boss is not left with only a
   refusal.
