---
name: clash-of-clans-strategy
description: "Use when answering Clash of Clans questions."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [gaming, clash-of-clans, coc, strategy, damage-calculator, town-hall]
    related_skills: [grounded-citations, blocked-page-recovery]
---

# Clash of Clans Strategy

Answers CoC mechanics questions from **verified current game data**, not from
model memory. CoC is a live-service game: a new Town Hall roughly yearly plus
monthly balance patches. Training data goes stale — in the first session of
this skill, Boss corrected "max TH 17" to "max TH 18" because the model
answered from stale priors. **Never quote a CoC stat without checking the
wiki table it comes from.**

## When to Use

- Boss asks anything about Clash of Clans: Town Hall levels, unlocks, troops,
  spells, hero equipment, pets, defenses, war, base layout, army comps
- Damage math: "berapa spell gempa biar building 6.200 HP ancur",
  "GA + Jetpack cukup ga?", "zapquake pattern-nya gimana"
- "Cuma HP building 6.200 itu yang mana?" — enumeration questions
- Meta/balance: "meta sekarang apa", "update bulan ini apa aja"

## Output style for Boss

Answer in **Indonesian**, kawaii-but-substantive tone (he's the Boss).
Lead with the direct answer, then show the math. Markdown tables are fine on
Telegram. Concrete numbers over adjectives.

⚠️ Keep the reply **fully Indonesian** — do not let English or Chinese source
text bleed through when paraphrasing wiki tables. Quote numbers, not prose.

⚠️ This applies to your **own prose too**, not just quoted source text. When
writing the answer, check that no stray non-Indonesian fragment slipped into a
sentence you authored (this happened on 2026-10-30: a stray CJK fragment landed
mid-sentence in the splash-reach answer). If it slipped through once, it can
slip through again — re-read the final message before sending.

For splash/geometry answers, the shape Boss wants is:

- **One line per building**: ✅ kena / ⚠️ borderline / ❌ nggak kena, with the
  distance in tiles in parentheses.
- **The numbers**: radius vs distance, damage vs HP, leftover HP.
- **The concrete fix**: how many Earthquakes / what level.
- **Caveat only where real** — the auto-target rule (Fireball hits the closest
  defense, not what you want) is worth one line; do not pad with generic
  warnings.

## The rule: verify, don't recall

Before answering any stat question, establish three things:

1. **Current max Town Hall + latest patch date** — Supercell blog
   (`supercell.com/en/games/clashofclans/blog/...`) + the wiki's TH guide
2. **The exact stat value** — from the wiki stats table, via the API below
3. **Whether a balance patch moved it** — the wikitext `==History==` table
   records every rebalance with old → new values

The History table is the step most often skipped and it is the one that
prevents confidently wrong answers. Example from the first session: Giant
Arrow L18 was 2,000 damage, then the May 2026 rework made it **1,500 flat but
2× vs Air Defense** — a page that quotes only "L18 = 2,000" is wrong for the
current game.

## Fetching exact game data (MediaWiki API)

The Fandom wiki exposes raw wikitext. This is the authoritative, parseable
source for every stat table — far better than reading a rendered page or
trusting a search snippet.

```bash
curl -sL --max-time 20 -A 'Mozilla/5.0' \
  'https://clashofclans.fandom.com/api.php?action=parse&page=<PAGE>&prop=wikitext&format=json&formatversion=2'
```

Non-obvious details that cost time if unknown:

- `formatversion=2` makes `parse.wikitext` a **plain string** (not a dict).
- Some pages contain **raw control characters** → `json.loads(..., strict=False)`
  is required or it raises `Invalid control character at: line 1 column N`.
- **Page titles vary.** Buildings live under a `/Home_Village` suffix
  (`Air_Defense/Home_Village`, `Town_Hall` is bare, `Clan_Castle` is bare,
  `Eagle_Artillery` is bare). Try the suffixed form, fall back to the bare
  form — check both before concluding a page doesn't exist.
- Stat tables sit after a `!Hitpoint` / `!Hitpoints` anchor, rows split on
  `|-`, the level is the first `|N` cell, and the HP is the plain numeric
  cell just before the cost cell.

`scripts/coc_wiki.py` does all of this (fetch + title fallback + table parse):

```bash
python scripts/coc_wiki.py --page Air_Defense --levels 15 16 17
python scripts/coc_wiki.py --page Earthquake_Spell --history
python scripts/coc_wiki.py --page Giant_Arrow --raw > /tmp/ga.wiki
```

**Hero equipment pages need `--raw`, not `--levels`.** `Giant_Arrow` and
`Rocket_Backpack` use a `rowspan="2"` header layout the table parser can't
match, so `--levels 18` returns "(no stats table found)". Dump the wikitext
and grep the damage row instead:

```bash
python scripts/coc_wiki.py --page Giant_Arrow --raw > /tmp/ga.wiki
grep -n -E '^\|1[5-8]\|' /tmp/ga.wiki    # → |18||class="change-highlight"|1,500|...
```

If the helper errors for any reason, fall back to the raw curl above (it is
the call that was actually verified working) and parse in-line — never let a
script failure stall the answer.

### Verify the script's inline HP tables against the wiki (once per quarter)

`scripts/damage_calc.py` carries **its own copy** of the building-HP table.
That copy can silently drift from `references/th18-stats.md` and from the
live game. On 2026-11-16 the script said `clan castle: {12: 4500, 13: 5200,
14: 6000}` while the wiki wikitext said **5,600 / 5,800 / 6,000** — a 600 HP
error on L13 that would have flipped the Gempa count on any non-max CC.

Whenever you look a building's HP up, confirm it **twice**: once from the
wiki (`--page <Building> --levels ...`) and once from the script
(`--lookup "<Building>"`). If they disagree, **fix the script's table** and
say so in your reply. When in doubt, drive the calc with `--hp <N>` so the
number comes from the wiki side.

## Splash-reach questions (screenshot of a base) — different class, fast path

This is a **separate question type** from damage math: "kalo fireball di [X], kena
[sama] [Y] engga?" — Boss sends a **photo of a base** and asks which buildings a
splash spell reaches. The Speed Rule's 4-step script does **not** apply (there is no
HP to look up first); instead the answer is **geometry + verified spell radius**.

**Do this, in this order:**

1. **Get the spell's exact numbers from the wiki** (radius + damage at Boss's level) →
   `references/fireball-splash-reach.md` has the full Fireball table, or fetch it.
2. **Check the spell's immunity rules** from the reference table. Most people get this
   backwards: the **Clan Castle is immune to Lightning but NOT to Earthquake**, the
   **Eagle Artillery IS spell-damageable** (EQ + Lightning both work), and **storages
   are immune to all spells**.
3. **Identify the buildings in the photo** — build a **montage** of wiki reference
   renders (top row) against your photo crops (bottom row) and send it to
   `vision_analyze` in **one** call. Recipe for fetching the wiki renders is in the
   reference file.
4. **Measure the distance in tiles** using a known footprint as the ruler
   (AD 3x3, CC 3x3, Eagle 4x4, TH 4x4). Wall-post spacing gives a rough sanity check
   (≈24–26 px/tile on a typical phone photo).
5. **Answer with a tile RANGE, not a fake-precise number** (base photos are shot at an
   angle). Say ✅ / ⚠️ / ❌ per building, show the radius comparison, and give the
   concrete fix (e.g. "butuh tambah 1 Gempa L8").

### ⚠️ The trap in this question type

The Fireball **cannot be aimed** — it always hits the **closest defense**, regardless
of distance. So "will it hit the Eagle?" really means "is the Eagle inside the
5-tile radius of the *closest* defense, which is where the splash lands". Never
promise Boss a specific target; explain the auto-target rule instead.

### 🚨 HARD STOP RULE — do not do forensic vision archaeology

This has now burned **twice** on 2026-10-30. The first blow-up ran ~60 tool
calls (ruler overlays, autocorrelation, ~8 montages, per-crop vision) for a
question that needed one montage and one ruler; the run got cut off
mid-verification and Boss had to correct it. The **same session repeated it**
on a second base-photo question and hit the max-tool-iterations cap.

Concrete budget for ANY base-photo question — **6 tool calls max**:

| # | Call | Purpose |
|---|---|---|
| 1 | 1 wiki fetch (spell radius + damage) | the numbers |
| 2 | 1 `execute_code` — build the montage (wiki refs vs photo crops) | ID buildings |
| 3 | 1 `vision_analyze` on that montage | read the IDs |
| 4 | 1 `execute_code` — ruler overlay on the 2–3 relevant buildings | measure tiles |
| 5 | 1 `vision_analyze` on the ruler | read the distances |
| 6 | answer | done |

If you reach call 6 without an answer, **answer with what you have** and name the
uncertainty. Do NOT add a 7th montage "to be sure". Repeating the montage with a
different layout is the exact failure mode — it produced ~8 montages in one run
and still didn't converge.

Corollaries:
- **One image, one question.** Ask `vision_analyze` for everything you need
  from a crop in a single prompt (ID + position + extent), not a chain of
  narrowing prompts on the same crop.
- **Never trust hand-counted wall segments as a ruler.** Autocorrelation on a
  perspective-distorted phone photo gave 20–27 px/tile across different wall
  runs in the same image. Use building footprints (AD 3×3, CC 3×3, Eagle 4×4,
  TH 4×4) as the ruler; wall spacing is a sanity check only (≈24–26 px/tile).
- If the photo is too ambiguous to identify a building confidently, **say which
  building you could not ID and answer for the rest** instead of grinding.

## Damage math procedure

1. **Building HP** at max level for the current TH (see
   `references/th18-stats.md` for the full table; re-derive when the TH moves).
2. **Flat damage** of each ability at max level (Giant Arrow, Rocket Backpack).
3. **Earthquake is % of the building's MAX HP**, with **diminishing returns
   1/n** per repeat on the same target: 1st = 29%, 2nd = 29%/3, 3rd = 29%/5.
   Levels 5→8 all do **29% building damage**; levels 6→8 only add *troop*
   damage, so do not mistake a higher EQ level for more building damage.
4. **Spell-slot budget** — Spell Factory L9 (10) + Dark Spell Factory L8 (1)
   + Clan Castle L14 (4) = **15 slots** at TH18. The slot budget, not the
   damage, is often the binding constraint. State the slot cost in the answer.
5. Sum, compare to HP, report the margin.

### Reading Boss's equipment levels

Boss states levels loosely: **"lv max"** = GA L18 (Common ceiling), Fireball
and Jetpack max = L27 (Epic ceiling). When he says **"jetpak lv 20"**,
Jetpack L20 = **1.700** — *worse* than the script's default L27 (2.150), and
that 450-damage gap is one whole Earthquake spell. Always pass the level he
actually named: `--equipment rocket-backpack:20`.

Show the **near-miss line** in the math block (e.g. "EQ #3 → 132 HP remaining
❌ nyaris!") so Boss can see *why* the count is 4 and not 3 — the boundary
cases are where he asks follow-ups.

### Cross-validate every calculation (mandatory)

Hand-computed CoC damage numbers must be checked against an independent
calculator before being delivered.

**Preferred: the offline script.** `scripts/damage_calc.py` is a valid
independent check — it runs in ~0.1s from inline TH18 tables, needs no browser,
and needs no external site. Cross-check by (a) running the script and (b)
recomputing the same numbers in one inline Python block. Two paths agreeing is
the check. Example from 2026-10-30: script said 2 Gempa (5.892,7 vs 5.800 HP);
inline recompute said 2 Gempa (overkill 92.7). Match → deliver.

**Browser calculator sites — only if Boss asks for sources or the number is
surprising.** Note these have varying protection and several sit behind Vercel
Security Checkpoint, which costs minutes and often fails headless:

- `clashcrafter.com/zapquake` — works, not Vercel-protected
- `clashcalculator.com/combo` — building-HP table per TH + equipment combos
- `cocdamagecalculator.netlify.app` — advanced, per-tick resolution

In the first session the hand calculation left **152.7 HP** and
clashcalculator reported **153** — a match, which is what made the answer
trustworthy. If your number and the calculator disagree, re-check the
assumptions before answering, and say which is right.

## Identifying a building from its HP

When Boss gives only an HP value ("bangunan yang HP nya 6200"), there may be
**multiple** matches — at TH18, 6,200 HP is both **Revenge Tower L2** and
**Eagle Artillery L7**. Enumerate the candidates from the HP table, name
them, and note that the damage math is identical because EQ scales off the
same HP. Don't silently pick one.

## Support files

- `references/th18-stats.md` — verified stat bank for the current TH: hero
  equipment values (incl. **Earthquake Boots** L1–18), spell values, spell-slot
  budget, full building-HP table, **Clan Castle level ladder (CC 5.800 HP =
  L13)**, worked GA+BP+EQ examples for 6.200 / 5.800 / **6.000 HP** targets,
  and a **self-audit checklist for the calc script's inline HP table** (it
  has drifted from the wiki before — verify before trusting it).
- `references/fireball-splash-reach.md` — **Fireball table (radius + damage per level)
  and spell-immunity matrix** (CC immune to Lightning but not EQ; Eagle IS
  spell-damageable; storages immune to all spells), building footprints, worked
  splash-reach examples, **how to download wiki reference renders**, how to identify
  buildings from a photo, and how to measure tiles.
- `scripts/coc_wiki.py` — fetch + parse CoC wiki stat tables via the
  MediaWiki API.
- `scripts/damage_calc.py` — **fast one-shot damage calculator**. Use this
  for "berapa gempa/petir buat bunuh X" questions. Runs in ~0.1s offline
  from inline TH18 stat tables; no browser, no calculator site. **Pass
  `--equipment` explicitly when Boss names a subset** — the default set is
  fireball + GA + Jetpack.

## Speed rule — Boss's exact flow, seconds not minutes

**Boss's rule (2026-10-28), verbatim:**
> "cari aja bangunan tersebut punya hp berapa, terus kan lv gempa nya pasti
> udah lv5 max 29%, terus skill fireball nya tinggal cari, terus giant arrow
> sama jetpack nya, abistu baru kamu itung. gausah berbelit sana sini"

Do exactly these four steps, in this order, then answer. Nothing else.

1. **Cari HP bangunan** → `python scripts/damage_calc.py --lookup "<Building>"`
   or `--building "<Building>" --level N`
2. **Gempa = 29% dari MAX HP** (EQ L5–L8 semua identik). Diminishing:
   29% → 29/3 → 29/5 → 29/7.
3. **Ambil equipment: Fireball, Giant Arrow, Rocket Backpack (Jetpack)**
   → levels Boss punya, cek tabel di `references/th18-stats.md`.
4. **Itung** → berapa Gempa yang perlu.

**Do NOT** launch a browser, hit calculator sites, or re-derive stats for
this. On 2026-10-28 Boss complained the answer took many minutes when the
math is 3 seconds — the delay was over-engineered validation (headless
Chrome, Vercel checkpoint, 4 calculator sites over raw CDP). Never again.

```bash
# the whole thing, one command, ~0.1s, offline
python scripts/damage_calc.py --building "Eagle Artillery" --level 5

# with per-equipment scenarios (GA & Jetpack are aimed - they may miss)
python scripts/damage_calc.py --building "Eagle Artillery" --level 5 --scenario

# one-liner for chat
python scripts/damage_calc.py --building "Eagle Artillery" --level 5 --quick
```

### ⚠️ `--equipment` is repeatable — and the DEFAULT includes Fireball

The script's default equipment set is **fireball + giant-arrow + rocket-backpack**.
If Boss names only a subset ("pake giant arrow sama jetpack", "cuma fireball +
gempa"), the default silently adds the missing pieces and produces a **wrong,
too-cheap answer**.

```bash
# WRONG for "pake GA + Jetpack saja" — default adds Fireball L18 (3.400)
python scripts/damage_calc.py --hp 5800

# RIGHT — name every piece Boss asked for, and only those
python scripts/damage_calc.py --hp 5800 --equipment giant-arrow:18 --equipment rocket-backpack:27

# RIGHT — Fireball at Boss's ACTUAL level (script default is L18, not L21)
python scripts/damage_calc.py --hp 5800 --equipment fireball:21
```

Check Boss's stated equipment level against the script default before trusting
the output. On 2026-10-30 Boss said "fb lv 21" while the script defaults to
Fireball L18 (3.400 vs 3.650) — a 250-damage gap that can flip a Gempa count.

**⚠️ `--scenario` rows are hardcoded around Fireball.** When you pass a custom
equipment set (e.g. GA + Jetpack only), the script still prints rows named
"Cuma Fireball yang kena", "Giant Arrow + Fireball", "Jetpack + Fireball" —
even though Fireball isn't in your set, so those rows read as nonsense
("TIDAK BISA ❌" for a build that never included a Fireball). Treat the
scenario printout as valid **only for the "Semua equipment kena" row** when
you override `--equipment`; compute the other scenarios yourself with a small
inline loop over the same EQ formula.

### Cross-validate against the offline script, not a browser

`scripts/damage_calc.py` **is** the cross-validator. Cross-check by (a) running
the script and (b) recomputing the same numbers in one inline Python block.
Two independent paths agreeing is the check. No browser, no Vercel checkpoint,
~0.1s each.

Example (2026-10-30, CC 5.800 HP, GA L18 + Rocket Backpack L27): script said
2 Gempa (total 5.892,7 vs 5.800); inline recompute said 2 Gempa (overkill
92.7). Match → answer.

Only reach for browser calculator sites when Boss asks for sources or the
number is surprising. **ClashCrafter** (`clashcrafter.com/zapquake`) is the
one that works — it is not Vercel-protected. `clashcalculator.com/combo`,
`zapquake.com`, and `clash-bases.com/tools/zapquake` all sit behind Vercel
Security Checkpoint for headless browsers. Use `--verify` (checks the wiki
`==History==` table for a patch in the last 90 days) instead of a browser.

### Always give the scenario breakdown

Fireball (Grand Warden) has splash radius → always hits.
Giant Arrow (Archer Queen) fires one arrow in a line → may miss.
Rocket Backpack (Dragon Duke) dashes a line → may miss.

So the honest answer is per-scenario, and `--scenario` prints exactly that:
all hit / Fireball only / GA+Fireball / Jetpack+Fireball. Boss wants the
spell count for the case that matters to him — usually "Cuma Fireball yang
kena" if the GA/Jetpack aren't lined up on the Eagle.

### Cross-validation: one calculator, not four

Only cross-validate when the number is surprising, the target is new, or
Boss asks for sources. Use the offline script (above) first — it is instant
and needs no browser.

## Pitfalls

- **Trusting the calc script's inline HP table over the wiki.** The script
  carries its own copy of the building-HP table and it drifted on 2026-11-16
  (Clan Castle L12/L13 were 4.500/5.200 in the script, 5.600/5.800 in the
  wiki). Cross-check the wiki first; fix the script when they disagree.
  Prefer `--hp <N>` when the wiki number is already known.
- **`coc_wiki.py --levels` fails on hero equipment pages** (`Giant_Arrow`,
  `Rocket_Backpack`) — their `rowspan="2"` headers break the table parser and
  it returns "(no stats table found)". Use `--raw` + grep instead. The script
  working does NOT mean the equipment doesn't exist.
- **Boss uses wrong/informal names for hero equipment.** He said "Jetta Pack"
  and later just "jetpack" for the **Rocket Backpack** (Dragon Duke), and
  "FB" for Fireball. Searching the wiki for the literal name returns **zero
  results** — `srsearch "Jetta"` → `[]`. Do not conclude the thing doesn't
  exist. Map the slang to the canonical page first:

  | Boss says | Actual |
  |---|---|
  | jetpack / jetta pack / RB | **Rocket Backpack** (Dragon Duke) |
  | FB / fireball | **Fireball** (Grand Warden) |
  | GA / giant arrow | **Giant Arrow** (Archer Queen) |
  | gempa | **Earthquake Spell** |
  | EQ boots / boots | **Earthquake Boots** (Barbarian King) |
  | RB | **Revenge Tower** in building context, Rocket Backpack in equipment context — disambiguate |

  Canonical pages: `Rocket_Backpack`, `Giant_Arrow`, `Fireball`,
  `Earthquake_Spell`, `Earthquake_Boots`, `Spiky_Ball`, `Seeking Shield`,
  `Flame Blower`, `Rocket_Spear`. `Hero_Equipment` lists all of them with
  the hero each belongs to — fetch that page when a name is unclear.

- **Answering CoC stats from memory.** The single most common failure. A new
  TH or a balance patch invalidates training-data priors. Verify first.
- **Skipping the `==History==` table.** It is where every rebalance lives
  (old → new values). A current-looking table can still carry a stale number
  if you read the wrong column or the wrong level row.
- **Reddit is 403 to `web_extract`** (both `www.` and `old.`). Don't retry it
  in a loop — go to the MediaWiki API for stats and to the community
  calculator sites for validation. That's the working alternative.
- **Confusing EQ building-damage % with troop-damage %.** Levels 6–8 look
  different in the table but do identical 29% to buildings.
- **Forgetting GA's 2× vs Air Defense.** It changes the answer qualitatively
  (an AD dies to GA + 1 EQ instead of 3).
- **Forgetting the diminishing-return curve.** "3 EQ = 87% damage" is wrong;
  3 EQ = 29 + 9.7 + 5.8 = **44.5%** of max HP.
- **Ignoring the spell-slot cost.** 13 EQ (BP-only) is technically possible at
  TH18 but leaves 0 slots for anything else.
- **Assuming one ability hit the building.** Give the answer per scenario
  (both abilities hit / only GA hits / only BP hits) — the numbers differ
  enormously and Boss's question rarely specifies.
- **Stale TH data in the reference file.** `references/th18-stats.md` is
  pinned to TH18; when TH19 lands, re-derive before reusing.
- **Misreading the wiki's "Fireball + max EQ destroys everything except the Eagle"
  line as an immunity list.** It is not. The Eagle Artillery **is** damaged by
  Earthquake and Lightning spells; it is simply expensive (6.200 HP). Only
  **storages** are truly spell-immune. Check
  `references/fireball-splash-reach.md` before telling Boss a building "can't
  be spelled".
- **Getting the Fireball radius wrong from a stale page.** Levels 18–23 are
  **5 tiles**, not 6 — the 6→5 cut shipped 2025-02-10. Boss's L21 = 5 tiles.
- **Believing the Fireball can be aimed at a chosen building.** It always
  targets the **closest defense**, so the splash centre is not under your control.
- **Passing a `static.wikia.nocookie.net` URL straight to `vision_analyze`.**
  It returns 403. Download the image to a local file first, then pass the local
  path.
- **Grinding vision forensics on a base photo.** One montage (wiki refs vs photo
  crops) + one ruler overlay is enough. See the splash-reach fast path above.
  The 6-call hard budget is binding — do not exceed it.
- **Using the calc script's default equipment set when Boss named a subset.**
  The default is fireball + GA + Jetpack. See the `--equipment` section above.
- **Assuming the script's default equipment level matches Boss's.** Script
  defaults: Fireball L18, Giant Arrow L18, Rocket Backpack L27. Boss said
  "fb lv 21" this session — the 250-damage gap matters.
