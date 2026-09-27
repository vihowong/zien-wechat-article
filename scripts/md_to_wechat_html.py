#!/usr/bin/env python3
"""把 Markdown 排版稿转成公众号可直接粘贴的内联样式 HTML。

格式约定见 references/platforms.md：`# 标题`、`> 元信息`、`## 导语`、`## 本文要点`、
`## 一、小标题`、正文段落、`- 列表`、`![图注](文件.png)`、`## 免责声明`、`## 往期推荐`。

用法：
    python md_to_wechat_html.py 排版稿.md 粘贴版.html
    python md_to_wechat_html.py 排版稿.md 粘贴版.html --stage-width 375
"""

import argparse
import re
import sys
from pathlib import Path

# —— 规格（2026-09 定稿：正文 14.5px，强调色只有 #021EAA）——
BODY = ("font-size: 14.5px; line-height: 1.8; letter-spacing: 0.02em; color: #1A1A1A; "
        "margin: 0 0 20px; text-align: justify;")
LI = ("font-size: 14.5px; line-height: 1.8; letter-spacing: 0.02em; color: #1A1A1A; "
      "margin: 0 0 10px;")
LEAD = "font-size: 15px; line-height: 1.8; letter-spacing: 0.02em; color: #353535; margin: 0;"
H1 = ("font-size: 19px; font-weight: 700; color: #021EAA; line-height: 1.5; margin: 0; "
      "border-left: 4px solid #021EAA; padding-left: 10px;")
H2 = "font-size: 16px; font-weight: 700; color: #021EAA; line-height: 1.6; margin: 0;"
H3 = "font-size: 15px; font-weight: 700; color: #021EAA; line-height: 1.6; margin: 0;"
CAP = "font-size: 13px; line-height: 1.7; color: #6B7280; margin: 0 0 24px; text-align: center;"
NOTE = "font-size: 13px; line-height: 1.8; color: #6B7280; margin: 0 0 3px;"
NOTE_SINGLE = "font-size: 13px; line-height: 1.8; color: #6B7280; margin: 0;"
PAST = "font-size: 15px; line-height: 2; margin: 0;"
ARROW = "color: #021EAA;"
H_MARGIN = {1: "32px 0 12px", 2: "24px 0 10px", 3: "20px 0 8px"}
H_STYLE = {1: H1, 2: H2, 3: H3}
H_TAG = {1: "h2", 2: "h3", 3: "h4"}


def inline(text):
    """**加粗** → 品牌蓝加粗；同时做最小限度的 HTML 转义。"""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"\*\*(.+?)\*\*", r'<strong style="color: #021EAA;">\1</strong>', text)


def heading(text, level):
    return [f'<section style="margin: {H_MARGIN[level]};">',
            f'  <{H_TAG[level]} style="{H_STYLE[level]}">{inline(text)}</{H_TAG[level]}>',
            "</section>"]


def figure(path, caption):
    return ['<section style="text-align: center; margin: 0 0 8px;">',
            f'  <img src="{path}" alt="{caption}" style="width: 100%; height: auto; '
            f'display: block; border-radius: 8px; border: 1px solid #E5E7EB;">',
            "</section>",
            f'<p style="{CAP}">图注：{inline(caption)}</p>']


class Converter:
    def __init__(self):
        self.title = ""
        self.meta = []
        self.out = []
        self.section = None
        self.in_ul = False
        self.open_wrap = False
        self.lead_slot = None

    def close_ul(self):
        if self.in_ul:
            self.out.append("</ul>")
            self.in_ul = False

    def open_ul(self):
        if not self.in_ul:
            self.out.append('<ul style="margin: 0 0 20px; padding-left: 1.2em;">')
            self.in_ul = True

    def close_wrap(self):
        self.close_ul()
        if self.open_wrap:
            self.out.append("</section>")
            self.open_wrap = False
            self.lead_slot = None

    def start_section(self, name):
        self.close_wrap()
        self.section = name
        if name == "导语":
            self.out.append('<section style="background-color: #F7F8FA; border-radius: 8px; '
                            'padding: 14px 16px; margin: 0 0 24px;">')
            self.out.append(f'  <p style="{LEAD}"></p>')
            self.open_wrap = True
            self.lead_slot = len(self.out) - 1
        elif name == "本文要点":
            self.out += heading("本文要点", 2)
        elif name == "免责声明":
            self.out.append('<section style="margin: 32px 0 0;">')
            self.open_wrap = True
        elif name == "往期推荐":
            self.out += heading("往期推荐", 1)
        elif name == "平台引导":
            self.out.append('<section style="margin: 24px 0 0;">')
            self.open_wrap = True
        else:
            self.out += heading(name, 1)

    def push_text(self, text):
        self.close_ul()
        html = inline(text)
        if self.section == "导语" and self.lead_slot is not None:
            self.out[self.lead_slot] = f'  <p style="{LEAD}">{html}</p>'
            self.lead_slot = None
        elif self.section == "平台引导":
            self.out.append(f'  <p style="{NOTE_SINGLE}">{html}</p>')
        else:
            self.out.append(f'<p style="{BODY}">{html}</p>')

    def push_item(self, item):
        if self.section == "免责声明":
            self.out.append(f'  <p style="{NOTE}">{inline(item)}</p>')
            return
        if self.section == "往期推荐":
            m = re.match(r"^\[(.+?)\]\((.+?)\)$", item)
            if m:
                self.out.append(f'<p style="{PAST}"><span style="{ARROW}">· </span>'
                                f'<a href="{m.group(2)}" style="text-decoration: none;">'
                                f'{inline(m.group(1))}</a></p>')
            else:
                self.out.append(f'<p style="{PAST}"><span style="{ARROW}">· </span>{inline(item)}</p>')
            return
        self.open_ul()
        self.out.append(f'  <li style="{LI}">{inline(item)}</li>')

    def run(self, md_text):
        for raw in md_text.splitlines():
            line = raw.rstrip()
            if line.startswith("# ") and not self.title:
                self.title = line[2:].strip()
                continue
            if line.startswith("> "):
                self.meta.append(line[2:].strip())
                continue
            if line.startswith("## "):
                self.start_section(line[3:].strip())
                continue
            if line.startswith("### "):
                self.close_ul()
                self.out += heading(line[4:].strip(), 3)
                continue
            if not line.strip():
                continue
            img = re.match(r"^!\[(.*?)\]\((.+?)\)$", line.strip())
            if img:
                self.close_ul()
                self.out += figure(img.group(2).strip(), img.group(1).strip())
                continue
            if line.startswith("- "):
                self.push_item(line[2:].strip())
                continue
            self.push_text(line.strip())
        self.close_wrap()
        return self.title, self.meta, "\n".join(self.out)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Markdown 排版稿 → 公众号内联样式 HTML")
    ap.add_argument("md", help="Markdown 排版稿")
    ap.add_argument("out", help="输出的 HTML")
    ap.add_argument("--stage-width", type=int, default=375, help="预览画布宽度，默认 375")
    args = ap.parse_args()

    src = Path(args.md)
    if not src.exists():
        raise SystemExit(f"找不到文件：{src}")
    title, meta, body = Converter().run(src.read_text(encoding="utf-8"))
    meta_html = "".join(f"<!-- {m} -->\n" for m in meta)
    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
  /* 预览外壳，只用于本地看效果；粘进公众号编辑器时不要带上这段 CSS */
  body {{ margin: 0; background: #E9EDF2; padding: 24px 0; display: flex; justify-content: center; }}
  #stage {{ width: {args.stage_width}px; background: #fff; padding: 24px 20px 40px; box-sizing: border-box; }}
</style>
</head>
<body>
{meta_html}<div id="stage">

<!-- ===== 从这里开始，整段复制进公众号编辑器 ===== -->

{body}

<!-- ===== 复制范围到此结束 ===== -->

</div>
</body>
</html>
"""
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"已生成 {out}（{out.stat().st_size / 1024:.1f} KB）")
    print("下一步：浏览器打开 → 全选 → 复制 → 粘进公众号编辑器；或跑 audit_article.py 体检。")


if __name__ == "__main__":
    main()
