#!/usr/bin/env python3
"""Curated batch: hand-picked, industry-matched images from sources whose *search*
is not scriptable but whose CDN is open.

Why hand-picked: Pexels' search page returns 403 and Unsplash sits behind a bot
wall, so the only reliable route is to find the numeric photo id (via a web search
for `site:pexels.com <topic>`) and then build the CDN url from the id. That gives
1800px originals -- far better than the 1024px ceiling of the CC-licensed pool.

Run it after editing SET, or just re-run it; it is idempotent (skips slugs that
already exist) and de-duplicates by perceptual hash like everything else.

  python fetch_stock.py --list
  python fetch_stock.py --run
"""
import argparse
import time
import urllib.parse

import stocklib as S

PEXELS = "Pexels License"
CC0 = "CC0"


def px(pid):
    return (f"https://images.pexels.com/photos/{pid}/pexels-photo-{pid}.jpeg"
            "?auto=compress&cs=tinysrgb&w=1800")


def px_alt(pid):
    return (f"https://images.pexels.com/photos/{pid}/pexels-photo-{pid}.png"
            "?auto=compress&cs=tinysrgb&w=1800")


def commons(title, width=1800):
    """Resolve a Commons File: title to a licensed thumbnail via the sanctioned API."""
    q = ("https://commons.wikimedia.org/w/api.php?action=query&format=json"
         "&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=" + str(width)
         + "&titles=" + urllib.parse.quote(title))
    j = S.http_json(q)
    p = next(iter(j["query"]["pages"].values()))
    ii = p["imageinfo"][0]
    meta = ii.get("extmetadata", {})
    lic = meta.get("LicenseShortName", {}).get("value", "?")
    artist = meta.get("Artist", {}).get("value", "")
    artist = artist.split(">")[-1].split("<")[0] if ">" in artist else artist
    return ii["thumburl"], lic, (artist or "Wikimedia Commons")[:60]


# slug, role, licence, credit, urls (tried in order)
SET = [
    # ---- 第二批（2026-10-14 网络检索新增） ------------------------------
    ("mobile-pay-phones", "支付工具 / 移动支付", PEXELS, "Pexels",
     [px(7621384), px_alt(7621384)]),
    ("desk-topdown", "办公 / 远程协作", PEXELS, "Pexels",
     [px(5239870), px_alt(5239870)]),
    ("finance-night", "税务合规 / 财务核算", PEXELS, "Pexels",
     [px(34862432), px_alt(34862432)]),
    ("strategy-meeting", "咨询服务 / 策略会", PEXELS, "Pexels",
     [px(36766684), px_alt(36766684)]),
    ("office-plant-dark", "办公空间 / 氛围", PEXELS, "Pexels",
     [px(25524617), px_alt(25524617)]),
    ("bank-heritage", "银行开户 / 银行建筑", PEXELS, "Pexels",
     [px(38081993), px_alt(38081993)]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--run", action="store_true")
    args = ap.parse_args()

    if args.list or not args.run:
        for slug, role, lic, credit, urls in SET:
            print(f"{slug:22s} {role:24s} {lic:16s} {urls[0][:78]}")
        return

    known = S.load_hashes()
    taken = {p.stem for p in S.IMG.glob("*.jpg")}
    sources = S.load_sources()
    print(f"library now: {len(taken)} images")

    added = 0
    for slug, role, lic, credit, urls in SET:
        if slug in taken:
            print(f"[{slug}] already present, skipped")
            continue
        ok = False
        for u in urls:
            try:
                data = S.http_bytes(u)
                if len(data) < 40000:
                    continue
                w, h, nbytes = S.save_final(data, slug)
            except Exception as e:
                print(f"[{slug}] {type(e).__name__} on {u.split('/')[-1][:40]}")
                continue
            if w < 1000:
                (S.IMG / f"{slug}.jpg").unlink(missing_ok=True)
                continue
            hh = S.dhash(S.IMG / f"{slug}.jpg")
            dup = S.is_duplicate(hh, known)
            if dup:
                (S.IMG / f"{slug}.jpg").unlink(missing_ok=True)
                print(f"[{slug}] DUP of {dup}, discarded")
                ok = True          # do not try the alt url, it is the same photo
                break
            known.append((slug, hh))
            taken.add(slug)
            sources[slug] = {"role": role, "license": lic, "credit": credit,
                             "source_url": u.split("?")[0], "origin": "curated"}
            added += 1
            ok = True
            print(f"[{slug}] OK {w}x{h} {nbytes//1024}KB  {role}")
            break
        if not ok:
            print(f"[{slug}] FAILED (all urls)")
        time.sleep(0.5)

    S.save_sources(sources)
    print(f"\nadded {added} images; library now {len(taken)}")


if __name__ == "__main__":
    main()
