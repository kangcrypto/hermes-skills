# Fireball & splash-reach reference (verified 2026-10-30)

Everything below was pulled from the Fandom wiki **raw wikitext** via the MediaWiki
API on 2026-10-30, not from model memory. Re-verify if a patch lands.

## Fireball (Grand Warden, Epic, Active) — full table

`!Damage Radius` / `!Projectile Damage` from the `Fireball` page.

| Level | Radius | Damage |
|---|---|---|
| 1–2 | 4 tiles | 1.500 |
| 3–4 | 4 tiles | 1.700 |
| 5 | 4 tiles | 1.800 |
| 6–7 | 4 tiles | 1.950 |
| 8 | 4 tiles | 2.050 |
| 9–10 | 5 tiles | 2.200 |
| 11 | 5 tiles | 2.350 |
| 12–13 | 5 tiles | 2.650 |
| 14 | 5 tiles | 2.750 |
| 15–16 | 5 tiles | 3.100 |
| 17 | 5 tiles | 3.250 |
| 18–19 | 5 tiles | 3.400 |
| 20 | 5 tiles | 3.500 |
| **21–22** | **5 tiles** | **3.650** |
| 23 | 5 tiles | 3.750 |
| 24–25 | 6 tiles | 3.900 |
| 26 | 6 tiles | 3.950 |
| 27 | 6 tiles | 4.100 |

**Boss's Fireball L21 = 3.650 damage, radius 5 tile.**

`==History==` on the same page:
- 2024-04-17 — fixed a bug where splash could only hit ground *or* air; now both.
- 2025-02-10 — radius at levels 18–23 cut 6 → 5 tiles (eSports fairness). A page that
  says "L21 = 6 tiles" is stale.

## Fireball mechanics (wiki wording)

- *"Throws a giant exploding fireball at the closest defense."*
- *"It targets the closest defense available (**irrespective of its distance to it**).
  If there are no defenses to target, the Fireball will go for the closest target it can
  find; this target can either be grounded or aerial."* → **you cannot aim it.**
- *"The Fireball can damage both ground and air simultaneously with its splash damage,
  regardless of where it hits."*
- Splash is **centred on the targeted building**, **full damage, no falloff**.
- *"Out of all sources of splash damage in the game, the Fireball has the largest splash
  radius"* — true only at L24–27 (6 tiles); L1–8 (4 tiles) is beaten by Scattershot's
  5-tile cone.
- The unassigned Crafting Station and *inactive* defenses are valid targets.
- Invisibility / Overgrowth spells filter the target but also **prevent damage** to
  covered buildings — they are for steering, not for sniping.
- Can wipe Clan Castle troops in the radius (hits ground + air). With a high enough
  Fireball + 1–2 Earthquakes you can destroy the CC so it never deploys.
- At TH18 the Inferno Artillery is *targetable* by the Fireball (it is no longer a
  defense).

## Spell immunity rules (the part people get wrong)

| Target | Lightning | Earthquake | Fireball | Notes |
|---|---|---|---|---|
| Gold / Dark Elixir Storage | immune | immune | immune | "storage buildings cannot be damaged by spells" |
| Town Hall | immune | damageable | damageable | needs 3 EQ to kill |
| **Clan Castle** | **immune** | **damageable** | **damageable** | *"immune to Lightning Spells, like the storages, but not Earthquake Spells"* (2020-12-07) |
| **Eagle Artillery** | damageable | damageable | damageable | *"A level 2 Eagle Artillery can be destroyed by 6 level 8 Lightning Spells and 1 level 5 Earthquake Spell"* |
| Walls | immune | damageable | immune | 4 EQ always break any wall; 3 EQ never do |

- Fireball + max EQ *"will destroy every single building except the Town Hall, Eagle
  Artillery, Walls, and Dark Elixir Storage"* — that sentence is about the *combo
  reliably reaching everything*, **not** an immunity list for the Eagle. The Eagle IS
  damaged by EQ and Lightning (see row above). Do not tell Boss the Eagle can't be
  spelled.
- Jump Spell does no building damage itself; it exists to let melee reach a target
  through walls.

## Key building footprints + HP (for tile rulers and leftover-HP math)

| Building | Size | HP |
|---|---|---|
| Air Defense | 3x3 | L16 = 2.000 (700 DPS) |
| Clan Castle | 3x3 | L1 600 · L8 4.400 · **L9 4.800** · L14 6.000 (troop cap L9 45, spell cap L9 1) |
| Eagle Artillery | 4x4 | L1 4.000 · L5 5.600 · L7 6.200 (merges into Inferno Artillery at TH17, `TH17=0`) |
| Town Hall | 4x4 | L18 = 10.800 |

## Worked splash-reach answer (Fireball L21 → AD, radius 5 tiles)

- **Eagle** at ~4–4,5 tile from the AD centre → inside the 5-tile radius → **kena**,
  3.650 flat. Eagle L7 (6.200 HP) → **2.550 HP left**.
- **Clan Castle** at ~5,5–6 tile → outside the radius → **tidak kena** (borderline:
  the near corner may clip, so say ⚠️ and give the fix).
- **Kill a CC L9 outright**: Fireball 3.650 + EQ L8 (29% × 4.800 = 1.392) = 5.042 >
  4.800 → **1 Gempa cukup**.
- **Kill an Eagle L7**: Fireball 3.650 + EQ#1 1.798 → 752 left; + EQ#2 599 → 153 left;
  + EQ#3 360 → dead. **3 Gempa**.

## Getting wiki reference renders (working recipe)

To identify a building in a photo, you need the wiki's own render.

1. **Find the exact filename.** The `pageimages` prop returns `NONE` for most building
   pages — useless here. Use the `images` prop to list candidates, or go straight to a
   known filename:
   ```
   action=query&titles=File:Air%20Defense16.png&prop=imageinfo&iiprop=url&iiurlwidth=380&format=json&formatversion=2
   ```
   → `query.pages[0].imageinfo[0].thumburl`
2. **Download with a browser-ish header set** (plain urllib gets 403):
   ```
   curl -sS --max-time 15 \
     -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36' \
     -H 'Referer: https://clashofclans.fandom.com/' \
     -H 'Accept: image/avif,image/webp,*/*' \
     -o out.webp "<thumburl>"
   ```
   The file may be **WebP despite the `.png` name** — PIL opens it fine, but `file` will
   say "RIFF ... Web/P".
3. **Fallback URL pattern** if the API lookup fails: hash the filename,
   `md5(filename)` → the first two hex chars are the path segment:
   `https://static.wikia.nocookie.net/clashofclans/images/{h[0]}/{h[0:2]}/{filename}/revision/latest`
4. ⚠️ **`vision_analyze` on a raw `static.wikia.nocookie.net` URL returns 403.**
   Always download to a local file first and pass the **local path** to vision.

## Identifying CoC buildings from a photo

Build a **montage**: wiki renders on the top row, your photo crops on the bottom row,
one montage image, one vision call. That is far cheaper than describing each crop in
separate calls.

Recognisable shapes (as rendered in-game, gold/blue TH18 skin):

- **Air Defense** — squat tower on a wooden barrel base, 3–4 missile pods on top,
  blue+gold. Distinct from everything else.
- **Eagle Artillery** — golden/teal mechanical bird, wings spread, on a gold pedestal.
- **Clan Castle** — squat stone keep with a **teal/blue roof, gold trim, diamond on top**.
- **Town Hall** — large gold multi-tower complex with a purple/teal core.
- **Dark Elixir Storage** — dark faceted vessel, black/gold, on legs.
- **Monolith** — dark stone spire with gold.
- **Furnace** — small, red glowing core.

Gotcha: the **navy dome with a glowing orange core** is *not* an Air Defense — it is a
storage/furnace-type building. Air Defense always has missile pods.

## Measuring tiles from a photo

- **Use a known footprint as the ruler**: AD 3x3, CC 3x3, Eagle 4x4, TH 4x4. Draw a
  PIL ruler overlay on the crop and read the edges off the tick marks.
- Wall skins repeat their posts every ~12 px in a typical phone photo → **1 tile ≈
  24–26 px**. Autocorrelation over wall bands is noisy and skin-dependent — treat it
  as a sanity check only, never as the primary measurement.
- **Radius is edge-to-edge.** For splash, compare *centre distance ± half the target's
  footprint* against the radius; a 4x4 Eagle whose centre is 4,5 tiles away still
  overhangs the circle, and a 3x3 CC whose centre is 5,5 tiles away mostly misses.
- Base photos are shot at a slight angle — the vertical axis is foreshortened. State
  your answer as a **tile range** ("4–4,5 tile"), not a fake-precise number.
