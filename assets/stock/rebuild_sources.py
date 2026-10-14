#!/usr/bin/env python3
"""Recover sources.json from the expansion log if a run is interrupted.

expand_stock.py checkpoints sources.json after every topic -- but a run started
before that change (or one killed mid-topic) can leave images in img/ with no
licence record. That must never happen silently: an image without a recorded
licence cannot be used.

The expansion log is written line by line and contains, for every accepted image,
its slug, licence code and source title, under its topic header. This script
parses that back into sources.json entries for exactly the images that are
missing, and refuses to touch anything that already has a record.

Usage
  python rebuild_sources.py --log "F:\\deepseek 测试\\_expand.log" --dry-run
  python rebuild_sources.py --log "F:\\deepseek 测试\\_expand.log"
"""
import argparse
import re
from pathlib import Path

import stocklib as S

TOPIC_RE = re.compile(r"^\[([a-z0-9\-]+)\]\s+(.*)$")
QUERY_RE = re.compile(r"^\s+query:\s*(.+)$")
OK_RE = re.compile(r"^\s+OK \(\d+/\d+\)\s+(\S+?)\.jpg\s+.*?\[(\w+)\]\s+(.*)$")


def read_log(log_path):
    """PowerShell's Tee-Object writes UTF-16LE; plain redirects write UTF-8. Sniff."""
    raw = Path(log_path).read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    for enc in ("utf-8", "utf-16"):
        try:
            t = raw.decode(enc)
            if t.count("\x00") < len(t) * 0.1:
                return t
        except Exception:
            continue
    return raw.decode("utf-8", errors="ignore")


def parse(log_path):
    """-> {slug: {"role", "query", "license", "title"}}"""
    out = {}
    role = query = None
    for line in read_log(log_path).splitlines():
        line = line.replace("\x00", "")
        m = TOPIC_RE.match(line)
        if m:
            role = m.group(2).strip()
            query = None
            continue
        m = QUERY_RE.match(line)
        if m:
            query = m.group(1).strip()
            continue
        m = OK_RE.match(line)
        if m and role:
            slug, lic, title = m.group(1), m.group(2), m.group(3).strip()
            out[slug] = {"role": role, "query": query or "",
                         "license": lic.upper(), "title": title}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    parsed = parse(args.log)
    sources = S.load_sources()
    imgs = {p.stem for p in S.IMG.glob("*.jpg")}
    missing = sorted(imgs - set(sources))
    print(f"log entries     : {len(parsed)}")
    print(f"images on disk  : {len(imgs)}")
    print(f"sources records : {len(sources)}")
    print(f"images MISSING a licence record: {len(missing)}")

    recovered = 0
    for slug in missing:
        info = parsed.get(slug)
        if not info:
            print(f"  !! {slug}: not in the log either -- source a replacement")
            continue
        print(f"  + {slug}  [{info['license']}]  {info['title'][:50]}")
        if not args.dry_run:
            sources[slug] = {"role": info["role"],
                             "license": info["license"],
                             "credit": "Openverse (recovered from log)",
                             "source_url": "",
                             "origin": "openverse-recovered",
                             "query": info["query"],
                             "title": info["title"]}
            recovered += 1

    if args.dry_run:
        print("\n(dry run -- nothing written)")
        return
    if recovered:
        S.save_sources(sources)
        print(f"\nrecovered {recovered} records -> sources.json")
    still = sorted(imgs - set(sources))
    if still:
        print(f"STILL MISSING ({len(still)}): {still}")
        print("These must be re-fetched or deleted before the library is usable.")
    else:
        print("every image now has a licence record")


if __name__ == "__main__":
    main()
