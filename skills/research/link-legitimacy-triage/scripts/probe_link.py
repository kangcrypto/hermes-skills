>#!/usr/bin/env python3
"""
probe_link.py — one-shot legitimacy probe for a shared link/post.

Subcommands
-----------
  page     <url>    og: meta, visible text, all outbound links, decoded
                   secure-data payloads + base64 shortener destinations
  github   <owner/repo>
                   repo legitimacy snapshot (stars, forks, license, push date,
                   release assets WITH download counts, contributors)
  youtube  <videoid>
                   three-way liveness verdict: alive / removed / bot-walled
  domain   <domain>
                   RDAP registration age + nameservers
  host     <host>   urlscan.io public reputation scan

Stdlib only. No API keys. Network required for all subcommands except
`page` (which shells out to headless Chrome when available).

Usage
-----
  python3 probe_link.py page    "https://www.facebook.com/share/v/XXXX/"
  python3 probe_link.py github  "FelipePrado0/SpartanPort"
  python3 probe_link.py youtube "fB4TS-oVIWo"
  python3 probe_link.py domain  "dlpsgame.com"
  python3 probe_link.py host    "akirabox.com"

Notes
-----
* `github` uses strict=False JSON parsing — the releases endpoint returns raw
  control characters that break the default json.loads().
* `youtube` distinguishes "removed for violating terms" from "Sign in to
  confirm you're not a bot" (datacenter-IP bot wall). Only the former is a
  legitimacy signal.
* `page` prefers headless Chrome for JS/meta extraction; falls back to a plain
  HTTP GET if Chrome is unavailable.
"""

import base64
import html
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
MOBILE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
             "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 "
             "Mobile/15E148 Safari/604.1")
TIMEOUT = 30


# ----------------------------------------------------------------- helpers

def fetch(url, ua=UA, timeout=TIMEOUT):
    """Plain HTTP GET -> (status, body_text). Never raises."""
    req = urllib.request.Request(url, headers={
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, f"ERROR: {e}"


def json_fetch(url, ua=UA):
    """HTTP GET -> parsed JSON. strict=False: some APIs embed raw control chars."""
    status, body = fetch(url, ua=ua)
    if status == 0:
        return None, body
    try:
        return json.loads(body, strict=False), body
    except Exception as e:
        return None, f"parse error: {e} (body head: {body[:200]})"


def chrome_dump(url, ua=UA, budget=15000):
    """Render page via headless Chrome and return the DOM string."""
    cmd = [
        "google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox",
        "--disable-dev-shm-usage", f"--virtual-time-budget={budget}",
        f"--user-agent={ua}", "--dump-dom", url,
    ]
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=90)
        return out.stdout.decode("utf-8", "replace")
    except Exception:
        return ""


def strip_tags(raw):
    body = re.sub(r"<script.*?</script>", "", raw, flags=re.S | re.I)
    body = re.sub(r"<style.*?</style>", "", body, flags=re.S | re.I)
    body = re.sub(r"<noscript.*?</noscript>", "", body, flags=re.S | re.I)
    txt = html.unescape(re.sub(r"<[^>]+>", "\n", body))
    lines = [l.strip() for l in txt.split("\n") if l.strip()]
    out = []
    for l in lines:
        if not out or out[-1] != l:
            out.append(l)
    return out


def b64(s):
    try:
        return base64.b64decode(s + "=" * (-len(s) % 4)).decode("utf-8", "replace")
    except Exception as e:
        return f"<decode error: {e}>"


# ------------------------------------------------------------------ page

def cmd_page(url):
    print(f"=== PROBE page: {url} ===\n")
    raw = chrome_dump(url)
    source = "headless-chrome"
    if not raw or len(raw) < 500:
        status, raw = fetch(url)
        source = f"http-get (status {status})"
    print(f"[source] {source}  ({len(raw)} bytes)\n")

    print("--- og:/description meta ---")
    for m in re.finditer(r'<meta[^>]+(?:property|name)="([^"]+)"[^>]+content="([^"]*)"', raw):
        k, v = m.group(1), html.unescape(m.group(2))
        if k.startswith("og:") or k in ("description", "twitter:title", "twitter:description"):
            print(f"  [{k}] {v[:400]}")

    print("\n--- visible text (first 60 lines) ---")
    for l in strip_tags(raw)[:60]:
        print("  ", l[:200])

    print("\n--- outbound links ---")
    links = []
    for l in re.findall(r'href="([^"]+)"', raw):
        l = html.unescape(l)
        if l.startswith("http") and l not in links:
            links.append(l)
    for l in links[:60]:
        print("  ", l[:180])

    # secure-data payloads (WordPress-style base64 link blocks)
    payloads = re.findall(r'data-payload="([^"]+)"', raw)
    if payloads:
        print(f"\n--- decoded secure-data payloads ({len(payloads)}) ---")
        for p in payloads:
            dec = b64(p)
            print("  [decoded]", dec[:500].replace("\n", " "))
            for h in dict.fromkeys(re.findall(r'href="([^"]+)"', dec)):
                print("      ->", html.unescape(h))

    # base64 shortener destinations
    shorts = re.findall(r'href="https?://[^"]*(?:clk\.sh|shorturl[^"]*|/full\?)[^"]*url=([^&"]+)', raw)
    if shorts:
        print("\n--- decoded shortener destinations ---")
        for u in dict.fromkeys(shorts):
            u = u.replace("&amp;", "&")
            print("  ", b64(u))

    # password hints near download blocks (host-class tell)
    pw = re.findall(r'(?i)password\s*:?\s*["\']?([^\s"\'<>]{3,40})', raw)
    if pw:
        print("\n--- archive passwords found (host-class signal) ---")
        for p in dict.fromkeys(pw):
            print("  ", p)


# --------------------------------------------------------------- github

def cmd_github(spec):
    repo = spec.strip().strip("/")
    if repo.count("/") != 1 or not all(repo.split("/")):
        print("  ERROR: expected 'owner/repo'")
        return
    print(f"=== PROBE github: {repo} ===\n")

    d, err = json_fetch(f"https://api.github.com/repos/{repo}")
    if d is None:
        print("  FAILED:", err[:300]); return
    if d.get("message"):
        print("  API says:", d["message"]); return

    print("--- repo ---")
    print(f"  full_name     : {d.get('full_name')}")
    print(f"  stars         : {d.get('stargazers_count')}")
    print(f"  forks         : {d.get('forks_count')}")
    print(f"  watchers      : {d.get('subscribers_count')}")
    print(f"  open issues   : {d.get('open_issues_count')}")
    print(f"  archived      : {d.get('archived')}")
    print(f"  created       : {d.get('created_at')}")
    print(f"  pushed        : {d.get('pushed_at')}")
    print(f"  license       : {(d.get('license') or {}).get('spdx_id')}")
    print(f"  homepage      : {d.get('homepage')}")
    print(f"  topics        : {d.get('topics')}")
    print(f"  description   : {d.get('description')}")

    rels, err = json_fetch(f"https://api.github.com/repos/{repo}/releases")
    print("\n--- releases (download_count = proof of life) ---")
    if rels is None:
        print("  FAILED:", err[:200])
    elif not rels:
        print("  (no releases)")
    else:
        for r in rels[:5]:
            print(f"  REL {r.get('tag_name')} | {r.get('name')} | published={r.get('published_at')} | pre={r.get('prerelease')}")
            for a in r.get("assets", [])[:8]:
                print(f"      {a['name'][:60]:60} {round(a['size']/1e6,1):>7}MB  dl={a['download_count']}")

    contrib, _ = json_fetch(f"https://api.github.com/repos/{repo}/contributors")
    print("\n--- contributors ---")
    if isinstance(contrib, list):
        for c in contrib[:10]:
            print(f"  {c.get('login'):28} commits={c.get('contributions')}")
    else:
        print("  (unavailable)")


# -------------------------------------------------------------- youtube

def cmd_youtube(vid):
    vid = vid.strip()
    if "youtu.be/" in vid:
        vid = vid.rsplit("/", 1)[-1].split("?")[0]
    if "watch?v=" in vid:
        vid = vid.split("watch?v=")[-1].split("&")[0]
    print(f"=== PROBE youtube: {vid} ===\n")

    status, body = fetch(f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid}&format=json")
    if status == 200 and body.strip().startswith("{"):
        try:
            o = json.loads(body)
            print("  oembed title   :", o.get("title"))
            print("  oembed author  :", o.get("author_name"), "->", o.get("author_url"))
            print("  => oembed OK (video is public and alive)")
        except Exception as e:
            print("  oembed parse error:", e)
    else:
        print(f"  oembed FAILED (status {status}) -> {body[:120]}")

    raw = chrome_dump(f"https://www.youtube.com/watch?v={vid}", budget=20000)
    if not raw:
        print("\n  [full status unavailable: headless chrome produced nothing]")
        return
    m = re.search(r'"reason":"((?:[^"\\]|\\.)*)"', raw)
    reason = m.group(1) if m else None
    ms = re.search(r'"status":"([A-Z_]+)"', raw)
    st = ms.group(1) if ms else None
    print("\n--- playabilityStatus ---")
    print("  status:", st)
    print("  reason:", reason)

    low = (reason or "").lower()
    if "removed" in low or "violat" in low or "terminated" in low or st == "ERROR":
        print("  => VERDICT: REMOVED (real signal — video is gone from YouTube)")
    elif "bot" in low or st == "LOGIN_REQUIRED":
        print("  => VERDICT: BOT-WALLED (your IP is blocked; the video may be FINE — NOT a signal)")
    else:
        print("  => VERDICT: ALIVE (no removal signal)")


# --------------------------------------------------------------- domain

def cmd_domain(domain):
    domain = domain.strip().lower().replace("https://", "").replace("http://", "").strip("/")
    print(f"=== PROBE domain: {domain} ===\n")
    d, err = json_fetch(f"https://rdap.org/domain/{domain}")
    if d is None:
        print("  FAILED:", err[:300]); return
    print("--- registration ---")
    for e in d.get("events", []):
        print(f"  {e.get('eventAction'):22} {e.get('eventDate')}")
    print("  status        :", d.get("status"))
    print("  nameservers   :", [n.get("ldhName") for n in d.get("nameservers", [])])
    reg = next((e.get("eventDate") for e in d.get("events", []) if e.get("eventAction") == "registration"), None)
    print("\n  NOTE: age only rules out the 'brand-new throwaway' tell.")
    print("        An old domain can still be a mature piracy/adware aggregator.")


# ----------------------------------------------------------------- host

def cmd_host(host):
    host = host.strip().lower()
    print(f"=== PROBE host reputation: {host} ===\n")
    d, err = json_fetch(f"https://urlscan.io/api/v1/search/?q=domain:{host}&size=10")
    if d is None:
        print("  FAILED:", err[:300]); return
    print("  total scans:", d.get("total"))
    for r in d.get("results", [])[:10]:
        v = r.get("verdicts", {}) or {}
        page = (r.get("page") or {}).get("url", "")
        bad = {k: v[k] for k in ("malicious", "suspicious") if k in v}
        print(f"  {page[:70]:70} {r.get('task',{}).get('time','')[:19]} {bad if bad else ''}")
    print("\n  NOTE: empty verdicts = no detections, NOT a safety guarantee.")
    print("        Combine with host-class knowledge (ad-heavy file hosts, archive passwords).")


# ------------------------------------------------------------------ main

COMMANDS = {
    "page": cmd_page,
    "github": cmd_github,
    "youtube": cmd_youtube,
    "domain": cmd_domain,
    "host": cmd_host,
}

if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        print("ERROR: need a subcommand and an argument")
        sys.exit(2)
    COMMANDS[sys.argv[1]](sys.argv[2])
