#!/usr/bin/env python3
"""Pick a fresh, non-repeating image set for one issue -- and remember it.

The point: 每期文章的素材图片不同. Every pick is recorded in usage.json, and the
next pick refuses anything already used, so two consecutive issues can never share
a photo. When the library runs dry the script says so and points at expand_stock.py.

usage.json
  { "issues": [ {"id": "...", "date": "...", "picked": ["slug", ...] } ] }

Usage
  python pick_stock.py --report                       # how much is still fresh
  python pick_stock.py --plan                         # suggest a set for a new issue
  python pick_stock.py --plan --n 6 --cover 1
  python pick_stock.py --role 税务 --n 3              # anything fresh in one business line
  python pick_stock.py --commit --issue 2026-10-20_香港公司注册 --n 6
  python pick_stock.py --reset                        # clear the ledger
"""
import argparse
import json
from collections import Counter
from datetime import date

import stocklib as S

# A cover needs a wide frame; content images need wide or square.
COVER_WIDE = ("landscape",)
CONTENT_OK = ("landscape", "square", "portrait")


def load_usage():
    if S.USAGE.exists():
        return json.loads(S.USAGE.read_text(encoding="utf-8"))
    return {"issues": []}


def save_usage(u):
    S.USAGE.write_text(json.dumps(u, ensure_ascii=False, indent=2), encoding="utf-8")


def load_manifest():
    if not S.MANIFEST.exists():
        raise SystemExit("manifest.json missing -- run: python analyze_stock.py")
    return json.loads(S.MANIFEST.read_text(encoding="utf-8"))


def used_slugs(usage):
    out = set()
    for iss in usage["issues"]:
        out.update(iss.get("picked", []))
    return out


# Licence tier: prefer images that need no credit line at all.
LIC_TIER = {"pexels": 0, "cc0": 0, "pdm": 0, "public": 0, "by": 1, "": 2}


def lic_tier(row):
    return LIC_TIER.get((row["license"] or "").split()[0].lower(), 2)


def needs_credit(row):
    return lic_tier(row) == 1


def score(row, want_orientation=None, prefer_group=None, prefer_role=None):
    """Higher is better. Encodes the design rules, not taste."""
    r = row["recommend"]
    s = 0.0
    s += 40 if r["scrim_alpha_needed"] is None else 0        # no scrim needed = better
    s += min(r["contrast_raw"], 12) * 2                       # more headroom = better
    s -= 30 * lic_tier(row)                                   # no-attribution first
    if want_orientation and row["orientation"] in want_orientation:
        s += 30
    if prefer_group and row["group"] == prefer_group:
        s += 25
    if prefer_role and prefer_role in (row["role"] or ""):
        s += 35
    s -= row["pairing_matches"][0]["cost"] * 0.25             # closer pairing match = better
    return s


def pick(rows, used, n, want_orientation=None, prefer_group=None, prefer_role=None,
         spread_groups=True):
    pool = [r for r in rows if r["slug"] not in used and r["duplicate_of"] is None]
    pool = [r for r in pool
            if want_orientation is None or r["orientation"] in want_orientation]
    if prefer_role:
        pool = [r for r in pool if prefer_role in (r["role"] or "")]
    if prefer_group:
        pool = [r for r in pool if r["group"] == prefer_group]
    pool.sort(key=lambda r: -score(r, want_orientation, prefer_group, prefer_role))
    if not spread_groups:
        return pool[:n]
    out, seen = [], Counter()
    for r in pool:
        if len(out) >= n:
            break
        if seen[r["group"]] >= 2 and len(set(seen)) >= 3:      # at most 2 per group
            continue
        out.append(r)
        seen[r["group"]] += 1
    if len(out) < n:                                           # relax the spread cap
        for r in pool:
            if len(out) >= n:
                break
            if r not in out:
                out.append(r)
    return out


def show(rows, title):
    print(f"\n{title}")
    for r in rows:
        rec = r["recommend"]
        m = r["pairing_matches"][0]
        flag = "  ** 需在图注署名（CC BY）**" if needs_credit(r) else ""
        print(f"  {r['slug']:24s} {r['group'][:12]:13s} {r['orientation']:9s} "
              f"{rec['text_side']:5s}/{rec['ink']:5s} c={rec['contrast_raw']:<6} "
              f"配对 P{m['no']}：底色 {m['base']} + 主色 {m['main']}"
              f"（{m['kind']}，ΔH {m['d_hue']}°）{flag}")
        print(f"      {r['file']}   [{r['license']}]  出处 {r['source_url'][:66]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--role")
    ap.add_argument("--group")
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--cover", type=int, default=1, help="how many of the picks are covers")
    ap.add_argument("--commit", action="store_true")
    ap.add_argument("--issue")
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()

    if args.reset:
        save_usage({"issues": []})
        print("usage.json cleared")
        return

    rows = load_manifest()
    usage = load_usage()
    used = used_slugs(usage)

    if args.report:
        fresh = [r for r in rows if r["slug"] not in used and r["duplicate_of"] is None]
        print(f"library         : {len(rows)} images")
        print(f"already used    : {len(used)}")
        print(f"still fresh     : {len(fresh)}")
        print(f"issues recorded : {len(usage['issues'])}")
        print("\nfresh by business line:")
        for g, c in Counter(r["group"] for r in fresh).most_common():
            print(f"  {g:16s} {c}")
        runs = len(fresh) // max(1, args.n)
        print(f"\n~{runs} more issues at {args.n} images each before the library runs dry")
        if runs < 3:
            print("  -> top up with: python expand_stock.py --query \"<主题英文>\" "
                  "--role <业务线> --count 4")
        return

    if args.role or args.group or args.plan:
        n_cover = args.cover if args.plan else 0
        covers = pick(rows, used, n_cover, COVER_WIDE, args.group, args.role) if n_cover else []
        cused = used | {r["slug"] for r in covers}
        body = pick(rows, cused, max(0, args.n - len(covers)), None, args.group, args.role)
        if covers:
            show(covers, f"封面（横构图，{len(covers)} 张）")
        show(body, f"配图（{len(body)} 张）")
        picks = covers + body
        if not picks:
            print("\nno fresh images match -- expand the library first")
            return
        print("\n用法：整篇只选一组配对（取第一张的建议即可），底色 = 该配对的底色、"
              "主色 = 该配对的主色；\n      品牌黄 #FFD400 另外单独放一处，面积 3–10%。"
              "规则见 references/pairing-library.md。")
        if args.commit:
            if not args.issue:
                raise SystemExit("--commit needs --issue <id>")
            usage["issues"].append({"id": args.issue, "date": str(date.today()),
                                    "picked": [r["slug"] for r in picks]})
            save_usage(usage)
            print(f"\nrecorded issue {args.issue}: {len(picks)} images")
        else:
            print("\n(dry run -- add --commit --issue <id> to record these)")
        return

    ap.print_help()


if __name__ == "__main__":
    main()
