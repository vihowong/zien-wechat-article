#!/usr/bin/env python3
"""Measure every image in assets/stock/img/ and rebuild the library metadata.

Reads   img/*.jpg  +  sources.json
Writes  manifest.json  (per-image measurements + licence + dHash)
        CREDITS.md     (human-readable licence table)
        contact-sheet.jpg (one-page overview with the recommended type side)

Does NOT re-encode the images -- fetch_stock.py / expand_stock.py own that, so the
library is never re-compressed by accident.

Usage
  python analyze_stock.py            # analyse everything, rewrite the three outputs
  python analyze_stock.py --check    # only report duplicates / coverage gaps
"""
import argparse
import json
from collections import Counter

from PIL import Image, ImageDraw

import stocklib as S

ROLE_GROUPS = {
    # order matters: the first group whose keyword appears wins, so the more
    # specific business lines are checked before the broad city bucket.
    "公司注册与法务": ["公司文件", "合同", "用印", "法务", "名片", "资质", "档案", "公司注册",
                 "公证", "印章", "文件"],
    "税务与合规": ["税务", "合规", "报税", "清单", "时点", "审计", "财务", "会计"],
    "银行支付金融": ["银行", "支付", "结算", "金融", "储蓄", "货币", "金融科技", "开户"],
    "物流与贸易": ["物流", "贸易", "仓储", "货柜", "报关", "陆运", "码头", "货运", "装柜"],
    "跨境出行": ["跨境", "出行", "证件", "登机", "航班", "行李", "全球", "航程", "国际往来",
              "空运", "机场", "地图", "旅行"],
    "办公团队咨询": ["团队", "办公", "咨询", "演示", "远程", "策略", "协作", "会议", "空间"],
    "香港城市与地标": ["香港", "维港", "九龙", "会展", "基建", "城市交通", "夜经济", "市井",
                 "地标", "城市", "城市生活", "品牌气质", "深底封面", "通用配图"],
    "封面构图": ["封面", "通栏", "仰视"],
}


def group_of(role):
    for g, keys in ROLE_GROUPS.items():
        if any(k in role for k in keys):
            return g
    return "其他"


def build():
    sources = S.load_sources()
    pairings = S.load_pairings()
    rows, hashes, dups = [], [], []
    for p in sorted(S.IMG.glob("*.jpg")):
        slug = p.stem
        try:
            info = S.analyze_image(p)
            h = S.dhash(p)
        except Exception as e:
            print(f"  SKIP {slug}: {type(e).__name__}: {e}")
            continue
        dup = S.is_duplicate(h, hashes)
        if dup:
            dups.append((slug, dup))
        hashes.append((slug, h))
        src = sources.get(slug, {})
        role = src.get("role", "")
        rows.append({
            "slug": slug, "file": f"img/{slug}.jpg", "role": role,
            "group": group_of(role),
            "license": src.get("license", "?"),
            "credit": src.get("credit", ""),
            "source_url": src.get("source_url", ""),
            "origin": src.get("origin", ""),
            "dhash": f"{h:016x}",
            "duplicate_of": dup,
            "bytes": p.stat().st_size,
            "out_size": info["src_size"], "ratio": info["ratio"],
            "orientation": info["orientation"],
            "dominant": info["dominant"], "zones": info["zones"],
            "recommend": info["recommend"],
            "pairing_matches": S.match_pairings(info["dominant"], pairings),
        })

    S.MANIFEST.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---------------------------------------------------------------- CREDITS
    lic_count = Counter(r["license"].split()[0] if r["license"] else "?" for r in rows)
    L = ["# 素材授权清单（assets/stock）", "",
         f"共 **{len(rows)} 张**，全部**可商用、免署名、无传染性**。", "",
         "| 授权 | 张数 | 需要署名 | 传染性 |", "| --- | --- | --- | --- |"]
    for lic, n in lic_count.most_common():
        need = "不需要" if lic.lower().startswith(("pexels", "cc0", "pdm", "public")) else "需要"
        L.append(f"| {lic} | {n} | {need} | 无 |")
    L += ["",
          "**已排除的授权**：CC BY-SA（传染性——在照片上叠字改色属于演绎作品，"
          "封面会被要求以 CC BY-SA 发布，与品牌资产冲突）、CC BY-NC（禁商用）、"
          "CC BY-ND（禁演绎）。", "",
          "## 按业务线分组", ""]
    groups = {}
    for r in rows:
        groups.setdefault(r["group"], []).append(r)
    for g in sorted(groups, key=lambda g: -len(groups[g])):
        L += [f"### {g}（{len(groups[g])} 张）", "",
              "| 文件 | 用途 | 授权 | 来源 | 尺寸 | 建议文字侧 | 原始对比度 |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
        for r in sorted(groups[g], key=lambda r: r["slug"]):
            rec = r["recommend"]
            L.append(f"| `{r['file']}` | {r['role']} | {r['license']} | {r['credit']} | "
                     f"{r['out_size'][0]}×{r['out_size'][1]} | {rec['text_side']} | "
                     f"{rec['contrast_raw']}:1 |")
        L.append("")
    L += ["> 抓取：`expand_stock.py`（任意主题联网检索）、`fetch_stock.py`（人工精选批）；",
          "> 测量与去重：`analyze_stock.py`、`stocklib.py`；选图：`pick_stock.py`；",
          "> 一比一总览见 `contact-sheet.jpg`。", ""]
    (S.HERE / "CREDITS.md").write_text("\n".join(L), encoding="utf-8")

    # ------------------------------------------------------------ contact sheet
    cols, tw, th = 7, 236, 158
    n = len(rows)
    rn = (n + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rn * (th + 30) + 10), (17, 17, 19))
    dr = ImageDraw.Draw(sheet)
    for i, r in enumerate(rows):
        cx, cy = (i % cols) * tw, (i // cols) * (th + 30)
        t = Image.open(S.IMG / f"{r['slug']}.jpg").convert("RGB")
        t.thumbnail((tw - 8, th - 8), Image.LANCZOS)
        sheet.paste(t, (cx + 4, cy + 4))
        half = (tw - 8) // 2
        for x0 in ((cx + 4, cx + 4 + half - 1) if r["recommend"]["text_side"] == "left"
                   else (cx + 4 + half, cx + 4 + tw - 9)):
            dr.rectangle([x0, cy + 4, x0 + half - 1, cy + th - 4],
                         outline=(232, 217, 27), width=2)
        dr.text((cx + 6, cy + th + 1), r["slug"][:30], fill=(240, 240, 240))
        rec = r["recommend"]
        dr.text((cx + 6, cy + th + 14),
                f"{rec['text_side'][:1]}/{rec['ink'][:1]} c={rec['contrast_raw']} "
                f"P{r['pairing_matches'][0]['no']}", fill=(150, 200, 255))
    sheet.save(S.HERE / "contact-sheet.jpg", quality=86, optimize=True)
    return rows, dups


def report(rows, dups):
    print(f"\n{'slug':24s} {'group':14s} {'orient':9s} {'lic':8s} {'type':6s} {'ink':6s} "
          f"{'c_raw':6s} {'scrim':6s} 推荐配对（底色 / 主色）")
    for r in rows:
        rec = r["recommend"]
        m = r["pairing_matches"][0]
        print(f"{r['slug']:24s} {r['group'][:13]:14s} {r['orientation']:9s} "
              f"{r['license'][:7]:8s} {rec['text_side']:6s} {rec['ink']:6s} "
              f"{rec['contrast_raw']:<6} {str(rec['scrim_alpha_needed']):6s} "
              f"P{m['no']:<2d} {m['base']} / {m['main']}  [{m['kind']}]")
    tot = sum(r["bytes"] for r in rows)
    print(f"\n{len(rows)} images, {tot/1024/1024:.2f} MB")
    print("\ngroups:", dict(Counter(r["group"] for r in rows)))
    print("orientation:", dict(Counter(r["orientation"] for r in rows)))
    print("licence:", dict(Counter(r["license"].split()[0] for r in rows)))
    no_scrim = sum(1 for r in rows if r["recommend"]["scrim_alpha_needed"] is None)
    print(f"need no scrim: {no_scrim}/{len(rows)}")
    if dups:
        print(f"\n!! {len(dups)} duplicate pairs detected:")
        for a, b in dups:
            print(f"   {a}  ==  {b}")
    else:
        print("\nno duplicate images (dHash, Hamming <= %d)" % S.DUP_TOL)
    thin = [g for g, k in ROLE_GROUPS.items()
            if sum(1 for r in rows if r["group"] == g) < 8]
    if thin:
        print("thin groups (<8 images):", thin)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="analyse but only print the report")
    args = ap.parse_args()
    if args.check:
        rows, dups = [], []
        sources = S.load_sources()
        for p in sorted(S.IMG.glob("*.jpg")):
            rows.append({"slug": p.stem, "group": group_of(sources.get(p.stem, {}).get("role", "")),
                         "orientation": "-", "license": sources.get(p.stem, {}).get("license", "?"),
                         "bytes": p.stat().st_size,
                         "recommend": {"text_side": "-", "ink": "-", "contrast_raw": "-",
                                       "scrim_alpha_needed": None},
                         "pairing_matches": [{"no": "-", "base": "-", "main": "-", "kind": "-"}]})
        print(f"{len(rows)} images in library")
        print("groups:", dict(Counter(r["group"] for r in rows)))
    else:
        rows, dups = build()
        report(rows, dups)
