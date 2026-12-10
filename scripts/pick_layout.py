#!/usr/bin/env python3
"""扫历史文章，给出本篇的排版风格轮换建议（六套版式，见 references/layout-styles.md）。

每篇文章的 `发布稿.md`（或 `公众号粘贴版.html`）里都有一条 `排版风格：L3 杂志编者按`，
本脚本读这些标记，统计最近用过的风格，按"相邻两篇不重复、同一套至少隔 2 篇、
30 天内不超过 2 次"给出建议。

用法：
    python pick_layout.py
    python pick_layout.py --column 载恩国际公众号 --recent 6
    python pick_layout.py --type 税制        # 按题材给我们推荐的两套
    python pick_layout.py --root D:\\文章
"""

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

DEFAULT_ROOT = Path.home() / "workspace" / "文章"

LAYOUTS = {
    "L1": "经典报告", "L2": "编号清单", "L3": "杂志编者按",
    "L4": "问答解读", "L5": "深底章节", "L6": "要点前置",
}

# 题材 → 推荐风格（与 references/layout-styles.md 的表一致）
TYPE_MAP = [
    (("清单", "材料", "对比", "步骤", "流程"), ["L2", "L6"]),
    (("税", "监管", "风险", "合规", "政策", "利得税"), ["L5", "L3"]),
    (("问题", "答疑", "FAQ", "误区", "困难", "为什么"), ["L4", "L1"]),
    (("研究", "准则", "准则", "制度", "体系"), ["L3", "L1"]),
    (("指南", "决策", "投资", "选择", "怎么选"), ["L6", "L2"]),
    (("账户", "开户", "银行", "机构", "支付"), ["L1", "L2"]),
]

MARKER = re.compile(r"排版风格：\s*(L\d)\s*([^\s（(【|]*)")
DATE_DIR = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")


def read_marker(project):
    for name in ("发布稿.md", "公众号粘贴版.html", "粘贴版.html"):
        f = project / name
        if not f.exists():
            continue
        try:
            m = MARKER.search(f.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        if m:
            return m.group(1), (m.group(2) or LAYOUTS.get(m.group(1), "")), name
    return None, None, None


def collect(root, column=None):
    rows = []
    if not root.exists():
        return rows
    columns = [root / column] if column else [p for p in root.iterdir() if p.is_dir()]
    for col in columns:
        if not col.is_dir():
            continue
        for project in sorted(col.iterdir()):
            if not project.is_dir():
                continue
            m = DATE_DIR.match(project.name)
            date = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None
            lid, lname, src = read_marker(project)
            rows.append({"column": col.name, "name": project.name, "date": date,
                         "layout": lid, "layout_name": lname, "source": src})
    rows.sort(key=lambda r: (r["date"] or dt.date(1970, 1, 1)), reverse=True)
    return rows


def recommend(rows, genre, today):
    used = [r for r in rows if r["layout"]]
    recent = used[:2]
    used_30 = [r for r in used if r["date"] and (today - r["date"]).days <= 30]
    count_30 = {}
    for r in used_30:
        count_30[r["layout"]] = count_30.get(r["layout"], 0) + 1

    preferred = None
    if genre:
        for keys, ids in TYPE_MAP:
            if any(k.lower() in genre.lower() for k in keys):
                preferred = ids
                break
    order = preferred or list(LAYOUTS)
    last_seen = {}
    for idx, r in enumerate(used):
        last_seen.setdefault(r["layout"], idx)

    def why(lid):
        notes = []
        if any(r["layout"] == lid for r in recent):
            notes.append("最近 2 篇用过")
        if count_30.get(lid, 0) >= 2:
            notes.append(f"30 天内已用 {count_30[lid]} 次")
        if lid not in last_seen:
            notes.append("近期没用过")
        return "，".join(notes) or "间隔已够"

    blocked = {r["layout"] for r in recent} | {k for k, v in count_30.items() if v >= 2}
    pick = next((lid for lid in order if lid not in blocked), None)
    if pick is None:
        pick = min(order, key=lambda lid: (last_seen.get(lid, 99), count_30.get(lid, 0)))
    return pick, why(pick), count_30


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="排版风格轮换建议")
    ap.add_argument("--root", default=str(DEFAULT_ROOT), help="文章根目录，默认 ~/workspace/文章")
    ap.add_argument("--column", help="只看某个栏目，如 载恩国际公众号")
    ap.add_argument("--recent", type=int, default=6, help="回看最近几篇，默认 6")
    ap.add_argument("--type", dest="genre", help="本篇题材关键词，如 清单 / 税制 / 答疑 / 指南")
    ap.add_argument("--today", help="按指定日期计算 30 天窗口（YYYY-MM-DD），默认今天")
    args = ap.parse_args()

    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    rows = collect(Path(args.root), args.column)
    seen = [r for r in rows if r["layout"]]

    print("=" * 78)
    print(f"载恩商务 · 排版风格轮换　根目录：{args.root}"
          + (f"　栏目：{args.column}" if args.column else "（全部栏目）"))
    print("-" * 78)
    if not seen:
        print("没有读到任何 `排版风格：` 标记——可能是还没有历史项目，或元信息里漏了这一行。")
        print(f"首篇建议：L1 经典报告（默认档）；之后按 layout-styles.md 的规则轮换。")
        print("=" * 78)
        return

    print(f"最近 {min(args.recent, len(seen))} 篇：")
    for r in seen[:args.recent]:
        date = r["date"].isoformat() if r["date"] else "—"
        print(f"  {date}  {r['layout']} {r['layout_name'] or '':<6}  {r['column']}/{r['name']}")

    pick, why, count_30 = recommend(rows, args.genre, today)
    if count_30:
        print("30 天内用过：" + "、".join(f"{k}×{v}" for k, v in sorted(count_30.items())))
    print("-" * 78)
    print(f"推荐：{pick} {LAYOUTS[pick]}")
    print(f"理由：{why}" + (f"；题材匹配 {args.genre}" if args.genre else ""))
    print(f"命令：python scripts/md_to_wechat_html.py 发布稿.md 公众号粘贴版.html --layout {pick}")
    print("=" * 78)


if __name__ == "__main__":
    main()
