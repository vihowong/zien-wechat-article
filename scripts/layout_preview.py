#!/usr/bin/env python3
"""生成六套排版风格的对照预览（同一篇示例文章，横向排开）。

预览文件放在项目的 `_工作文件\\` 里，只用于看效果，不要交付。

用法：
    python layout_preview.py                       # 用内置示例文章
    python layout_preview.py --md 发布稿.md          # 用真实稿子当样本
    python layout_preview.py --out _工作文件/版式预览.html --width 400

生成后建议渲染成 PNG 存档：
    python render_html.py _工作文件/版式预览.html _工作文件/版式预览.png --width 2520 --height 2400
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from md_to_wechat_html import LAYOUT_CLASSES, Converter  # noqa: E402

SAMPLE = """# 离岸豁免：你的公司算不算？

> 示例文章，仅用于对比六套排版风格

## 导语
每年报税季，问得最多的一句话是"我们这种算不算离岸"。这篇给出三个可以自查的条件、最常见的驳回原因与材料准备顺序，看完你能判断自己值不值得报这一次。

## 本文要点
- 判断离岸豁免看三件事，不是看公司注册地
- 最常被驳回的原因是业务痕迹全在香港
- 材料准备有顺序，顺序错了要重做一轮

## 一、先判断：三件事决定能不能报
离岸豁免的核心不是"公司在哪里注册"，而是"利润在哪里产生"。香港税务局（IRD）看的是业务的实际发生地。

::: 结论
用一个问题自查：把这门生意的办公室搬到内地，收入还会不会有？不会，就说明利润来源可能不在香港。
:::

### 条件一：业务合同在哪里签
合同的签署地与谈判过程是税务局最先看的材料。

## 二、最常见的三个驳回原因
被驳回不等于做错，多数是材料把结论说死了、却没有把过程写清楚。

- 只有结论性说明，没有过程证据
- 银行流水与业务合同对不上

::: 风险
报税季结束后再补材料，当年的申报期已经过了。以税务局最新规定为准。
:::

::: 拉引
离岸豁免的本质是把利润的产生过程讲清楚，不是把公司搬到离岸。
:::

## 结语
先自查三个条件，再决定报不报，比先做完一整套材料再被打回来要省事得多。

## 免责声明
- 文章撰写相关信息、数据和素材均整理来源于网络。
- 内容只作为知识分享和讨论，仅供参考。

## 往期推荐
- [如何在香港获得离岸免税资格](https://mp.weixin.qq.com/s/xxxx)

## 平台引导
关注「载恩商务」，回复"利得税"获取自查表。
"""


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="六套排版风格对照预览")
    ap.add_argument("--md", help="用作样本的 Markdown 排版稿（默认用内置示例）")
    ap.add_argument("--out", default="layout-preview.html", help="输出的 HTML 路径")
    ap.add_argument("--width", type=int, default=375, help="每列的画布宽度，默认 375")
    args = ap.parse_args()

    sample = Path(args.md).read_text(encoding="utf-8") if args.md else SAMPLE
    columns = []
    for cls in LAYOUT_CLASSES:
        layout = cls()
        _title, _meta, body = Converter(layout).run(sample)
        columns.append(
            f'<div class="col">'
            f'<div class="tag">{layout.id}　{layout.name}</div>'
            f'<div class="hint">{layout.hint}</div>'
            f'<div class="stage">{body}</div>'
            f"</div>"
        )

    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>载恩商务 · 六套排版风格对照</title>
<style>
  body {{ margin: 0; padding: 28px; background: #E9EDF2;
          font-family: "PingFang SC", "Microsoft YaHei", sans-serif; }}
  h1 {{ font-size: 20px; color: #0B1C36; margin: 0 0 6px; }}
  .note {{ font-size: 13px; color: #6B7280; margin: 0 0 20px; }}
  .row {{ display: flex; gap: 20px; align-items: flex-start; }}
  .col {{ width: {args.width}px; flex: 0 0 auto; }}
  .tag {{ font-size: 14px; font-weight: 700; color: #021EAA; margin: 0 0 2px; }}
  .hint {{ font-size: 12px; color: #6B7280; margin: 0 0 8px; min-height: 30px; }}
  .stage {{ background: #fff; padding: 24px 20px 40px; box-sizing: border-box;
            border-radius: 6px; }}
</style>
</head>
<body>
<h1>六套排版风格对照</h1>
<p class="note">同一篇文章的六种版式。正文一律 14.5px、强调色一律 #021EAA；差别只在小标题、
导语、要点与章节界面的形状。只用于选风格，不要交付本文件。</p>
<div class="row">
{''.join(columns)}
</div>
</body>
</html>
"""
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"已生成 {out}（{out.stat().st_size / 1024:.1f} KB，{len(LAYOUT_CLASSES)} 套风格并排）")
    print("下一步：浏览器打开看效果；或跑 render_html.py 存成 PNG 归档。")


if __name__ == "__main__":
    main()
