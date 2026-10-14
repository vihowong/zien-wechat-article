#!/usr/bin/env python3
"""Harvest commercially-usable stock photos for the ZIEN industry set.

Source policy (2026-10, decided after licence recon)
----------------------------------------------------
  TIER 1  CC0 / Public Domain Mark  -> no attribution, no share-alike.  PREFERRED.
  TIER 2  CC BY                     -> commercial OK, attribution required. Allowed,
                                       the credit line is auto-recorded.
  BANNED  CC BY-SA  -> share-alike would contaminate载恩 brand assets: a cover with
                       overlaid text + recolouring is an adaptation, so the adapted
                       cover would have to be released under CC BY-SA. Not acceptable
                       for brand material.
  BANNED  CC BY-NC / CC BY-ND       -> no commercial use / no derivatives.

Index: Openverse (https://api.openverse.org) -- a cross-site search engine over
Flickr, Wikimedia Commons, the WordPress Photo Directory and others. It is the one
index that both searches the open web AND returns machine-readable licence data.

Usage
  python harvest_stock.py --search                 # list candidates only
  python harvest_stock.py --fetch                  # download candidates to raw/
"""
import argparse
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
OK_LICENCES = "cc0,pdm,by"

# slug -> (industry role, English search query)
TOPICS = {
    "hk-skyline-day":   ("公司注册 / 通用", "Hong Kong skyline Victoria Harbour daytime"),
    "hk-skyline-night": ("强题深底 / 风险与税制", "Hong Kong Victoria Harbour skyline night"),
    "hk-central":       ("银行开户", "Hong Kong Central district skyscrapers"),
    "hk-icc":           ("跨境商务", "International Commerce Centre Hong Kong"),
    "hk-ferry":         ("品牌气质", "Star Ferry Victoria Harbour Hong Kong"),
    "container-port":   ("物流与贸易", "container terminal port cranes"),
    "cargo-ship":       ("跨境物流", "container ship cargo sea"),
    "air-freight":      ("国际往来", "cargo airplane airport freight"),
    "hk-airport":       ("商务出行", "Hong Kong International Airport terminal"),
    "documents-signing": ("公司文件 / 审计", "signing contract documents pen desk"),
    "office-desk":      ("通用配图", "office desk laptop notebook workspace"),
    "business-meeting": ("咨询服务", "business meeting handshake office"),
    "bank-building":    ("银行开户", "bank building facade finance district"),
    "finance-report":   ("税务合规", "financial report chart calculator desk"),
    "passport-travel":  ("跨境出行", "passport boarding pass travel documents"),
    "skyscrapers-up":   ("封面竖构图", "looking up skyscrapers glass facade"),
}


def get_json(url, timeout=45, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                       "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(2 + 2 * i)


def search(query, page_size=12):
    url = ("https://api.openverse.org/v1/images/?q=" + urllib.parse.quote(query)
           + "&license=" + OK_LICENCES
           + "&extension=jpg&size=large&mature=false&page_size=" + str(page_size))
    j = get_json(url)
    out = []
    for it in j.get("results", []):
        w, h = it.get("width") or 0, it.get("height") or 0
        if w < 1600:
            continue
        ratio = (w / h) if h else 0
        if not (1.10 <= ratio <= 2.60):          # need wide or squarish frames
            continue
        lic = (it.get("license") or "").lower()
        if lic not in ("cc0", "pdm", "by"):
            continue
        out.append({
            "title": it.get("title") or "",
            "creator": it.get("creator") or "",
            "license": lic,
            "license_version": it.get("license_version") or "",
            "source": it.get("source") or "",
            "foreign_landing_url": it.get("foreign_landing_url") or "",
            "url": it.get("url"),
            "width": w, "height": h, "ratio": round(ratio, 2),
        })
    # licence tier first, then resolution
    tier = {"cc0": 0, "pdm": 0, "by": 1}
    out.sort(key=lambda c: (tier.get(c["license"], 9), -c["width"]))
    return out


def download(url, dest, timeout=90):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "image/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    if len(data) < 40000:
        raise ValueError("suspiciously small: %d bytes" % len(data))
    dest.write_bytes(data)
    return len(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--search", action="store_true")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--per-topic", type=int, default=3)
    args = ap.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for slug, (role, query) in TOPICS.items():
        try:
            cands = search(query)
        except Exception as e:
            print(f"[{slug}] SEARCH FAIL {type(e).__name__}: {e}")
            continue
        print(f"[{slug}] {role} :: {query}")
        print(f"    {len(cands)} candidates (>=1600px, jpg, licence-ok)")
        picked = cands[:args.per_topic]
        for i, c in enumerate(picked):
            print(f"      {i+1}. [{c['license']}{c['license_version']}] {c['width']}x{c['height']} "
                  f"r={c['ratio']} {c['title'][:44]}")
            print(f"         {c['url']}")
        manifest[slug] = {"role": role, "query": query, "candidates": picked}
        if args.fetch:
            for i, c in enumerate(picked):
                dest = RAW / f"{slug}__{i+1}.jpg"
                try:
                    n = download(c["url"], dest)
                    c["file"] = dest.name
                    print(f"      -> saved {dest.name} ({n//1024} KB)")
                except Exception as e:
                    print(f"      -> FAIL {type(e).__name__}: {e}")
                time.sleep(0.6)
        time.sleep(1.2)

    if args.search or args.fetch:
        (HERE / "candidates.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print("\nwrote candidates.json")


if __name__ == "__main__":
    main()
