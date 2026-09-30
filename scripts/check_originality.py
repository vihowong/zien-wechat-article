#!/usr/bin/env python3
"""原创度检测：把发布稿与参考原文逐字比对，找出连续重合的字串。

为什么需要它：微信公众号把"搬运、抄袭、洗稿，大篇幅引用他人创作内容"列为低创作度内容，
不适合推荐。改写稿靠肉眼判断"像不像"不可靠，这个脚本给出可直接判断的数字。

做法：把两份文本都压成纯文字，滑动窗口取 n 字片段做集合比对，找出连续命中的区间。
窗口取 16 字是判定线——中文 16 字连续相同，基本不可能是巧合；12 字窗口作为预警参考。

用法：
    python check_originality.py 发布稿.md 原文.txt
    python check_originality.py 发布稿.md https://example.com/article
    python check_originality.py 发布稿.md 原文1.txt 原文2.html --window 16 --json

判定（以 16 字窗口的独立重合片段数计）：
    0–3 处   PASS   通常只剩专有名词与固定译名，属正常
    4–8 处   WARN   回去把这些段落换一种说法重写
    9 处以上 FAIL   结构或表达仍贴着原文，需要重写而不只是替换同义词

退出码：正常 0；加了 --strict 且结论为 FAIL 时返回 1。
"""

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/125.0 Safari/537.36")

WARN_AT = 4      # 16 字窗口重合片段达到此数即 WARN
FAIL_AT = 9      # 达到此数即 FAIL
MAX_SHOWN = 15


def strip_html(raw):
    try:
        from lxml import html as LH
    except ImportError:
        # 没有 lxml 时退化成正则去标签，够用
        raw = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", raw)
        return re.sub(r"(?s)<[^>]+>", " ", raw)
    doc = LH.fromstring(raw)
    for bad in doc.xpath("//script|//style|//noscript|//svg"):
        bad.getparent().remove(bad)
    # 优先取正文容器，取不到就退回全页
    for xp in ('//*[contains(@class,"blog-scope")]', "//article", "//main"):
        found = doc.xpath(xp)
        if found:
            return found[0].text_content()
    return doc.text_content()


def read_source(src):
    if re.match(r"^https?://", src):
        req = urllib.request.Request(src, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=45) as r:
            return strip_html(r.read().decode("utf-8", "replace")), src
    p = Path(src)
    if not p.exists():
        raise SystemExit(f"找不到文件：{p}")
    raw = p.read_text(encoding="utf-8", errors="replace")
    if re.search(r"(?is)<(html|body|div|p)\b", raw[:2000]):
        raw = strip_html(raw)
    return raw, str(p)


def read_draft(path):
    """读发布稿，剔除发布信息块（> 引用）、图片、链接行，只留正文。"""
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"找不到文件：{p}")
    keep = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s or s.startswith(">") or s.startswith("!") or s.startswith("[") or s.startswith("|"):
            continue
        if s.startswith("- [") or re.match(r"^[-*]\s*\[.+\]\(.+\)$", s):
            continue
        keep.append(re.sub(r"^#+\s*", "", s))
    return "\n".join(keep)


def squash(text):
    """压成参与比对的形式：去掉空白，保留中英文与数字。"""
    return re.sub(r"\s+", "", text)


def find_runs(mine, src, n):
    """返回 mine 中所有连续命中 src 的 n 字以上片段。"""
    if len(src) < n or len(mine) < n:
        return []
    pool = {src[i:i + n] for i in range(len(src) - n)}
    runs, i = [], 0
    while i < len(mine) - n:
        if mine[i:i + n] in pool:
            j = i
            while j < len(mine) - n and mine[j:j + n] in pool:
                j += 1
            runs.append(mine[i:j + n - 1])
            i = j
        else:
            i += 1
    return runs


def classify(runs):
    """把重合片段归成专有名词型与实质重合型。

    只有三种情况算专有名词，其余一律算实质重合（宁可严一点）：
    ① 中文成分少于 4 字——纯英文名、缩写、网址；
    ② 「中文术语＋括号英文」的标准译法，如 注册代理地址（Registered Agent Address）；
    ③ 整段全英文。
    中文句子即使夹带表单名（如"提交 Form 5472 并附..."），仍按实质重合计。
    """
    terms, real = [], []
    for r in runs:
        cjk = re.findall(r"[\u4e00-\u9fff]", r)
        is_term = (
            len(cjk) < 4
            or re.fullmatch(r"[\u4e00-\u9fff]{2,12}[（(][A-Za-z0-9 .,&/'’-]+[）)]?", r)
            or re.fullmatch(r"[A-Za-z0-9 .,:;/_()\-（）]+", r)
        )
        (terms if is_term else real).append(r)
    return terms, real


def compare(mine, src, window):
    runs = find_runs(mine, src, window)
    uniq = sorted(set(runs), key=len, reverse=True)
    terms, real = classify(uniq)
    matched = sum(len(r) for r in runs)
    return {
        "window": window,
        "fragments": len(uniq),
        "real_fragments": len(real),
        "term_fragments": len(terms),
        "longest": len(uniq[0]) if uniq else 0,
        "matched_chars": matched,
        "overlap_rate": round(matched / max(len(mine), 1) * 100, 2),
        "top_real": real[:MAX_SHOWN],
        "top_terms": terms[:8],
    }


def verdict(count):
    if count >= FAIL_AT:
        return "FAIL"
    if count >= WARN_AT:
        return "WARN"
    return "PASS"


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="发布稿 vs 参考原文的原创度检测")
    ap.add_argument("draft", help="发布稿 Markdown")
    ap.add_argument("sources", nargs="+", help="参考原文：本地文件或 URL，可给多个")
    ap.add_argument("--window", type=int, default=16, help="主判定窗口字数，默认 16")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--strict", action="store_true", help="结论为 FAIL 时返回退出码 1")
    args = ap.parse_args()

    mine = squash(read_draft(args.draft))
    if not mine:
        raise SystemExit("发布稿正文为空，检查是否所有内容都被当成发布信息过滤掉了")

    results = []
    for s in args.sources:
        raw, label = read_source(s)
        src = squash(raw)
        main_cmp = compare(mine, src, args.window)
        warn_cmp = compare(mine, src, 12)
        main_cmp.update({"source": label, "source_chars": len(src),
                         "baseline_12": {"fragments": warn_cmp["fragments"],
                                         "longest": warn_cmp["longest"]}})
        results.append(main_cmp)

    overall = max((verdict(r["real_fragments"]) for r in results),
                  key=lambda v: {"PASS": 0, "WARN": 1, "FAIL": 2}[v])

    if args.json:
        print(json.dumps({"draft": args.draft, "draft_chars": len(mine),
                          "verdict": overall, "results": results},
                         ensure_ascii=False, indent=2))
    else:
        print("=" * 74)
        print(f"原创度检测　{args.draft}　（正文 {len(mine)} 字，主判定窗口 {args.window} 字）")
        print("=" * 74)
        for r in results:
            v = verdict(r["real_fragments"])
            print(f"\n参考源：{r['source']}（{r['source_chars']} 字）")
            print(f"  [{v}] {r['window']} 字窗口：实质重合 {r['real_fragments']} 处，"
                  f"专有名词 {r['term_fragments']} 处，最长 {r['longest']} 字")
            print(f"        12 字窗口预警：{r['baseline_12']['fragments']} 处，"
                  f"最长 {r['baseline_12']['longest']} 字")
            print(f"        重合字数占全文 {r['overlap_rate']}%")
            if r["top_real"]:
                print("  需要改写的片段（连续相同，不含专有名词）：")
                for frag in r["top_real"]:
                    print(f"    [{len(frag)}字] {frag}")
            if r["top_terms"]:
                print("  专有名词/固定译名（可保留）：")
                for frag in r["top_terms"]:
                    print(f"    [{len(frag)}字] {frag}")
        print("\n" + "-" * 74)
        print(f"结论：{overall}　判定线：实质重合 0–{WARN_AT - 1} 处 PASS；"
              f"{WARN_AT}–{FAIL_AT - 1} 处 WARN；{FAIL_AT} 处以上 FAIL")
        if overall != "PASS":
            print("下一步：把上面列出的片段所在段落整段换一种说法重写，"
                  "换句式与信息顺序，而不是替换同义词。")

    if args.strict and overall == "FAIL":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
