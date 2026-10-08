#!/usr/bin/env python3
"""标题候选体检：长度、主题词位置、极限词、读者动机、平台适配与推荐分。

输入是一份标题候选清单（项目里的 `标题候选.md`），或者用 --title 直接给几条。
脚本按 [references/titles-and-covers.md](../references/titles-and-covers.md) 的规则打分，
输出排序后的表格；加 --write 可以把结果写回一份标准格式的 `标题候选.md`。

用法：
    python check_titles.py 标题候选.md
    python check_titles.py 标题候选.md --article 发布稿.md
    python check_titles.py --title "香港公司开户如何选择？" --title "开户被拒的三个原因"
    python check_titles.py 标题候选.md --write 标题候选.md
"""

import argparse
import re
import sys
from pathlib import Path

# 账号高频主题词（可用 --keyword 覆盖或追加）
DEFAULT_KEYWORDS = ["香港", "公司", "银行", "账户", "开户", "注册", "税务", "利得税",
                    "离岸", "商标", "支付", "汇款", "年审", "审计", "牌照", "合规"]

# 极限词与承诺性表述（命中即扣合规分）
BANNED = ["最好", "最佳", "最强", "最大", "最便宜", "最快", "最低价", "最高",
          "第一", "唯一", "100%", "百分百", "必看", "必读", "震惊", "不看后悔",
          "稳赚", "零风险", "保证", "一定能", "绝对", "全网", "顶级", "包过",
          "免费领取", "限时抢"]

MOTIVES = [
    ("疑问", r"[？?]|什么|怎么|如何|为何|为什么|吗$|算不算|要不要"),
    ("清单", r"指南|清单|一览|盘点|汇总|详解|全解析|有哪些|几个|几步|几类|N 个"),
    ("对比", r"对比|区别|差异|优缺点|哪个好|vs|VS|还是"),
    ("时效", r"最新|本月|\d+月|20\d\d|今年|更新|新政|变化"),
    ("避坑", r"坑|避坑|误区|风险|注意|被拒|驳回|失败|踩雷"),
    ("自查", r"自查|算不算|能不能|值不值|判断|对照|三个条件"),
    ("数字", r"\d|一|二|三|四|五|六|七|八|九|十"),
]

PLATFORMS = ["公众号", "知乎", "百家号", "今日头条"]


def count_len(title):
    """标题长度：中日韩字符按 1 算，连续的拉丁字母/数字按 1 个词算。"""
    t = re.sub(r"\s+", "", title)
    latin = re.findall(r"[A-Za-z0-9]+", t)
    cjk = len(re.sub(r"[A-Za-z0-9]+", "", t))
    return cjk + len(latin), len(t)


def motives_of(title):
    return [name for name, pat in MOTIVES if re.search(pat, title)]


def banned_in(title):
    return [w for w in BANNED if w in title]


def parse_candidates(text):
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("```"):
            continue
        if set(line) <= set("-|: "):
            continue
        if line.startswith(">"):          # 本技能里 `>` 一律是不发布的元信息
            continue
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if cells[0] in ("#", "序号", "编号") or len(cells) < 2 or \
                    cells[1] in ("候选标题", "标题", "标题文本"):
                continue
            title = cells[1].strip()
            if 4 <= len(title) <= 60 and title not in out:
                out.append(title)
            continue
        line = re.sub(r"^\d+\s*[.、)]\s*", "", line)
        line = re.sub(r"^[-*·]\s*", "", line)
        if line.rstrip().endswith(("：", ":")):      # 只写了平台标签、还没填标题
            continue
        m = re.match(r"^(公众号|知乎|百家号|今日头条|头条|微信)[^：:]{0,12}[：:]\s*(.*)$", line)
        if m:
            line = m.group(2).strip()
        line = re.sub(r"^(首选|备选|候选|推荐|标题|标题候选)\s*[：:]\s*", "", line)
        title = line.split("｜")[0].strip()
        if 4 <= len(title) <= 80 and title not in out:
            out.append(title)
    return out


def score(title, keywords, article_text=None, declared_platform=None):
    n_visual, n_raw = count_len(title)
    motives = motives_of(title)
    banned = banned_in(title)
    head12 = title[:12]
    hits = [k for k in keywords if k in title]
    early = [k for k in hits if title.find(k) <= 5 or k in head12]

    s_consist = 1
    missing = []
    if article_text is not None:
        core = [k for k in hits] or [k for k in keywords if k in article_text][:2]
        missing = [k for k in core if k not in article_text]
        s_consist = 2 if core and not missing else 0
    s_motive = 2 if motives else 0
    s_conc = 2 if (re.search(r"\d|【.+?】|银行|税务局|汇丰|渣打|香港", title)) else (1 if hits else 0)
    s_platform = 2 if early else (1 if hits else 0)
    s_comply = 0 if banned else 2
    total = s_consist + s_motive + s_conc + s_platform + s_comply

    best_platform = []
    if n_raw <= 22 and early:
        best_platform.append("公众号")
    if re.search(r"[？?]|什么|如何|怎么|为什么", title):
        best_platform.append("知乎")
    if early and n_raw <= 20:
        best_platform.extend(["百家号", "今日头条"])
    if declared_platform and declared_platform in PLATFORMS:
        best_platform = [declared_platform] + [p for p in best_platform if p != declared_platform]

    return {"title": title, "n_visual": n_visual, "n_raw": n_raw, "motives": motives,
            "banned": banned, "keywords": hits, "early": bool(early), "score": total,
            "platforms": best_platform[:2] or ["待定"], "consist": s_consist, "missing": missing}


def reason(item):
    bits = []
    if item["early"]:
        bits.append("主题词前置")
    if item["motives"]:
        bits.append("命中" + "/".join(item["motives"][:2]) + "动机")
    if item["n_raw"] > 22:
        bits.append("偏长，把范围挪进【】")
    if item["banned"]:
        bits.append("有极限词：" + "、".join(item["banned"]))
    if item["consist"] == 0 and item["missing"]:
        bits.append("正文里没有：" + "、".join(item["missing"][:3]))
    if not item["motives"]:
        bits.append("缺一个读者动机（疑问/清单/对比/时效/避坑/自查）")
    return "；".join(bits) or "中规中矩"


def report(items):
    print("=" * 92)
    print("载恩商务 · 标题候选体检")
    print("-" * 92)
    print(f"{'#':<3}{'分':<4}{'字数':<6}{'动机':<14}{'首选平台':<12}标题")
    for i, it in enumerate(items, 1):
        flag = "!" if it["banned"] else " "
        print(f"{i:<3}{it['score']:<4}{it['n_raw']:<6}{('、'.join(it['motives']) or '—'):<14}"
              f"{it['platforms'][0]:<12}{flag}{it['title']}")
        print(f"   → {reason(it)}")
    best = [it for it in items if it["score"] >= 8 and not it["banned"] and it["motives"]]
    print("-" * 92)
    if best:
        print(f"建议首选（≥8 分）：{best[0]['title']}")
        if len(best) > 1:
            print("可用备选：" + "；".join(it["title"] for it in best[1:4]))
    else:
        print("没有 ≥8 分的候选：补一条命中读者动机、主题词前置的写法再来一遍。")
    print("=" * 92)


def write_md(items, path):
    lines = ["# 标题候选", "",
             "> 由 scripts/check_titles.py 生成；发布前选一个填回发布稿.md 的元信息。", "",
             "| # | 候选标题 | 动机 | 字数 | 最适合 | 推荐分 | 说明 |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for i, it in enumerate(items, 1):
        lines.append(f"| {i} | {it['title']} | {'、'.join(it['motives']) or '—'} | {it['n_raw']} | "
                     f"{it['platforms'][0]} | {it['score']} | {reason(it)} |")
    lines.append("")
    Path(path).write_text("\n".join(lines), encoding="utf-8")
    print(f"已写入 {path}")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="标题候选体检")
    ap.add_argument("source", nargs="?", help="标题候选清单（Markdown / 纯文本）")
    ap.add_argument("--title", action="append", default=[], help="直接给一条标题，可重复")
    ap.add_argument("--article", help="正文稿（用于核对标题里的词正文有没有）")
    ap.add_argument("--keyword", action="append", default=[], help="追加主题词")
    ap.add_argument("--write", help="把体检结果写成 Markdown 表格")
    args = ap.parse_args()

    titles = list(args.title)
    if args.source:
        p = Path(args.source)
        if not p.exists():
            raise SystemExit(f"找不到文件：{p}")
        titles += parse_candidates(p.read_text(encoding="utf-8"))
    if not titles:
        raise SystemExit("没有候选标题：给一个文件，或用 --title 传几条。")

    keywords = DEFAULT_KEYWORDS + args.keyword
    article_text = Path(args.article).read_text(encoding="utf-8") if args.article else None
    if article_text:
        article_text = re.sub(r"\s+", "", article_text)

    items = [score(t, keywords, article_text) for t in titles]
    items.sort(key=lambda it: -it["score"])
    report(items)
    if args.write:
        write_md(items, args.write)


if __name__ == "__main__":
    main()
