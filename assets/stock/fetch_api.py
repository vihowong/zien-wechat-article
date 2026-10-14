#!/usr/bin/env python3
"""Bulk acquisition through official stock APIs -- one env var away from working.

Why this file exists
--------------------
Measured source survey (2026-10):

  Wikimedia Commons API   reliable, no bot wall, but modern *business* imagery is
                          thin (results skew historical / public-domain scans).
  Openverse API           the best licence-clean *index*, but anonymous access is
                          capped at page_size<=20 and Cloudflare-walls bursts.
                          Its pool for abstract business topics is ~1024px only.
  Pexels / Pixabay CDN    images download fine, but their *search* pages return 403
                          and there is no keyless way to enumerate ids.
  Unsplash / StockSnap    search pages behind bot walls (Anubis / SSL resets).

Net: a curated library plus topic-driven Openverse expansion covers a lot, but for
*volume* and *arbitrary topics* the right tool is an official API key. Both Pexels
and Pixabay hand out free keys that allow commercial use:

  Pexels   https://www.pexels.com/api/        5 000 requests/hour, free
  Pixabay  https://pixabay.com/api/docs/      100 requests/60s, free

Set one of these and this script unlocks bulk, topic-driven, licence-clean pulling:

  setx PEXELS_API_KEY  "your-key-here"
  setx PIXABAY_API_KEY "your-key-here"

Usage
  python fetch_api.py --status
  python fetch_api.py --topic "warehouse logistics" --role 物流 --count 12
  python fetch_api.py --run --per-topic 6          # walk the expand_stock topic table
"""
import argparse
import json
import os
import time
import urllib.parse

import stocklib as S

PEXELS_KEY = os.environ.get("PEXELS_API_KEY", "").strip()
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "").strip()


# --------------------------------------------------------------- API clients
def pexels_search(query, per_page=24, page=1):
    import urllib.request
    url = ("https://api.pexels.com/v1/search?query=" + urllib.parse.quote(query)
           + f"&per_page={per_page}&page={page}&orientation=all")
    req = urllib.request.Request(url, headers={
        "Authorization": PEXELS_KEY, "User-Agent": S.UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=45) as r:
        data = json.loads(r.read())
    out = []
    for p in data.get("photos", []):
        src = p.get("src", {})
        url_i = src.get("large2x") or src.get("large") or src.get("original")
        w, h = p.get("width") or 0, p.get("height") or 0
        if not url_i or w < 1024:
            continue
        out.append({"title": (p.get("alt") or "pexels photo")[:70],
                    "creator": p.get("photographer") or "Pexels",
                    "license": "pexels", "license_version": "1.0",
                    "source": "Pexels", "foreign_landing_url": p.get("url") or "",
                    "url": url_i, "width": w, "height": h,
                    "ratio": round(w / h, 2) if h else 0})
    return out


def pixabay_search(query, per_page=30, page=1):
    url = ("https://pixabay.com/api/?key=" + PIXABAY_KEY
           + "&q=" + urllib.parse.quote(query)
           + f"&image_type=photo&per_page={max(3, min(per_page, 200))}&page={page}"
           + "&safesearch=true")
    data = S.http_json(url)
    out = []
    for p in data.get("hits", []):
        url_i = p.get("largeImageURL") or p.get("webformatURL")
        w, h = p.get("imageWidth") or 0, p.get("imageHeight") or 0
        if not url_i or w < 1024:
            continue
        out.append({"title": (p.get("tags") or "pixabay photo")[:70],
                    "creator": p.get("user") or "Pixabay",
                    "license": "pixabay", "license_version": "1.0",
                    "source": "Pixabay",
                    "foreign_landing_url": p.get("pageURL") or "",
                    "url": url_i, "width": w, "height": h,
                    "ratio": round(w / h, 2) if h else 0})
    return out


def search(query):
    if PEXELS_KEY:
        return pexels_search(query), "Pexels API"
    if PIXABAY_KEY:
        return pixabay_search(query), "Pixabay API"
    return [], "none"


# ------------------------------------------------------------------ acquire
def acquire(slug_base, role, query, count, known, taken, sources):
    print(f"\n[{slug_base}] {role}\n    query: {query}")
    try:
        cands, via = search(query)
    except Exception as e:
        print(f"    SEARCH FAIL {type(e).__name__}: {str(e)[:90]}")
        return 0
    print(f"    {len(cands)} candidates via {via}")
    got = 0
    for c in cands:
        if got >= count:
            break
        slug = slug_base
        n = 2
        while slug in taken:
            slug = f"{slug_base}-{n}"
            n += 1
        try:
            data = S.http_bytes(c["url"])
            if len(data) < 40000:
                continue
            w, h, nbytes = S.save_final(data, slug)
        except Exception as e:
            print(f"    skip ({type(e).__name__}) {c['title'][:40]}")
            continue
        if w < 1000:
            (S.IMG / f"{slug}.jpg").unlink(missing_ok=True)
            continue
        hh = S.dhash(S.IMG / f"{slug}.jpg")
        dup = S.is_duplicate(hh, known)
        if dup:
            (S.IMG / f"{slug}.jpg").unlink(missing_ok=True)
            print(f"    DUP of {dup} -> discarded")
            continue
        known.append((slug, hh))
        taken.add(slug)
        sources[slug] = {"role": role, "license": "Pexels License" if PEXELS_KEY
                         else "Pixabay License",
                         "credit": c["creator"], "source_url": c["foreign_landing_url"],
                         "origin": "api", "query": query, "title": c["title"]}
        got += 1
        print(f"    OK ({got}/{count}) {slug}.jpg {w}x{h} {nbytes//1024}KB {c['title'][:38]}")
        time.sleep(0.3)
    return got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--topic")
    ap.add_argument("--role", default="自定义")
    ap.add_argument("--slug", default="custom")
    ap.add_argument("--count", type=int, default=8)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--per-topic", type=int, default=5)
    args = ap.parse_args()

    if args.status or not (args.topic or args.run):
        print("PEXELS_API_KEY  :", "set" if PEXELS_KEY else "NOT set")
        print("PIXABAY_API_KEY :", "set" if PIXABAY_KEY else "NOT set")
        if not (PEXELS_KEY or PIXABAY_KEY):
            print("""
Neither key is set, so bulk acquisition is disabled. Both are free and allow
commercial use:

  Pexels   https://www.pexels.com/api/      5000 req/hour
  Pixabay  https://pixabay.com/api/docs/    100 req/60s

  1. register and copy the key
  2. setx PEXELS_API_KEY "xxxx"      (then open a new shell)
  3. python fetch_api.py --topic "warehouse logistics" --role 物流 --count 12

Meanwhile expand_stock.py works with no key at all (Openverse, licence-filtered).""")
        return

    known = S.load_hashes()
    taken = {p.stem for p in S.IMG.glob("*.jpg")}
    sources = S.load_sources()
    print(f"library now: {len(taken)} images")

    if args.topic:
        acquire(args.slug, args.role, args.topic, args.count, known, taken, sources)
    elif args.run:
        try:
            from expand_stock import TOPICS
        except Exception as e:
            raise SystemExit(f"cannot import TOPICS from expand_stock.py: {e}")
        total = 0
        for slug, role, q in TOPICS:
            total += acquire(slug, role, q, args.per_topic, known, taken, sources)
            time.sleep(1)
        print(f"\naccepted {total} new images")
    S.save_sources(sources)


if __name__ == "__main__":
    main()
