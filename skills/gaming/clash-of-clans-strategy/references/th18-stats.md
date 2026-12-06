# TH18 Verified Stat Bank

**Snapshot date:** 2026-10-26. Pinned to **Town Hall 18** (released
2025-11-17, "Crash Lands"). TH19 not announced; community estimates late 2026.

⚠️ **Re-derive before reusing.** Every number here was pulled from the
Fandom wiki's raw wikitext on 2026-10-26 and verified against
`clashcalculator.com/combo`. Balance patches land monthly — check the
`==History==` table of any page before trusting a figure.

## Spell slot budget (TH18)

| Source | Slots |
|---|---|
| Spell Factory L9 | 10 |
| Dark Spell Factory L8 | 1 |
| Clan Castle L14 | 4 |
| **Total** | **15** |

The slot budget is often the binding constraint, not raw damage.

## Hero equipment (max level)

### Giant Arrow — Archer Queen, Common, Active
Max level 18 (unlocked at TH14 / Blacksmith L7). Pierces every building in a
straight line across the whole village. One-time use per ability.

| Level | Projectile damage |
|---|---|
| 1–2 | 750 |
| 3–5 | 850 |
| 6–8 | 1.000 |
| 9–11 | 1.100 |
| 12–14 | 1.200 |
| 15–17 | 1.350 |
| **18** | **1.500** |

- **2× damage vs Air Defense** (added 2026-05-26 rework) → L18 hits an AD for
  **3.000**. This is why GA is now an AD-specialist weapon, not a generic opener.
- Before the May 2026 rework: L18 was **2.000** flat, 1× vs AD. Any source
  quoting "L18 = 2.000" without mentioning the 2× AD rule is stale.
- Also grants +132 DPS and +581 HP to the Queen.
- Rage Spell does **not** boost the arrow's damage.
- Direction = line from the Queen to her current target.

### Rocket Backpack — Dragon Duke, Epic, Active
Unlocked 2026-04-08 ("Sound of Clash" event) or Trader for 1,500 gems.
Duke dashes in a straight line across the base at 15 tiles/s, damaging
everything in the path. **Untargetable** during the dash; won't trigger traps
or Clan Castle troops, but does reveal Hidden Teslas.

| Level | Ability damage |
|---|---|
| 1–2 | 575 |
| 3–5 | 750 |
| 6–8 | 950 |
| 9–11 | 1.125 |
| 12–14 | 1.325 |
| 15–17 | 1.500 |
| 18–20 | 1.700 |
| 21–23 | 1.875 |
| 24–26 | 2.050 |
| **27** | **2.150** |

- Damage area radius 4 tiles.
- Also grants +86 DPS, +3,200 HP, +2,000 HP recovery at L27.
- 2026-05-26 change: Flame Blower always blows in the **Duke's initial
  direction**, not the Backpack's travel direction.
- Poof: the Duke's pet is transported along and re-placed after the dash.

### Equipment level ceilings
- Common: **18** (TH14+ for full value)
- Epic: **27** (Blacksmith L9)

### Monolith Arrow — Archer Queen, Epic, PASSIVE (NEW, 2026-06-04)
Unlocked in the **Anime Fury Medal Event** (2026-06-04), or Trader for
1,500 gems. **Passive** — not an ability, so it fires with every AQ attack.
The Queen's attacks deal **bonus damage proportional to the target's MAX
HP**, like the Monolith building does.

Three damage tiers by **total housing space deployed** (heroes count 25,
siege 1, spells/pets/subtroops don't):

| Deployed | Tier | L18 | L21 | L27 |
|---|---|---|---|---|
| ≤180 HS | MonolithMod-3 | 12.5% | 13% | **14%** |
| 181–250 HS | MonolithMod-2 | 9.4% | 9.6% | **10%** |
| 251+ HS | MonolithMod-1 | 4.6% | 4.7% | **5%** |

- Bonus damage **cannot** be modified by Rage Spell or difficulty modifiers.
- Damage only drops once the threshold is **surpassed**, not equalled (exactly
  180 HS → still tier 1; exactly 250 HS → still tier 2).
- Best used in **Queen Charge / Queen Walk** (few troops deployed early),
  weakest in a full-army deploy.
- 2026-06-16: the old 460-HS deactivation limit was **removed**.

⚠️ Monolith Arrow (Epic, passive) is a **different item** from Giant Arrow
(Common, active). Boss saying "arrow lv max" is ambiguous — if he owns the
Epic Monolith Arrow, the Queen needs ~14% of the target's max HP per hit
(scaling with troops deployed), not a flat 1.500.

### Monolith (building) — TH18
Max level **5** = **5,959 HP** (wiki `Monolith` page, verified 2026-11-22).
Levels: L1 4,747 · L2 5,050 · L3 5,353 · L4 5,656 · L5 5,959.
**Supercharge L2 = 6,161 HP** (the 6,161 figure on the wiki page belongs to
the supercharge table, not the base level table).
Bonus damage per shot: L5 = 15% of the target's max HP.


### Full equipment damage table (all levels, verified 2026-10-28)

`python scripts/damage_calc.py --equipment-table` dumps this live.

| Equipment | Hero | Max | Notes |
|---|---|---|---|
| Fireball | Grand Warden | L27 | splash radius 4/5/6 tiles, **no falloff** |
| Giant Arrow | Archer Queen | L18 | **2× vs Air Defense** |
| Rocket Backpack (Jetpack) | Dragon Duke | L27 | line dash, radius 4 tiles |
| Spiky Ball | Royal Champion | L27 | **damage PER TARGET**, bounces 2→8 targets |
| Seeking Shield | Royal Champion | L18 | **damage PER TARGET**, always 4 targets (Ground & Air) |
| Flame Blower | Minion Prince | L18 | cone, radius scales with level |

**Fireball** — L1-2:1.500 · L3-4:1.700 · L5:1.800 · L6-7:1.950 · L8:2.050 ·
L9-10:2.200 · L11:2.350 · L12-13:2.650 · L14:2.750 · L15-16:3.100 · L17:3.250 ·
L18-19:3.400 · L20:3.500 · L21-22:3.650 · L23:3.750 · L24-25:3.900 · L26:3.950 ·
**L27:4.100**. Radius: L1-8 = 4 tiles, L9-23 = 5 tiles, L24-27 = 6 tiles.

**Giant Arrow** — L1-2:750 · L3-5:850 · L6-8:1.000 · L9-11:1.100 · L12-14:1.200 ·
L15-17:1.350 · **L18:1.500** (×2 vs AD).

**Rocket Backpack** — L1-2:575 · L3-5:750 · L6-8:950 · L9-11:1.125 ·
L12-14:1.325 · L15-17:1.500 · L18-20:1.700 · L21-23:1.875 · L24-26:2.050 ·
**L27:2.150**.

**Spiky Ball** (per target) — L1-2:1.000×2 · L3-5:1.250×3 · L6-8:1.500×4 ·
L9-11:1.750×5 · L12-14:2.000×6 · L15-17:2.250×6 · L18-20:2.500×7 ·
L21-23:2.750×7 · L24-26:3.000×7 · **L27:3.250×8**.

**Seeking Shield** (per target, ×4) — L1-2:1.000 · L3-5:1.250 · L6-8:1.500 ·
L9-11:1.750 · L12-14:2.000 · L15-17:2.250 · **L18:2.500**.

**Flame Blower** — L1-2:1.300 · L3-5:1.375 · L6-8:1.500 · L9-11:1.750 ·
L12-14:2.000 · L15-17:2.250 · **L18:2.500**.

## Spells

### Earthquake Spell — Dark Spell, 1 housing space
| Level | Building damage | Troop damage | Radius |
|---|---|---|---|
| 1 | 14.5% | — | 3.5 |
| 4 | 25% | — | 4.4 |
| 5 | 29% | — | 4.7 |
| 6 | 29% | 5% | 4.7 |
| 7 | 29% | 10% | 4.7 |
| **8** | **29%** | **14.5%** | 4.7 |

- Damage is % of the building's **MAX** HP, not current HP.
- **Diminishing returns 1/n** on the same building: 1st = 29%, 2nd = 29%/3,
  3rd = 29%/5, 4th = 29%/7.
- **Levels 5→8 do identical 29% to buildings.** Higher EQ only adds troop
  damage. EQ L5 == EQ L8 vs buildings.
- Cannot destroy storages (but CAN damage collectors, Town Hall, Clan Castle).
- **Walls**: 4 EQ always destroy any wall; 3 EQ never do. Wall damage has an
  extra +5(n−1)²% per repeat.
- Drop **highest level first** — the diminishing counter is shared across
  levels, so order matters when mixing EQ levels (e.g. Clan Castle donations).
- Earthquake Boots counts as one EQ use.
- 29% + 9.67% + 5.8% = **44.5%** for 3 EQ. Not 87%.

### Lightning Spell — Elixir, 1 housing space
| Level | Damage |
|---|---|
| 9 | 560 |
| 12 | 680 |
| **13** | **720** |

Flat damage. Cannot hit storages, Town Hall, or Clan Castle.

### Fireball — Grand Warden, Epic, Active
Max level 27 (Blacksmith L9). Splash damage to every building in radius —
**full damage, no falloff**. Targets the *closest defense* (Eagle Artillery
counts as a defense). Damages ground AND air simultaneously.

| Level | Radius | Projectile damage |
|---|---|---|
| 1–8 | 4 tiles | 1,500 → 2,050 |
| 9–14 | 5 tiles | 2,200 → 2,750 |
| 15 | 5 tiles | 3,100 |
| 16 | 5 tiles | 3,100 |
| 17 | 5 tiles | 3,250 |
| **18** | **5 tiles** | **3,400** |
| 19 | 5 tiles | 3,400 |
| 20 | 5 tiles | 3,500 |
| 21–22 | 5 tiles | 3,650 |
| 23 | 5 tiles | 3,750 |
| 24–25 | 6 tiles | 3,900 |
| 26 | 6 tiles | 3,950 |
| **27** | **6 tiles** | **4,100** |

- Splash is **centered on the targeted building**. A 4×4 Eagle Artillery
  fully inside a 5-tile radius takes the full projectile damage.
- 2025-02-10: radius at levels 18–23 was cut 6 → 5 tiles (eSports fairness).
- Rage Spell does not boost the Fireball.
- Fireball + max EQ destroys every building except Town Hall, Eagle Artillery,
  walls, and DE storages (storages are spell-immune).

## Building HP table (TH18, max level)

| Building | Max lvl | HP |
|---|---|---|
| Smasher Guardian | 5 | 16,000 |
| Logger Guardian | 5 | 12,000 |
| Longshot Guardian | 5 | 11,000 |
| Town Hall | 18 | 10,800 |
| Super Wizard Tower | 2 | 6,300 |
| **Revenge Tower** | **2** | **6,200** |
| **Eagle Artillery** | **7** | **6,200** |
| Ricochet Cannon | 4 | 6,100 |
| Air Bombs / Roaster | 10 | 6,000 |
| Clan Castle | 14 | 6,000 |
| Monolith | 5 | 5,959 |
| Monolith **Supercharge L2** | SC2 | 6,161 |
| Scattershot | 7 | 5,800 |
| Multi Archer Tower | 4 | 5,500 |
| Firespitter | 3 | 5,300 |
| Inferno Tower | 12 | 5,100 |
| X-Bow | 13 | 5,000 |
| Lava Launcher | 10 | 4,900 |
| Multi Gear Tower | 3 | 4,350 |
| **Eagle Artillery** | **5** | **5,600** |
| Wizard Tower | 17 | 3,300 |
| Spell Tower | 4 | 3,200 |
| Bomb Tower | 13 | 3,050 |
| Mortar | 18 | 2,550 |
| Cannon | 21 | 2,250 |
| Air Defense | 16 | 2,000 |
| Archer Tower | 21 | 1,800 |
| Hidden Tesla | 17 | 1,750 |
| Air Sweeper | 7 | 1,050 |

**Note the 6,200 tie:** Revenge Tower L2 and Eagle Artillery L7 both sit at
6,200 HP. Always name both when Boss gives only an HP value.

## Clan Castle level ladder (verified 2026-10-30 from wiki wikitext)

Needed because Boss gives CC HP, not the level — and **5,800 HP = CC L13**,
which is a different level from the max L14 (6,000 HP). The EQ math scales
off the same number either way, but name the level so Boss can match it to
his base.

| Level | HP | | Level | HP |
|---|---|---|---|---|
| 1 | 600 | | 8 | 4,400 |
| 2 | 1,200 | | 9 | 4,800 |
| 3 | 1,800 | | 10 | 5,200 |
| 4 | 2,600 | | 11 | 5,400 |
| 5 | 3,000 | | 12 | 5,600 |
| 6 | 3,400 | | 13 | **5,800** |
| 7 | 4,000 | | 14 | **6,000** (max) |

**Scattershot L7 is also 5,800 HP** — a second match for that value. When Boss
says "CC 5800" he names the building, so just confirm the level.

## Earthquake Boots — Barbarian King, Common, Active

Unlocked at Blacksmith completion (TH8+). Max level 18. Alternative to EQ
spells: instant wall destruction + % building damage.

| Level | Building % | Troop % |
|---|---|---|
| 1–2 | 10% | 5% |
| 3–5 | 20% | 10% |
| 6–8 | 30% | 15% |
| 9–11 | 34% | 17% |
| 12–14 | 36% | 18% |
| 15–17 | 38% | 19% |
| **18** | **40%** | **20%** |

- Radius **8 tiles** (16-tile diameter), targets **ground** only.
- **Can damage storages** — unlike normal Earthquake Spells.
- Counts as **one EQ use** for the diminishing-returns counter, and suffers
  the same reduction if the building was already hit by EQ spells.
- Useful note: EQ Boots L18 (40% = 2.320 on a 5.800 HP building) + 1 EQ
  spell (29% = 1.682) + GA (1.500) + Jetpack (2.150) = **7.652 vs 5.800** →
  overkill. So **EQ Boots + GA + Jetpack + 1 Gempa** kills a 5.800 HP CC
  with only **1 spell slot** (the Boots are free — they're an ability).
  Worth mentioning whenever Boss is short on spell slots.

## Worked example — 6,200 HP target

**Setup:** Giant Arrow L18 + Rocket Backpack L27 both hit the same building,
plus Earthquake L8 spells.

```
GA L18 flat          = 1,500
BP L27 flat          = 2,150
                     --------
Combined             = 3,650   → 2,550 HP remaining

EQ #1 = 29% × 6,200  = 1,798   →    752 remaining  ❌ alive
EQ #2 = 29/3 × 6,200 =   599   →    153 remaining  ❌ alive
EQ #3 = 29/5 × 6,200 =   360   →   -207 remaining  ✅ DEAD
```

**Answer: 3 Earthquake spells** (3 spell slots of 15).

### Scenario table — 6,200 HP target

| Scenario | EQ needed | Spell slots |
|---|---|---|
| GA + BP both hit | **3 EQ** | 3 |
| GA + BP + 1 Lightning | 2 EQ also kills | 3 |
| GA + BP + 1 Lightning, only 1 EQ | not enough (32 HP left) | 3 |
| Only BP hits | 13 EQ | 13 |
| Only GA hits | impossible (>15 EQ) | ❌ |
| 3× Lightning L13 alone | not enough (4.040 HP left) | 3 |

### Air Defense variant (GA hits 2×)
AD L16 = 2,000 HP. GA L18 vs AD = **3,000** → already overkills on its own.
GA + 1 EQ kills an AD comfortably.

### Cross-validation
Hand calculation left **152.7 HP** after 2 EQ; `clashcalculator.com/combo`
independently reported **153** remaining. Match confirmed.

## Worked example — 5,800 HP Clan Castle L13 (2026-10-30)

**Setup:** Giant Arrow L18 + Rocket Backpack L27 hit the CC. Boss asked
"berapa gempa?" — answer was **2 Gempa**, using only **2 spell slots**.

```
GA L18 flat           = 1,500
RB L27 flat           = 2,150
                      --------
Combined              = 3,650   → 2,150 HP remaining

EQ #1 = 29% × 5,800   = 1,682   →    468 remaining  ❌ alive
EQ #2 = 29/3 × 5,800 =   561   →     -93 remaining  ✅ DEAD
```

**Answer: 2 Earthquake spells** (2 spell slots of 15). Overkill 93 HP.

**Cross-validated two ways:** `damage_calc.py --hp 5800 --equipment
giant-arrow:18 --equipment rocket-backpack:27` → "2 Gempa (2 slot)", and an
inline Python recompute → 5.892,7 total vs 5.800 HP. Both agreed.

### Scenario table — 5,800 HP CC L13

| Scenario | EQ needed | Spell slots |
|---|---|---|
| GA + Jetpack both hit | **2 EQ** | 2 |
| GA + Jetpack + Fireball L21 | **0 EQ** (flat 7.300 > 5.800) | 0 |
| GA + Jetpack + EQ Boots L18 (40%) | **0 EQ** (flat 3.650 + 2.320 = 5.970) | 0 |
| GA + Jetpack + 1 Lightning L13 (720) | 1 EQ | 2 |
| Only Jetpack hits | 11 EQ | 11 |
| Only GA hits | impossible (max 15 EQ = 5.429 total < 5.800) | ❌ |

Note: Fireball L21 (3.650) + GA (1.500) + Jetpack (2.150) = **7.300 flat**,
which already kills a 5.800 HP CC with **zero spells**. But Fireball is
one-use-per-raid and auto-targets the closest defense — it is often better
spent on a harder target, so don't assume it should go here.

**EQ spell-count method for "only X hits" rows:** the n-th quake does
29%/(2n−1) of max HP, so k quakes = 29% × H × Σ1/(2n−1). Cumulative sums
Σ: 1 → 1.000, 2 → 1.333, 5 → 1.787, 8 → 2.022, 10 → 2.133, 11 → **2.181**,
15 → 2.336. All 15 quakes = **67.7%** of max HP, which is why the wiki says
"quakes alone can never finish a building".

## Worked example — 6,000 HP Clan Castle L14 (2026-11-16)

**Setup:** Boss asked "HP CC 6.000, pake Giant Arrow lv max + Rocket Backpack
lv 20, butuh berapa gempa?" — answer was **4 Gempa** (4 of 15 slots).

```
GA L18 flat           = 1.500
RB L20 flat           = 1.700
                      --------
Combined              = 3.200   → 2.800 HP remaining

EQ #1 = 29% × 6.000   = 1.740   → 1.060 remaining  ❌
EQ #2 = 29/3 × 6.000  =   580   →   480 remaining  ❌
EQ #3 = 29/5 × 6.000  =   348   →   132 remaining  ❌ (nyaris!)
EQ #4 = 29/7 × 6.000  =   248,6 →  -116,6 remaining  ✅ DEAD
```

Total 6.116,6 vs 6.000 HP → overkill 116,6. **Answer: 4 Gempa.**

### Scenario table — 6,000 HP CC L14

| Scenario | Gempa | Slot | Flat total |
|---|---|---|---|
| GA L18 + Jetpack L20 | **4** | 4 | 3.200 |
| GA L18 + Jetpack L27 (2.150) | **3** | 3 | 3.650 |
| GA L18 + Jetpack L20 + Petir L13 (720) | **2** | 2 | 3.920 |
| GA L18 + Jetpack L20 + Fireball L21 (3.650) | **0** | 0 | 6.850 |
| GA L18 + Jetpack L20 + EQ Boots L18 (40% = 2.400) | **1** | 1 | 5.600 |
| GA L18 + Jetpack L27 + EQ Boots L18 (40%) | **0** | 0 | 6.050 |
| Cuma Jetpack L20 kena (GA miss) | ❌ >15 Gempa | — | 1.700 |
| Cuma GA L18 kena | ❌ >15 Gempa | — | 1.500 |

Note the near-miss at 3 Gempa (132 HP left) — worth showing Boss so he sees
why 4 and not 3. Also note Jetpack **L27 → 3 Gempa**, one fewer than L20.

⚠️ **Data fix logged 2026-11-16:** `scripts/damage_calc.py` had
`clan castle: {12: 4500, 13: 5200, 14: 6000}` — wrong. The wiki wikitext
gives **5,600 / 5,800 / 6,000**. The script's table has been corrected.
Always confirm an HP against the wiki before trusting the script.

## Worked example — 5,600 HP Clan Castle L12 (2026-11-16)

**Setup:** Boss asked "CC 5.600, pake Jetpack + Giant Arrow (yang tadi)" — i.e.
GA L18 + Rocket Backpack L20. Answer: **3 Gempa** (3 of 15 slots).

```
GA L18 flat           = 1.500
RB L20 flat           = 1.700
                      --------
Combined              = 3.200   → 2.400 HP remaining

EQ #1 = 29% × 5.600   = 1.624   →   776 remaining  ❌
EQ #2 = 29/3 × 5.600  =   541,3 →   234,7 remaining  ❌
EQ #3 = 29/5 × 5.600  =   324,8 →   -90,1 remaining  ✅ DEAD
```

Total 6.090,1 vs 5.600 HP → overkill 90,1. **Answer: 3 Gempa.**

| Scenario | Gempa | Slot | Flat total |
|---|---|---|---|
| GA L18 + Jetpack L20 | **3** | 3 | 3.200 |
| GA L18 + Jetpack L27 (2.150) | **2** | 2 | 3.650 |
| GA L18 + Jetpack L20 + Petir L13 (720) | **2** | 2 | 3.920 |
| GA L18 + Jetpack L20 + EQ Boots L18 (40% = 2.240) | **1** | 1 | 5.440 |
| GA L18 + Jetpack L20 + Fireball L27 (4.100) | **0** | 0 | 7.300 |
| Cuma Jetpack L20 kena | ❌ >15 Gempa | — | 1.700 |
| Cuma GA L18 kena | ❌ >15 Gempa | — | 1.500 |

## Worked example — 6,100 HP Ricochet Cannon L4 + Fireball (2026-11-16)

**Setup:** "bangunan HP 6.100, pake Fireball lv max, berapa gempa?" —
Fireball L27 (4.100, radius 6 tiles, no falloff). Answer: **2 Gempa**.

```
FB L27 flat           = 4.100   → 2.000 HP remaining

EQ #1 = 29% × 6.100   = 1.769   →   231 remaining  ❌ (nyaris!)
EQ #2 = 29/3 × 6.100  =   589,7 →  -358,7 remaining  ✅ DEAD
```

| Scenario | Gempa | Slot | Flat total |
|---|---|---|---|
| Fireball L27 (max) | **2** | 2 | 4.100 |
| Fireball L21 (3.650) | **3** | 3 | 3.650 |
| Fireball L27 + Petir L13 (720) | **1** | 1 | 4.820 |
| Fireball L27 + EQ Boots L18 (40% = 2.440) | **0** | 0 | 6.540 |
| Cuma Gempa | ❌ >15 Gempa | — | — |

## Quick-answer table — CC HP ladder × equipment (verified 2026-11-16)

| Target | GA L18 + Jetpack L20 | GA L18 + Jetpack L27 | Fireball L27 | Fireball L21 |
|---|---|---|---|---|
| CC L14 — 6.000 HP | 4 Gempa | 3 Gempa | — | — |
| Ricochet Cannon L4 — 6.100 HP | — | — | 2 Gempa | 3 Gempa |
| CC L13 — 5.800 HP | 3 Gempa | 2 Gempa | — | — |
| CC L12 — 5.600 HP | 3 Gempa | 2 Gempa | — | — |

Common bonus combos: +1 Petir L13 (720) saves 1 Gempa · +EQ Boots L18 (40%)
saves 2 Gempa · +Fireball L27 = 0 Gempa (flat 7.300 > any CC HP) · only one
equipment landing = **impossible** (>15 Gempa; 15 Gempa = 67,7% of max HP).

## Self-audit checklist — the calc script's inline HP table

`scripts/damage_calc.py` keeps its **own** copy of the building-HP table
(`BUILDING_HP`). It has already drifted once (Clan Castle, 2026-11-16). When
you use a building for the first time in a while, pull the wiki row and diff
it against the script. One command per building:

```bash
cd <skill_dir>/gaming/clash-of-clans-strategy
python scripts/coc_wiki.py --page Clan_Castle --levels 10 11 12 13 14
python scripts/damage_calc.py --lookup "Clan Castle"
```

The wiki row is the truth. If the script disagrees, patch
`BUILDING_HP["<building>"]` in `scripts/damage_calc.py`, then note the fix
in this file so the next session knows the value was re-verified and when.

Not yet re-audited against the wiki (only Clan Castle was, on 2026-11-16):
every other building in `BUILDING_HP` still carries its 2026-10-26 snapshot.

## TH18 structural changes worth remembering

- **Town Hall weapon removed.** Replaced by **Guardians** (Smasher, Longshot,
  Logger) — only **one defends at a time**, so max one (L5) rather than three
  at L2. TH itself no longer counts as a defensive building, so
  defense-targeting troops walk past it.
- **Revenge Tower** — dormant at start, wakes at 5 / 25 / 50 buildings
  destroyed (thresholds raised from 5/20/40 on 2026-01-28). Stage 3 bounces
  to 3 targets. Built and upgraded with **Dark Elixir**.
- **Super Wizard Tower** ×2 — merge two L17 Wizard Towers. Attack chains to
  up to **15** nearby enemies. Plus 1 more Wizard Tower (6 total).
- No new troops/spells at TH18 — Meteor Golem unlocks at TH17, Totem Spell at
  TH16.
- Pet: **Greedy Raven** (Pet House L12).
- Army Camp L14 = 352 troop; Clan Castle L14 = 55 troop / 4 spells / 2 siege.
- Laboratory max L16.
- Hero caps: BK/AQ 110, Minion Prince 95, Grand Warden 85, Royal Champion 55,
  Dragon Duke 25.
- **All merges are mandatory** before upgrading to the next TH (both TH17→18
  and TH18→19 required every available merge).
- Walls: 325 pieces, level 19.
- 18 buildings accept Supercharges; charges are wiped when the building gains
  a new level, so do them last.

## Other current-meta facts (2026-10)

- October 2026 balance: nerf to Dragon Duke's **Fire Heart** (bonus damage
  removed, −8% bonus HP, healing 150→140 HP/s at max), nerf to Ruin Witch's
  **Ruin Knights** (housing 20→18 so Spring Traps can launch them, plus
  speed/HP/damage cuts), buffs to Hog Rider / Miner / P.E.K.K.A / Meteor Golem,
  buff to Archer Queen's **Frozen Arrow** (+5% slow per level, damage 168→175 at
  max), buff to Minion Prince's **Portal Pendant** (+1,200 bonus HP at max).
- Ruin Witch had the highest 3-star rate of any meaningfully-used troop
  (~76%) before the October nerf.
- Clash-O-Ween 2026 ran 1–31 October ("Cosmic Curse: Portal Panic").
