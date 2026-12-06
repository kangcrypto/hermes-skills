#!/usr/bin/env python3
"""Fetch and parse Clash of Clans wiki stat tables via the Fandom MediaWiki API.

The Fandom wiki exposes raw wikitext containing every stat table. This helper
handles the non-obvious parts:

  * formatversion=2 -> parse.wikitext is a plain string (not a dict)
  * some pages contain raw control chars -> json.loads(strict=False)
  * page titles vary: try "<Page>/Home_Village", then "<Page>"
  * stat tables sit after a "!Hitpoint"/"!Hitpoints" anchor, rows split on "|-"

Usage:
    python coc_wiki.py --page Air_Defense
    python coc_wiki.py --page Air_Defense --levels 15 16 17
    python coc_wiki.py --page Earthquake_Spell --history
    python coc_wiki.py --page Giant_Arrow --raw > ga.wiki

Stdlib only. No network auth needed.
"""

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request

API = "https://clashofclans.fandom.com/api.php"
UA = "Mozilla/5.0 (X11; Linux x86_64) coc-wiki-helper"


def fetch(title, timeout=25):
    """Return wikitext for a page, trying /Home_Village then bare title."""
    candidates = [f"{title}/Home_Village", title]
    last_err = ""
    for cand in candidates:
        url = (
            f"{API}?action=parse&page={urllib.parse.quote(cand, safe='/')}"
            f"&prop=wikitext&format=json&formatversion=2"
        )
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"), strict=False)
        except Exception as exc:  # noqa: BLE001 - surface as message, try next
            last_err = f"{cand}: {exc}"
            continue
        if "error" in data:
            last_err = f"{cand}: {data['error'].get('info', 'not found')}"
            continue
        return cand, data["parse"]["wikitext"]
    return None, last_err


def find_history(text):
    """Return the raw ==History== section (where every rebalance lives)."""
    m = re.search(r"==\s*History\s*==(.*?)(?=\n==[^=]|\Z)", text, re.S)
    return m.group(1).strip() if m else ""


def parse_stats(text):
    """Parse the main stats table -> list of (level, [numeric cells])."""
    idx = text.find("!Hitpoint")
    if idx == -1:
        idx = text.find("Hitpoint")
    if idx == -1:
        return []
    seg = text[idx:]
    rows = []
    for row in seg.split("|-"):
        m = re.search(r"^\|\s*(\d{1,2})\s*$", row, re.M)
        if not m:
            continue
        level = int(m.group(1))
        cells = [c.strip() for c in row.split("\n|") if c.strip()]
        # numeric-only cell values, in column order
        nums = []
        for cell in cells:
            v = re.sub(r'class="[^"]*"', "", cell)
            v = re.sub(r"\{\{[^}]*\}\}", "", v)
            v = v.strip("| ").replace(",", "")
            if re.fullmatch(r"\d+(?:\.\d+)?%?", v):
                nums.append(v)
        rows.append((level, nums, cells))
    return rows


def print_table(rows, levels=None):
    if not rows:
        print("(no stats table found)")
        return
    print(f"{'LVL':>4}  {'NUMERIC CELLS':<52} RAW")
    print("-" * 110)
    for level, nums, cells in rows:
        if levels and level not in levels:
            continue
        raw = " | ".join(c[:60] for c in cells[1:5])
        print(f"{level:>4}  {str(nums[:8]):<52} {raw}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--page", required=True, help="e.g. Air_Defense, Giant_Arrow")
    ap.add_argument("--levels", type=int, nargs="*", default=None,
                    help="only show these levels")
    ap.add_argument("--history", action="store_true",
                    help="print the ==History== rebalance section")
    ap.add_argument("--raw", action="store_true", help="dump raw wikitext")
    args = ap.parse_args()

    title, text = fetch(args.page)
    if title is None:
        print(f"FAILED to fetch {args.page}: {text}", file=sys.stderr)
        return 1

    if args.raw:
        print(text)
        return 0

    print(f"=== {title} (wikitext {len(text)} chars) ===")
    if args.history:
        hist = find_history(text)
        print("\n--- HISTORY ---\n")
        print(hist if hist else "(no history section)")
        return 0

    print_table(parse_stats(text), args.levels)
    return 0


if __name__ == "__main__":
    sys.exit(main())
