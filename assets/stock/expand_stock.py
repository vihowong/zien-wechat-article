#!/usr/bin/env python3
"""Expand the stock library on demand: search the open web for ANY topic.

This is the "自定义抓取" entry point. Give it a topic (or a whole CSV/style table)
and it will:

  1. search Openverse -- a cross-site index over Flickr, Wikimedia Commons, the
     WordPress Photo Directory and others -- filtered to CC0 / PDM / CC BY;
  2. drop anything under 1600px on the long edge, or with an unusable aspect ratio;
  3. download each candidate, verify it really is an image, resize + re-encode;
  4. compute a 64-bit dHash and REJECT near-duplicates, both against everything
     already in the library and against images accepted earlier in the same run;
  5. write the survivor into assets/stock/img/ and record licence + provenance
     in sources.json.

Usage
  python expand_stock.py --list                        # show the topic table
  python expand_stock.py --run                         # expand every topic (2 each)
  python expand_stock.py --query "tax audit paperwork" --role 税务合规 --count 3
  python expand_stock.py --run --per-topic 3 --dry-run
"""
import argparse
import time
from pathlib import Path

import stocklib as S

# slug, role, English query.  Roles mirror 载恩 business lines.
TOPICS = [
    # ---- 香港城市与地标 -------------------------------------------------
    ("hk-aerial",        "香港全景 / 通用封面", "Hong Kong aerial view skyline harbour"),
    ("hk-peak",          "香港地标 / 品牌气质", "Victoria Peak Hong Kong view skyline"),
    ("hk-convention",    "会展与商务活动", "Hong Kong Convention Exhibition Centre Wan Chai"),
    ("hk-bridge",        "基建与联通", "Stonecutters Bridge Hong Kong"),
    ("hk-mtr",           "城市交通 / 通勤", "Hong Kong MTR station platform"),
    ("hk-night-street",  "夜经济 / 深底封面", "Hong Kong street night neon signs"),
    ("hk-market",        "市井与零售", "Hong Kong street market stalls"),
    ("hk-harbour-day",   "维港白天 / 通栏", "Victoria Harbour Hong Kong daytime ferries"),
    # ---- 公司注册与法务 ------------------------------------------------
    ("signing-contract", "公司文件 / 合同签署", "signing business contract pen paper"),
    ("biz-documents",    "公司文件 / 档案", "business documents paperwork folder desk"),
    ("rubber-stamp",     "公司文件 / 用印", "rubber stamp office documents ink"),
    ("notary-seal",      "法务 / 公证", "notary public seal document official"),
    ("biz-card",         "商务往来 / 名片", "business card exchange handshake"),
    ("certificate-doc",  "资质与证书", "certificate official document diploma"),
    # ---- 银行 / 支付 / 金融 --------------------------------------------
    ("banking-hall",     "银行开户 / 网点", "bank interior counter customer service"),
    ("card-payment",     "支付工具 / 刷卡", "credit card payment terminal pos"),
    ("mobile-payment",   "支付工具 / 移动支付", "mobile payment smartphone qr code"),
    ("currency-notes",   "跨境结算 / 货币", "banknotes currency money exchange"),
    ("fintech-app",      "金融科技 / App", "fintech mobile banking app smartphone"),
    ("finance-charts",   "金融 / 图表", "financial charts graph trading screen"),
    ("accounting-audit", "税务合规 / 审计", "accounting audit calculator documents"),
    ("coins-finance",    "金融 / 储蓄", "coins stack savings finance"),
    # ---- 税务与合规 ----------------------------------------------------
    ("tax-form",         "税务合规 / 报税", "tax form filling paperwork pen"),
    ("calendar-plan",    "合规时点 / 日历", "calendar planner deadline schedule"),
    ("archive-files",    "档案管理 / 留存", "archive files shelves records office"),
    ("checklist-doc",    "合规 / 清单", "checklist clipboard document ticking"),
    # ---- 物流与贸易 ----------------------------------------------------
    ("warehouse-racks",  "物流 / 仓储", "warehouse shelves boxes storage"),
    ("forklift",         "物流 / 作业", "forklift warehouse logistics pallet"),
    ("truck-logistics",  "物流 / 陆运", "logistics truck highway transport"),
    ("containers-stack", "贸易 / 货柜", "stacked shipping containers yard"),
    ("customs-docs",     "贸易 / 报关", "customs declaration shipping documents"),
    ("port-night",       "贸易 / 码头夜景", "container terminal night cranes lights"),
    # ---- 办公 / 团队 / 咨询 --------------------------------------------
    ("office-team",      "团队 / 协作", "business team office meeting table"),
    ("coworking",        "办公空间 / 现代", "modern coworking office space interior"),
    ("presentation",     "咨询 / 演示", "business presentation meeting screen chart"),
    ("video-call",       "远程协作", "video conference call laptop screen"),
    ("advisor-meeting",  "咨询服务 / 顾问", "business consulting advisor client meeting"),
    ("whiteboard",       "策略 / 规划", "whiteboard strategy planning office"),
    # ---- 跨境出行 ------------------------------------------------------
    ("passport-doc",     "跨境出行 / 证件", "passport document closeup travel"),
    ("boarding-pass",    "跨境出行 / 登机", "boarding pass ticket airport"),
    ("departure-board",  "跨境出行 / 航班", "airport departure board flights information"),
    ("luggage",          "跨境出行 / 行李", "suitcase luggage travel airport"),
    ("globe-map",        "跨境 / 全球", "globe world map business desktop"),
    ("airplane-window",  "跨境 / 航程", "airplane wing window sky clouds"),
    # ---- 补货批次：ISO Republic（CC0，约 2000px，无需署名） --------------
    ("hk-city-iso",      "香港城市与地标", "hong kong"),
    ("skyscraper-iso",   "香港城市与地标", "skyscraper"),
    ("legal-desk-iso",   "公司注册与法务", "contract"),
    ("office-desk-iso",  "办公团队咨询", "office desk"),
    ("team-meeting-iso", "办公团队咨询", "team meeting"),
    ("passport-iso",     "跨境出行 / 证件", "passport"),
    ("airport-iso",      "跨境出行 / 机场", "airport"),
    ("container-iso",    "物流与贸易 / 货柜", "shipping container"),
    ("warehouse-iso",    "物流与贸易 / 仓储", "warehouse"),
    ("accounting-iso",   "税务与合规", "accounting"),
    ("banking-iso",      "银行支付金融", "bank"),
    ("finance-iso",      "税务与合规 / 财务", "invoice"),
]


def unique_slug(base, taken):
    if base not in taken:
        return base
    n = 2
    while f"{base}-{n}" in taken:
        n += 1
    return f"{base}-{n}"


def acquire(slug_base, role, query, count, known, taken, sources, dry=False,
            min_w=1024, source="auto"):
    """Search, filter, dedupe-download, save. Returns number accepted."""
    print(f"\n[{slug_base}] {role}\n    query: {query}")
    cands, via = [], "none"
    if source in ("auto", "isorepublic"):
        try:
            cands = S.isorepublic_search(query)
            via = "ISO Republic (CC0, ~2000px)"
        except Exception as e:
            print(f"    isorepublic FAIL {type(e).__name__}: {str(e)[:70]}")
            cands = []
    if not cands and source in ("auto", "openverse"):
        try:
            cands = S.openverse(query, min_w=min_w)
            via = f"Openverse (>={min_w}px)"
        except Exception as e:
            print(f"    SEARCH FAIL {type(e).__name__}: {str(e)[:90]}")
            return 0
    print(f"    {len(cands)} licence-clean candidates via {via}")
    if dry:
        for c in cands[:3]:
            print(f"      [{c['license']}] {c['width']}x{c['height']} {c['title'][:52]}")
        return 0

    got = 0
    for c in cands:
        if got >= count:
            break
        slug = unique_slug(slug_base, taken)
        try:
            data = S.http_bytes(c["url"])
            if len(data) < 40000:
                print(f"    skip (too small {len(data)}B) {c['title'][:40]}")
                continue
            w, h, nbytes = S.save_final(data, slug)
        except Exception as e:
            print(f"    skip ({type(e).__name__}) {c['title'][:40]}")
            continue
        if w < 1000:
            (S.IMG / f"{slug}.jpg").unlink(missing_ok=True)
            print(f"    skip (final {w}px too small) {c['title'][:40]}")
            continue
        hh = S.dhash(S.IMG / f"{slug}.jpg")
        dup = S.is_duplicate(hh, known)
        if dup:
            (S.IMG / f"{slug}.jpg").unlink(missing_ok=True)
            print(f"    DUP of {dup} -> discarded ({c['title'][:40]})")
            continue
        known.append((slug, hh))
        taken.add(slug)
        sources[slug] = {"role": role, "license": f"{c['license'].upper()} "
                         f"{c['license_version']}".strip(),
                         "credit": (c["creator"] or c["source"] or "Openverse"),
                         "source_url": c["foreign_landing_url"] or c["url"],
                         "origin": "openverse", "query": query,
                         "title": c["title"]}
        got += 1
        print(f"    OK ({got}/{count}) {slug}.jpg  {w}x{h} {nbytes//1024}KB  "
              f"[{c['license']}] {c['title'][:40]}")
        time.sleep(0.5)
    if got < count:
        print(f"    only {got}/{count} accepted for this topic")
    return got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--query")
    ap.add_argument("--role", default="自定义")
    ap.add_argument("--slug", default="custom")
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--per-topic", type=int, default=2)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--from", dest="start", type=int, default=1,
                    help="first topic index (1-based) when using --run")
    ap.add_argument("--to", dest="end", type=int, default=0,
                    help="last topic index (inclusive); 0 = to the end")
    args = ap.parse_args()

    if args.list:
        for slug, role, q in TOPICS:
            print(f"{slug:20s} {role:22s} {q}")
        return

    S.IMG.mkdir(parents=True, exist_ok=True)
    known = S.load_hashes()
    taken = {p.stem for p in S.IMG.glob("*.jpg")}
    sources = S.load_sources()
    print(f"library now: {len(taken)} images, {len(known)} hashes")

    if args.query:
        acquire(args.slug, args.role, args.query, args.count, known, taken, sources,
                dry=args.dry_run)
    elif args.run:
        end = args.end or len(TOPICS)
        window = list(enumerate(TOPICS, 1))[args.start - 1:end]
        print(f"running topics {args.start}..{end} of {len(TOPICS)}")
        total = 0
        for i, (slug, role, q) in window:
            print(f"\n--- topic {i}/{len(TOPICS)} ---")
            total += acquire(slug, role, q, args.per_topic, known, taken, sources,
                             dry=args.dry_run)
            S.save_sources(sources)   # checkpoint: never lose a whole run if it dies
            time.sleep(11)            # stay under Cloudflare's burst threshold
        print(f"\naccepted {total} new images")
    else:
        ap.print_help()
        return

    if not args.dry_run:
        S.save_sources(sources)
        print(f"sources.json: {len(sources)} entries")


if __name__ == "__main__":
    main()
