#!/usr/bin/env python3
"""把 Markdown 排版稿转成公众号可直接粘贴的内联样式 HTML。

格式约定见 references/platforms.md：`# 标题`、`> 元信息`、`## 导语`、`## 本文要点`、
`## 一、小标题`、正文段落、`- 列表`、`![图注](文件.png)`、`::: 结论` 结构件、
`## 免责声明`、`## 往期推荐`、`## 平台引导`。

六套排版风格（L1–L6）见 references/layout-styles.md。换风格只换版式语言——小标题、
导语、要点与章节界面的形状；**正文字号 14.5px、强调色 #021EAA、段距 20px、
图片比例 1.9:1、结尾三件套在六套风格里完全一致**。

用法：
    python md_to_wechat_html.py 排版稿.md 粘贴版.html
    python md_to_wechat_html.py 排版稿.md 粘贴版.html --layout L3
    python md_to_wechat_html.py --list-layouts
"""

import argparse
import re
import sys
from pathlib import Path

# —— 锁定的基础规格（2026-09 定稿：正文 14.5px，强调色只有 #021EAA）——
BLUE = "#021EAA"
YELLOW = "#FFD400"
INK = "#0B1C36"
PAPER = "#F5F6F8"
PAPER_SOFT = "#F7F8FA"
LINE = "#E5E7EB"
RED = "#FF2941"
GRAY = "#6B7280"

BODY = ("font-size: 14.5px; line-height: 1.8; letter-spacing: 0.02em; color: #1A1A1A; "
        "margin: 0 0 20px; text-align: justify;")
LI = ("font-size: 14.5px; line-height: 1.8; letter-spacing: 0.02em; color: #1A1A1A; "
      "margin: 0 0 10px;")
LEAD = "font-size: 15px; line-height: 1.8; letter-spacing: 0.02em; color: #353535; margin: 0;"
LEAD_REVERSE = "font-size: 15px; line-height: 1.8; letter-spacing: 0.02em; color: #FFFFFF; margin: 0;"
CAP = "font-size: 13px; line-height: 1.7; color: #6B7280; margin: 0 0 24px; text-align: center;"
NOTE = "font-size: 13px; line-height: 1.8; color: #6B7280; margin: 0 0 3px;"
NOTE_SINGLE = "font-size: 13px; line-height: 1.8; color: #6B7280; margin: 0;"
PAST = "font-size: 15px; line-height: 2; margin: 0;"
ARROW = f"color: {BLUE};"
KICKER = (f"font-size: 13px; font-weight: 700; color: {BLUE}; letter-spacing: 0.08em; "
          f"margin: 0 0 6px;")

H1 = (f"font-size: 19px; font-weight: 700; color: {BLUE}; line-height: 1.5; margin: 0; "
      f"border-left: 4px solid {BLUE}; padding-left: 10px;")
H2 = f"font-size: 16px; font-weight: 700; color: {BLUE}; line-height: 1.6; margin: 0;"
H3 = f"font-size: 15px; font-weight: 700; color: {BLUE}; line-height: 1.6; margin: 0;"

H_MARGIN = {1: "32px 0 12px", 2: "24px 0 10px", 3: "20px 0 8px"}
H_TAG = {1: "h2", 2: "h3", 3: "h4"}

# 固定模块：不参与风格轮换，也不参与一级标题编号
FIXED_SECTIONS = ("导语", "本文要点", "免责声明", "往期推荐", "平台引导")
NO_CHIP = ("结语", "小结", "总结", "结尾")
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"


def inline(text):
    """**加粗** → 品牌蓝加粗；同时做最小限度的 HTML 转义。"""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"\*\*(.+?)\*\*", rf'<strong style="color: {BLUE};">\1</strong>', text)


def figure(path, caption):
    return ['<section style="text-align: center; margin: 0 0 8px;">',
            f'  <img src="{path}" alt="{caption}" style="width: 100%; height: auto; '
            f'display: block; border-radius: 8px; border: 1px solid {LINE};">',
            "</section>",
            f'<p style="{CAP}">图注：{inline(caption)}</p>']


class Layout:
    """一套版式语言。子类只改形状，不改字号、色值、图片比例与结尾三件套。"""

    id = "L0"
    name = "未命名"
    hint = ""
    numbered = False          # 一级标题是否带序号/胶囊
    chip_prefix = ""          # 序号前面的字，如 "Q"

    def __init__(self):
        self.h1_index = 0
        self.item_index = 0

    # —— 计数 ——
    def enter_body_section(self):
        self.h1_index += 1
        self.item_index = 0

    def next_item(self):
        self.item_index += 1
        return self.item_index

    # —— 导语 ——
    def lead(self, html):
        return ['<section style="background-color: #F7F8FA; border-radius: 8px; '
                'padding: 14px 16px; margin: 0 0 24px;">',
                f'  <p style="{LEAD}">{html}</p>',
                "</section>"]

    # —— 标题 ——
    def heading(self, level, html):
        return [f'<section style="margin: {H_MARGIN[level]};">',
                f'  <{H_TAG[level]} style="{[None, H1, H2, H3][level]}">{html}</{H_TAG[level]}>',
                "</section>"]

    def h1(self, html, raw="", fixed=False):
        return self.heading(1, html)

    def h2(self, html):
        return self.heading(2, html)

    def h3(self, html, raw=""):
        return self.heading(3, html)

    # —— 列表 ——
    def ul_open(self):
        return '<ul style="margin: 0 0 20px; padding-left: 1.2em;">'

    def li(self, html, index):
        return f'  <li style="{LI}">{html}</li>'

    # —— 结构件 ——
    def callout(self, kind, paras):
        body = [f'  <p style="{BODY}">{p}</p>' for p in paras]
        if kind == "风险":
            return [f'<section style="background-color: #FFF5F5; border-left: 3px solid {RED}; '
                    f'border-radius: 0 8px 8px 0; padding: 12px 14px; margin: 24px 0;">',
                    f'  <p style="{KICKER}">风险提示</p>',
                    *body, "</section>"]
        if kind == "拉引":
            inner = "".join(f'  <p style="font-size: 16px; font-weight: 700; color: {BLUE}; '
                            f'line-height: 1.8; letter-spacing: 0.02em; margin: 0;">{p}</p>'
                            for p in paras)
            return [f'<section style="border-left: 3px solid {BLUE}; '
                    f'padding: 2px 0 2px 14px; margin: 24px 0;">', inner, "</section>"]
        if kind == "提示":
            return [f'<section style="background-color: {PAPER_SOFT}; border: 1px solid {LINE}; '
                    f'border-left: 4px solid {YELLOW}; border-radius: 0 8px 8px 0; '
                    f'padding: 12px 14px; margin: 24px 0;">',
                    f'  <p style="{KICKER}">提示</p>',
                    *body, "</section>"]
        label = {"案例": "案例", "结论": "结论"}.get(kind, kind or "提示")
        return [f'<section style="background-color: {PAPER}; border-left: 4px solid {BLUE}; '
                f'border-radius: 0 8px 8px 0; padding: 12px 14px; margin: 24px 0;">',
                f'  <p style="{KICKER}">{label}</p>',
                *body, "</section>"]


class L1Classic(Layout):
    """现行版式：蓝竖线小标题 + 灰底导语卡 + 圆点列表。"""

    id = "L1"
    name = "经典报告"
    hint = "默认档；账户、机构、流程类长文"


class L2Numbered(Layout):
    id = "L2"
    name = "编号清单"
    hint = "序号方块小标题 + 编号卡片要点；清单、材料、多步流程"
    numbered = True

    def h1(self, html, raw="", fixed=False):
        if fixed or raw in NO_CHIP:
            return self.heading(1, html)
        n = self.h1_index
        chip = (f'<span style="display: inline-block; min-width: 26px; height: 22px; '
                f'line-height: 22px; text-align: center; background-color: {BLUE}; '
                f'color: #FFFFFF; font-size: 13px; font-weight: 700; border-radius: 6px; '
                f'margin-right: 8px; vertical-align: 3px;">{n:02d}</span>')
        return [f'<section style="margin: {H_MARGIN[1]};">',
                f'  {chip}<{H_TAG[1]} style="display: inline; {H1}">{html}</{H_TAG[1]}>',
                "</section>"]

    def h3(self, html, raw=""):
        style = (f"font-size: 15px; font-weight: 700; color: {BLUE}; line-height: 1.6; "
                 f"margin: 0; display: inline-block; border-bottom: 2px solid {YELLOW}; "
                 f"padding-bottom: 2px;")
        return [f'<section style="margin: {H_MARGIN[3]};">',
                f'  <h4 style="{style}">{html}</h4>',
                "</section>"]

    def ul_open(self):
        return '<ul style="margin: 0 0 20px; padding-left: 0; list-style: none;">'

    def li(self, html, index):
        mark = CIRCLED[index - 1] if 1 <= index <= len(CIRCLED) else f"{index}."
        style = (f"{LI} background-color: {PAPER}; border-radius: 8px; padding: 12px 14px; "
                 f"list-style: none;")
        return (f'  <li style="{style}"><span style="color: {BLUE}; font-weight: 700; '
                f'margin-right: 6px;">{mark}</span>{html}</li>')


class L3Editorial(Layout):
    id = "L3"
    name = "杂志编者按"
    hint = "上细线 + 黄短横标题 + 编者按导语 + 拉引句；研究、准则、税制"

    def lead(self, html):
        return [f'<section style="background-color: {PAPER}; border-top: 3px solid {YELLOW}; '
                f'padding: 16px 16px 14px; margin: 0 0 24px;">',
                f'  <p style="{KICKER} letter-spacing: 0.2em;">编者按</p>',
                f'  <p style="{LEAD}">{html}</p>',
                "</section>"]

    def h1(self, html, raw="", fixed=False):
        if fixed:
            return self.heading(1, html)
        style = (f"font-size: 19px; font-weight: 700; color: {BLUE}; line-height: 1.5; margin: 0;")
        return [f'<section style="margin: 36px 0 14px; border-top: 1px solid {LINE}; '
                f'padding-top: 14px;">',
                f'  <span style="display: block; width: 28px; height: 3px; '
                f'background-color: {YELLOW}; margin: 0 0 10px;"></span>',
                f'  <{H_TAG[1]} style="{style}">{html}</{H_TAG[1]}>',
                "</section>"]

    def h3(self, html, raw=""):
        style = (f"font-size: 15px; font-weight: 700; color: {BLUE}; line-height: 1.6; margin: 0;")
        return [f'<section style="margin: {H_MARGIN[3]};">',
                f'  <h4 style="{style}"><span style="color: {YELLOW};">■ </span>{html}</h4>',
                "</section>"]

    def ul_open(self):
        return '<ul style="margin: 0 0 20px; padding-left: 0; list-style: none;">'

    def li(self, html, index):
        style = f"{LI} list-style: none; padding-left: 1.1em; text-indent: -1.1em;"
        return (f'  <li style="{style}"><span style="color: {BLUE};">—</span> {html}</li>')


class L4QA(Layout):
    id = "L4"
    name = "问答解读"
    hint = "Q 胶囊小标题 + 问句结构；问题解析、FAQ、误区澄清"
    numbered = True
    chip_prefix = "Q"

    def lead(self, html):
        return [f'<section style="background-color: {PAPER_SOFT}; border-radius: 8px; '
                f'padding: 14px 16px; margin: 0 0 24px;">',
                f'  <p style="{KICKER}">本篇回答</p>',
                f'  <p style="{LEAD}">{html}</p>',
                "</section>"]

    def h1(self, html, raw="", fixed=False):
        if fixed or raw in NO_CHIP:
            return self.heading(1, html)
        chip = (f'<span style="display: inline-block; background-color: {BLUE}; color: #FFFFFF; '
                f'font-size: 13px; font-weight: 700; border-radius: 999px; padding: 3px 10px; '
                f'margin-right: 8px; vertical-align: 3px;">Q{self.h1_index}</span>')
        return [f'<section style="margin: {H_MARGIN[1]};">',
                f'  {chip}<{H_TAG[1]} style="display: inline; {H1}">{html}</{H_TAG[1]}>',
                "</section>"]


class L5Dark(Layout):
    id = "L5"
    name = "深底章节"
    hint = "墨蓝通栏章节条 + 反白导语；风险、监管、税制、强结论"

    def lead(self, html):
        return [f'<section style="background-color: {INK}; border-radius: 8px; '
                f'padding: 16px 16px 14px; margin: 0 0 24px;">',
                f'  <span style="display: block; width: 28px; height: 3px; '
                f'background-color: {YELLOW}; margin: 0 0 10px;"></span>',
                f'  <p style="{LEAD_REVERSE}">{html}</p>',
                "</section>"]

    def h1(self, html, raw="", fixed=False):
        if fixed or raw in NO_CHIP:
            return self.heading(1, html)
        style = (f"font-size: 19px; font-weight: 700; color: #FFFFFF; line-height: 1.5; margin: 0;")
        return [f'<section style="margin: {H_MARGIN[1]}; background-color: {INK}; '
                f'border-radius: 8px; padding: 14px 16px;">',
                f'  <{H_TAG[1]} style="{style}">{html}</{H_TAG[1]}>',
                f'  <span style="display: block; width: 28px; height: 3px; '
                f'background-color: {YELLOW}; margin-top: 10px;"></span>',
                "</section>"]

    def callout(self, kind, paras):
        if kind != "结论":
            return super().callout(kind, paras)
        body = [f'  <p style="font-size: 15px; line-height: 1.8; letter-spacing: 0.02em; '
                f'color: #FFFFFF; margin: 0 0 20px;">{p}</p>' for p in paras]
        return [f'<section style="background-color: {BLUE}; border-radius: 8px; '
                f'padding: 12px 14px; margin: 24px 0;">',
                f'  <p style="font-size: 13px; font-weight: 700; color: {YELLOW}; '
                f'letter-spacing: 0.08em; margin: 0 0 6px;">结论</p>',
                *body, "</section>"]


class L6Takeaway(Layout):
    id = "L6"
    name = "要点前置"
    hint = "结论卡前置 + 勾选清单；指南、决策类长文"

    def lead(self, html):
        return [f'<section style="background-color: {PAPER}; border-left: 4px solid {BLUE}; '
                f'border-radius: 0 8px 8px 0; padding: 14px 16px; margin: 0 0 24px;">',
                f'  <p style="{KICKER}">先看结论</p>',
                f'  <p style="{LEAD}">{html}</p>',
                "</section>"]

    def h1(self, html, raw="", fixed=False):
        if fixed or raw in NO_CHIP:
            return self.heading(1, html)
        style = (f"font-size: 19px; font-weight: 700; color: {BLUE}; line-height: 1.5; margin: 0;")
        return [f'<section style="margin: {H_MARGIN[1]}; background-color: {PAPER}; '
                f'border-left: 4px solid {BLUE}; border-radius: 0 8px 8px 0; '
                f'padding: 12px 14px;">',
                f'  <{H_TAG[1]} style="{style}">{html}</{H_TAG[1]}>',
                "</section>"]

    def ul_open(self):
        return '<ul style="margin: 0 0 20px; padding-left: 0; list-style: none;">'

    def li(self, html, index):
        style = f"{LI} list-style: none; padding-left: 1.3em; text-indent: -1.3em;"
        return (f'  <li style="{style}"><span style="color: {BLUE}; font-weight: 700; '
                f'margin-right: 6px;">✓</span>{html}</li>')


LAYOUT_CLASSES = [L1Classic, L2Numbered, L3Editorial, L4QA, L5Dark, L6Takeaway]
LAYOUTS = {cls.id: cls for cls in LAYOUT_CLASSES}


def resolve_layout(key):
    k = (key or "").strip()
    if k.upper() in LAYOUTS:
        return LAYOUTS[k.upper()]()
    for cls in LAYOUT_CLASSES:
        if k and k in (cls.name, cls.hint):
            return cls()
    raise SystemExit(f"未知排版风格：{key}（可用：{'、'.join(f'{c.id} {c.name}' for c in LAYOUT_CLASSES)}）")


class Converter:
    def __init__(self, layout):
        self.layout = layout
        self.title = ""
        self.meta = []
        self.out = []
        self.section = None
        self.in_ul = False
        self.open_wrap = False
        self.lead_slot = None
        self.callout_kind = None
        self.callout_buf = []

    # —— 容器管理 ——
    def close_ul(self):
        if self.in_ul:
            self.out.append("</ul>")
            self.in_ul = False

    def open_ul(self):
        if not self.in_ul:
            self.out.append(self.layout.ul_open())
            self.in_ul = True

    def close_wrap(self):
        self.close_ul()
        if self.open_wrap:
            self.out.append("</section>")
            self.open_wrap = False
            self.lead_slot = None

    def flush_callout(self):
        if self.callout_kind is None:
            return
        paras = [p for p in self.callout_buf if p.strip()]
        kind, self.callout_kind, self.callout_buf = self.callout_kind, None, []
        self.close_ul()
        if paras:
            self.out += self.layout.callout(kind, paras)

    # —— 各段 ——
    def start_section(self, name):
        self.close_wrap()
        self.section = name
        if name == "导语":
            html_slot = len(self.out)
            self.out.append(None)          # 占位，导语文本进来时替换
            self.lead_slot = html_slot
            self.open_wrap = False
        elif name == "本文要点":
            self.out += self.layout.h2("本文要点")
        elif name == "免责声明":
            self.out.append('<section style="margin: 32px 0 0;">')
            self.open_wrap = True
        elif name == "往期推荐":
            self.out += self.layout.h1("往期推荐", raw=name, fixed=True)
        elif name == "平台引导":
            self.out.append('<section style="margin: 24px 0 0;">')
            self.open_wrap = True
        else:
            self.layout.enter_body_section()
            self.out += self.layout.h1(name, raw=name, fixed=False)

    def push_text(self, text):
        self.close_ul()
        html = inline(text)
        if self.callout_kind is not None:
            self.callout_buf.append(html)
            return
        if self.section == "导语" and self.lead_slot is not None:
            self.out[self.lead_slot] = "\n".join(self.layout.lead(html))
            self.lead_slot = None
        elif self.section == "平台引导":
            self.out.append(f'  <p style="{NOTE_SINGLE}">{html}</p>')
        else:
            self.out.append(f'<p style="{BODY}">{html}</p>')

    def push_item(self, item):
        if self.callout_kind is not None:      # 结构件里写成列表的，按段落收进去
            self.callout_buf.append(inline(item))
            return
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
        self.out.append(self.layout.li(inline(item), self.layout.next_item()))

    # —— 主循环 ——
    def run(self, md_text):
        for raw in md_text.splitlines():
            line = raw.rstrip()
            if line.startswith(":::") and self.section not in ("导语", "免责声明", "往期推荐"):
                body = line[3:].strip()
                if self.callout_kind is not None and not body:
                    self.flush_callout()
                    continue
                if self.callout_kind is not None:      # 新开一个，先收尾上一个
                    self.flush_callout()
                if not body:
                    continue
                kind, _, rest = body.partition("｜")
                kind = kind.strip().rstrip("：:")
                self.callout_kind = kind
                if rest.strip():
                    self.callout_buf.append(inline(rest.strip()))
                continue
            if line.startswith("# ") and not self.title:
                self.title = line[2:].strip()
                continue
            if line.startswith("> "):
                self.meta.append(line[2:].strip())
                continue
            if line.startswith("## "):
                self.flush_callout()
                self.start_section(line[3:].strip())
                continue
            if line.startswith("### "):
                self.flush_callout()
                self.close_ul()
                self.out += self.layout.h3(line[4:].strip(), raw=line[4:].strip())
                continue
            if not line.strip():
                continue
            img = re.match(r"^!\[(.*?)\]\((.+?)\)$", line.strip())
            if img:
                self.flush_callout()
                self.close_ul()
                self.out += figure(img.group(2).strip(), img.group(1).strip())
                continue
            if line.startswith("- "):
                self.push_item(line[2:].strip())
                continue
            self.push_text(line.strip())
        self.flush_callout()
        self.close_wrap()
        return self.title, self.meta, "\n".join(x for x in self.out if x is not None)
def build_page(title, meta, body, layout, stage_width):
    meta_html = "".join(f"<!-- {m} -->\n" for m in meta)
    meta_html += f"<!-- 排版风格：{layout.id} {layout.name}（由 md_to_wechat_html.py 生成） -->\n"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
  /* 预览外壳，只用于本地看效果；粘进公众号编辑器时不要带上这段 CSS */
  body {{ margin: 0; background: #E9EDF2; padding: 24px 0; display: flex; justify-content: center; }}
  #stage {{ width: {stage_width}px; background: #fff; padding: 24px 20px 40px; box-sizing: border-box; }}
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


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Markdown 排版稿 → 公众号内联样式 HTML")
    ap.add_argument("md", nargs="?", help="Markdown 排版稿")
    ap.add_argument("out", nargs="?", help="输出的 HTML")
    ap.add_argument("--layout", default="L1",
                    help="排版风格 ID 或名称：L1 经典报告 / L2 编号清单 / L3 杂志编者按 / "
                         "L4 问答解读 / L5 深底章节 / L6 要点前置（默认 L1）")
    ap.add_argument("--stage-width", type=int, default=375, help="预览画布宽度，默认 375")
    ap.add_argument("--list-layouts", action="store_true", help="列出六套排版风格")
    args = ap.parse_args()

    if args.list_layouts:
        for cls in LAYOUT_CLASSES:
            print(f"{cls.id}  {cls.name}　{cls.hint}")
        return
    if not args.md or not args.out:
        raise SystemExit("用法：python md_to_wechat_html.py 排版稿.md 粘贴版.html [--layout L3]")

    src = Path(args.md)
    if not src.exists():
        raise SystemExit(f"找不到文件：{src}")
    layout = resolve_layout(args.layout)
    title, meta, body = Converter(layout).run(src.read_text(encoding="utf-8"))
    page = build_page(title, meta, body, layout, args.stage_width)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"已生成 {out}（{out.stat().st_size / 1024:.1f} KB，排版风格 {layout.id} {layout.name}）")
    print("下一步：浏览器打开 → 全选 → 复制 → 粘进公众号编辑器；或跑 audit_article.py 体检。")


if __name__ == "__main__":
    main()
