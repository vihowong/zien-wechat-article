#!/usr/bin/env python3
"""为文章项目创建标准目录（所有文章项目统一放在 ~/workspace/文章/ 下，一个项目一个文件夹）。

目录分两层：`~/workspace/文章/<栏目>/<YYYY-MM-DD>_<主题关键词>/`

- 栏目：内容所属的专栏，默认 `载恩国际公众号`（其它见 --column）。
- 项目：`YYYY-MM-DD_主题关键词`——日期在前便于按时间排序，主题关键词用中文短语，
  不带空格和标点，控制在 20 字内，便于以后搜索。

用法：
    python new_project.py 香港财务报告准则HKFRS
    python new_project.py 香港利得税指南 --date 2026-10-08
    python new_project.py 通用AI技能分类清单 --column AI技能专栏
    python new_project.py --root ~/workspace/文章 某主题        # 换根目录（默认 ~/workspace/文章）
"""

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

DEFAULT_ROOT = Path.home() / "workspace" / "文章"
DEFAULT_COLUMN = "载恩国际公众号"
SUBDIRS = ["封面", "配图", "素材", "_工作文件"]


def safe_name(text):
    name = re.sub(r"[\\/:*?\"<>|\s]+", "", text.strip())
    return name[:24]


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="创建文章项目目录（默认 ~/workspace/文章）")
    ap.add_argument("topic", help="主题关键词，例如 香港财务报告准则HKFRS")
    ap.add_argument("--root", default=str(DEFAULT_ROOT), help="项目根目录，默认 ~/workspace/文章")
    ap.add_argument("--column", default=DEFAULT_COLUMN,
                    help=f"栏目（根目录下的专栏文件夹），默认 {DEFAULT_COLUMN}")
    ap.add_argument("--date", default=dt.date.today().isoformat(), help="日期，默认今天")
    ap.add_argument("--dry-run", action="store_true", help="只打印将要创建的路径")
    args = ap.parse_args()

    topic = safe_name(args.topic)
    if not topic:
        raise SystemExit("主题关键词不能为空")
    column = safe_name(args.column)
    if not column:
        raise SystemExit("栏目名不能为空")
    root = Path(args.root)
    project = root / column / f"{args.date}_{topic}"

    if args.dry_run:
        print(project)
        return

    (root / column).mkdir(parents=True, exist_ok=True)
    project.mkdir(parents=True, exist_ok=True)
    for sub in SUBDIRS:
        (project / sub).mkdir(exist_ok=True)
    readme = project / "_工作文件" / "项目说明.md"
    if not readme.exists():
        readme.write_text(
            f"# {topic}\n\n"
            f"- 创建日期：{args.date}\n"
            f"- 栏目：{column}\n"
            f"- 交付物：发布稿.md（完整版 Markdown）、标题候选.md（6–8 个候选标题）、"
            f"公众号粘贴版.html、封面/、配图/\n"
            f"- 素材：原始文档与参考图放 素材/\n"
            f"- _工作文件：中间产物（渲染预览、QA 页面图等），可随时删\n\n"
            f"- 排版风格：先跑 `python scripts/pick_layout.py` 拿建议，再在发布稿.md 的元信息里写一行"
            f"`> 排版风格：L3 杂志编者按`（六套版式见 layout-styles.md）\n"
            f"- 标题候选：正文定稿后再出（`python scripts/check_titles.py 标题候选.md`）\n\n"
            f"规范见 skill：zien-wechat-article（正文 14.5px、强调色 #021EAA、段距 20px；"
            f"字号与色值不随版式变化）\n",
            encoding="utf-8",
        )
    title_pool = project / "标题候选.md"
    if not title_pool.exists():
        title_pool.write_text(
            "# 标题候选\n\n"
            "> 正文定稿后再填（6–8 个，覆盖 ≥4 种读者动机）。\n"
            "> 填完跑：python scripts/check_titles.py 标题候选.md --article 发布稿.md\n"
            "> 选定首选后，回填到 发布稿.md 元信息的「首选标题」与封面主标题。\n\n"
            "| # | 候选标题 | 动机 | 字数 | 最适合 | 推荐分 | 说明 |\n"
            "| --- | --- | --- | --- | --- | --- | --- |\n"
            "| 1 |  |  |  |  |  |  |\n"
            "| 2 |  |  |  |  |  |  |\n"
            "| 3 |  |  |  |  |  |  |\n"
            "| 4 |  |  |  |  |  |  |\n"
            "| 5 |  |  |  |  |  |  |\n"
            "| 6 |  |  |  |  |  |  |\n\n"
            "## 平台变体\n\n"
            "- 公众号（首选）：\n"
            "- 知乎（提问式）：\n"
            "- 百家号 / 今日头条（结论直给，前 12 字独立成立）：\n",
            encoding="utf-8",
        )
    print(f"已创建：{project}")
    for sub in SUBDIRS:
        print(f"  {sub}/")


if __name__ == "__main__":
    main()
