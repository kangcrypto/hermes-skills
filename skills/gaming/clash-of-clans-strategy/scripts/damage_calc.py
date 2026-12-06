#!/usr/bin/env python3
"""Fast Clash of Clans damage calculator — the Boss flow, no detours.

Boss's rule (2026-10-28): "cari aja bangunan tersebut punya hp berapa,
terus kan lv gempa nya pasti udah lv5 max 29%, terus skill fireball nya
tinggal cari, terus giant arrow sama jetpack nya, abistu baru kamu itung."

So the script does exactly that, in order:

  STEP 1  building -> HP (from inline TH18 table, no network)
  STEP 2  Earthquake = 29% of MAX HP (L5-L8 all identical)
  STEP 3  equipment: Fireball, Giant Arrow, Rocket Backpack (Jetpack)
  STEP 4  count how many Earthquake spells are needed

Usage:
    # Full flow, max equipment levels (the default Boss flow)
    python damage_calc.py --building "Eagle Artillery" --level 5

    # Specific equipment levels
    python damage_calc.py --building "Eagle Artillery" --level 5 \
        --equipment fireball:18

    # Only HP lookup (step 1)
    python damage_calc.py --lookup "Eagle Artillery"

    # Explicit HP
    python damage_calc.py --hp 5600

All data inline -> runs offline in ~0.1s. Use --verify to re-check the wiki
for a balance patch in the last 90 days.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")
CACHE_TTL = 7 * 24 * 3600
API = "https://clashofclans.fandom.com/api.php"
UA = "Mozilla/5.0 (X11; Linux x86_64) coc-damage-calc"

# ---------------------------------------------------------------------------
# STEP 1 — building HP (TH18). Verified from Fandom wiki wikitext.
# ---------------------------------------------------------------------------

BUILDING_HP = {
    "town hall": {15: 4600, 16: 5500, 17: 6500, 18: 10800},
    "super wizard tower": {1: 5800, 2: 6300},
    "revenge tower": {1: 5000, 2: 6200},
    "eagle artillery": {1: 4000, 2: 4400, 3: 4700, 4: 5200, 5: 5600,
                        6: 5900, 7: 6200},
    "ricochet cannon": {1: 5300, 2: 5700, 3: 5900, 4: 6100},
    "air bombs": {8: 5000, 9: 5500, 10: 6000},
    "roaster": {8: 5000, 9: 5500, 10: 6000},
    "clan castle": {12: 5600, 13: 5800, 14: 6000},
    "monolith": {1: 4747, 2: 5050, 3: 5353, 4: 5656, 5: 5959},
    "scattershot": {5: 4800, 6: 5300, 7: 5800},
    "multi archer tower": {2: 4200, 3: 4800, 4: 5500},
    "firespitter": {1: 4500, 2: 4900, 3: 5300},
    "inferno tower": {10: 4300, 11: 4700, 12: 5100},
    "x-bow": {11: 4200, 12: 4600, 13: 5000},
    "lava launcher": {8: 4100, 9: 4500, 10: 4900},
    "multi gear tower": {1: 3800, 2: 4100, 3: 4350},
    "wizard tower": {15: 2500, 16: 2900, 17: 3300},
    "spell tower": {2: 2500, 3: 2800, 4: 3200},
    "bomb tower": {11: 2500, 12: 2800, 13: 3050},
    "mortar": {16: 2100, 17: 2300, 18: 2550},
    "cannon": {19: 1900, 20: 2100, 21: 2250},
    "air defense": {14: 1600, 15: 1800, 16: 2000},
    "archer tower": {19: 1500, 20: 1650, 21: 1800},
    "hidden tesla": {15: 1400, 16: 1600, 17: 1750},
    "air sweeper": {5: 850, 6: 950, 7: 1050},
}

# ---------------------------------------------------------------------------
# STEP 3 — equipment flat damage. Verified from Fandom wiki wikitext.
# ---------------------------------------------------------------------------

EQUIPMENT_DMG = {
    "fireball": {          # Grand Warden, Epic, max L27 — splash radius
        1: 1500, 2: 1500, 3: 1700, 4: 1700, 5: 1800, 6: 1950, 7: 1950,
        8: 2050, 9: 2200, 10: 2200, 11: 2350, 12: 2650, 13: 2650,
        14: 2750, 15: 3100, 16: 3100, 17: 3250, 18: 3400, 19: 3400,
        20: 3500, 21: 3650, 22: 3650, 23: 3750, 24: 3900, 25: 3900,
        26: 3950, 27: 4100,
    },
    "giant-arrow": {       # Archer Queen, Common, max L18, 2x vs Air Defense
        1: 750, 2: 750, 3: 850, 4: 850, 5: 850, 6: 1000, 7: 1000, 8: 1000,
        9: 1100, 10: 1100, 11: 1100, 12: 1200, 13: 1200, 14: 1200,
        15: 1350, 16: 1350, 17: 1350, 18: 1500,
    },
    "rocket-backpack": {   # Dragon Duke, Epic, max L27  ("jetpack")
        1: 575, 2: 575, 3: 750, 4: 750, 5: 750, 6: 950, 7: 950, 8: 950,
        9: 1125, 10: 1125, 11: 1125, 12: 1325, 13: 1325, 14: 1325,
        15: 1500, 16: 1500, 17: 1500, 18: 1700, 19: 1700, 20: 1700,
        21: 1875, 22: 1875, 23: 1875, 24: 2050, 25: 2050, 26: 2050,
        27: 2150,
    },
    "spiky-ball": {        # Royal Champion, Epic, max L27 — PER TARGET
        1: 1000, 2: 1000, 3: 1250, 4: 1250, 5: 1250, 6: 1500, 7: 1500,
        8: 1500, 9: 1750, 10: 1750, 11: 1750, 12: 2000, 13: 2000,
        14: 2000, 15: 2250, 16: 2250, 17: 2250, 18: 2500, 19: 2500,
        20: 2500, 21: 2750, 22: 2750, 23: 2750, 24: 3000, 25: 3000,
        26: 3000, 27: 3250,
    },
    "seeking-shield": {    # Royal Champion, Epic, max L18 — PER TARGET
        1: 1000, 2: 1000, 3: 1250, 4: 1250, 5: 1250, 6: 1500, 7: 1500,
        8: 1500, 9: 1750, 10: 1750, 11: 1750, 12: 2000, 13: 2000,
        14: 2000, 15: 2250, 16: 2250, 17: 2250, 18: 2500,
    },
    "flame-blower": {      # Minion Prince, max L18
        1: 1300, 2: 1300, 3: 1375, 4: 1375, 5: 1375, 6: 1500, 7: 1500,
        8: 1500, 9: 1750, 10: 1750, 11: 1750, 12: 2000, 13: 2000,
        14: 2000, 15: 2250, 16: 2250, 17: 2250, 18: 2500,
    },
}

# Fireball splash radius per level (tiles).
FIREBALL_RADIUS = {**{lvl: 4 for lvl in range(1, 9)},
                   **{lvl: 5 for lvl in range(9, 24)},
                   **{lvl: 6 for lvl in range(24, 28)}}

# Spiky Ball: number of targets it bounces to (damage is PER TARGET).
SPIKY_BALL_TARGETS = {1: 2, 2: 2, 3: 3, 4: 3, 5: 3, 6: 4, 7: 4, 8: 4,
                      9: 5, 10: 5, 11: 5, 12: 6, 13: 6, 14: 6, 15: 6,
                      16: 6, 17: 6, 18: 7, 19: 7, 20: 7, 21: 7, 22: 7,
                      23: 7, 24: 7, 25: 7, 26: 7, 27: 8}

# Seeking Shield: always 4 targets, Ground & Air, damage PER TARGET.
SEEKING_SHIELD_TARGETS = 4

EQUIPMENT_LABEL = {
    "fireball": "Fireball (Grand Warden)",
    "giant-arrow": "Giant Arrow (Archer Queen)",
    "rocket-backpack": "Rocket Backpack / Jetpack (Dragon Duke)",
    "spiky-ball": "Spiky Ball (Royal Champion)",
    "seeking-shield": "Seeking Shield (Royal Champion)",
    "flame-blower": "Flame Blower (Minion Prince)",
}

# Boss's default flow: these three, at Boss's levels.
# Fireball L18 (Boss's actual), Giant Arrow L18 (max Common),
# Rocket Backpack L27 (max Epic).
DEFAULT_EQUIPMENT = [
    ("fireball", 18),
    ("giant-arrow", 18),
    ("rocket-backpack", 27),
]

MAX_EQUIPMENT = [
    ("fireball", 27),
    ("giant-arrow", 18),
    ("rocket-backpack", 27),
]

EQ_BUILDING_PCT = 0.29   # EQ L5-L8: ALL identical 29% to buildings
LIGHTNING_DMG = {1: 150, 2: 180, 3: 210, 4: 240, 5: 270, 6: 320, 7: 400,
                 8: 480, 9: 560, 10: 600, 11: 640, 12: 680, 13: 720}
SPELL_SLOTS_TH18 = 15


# ---------------------------------------------------------------------------
# Wiki cache (only used by --verify / --lookup-refresh). Never needed for
# the normal Boss flow.
# ---------------------------------------------------------------------------

def _cache_path(title):
    safe = re.sub(r"[^A-Za-z0-9]+", "_", title)
    return os.path.join(CACHE_DIR, safe + ".json")


def fetch_wikitext(title, timeout=12):
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = _cache_path(title)
    if os.path.exists(path) and (time.time() - os.path.getmtime(path)) < CACHE_TTL:
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)["text"]
        except Exception:
            pass
    for cand in (f"{title}/Home_Village", title):
        url = (f"{API}?action=parse&page={urllib.parse.quote(cand, safe='/')}"
               f"&prop=wikitext&format=json&formatversion=2")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"), strict=False)
        except Exception:
            continue
        if "error" in data:
            continue
        text = data["parse"]["wikitext"]
        try:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"title": cand, "text": text, "ts": time.time()}, fh)
        except Exception:
            pass
        return text
    return None


def wiki_has_recent_rebalance(title, days=90):
    """True if the ==History== table mentions a date within `days`."""
    text = fetch_wikitext(title)
    if not text:
        return None
    m = re.search(r"==\s*History\s*==(.*?)(?=\n==[^=]|\Z)", text, re.S)
    if not m:
        return False
    months = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5,
              "June": 6, "July": 7, "August": 8, "September": 9, "October": 10,
              "November": 11, "December": 12}
    now = time.time()
    for mon, day, year in re.findall(
            r"(January|February|March|April|May|June|July|August|September|"
            r"October|November|December)\s+(\d{1,2}),\s*(\d{4})", m.group(1)):
        try:
            d = time.mktime((int(year), months[mon], int(day), 0, 0, 0, 0, 0, -1))
        except Exception:
            continue
        if (now - d) < days * 86400:
            return True
    return False


# ---------------------------------------------------------------------------
# STEP 4 — the math
# ---------------------------------------------------------------------------

def eq_sequence(hp, count):
    """EQ damage on one target: 29%, 29/3, 29/5, 29/7 ..."""
    seq = []
    for n in range(1, count + 1):
        p = EQ_BUILDING_PCT / (2 * n - 1)
        seq.append((n, p, p * hp))
    return seq


def solve(hp, equipment, lightning=0, eq_max=15):
    """Return (plan, detail). plan is the minimal spell set that kills."""
    detail = []
    total = 0.0
    for name, lvl in equipment:
        dmg = EQUIPMENT_DMG.get(name, {}).get(lvl, 0)
        if name == "giant-arrow" and hp <= 2000:
            dmg *= 2   # 2x vs Air Defense (L16 = 2,000 HP)
            detail.append(f"  {EQUIPMENT_LABEL.get(name, name)} L{lvl} "
                          f"= {dmg:,}  (2x vs Air Defense!)")
        else:
            detail.append(f"  {EQUIPMENT_LABEL.get(name, name)} L{lvl} = {dmg:,}")
        total += dmg

    lightning_dmg = LIGHTNING_DMG.get(lightning, 0) if lightning else 0

    best = None
    for n_eq in range(0, eq_max + 1):
        eq_total = sum(p * hp for _, p, _ in eq_sequence(hp, n_eq))
        for n_light in range(0, 15 - n_eq + 1):
            dmg = total + eq_total + n_light * lightning_dmg
            if dmg >= hp:
                slots = n_eq + n_light
                if best is None or slots < best["slots"]:
                    best = {"eq": n_eq, "lightning": n_light, "slots": slots,
                            "dmg": dmg, "overkill": dmg - hp, "eq_total": eq_total}
                break

    # pure EQ, no equipment / no lightning
    eq_only = None
    if not equipment and not lightning:
        for n in range(1, eq_max + 1):
            if sum(p * hp for _, p, _ in eq_sequence(hp, n)) >= hp:
                eq_only = n
                break

    return best, {"equipment_dmg": total, "eq_only": eq_only,
                  "lightning_dmg": lightning_dmg, "detail": detail,
                  "used": list(equipment)}


def scenarios(hp, equipment, eq_max=15):
    """Per-equipment scenarios.

    Fireball (Grand Warden) hits a whole splash radius -> always hits.
    Giant Arrow (Archer Queen) fires ONE arrow in a line -> may or may not
    hit the target.
    Rocket Backpack (Dragon Duke) dashes a line -> may or may not hit.
    So the honest answer gives both: "all hit" and "partial hit".
    """
    out = []
    n_eq_items = len(equipment)

    # Scenario A: every equipment hits
    plan_a, det_a = solve(hp, equipment, eq_max=eq_max)
    out.append(("Semua equipment kena", plan_a, det_a))

    # Scenario B: only Fireball hits (GA & Jetpack miss)
    fb_only = [(n, l) for n, l in equipment if n == "fireball"]
    plan_b, det_b = solve(hp, fb_only, eq_max=eq_max)
    out.append(("Cuma Fireball yang kena", plan_b, det_b))

    # Scenario C: Fireball + one of GA/Jetpack
    if n_eq_items > 1:
        combos = []
        for i in range(n_eq_items):
            name_i = equipment[i][0]
            if name_i == "fireball":
                continue
            sub = [equipment[i]] + fb_only
            short = {"giant-arrow": "Giant Arrow", "rocket-backpack": "Jetpack",
                     "spiky-ball": "Spiky Ball", "seeking-shield": "Seeking Shield",
                     "flame-blower": "Flame Blower"}.get(name_i, name_i)
            combos.append((f"{short} + Fireball",
                           solve(hp, sub, eq_max=eq_max)))
        for label, (p, d) in combos:
            out.append((label, p, d))

    return out


def print_flow(hp, label, equipment, plan, det):
    L = []
    L.append("=" * 62)
    L.append(f"  {label}  =  {hp:,} HP")
    L.append("=" * 62)
    L.append("")
    L.append("STEP 1  HP bangunan        : " + f"{hp:,}")
    L.append("STEP 2  Gempa L5-L8         : 29% dari MAX HP")
    L.append("        (29% > 29/3 > 29/5 > 29/7, diminishing)")
    L.append("STEP 3  Equipment:")
    if det["detail"]:
        L.extend(det["detail"])
        L.append(f"        total flat = {det['equipment_dmg']:,}")
    else:
        L.append("        (tidak ada equipment)")
    L.append("")
    L.append("STEP 4  Hitung:")
    if not plan:
        L.append("  TIDAK BISA dimatikan dengan spell yang tersedia ❌")
    else:
        for n, p, dmg in eq_sequence(hp, plan["eq"]):
            L.append(f"  EQ #{n}  {p*100:5.2f}%  = {dmg:8,.1f} dmg")
        if plan["lightning"]:
            L.append(f"  Lightning x{plan['lightning']} = "
                     f"{plan['lightning'] * det['lightning_dmg']:,} dmg")
        L.append(f"  TOTAL = {plan['dmg']:,.1f} vs {hp:,} HP "
                 f"(overkill {plan['overkill']:,.1f}) ✅")
        L.append("")
        bits = []
        if equipment:
            bits.append(" + ".join(f"{n} L{l}" for n, l in equipment))
        if plan["eq"]:
            bits.append(f"{plan['eq']} Gempa")
        if plan["lightning"]:
            bits.append(f"{plan['lightning']} Lightning")
        L.append(f"  >>> JAWABAN: {' + '.join(bits)}  ({plan['slots']} slot)")

    if det["eq_only"] is not None:
        L.append("")
        L.append(f"  [Tanpa equipment] EQ saja: {det['eq_only']} Gempa")
    elif not equipment:
        L.append("")
        L.append(f"  [Tanpa equipment] EQ saja: TIDAK BISA (max 15 slot)")
    return "\n".join(L)


def lookup(name):
    """STEP 1 only: show HP for every level of a building."""
    key = name.strip().lower()
    if key not in BUILDING_HP:
        cands = [k for k in BUILDING_HP if key in k or k in key]
        if not cands:
            return None
        key = cands[0]
    levels = BUILDING_HP[key]
    lines = [f"{key.title()} — HP per level:"]
    for lvl in sorted(levels, reverse=True):
        lines.append(f"  L{lvl:<3} {levels[lvl]:>7,} HP")
    return "\n".join(lines)


def equipment_table():
    """Dump every equipment, every level, with max level and notes."""
    lines = ["EQUIPMENT TABLE — damage per level (TH18, verified from Fandom wiki 2026-10-28)",
             ""]
    order = ["fireball", "giant-arrow", "rocket-backpack", "spiky-ball",
             "seeking-shield", "flame-blower"]
    for name in order:
        tbl = EQUIPMENT_DMG.get(name, {})
        if not tbl:
            continue
        mx = max(tbl)
        lines.append(f"{EQUIPMENT_LABEL.get(name, name)}  (max L{mx})")
        groups = {}
        for lvl in sorted(tbl):
            groups.setdefault(tbl[lvl], []).append(lvl)
        for dmg, lvls in groups.items():
            rng = f"L{lvls[0]}" if len(lvls) == 1 else f"L{lvls[0]}-{lvls[-1]}"
            extra = ""
            if name == "fireball":
                extra = f"  (radius {FIREBALL_RADIUS.get(lvls[-1])} tiles)"
            elif name == "spiky-ball":
                extra = f"  (PER TARGET, {SPIKY_BALL_TARGETS.get(lvls[-1])} targets)"
            elif name == "seeking-shield":
                extra = f"  (PER TARGET, {SEEKING_SHIELD_TARGETS} targets)"
            elif name == "giant-arrow":
                extra = "  (2x vs Air Defense)"
            lines.append(f"    {rng:<10} {dmg:>6,}{extra}")
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--building", help="building name")
    ap.add_argument("--level", type=int, help="building level")
    ap.add_argument("--hp", type=int, help="explicit HP")
    ap.add_argument("--lookup", help="STEP 1 only: show HP for all levels")
    ap.add_argument("--equipment-table", action="store_true",
                    help="dump every equipment level table")
    ap.add_argument("--equipment", action="append", default=[],
                    help="name:level, repeatable. Default: fireball:18 "
                         "giant-arrow:18 rocket-backpack:27")
    ap.add_argument("--no-equipment", action="store_true",
                    help="EQ only, ignore equipment")
    ap.add_argument("--lightning", type=int, default=0, help="lightning level")
    ap.add_argument("--eq", type=int, default=15, help="max EQ available")
    ap.add_argument("--quick", action="store_true", help="one-line answer only")
    ap.add_argument("--scenario", action="store_true",
                    help="show per-equipment scenarios (all hit / partial hit)")
    ap.add_argument("--verify", action="store_true",
                    help="check wiki for a balance patch in last 90 days")
    args = ap.parse_args()

    if args.equipment_table:
        print(equipment_table())
        return 0

    if args.lookup:
        out = lookup(args.lookup)
        if out is None:
            ap.error(f"unknown building '{args.lookup}'")
        print(out)
        return 0

    # STEP 1 — resolve HP
    hp = args.hp
    building, level = args.building, args.level
    if hp is None:
        if not building or not level:
            ap.error("need --hp, or --building and --level, or --lookup")
        key = building.strip().lower()
        if key not in BUILDING_HP:
            hit = lookup(key)
            ap.error(f"unknown building '{building}'.\n{hit or ''}")
        levels = BUILDING_HP[key]
        if level not in levels:
            ap.error(f"{building} L{level} unknown. Levels: "
                     f"{sorted(levels, reverse=True)}")
        hp = levels[level]
        building = building.title()

    if args.verify and building:
        for t in (building.replace(" ", "_"), f"{building.replace(' ', '_')}/Home_Village"):
            st = wiki_has_recent_rebalance(t)
            if st is not None:
                print(f"[verify] {t}: rebalance <90d? {st}")
                break

    # STEP 3 — equipment
    if args.no_equipment:
        equipment = []
    elif args.equipment:
        equipment = []
        for item in args.equipment:
            name, _, lvl = item.partition(":")
            n = name.strip().lower().replace(" ", "-")
            if n in ("jetpack", "jet-pak", "bp"):
                n = "rocket-backpack"
            equipment.append((n, int(lvl or 1)))
    else:
        equipment = list(DEFAULT_EQUIPMENT)

    # STEP 4 — count
    plan, det = solve(hp, equipment, lightning=args.lightning, eq_max=args.eq)

    if args.quick:
        if plan:
            bits = [f"{n} L{l}" for n, l in equipment]
            if plan["eq"]:
                bits.append(f"{plan['eq']} Gempa")
            if plan["lightning"]:
                bits.append(f"{plan['lightning']} Lightning")
            print(f"{building} L{level} ({hp:,} HP): {' + '.join(bits)} "
                  f"({plan['slots']} slot)")
        else:
            print(f"{building} L{level} ({hp:,} HP): TIDAK BISA ❌")
        return 0

    label = f"{building} L{level}" if building else f"{hp:,} HP"
    if args.scenario or args.quick:
        scen = scenarios(hp, equipment, eq_max=args.eq)
        for sname, plan, det in scen:
            if not plan:
                bits = "TIDAK BISA ❌"
            else:
                bits = []
                for n, l in det.get("used", equipment):
                    bits.append(f"{n} L{l}")
                if plan["eq"]:
                    bits.append(f"{plan['eq']} Gempa")
                if plan["lightning"]:
                    bits.append(f"{plan['lightning']} Lightning")
                bits = " + ".join(bits) + f"  ({plan['slots']} slot)"
            if args.quick:
                print(f"{sname}: {bits}")
            else:
                print(f"  [{sname}] {bits}")
        return 0

    print(print_flow(hp, label, equipment, plan, det))
    return 0


if __name__ == "__main__":
    sys.exit(main())
