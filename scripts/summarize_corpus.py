#!/usr/bin/env python3
"""把 crawl_account.py 抓到的语料汇总成规范统计，并可生成封面拼图。

用法：
    python summarize_corpus.py corpus/corpus.json
    python summarize_corpus.py corpus/corpus.json --sheet assets/reference-covers.png --cols 6

输出内容：时间分布、正文字号/段距/字距/行高的全站分布、配图比例与体积统计、
结尾三件套覆盖率、按年份的漂移对比，以及（可选）封面拼图。
"""

import argparse
import datetime as dt
import json
import re
import statistics
from collections import Counter
from pathlib import Path


def pct(part, total):
    return f"{part/total*100:.0f}%" if total else "-"


def asset_id(url):
    """从图片地址里取出素材 id（同一素材在不同文章里的地址只有尺寸段不同）。"""
    m = re.search(r"/([A-Za-z0-9_\-]{20,})/(?:0|300|640)", url or "")
    return m.group(1) if m else (url or "")


def load(path):
    recs = json.loads(Path(path).read_text(encoding="utf-8"))
    for r in recs:
        r["date"] = dt.datetime.fromtimestamp(r.get("ct") or 0, dt.timezone(dt.timedelta(hours=8)))
        r["year"] = r["date"].year
        r["title"] = (r.get("title") or "").strip()
    # 同一篇可能同时以 slug 与 mid/sn 形式被抓到两次：按（标题+时间）去重，保留正文最长的那次
    seen, uniq = set(), []
    for r in sorted(recs, key=lambda r: -(r.get("text_len") or 0)):
        key = (r["title"], r.get("ct"))
        if r.get("text_len") and key in seen:
            continue
        seen.add(key)
        uniq.append(r)
    return [r for r in uniq if r.get("text_len")], [r for r in uniq if not r.get("text_len")]


def report(recs, skipped):
    n = len(recs)
    print("=" * 88)
    print(f"载恩商务 语料统计　有效 {n} 篇" + (f"　（另有 {len(skipped)} 条未取到正文）" if skipped else ""))
    print(f"时间跨度：{min(r['date'] for r in recs):%Y-%m-%d} → {max(r['date'] for r in recs):%Y-%m-%d}")

    year = Counter(r["year"] for r in recs)
    print("按年篇数：" + "　".join(f"{y}:{c}" for y, c in sorted(year.items())))

    # ---------- 标题 ----------
    lens = [len(r["title"]) for r in recs if r["title"]]
    print("\n【标题】")
    print(f"  长度：中位 {statistics.median(lens):.0f} 字　最短 {min(lens)}　最长 {max(lens)}")
    pats = {
        "问号收尾/含问号": lambda t: "？" in t or "?" in t,
        "含【】补充": lambda t: "【" in t,
        "中文冒号分主副": lambda t: "：" in t,
        "带英文原文括号": lambda t: bool(re.search(r"[（(][A-Za-z]", t)),
        "什么是/是何": lambda t: t.startswith("什么是") or "是什么" in t,
        "如何/怎么": lambda t: ("如何" in t or "怎么" in t),
        "指南/全面/详解": lambda t: any(k in t for k in ("指南", "全面", "详解", "概览", "介绍")),
        "香港": lambda t: "香港" in t,
    }
    for name, fn in pats.items():
        c = sum(1 for r in recs if fn(r["title"]))
        print(f"  {name}：{c} 篇（{pct(c, n)}）")
    print("  高频主题词：" + "　".join(f"{w}:{c}" for w, c in
          Counter(w for r in recs for w in re.findall(r"香港|银行|账户|公司|注册|开户|税|牌照|外汇|CRS|支付|年审|审计", r["title"])).most_common(10)))

    # ---------- 正文样式 ----------
    print("\n【正文样式】")
    size_by_article = Counter(r.get("main_body_px") for r in recs)
    print("  各篇主用字号：" + "　".join(f"{k:g}px×{v}篇" for k, v in size_by_article.most_common() if k))
    char_size = Counter()
    for r in recs:
        for k, v in (r.get("font_size_chars") or {}).items():
            char_size[float(k)] += v
    total_chars = sum(char_size.values()) or 1
    print("  按字数加权：" + "　".join(f"{k:g}px {pct(v, total_chars)}" for k, v in char_size.most_common(6)))
    below17 = sum(v for k, v in char_size.items() if k < 16)
    print(f"  小于 16px 的文字占全部正文字数：{pct(below17, total_chars)}")

    gaps = Counter()
    for r in recs:
        for g, c in (r.get("gap_values") or []):
            gaps[float(g)] += c
    total_gaps = sum(gaps.values()) or 1
    print("  正文段距分布：" + "　".join(f"{g:g}px {pct(c, total_gaps)}" for g, c in gaps.most_common(8)))
    tight = sum(c for g, c in gaps.items() if g < 12)
    print(f"  小于 12px 的段距：{pct(tight, total_gaps)}（共 {tight} 处）")

    lh_bad = [r.get("line_height_bad_share") or 0 for r in recs]
    lh_hit = [x for x in lh_bad if x > 0.05]
    print(f"  行高低于 1.5 倍的影响面：{pct(len(lh_hit), n)} 的文章存在（最严重 {max(lh_bad)*100:.0f}%）")

    ls_px = sum(1 for r in recs if any(k.endswith("px") for k, _ in (r.get("letter_spacing_values") or [])))
    ls_many = sum(1 for r in recs if len(r.get("letter_spacing_values") or []) > 2)
    print(f"  字距出现 px 硬值：{ls_px} 篇（{pct(ls_px, n)}）　字距值超过 2 种：{ls_many} 篇（{pct(ls_many, n)}）")

    fp = sum(1 for r in recs if (r.get("paste_fingerprint") or 0) > 0)
    print(f"  带粘贴残留指纹（mp-quote / 0.034em）：{fp} 篇（{pct(fp, n)}）")

    # ---------- 图文 ----------
    print("\n【图文】")
    img_counts = [r.get("image_count") or 0 for r in recs]
    print(f"  每篇配图数：中位 {statistics.median(img_counts):.0f}　最少 {min(img_counts)}　最多 {max(img_counts)}"
          f"　平均 {statistics.mean(img_counts):.1f}")
    chars_per_img = [r["text_len"] / (r.get("image_count") or 1) for r in recs if r.get("image_count")]
    if chars_per_img:
        print(f"  每张图对应字数：中位 {statistics.median(chars_per_img):.0f} 字")
    ratios = Counter()
    for r in recs:
        for k, v in (r.get("image_ratios") or []):
            ratios[k] += v
    top = ratios.most_common(14)
    print("  图片宽高比（宽:高）Top：" + "　".join(f"{k}:1×{v}" for k, v in top))
    ratio_kinds = [len(r.get("image_ratios") or []) for r in recs]
    print(f"  单篇图片比例种类：中位 {statistics.median(ratio_kinds):.0f} 种　最多 {max(ratio_kinds)} 种")
    hard = sum(1 for r in recs if (r.get("hardcoded_images") or 0) > 0)
    print(f"  存在写死像素宽的图片：{hard} 篇（{pct(hard, n)}）")
    paras = [r.get("avg_para_len") or 0 for r in recs if r.get("avg_para_len")]
    if paras:
        print(f"  平均段长：中位 {statistics.median(paras):.0f} 字　最长单篇均值 {max(paras):.0f} 字")

    # ---------- 结构 ----------
    print("\n【结构】")
    for key, label in (("has_disclaimer", "免责声明"), ("has_past", "往期推荐"), ("has_profile", "公众号名片")):
        c = sum(1 for r in recs if r.get(key))
        print(f"  {label}：{c} 篇（{pct(c, n)}）")
    past = [r.get("past_count") or 0 for r in recs]
    print(f"  往期条目数（▶ 计数）：中位 {statistics.median(past):.0f}　最多 {max(past)}")
    covers = sum(1 for r in recs if r.get("cover"))
    sq = sum(1 for r in recs if r.get("cover_sq"))
    print(f"  分享大图 / 方图：{covers} 篇 / {sq} 篇（{pct(min(covers,sq), n)} 两种都有）")
    sums = sum(1 for r in recs if (r.get("summary") or "").strip())
    print(f"  填写了摘要：{sums} 篇（{pct(sums, n)}）")

    # ---------- 共享素材 ----------
    use, meta = {}, {}
    for r in recs:
        for img in r.get("images") or []:
            aid = asset_id(img.get("src"))
            use.setdefault(aid, []).append(r)
            meta.setdefault(aid, img)
    shared = sorted(use.items(), key=lambda kv: -len(kv[1]))
    print("\n【共享素材】复用最多的图片（建议各压缩一次，全站受益）：")
    for aid, rs in shared[:8]:
        if len(rs) < 2:
            break
        info = meta[aid]
        print(f"  ×{len(rs):<3}篇 ratio={info.get('ratio')} type={info.get('type')}  …{aid[-22:]}")

    # ---------- 年度漂移 ----------
    print("\n【逐年漂移】")
    print(f"  {'年':<6}{'篇数':<6}{'主用字号':<12}{'中位段距':<12}{'配图/篇':<10}{'粘贴残留':<10}")
    for y in sorted({r["year"] for r in recs}):
        sub = [r for r in recs if r["year"] == y]
        sizes = Counter(r.get("main_body_px") for r in sub).most_common(1)[0][0]
        g = Counter()
        for r in sub:
            for k, v in (r.get("gap_values") or []):
                g[float(k)] += v
        gmed = statistics.median([k for k, v in g.items() for _ in range(v)]) if g else 0
        imgs = statistics.mean([r.get("image_count") or 0 for r in sub])
        fpr = sum(1 for r in sub if (r.get("paste_fingerprint") or 0) > 0)
        print(f"  {y:<6}{len(sub):<6}{(f'{sizes:g}px' if sizes else '-'):<12}"
              f"{gmed:<12.0f}{imgs:<10.1f}{pct(fpr, len(sub)):<10}")


def build_sheet(recs, out_path, cols=6, cell=260):
    from PIL import Image, ImageDraw, ImageFont
    picked = [r for r in recs if r.get("cover_file")]
    if not picked:
        print("没有可用的封面文件，跳过拼图。")
        return
    base = Path(picked[0].get("_base", "."))
    rows = (len(picked) + cols - 1) // cols
    cap = 34
    sheet = Image.new("RGB", (cols * cell, rows * (cell + cap)), (240, 242, 245))
    draw = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 15)
    except Exception:
        f = ImageFont.load_default()
    for idx, r in enumerate(picked):
        p = Path(r["_base"]) / r["cover_file"]
        try:
            im = Image.open(p).convert("RGB")
        except Exception:
            continue
        im.thumbnail((cell - 12, cell - 12))
        x = (idx % cols) * cell
        y = (idx // cols) * (cell + cap)
        sheet.paste(im, (x + 6, y + 6))
        label = f"{r['date']:%y-%m} {r['title'][:16]}"
        draw.text((x + 6, y + cell + 6), label, font=f, fill=(60, 66, 78))
    sheet.save(out_path)
    print(f"\n封面拼图已生成：{out_path}（{len(picked)} 张，{sheet.width}×{sheet.height}）")


def main():
    ap = argparse.ArgumentParser(description="载恩商务语料统计")
    ap.add_argument("corpus", help="corpus.json 路径")
    ap.add_argument("--sheet", help="输出封面拼图 PNG 路径")
    ap.add_argument("--cols", type=int, default=6)
    args = ap.parse_args()

    base = str(Path(args.corpus).resolve().parent)
    recs, skipped = load(args.corpus)
    for r in recs:
        r["_base"] = base
    report(recs, skipped)
    if args.sheet:
        build_sheet(recs, args.sheet, args.cols)


if __name__ == "__main__":
    main()
