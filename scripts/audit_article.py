#!/usr/bin/env python3
"""载恩商务公众号文章排版体检。

输入可以是本地草稿 HTML，也可以是已发布文章的公开链接；脚本按"文字实际生效的样式"
（内联声明 + 微信平台默认值）统计，并按载恩的排版规格给出 PASS / WARN / FAIL。

用法：
    python audit_article.py 草稿.html
    python audit_article.py https://mp.weixin.qq.com/s/xxxxxxxx --media
    python audit_article.py 草稿.html --json

退出码：正常 0；用了 --strict 且存在 FAIL 时为 1。
"""

import argparse
import json
import os
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

try:
    from lxml import html as LH
except ImportError:  # pragma: no cover
    raise SystemExit("需要 lxml：pip install lxml")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/125.0 Safari/537.36")

# 微信平台给正文的默认值（实测自平台样式表）
PLATFORM = {
    "font-size": 17.0,
    "line-height": "1.6",
    "letter-spacing": "0.034em",
    "color": "rgba(0, 0, 0, 0.9)",
    "font-weight": "400",
}
PLATFORM_BASE_PX = 17.0     # :root{--articleFontsize: 17px}
MOBILE_CONTENT_PX = 335     # 375px 屏 − 左右各 20px
DESKTOP_CONTENT_PX = 677

TARGET_BODY_PX = 14.5      # 载恩账号标准（2026-09 定稿）
MIN_BODY_PX = 14.0         # 低于此值视为正文过小
TARGET_PARAGRAPH_GAP_PX = 20.0
MIN_PARAGRAPH_GAP_PX = 12.0

INHERIT_KEYS = ("font-size", "line-height", "letter-spacing", "color", "font-weight")


def load(source):
    if re.match(r"^https?://", source):
        req = urllib.request.Request(source, headers={"User-Agent": UA, "Referer": "https://mp.weixin.qq.com/"})
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.read().decode("utf-8", "replace"), source
    p = Path(source)
    if not p.exists():
        raise SystemExit(f"找不到文件：{p}")
    return p.read_text(encoding="utf-8", errors="replace"), str(p)


def decls(el):
    out = {}
    for part in (el.get("style") or "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip().lower()] = v.strip()
    return out


def px(value, base):
    if isinstance(base, str):                      # 上一层给了 em / var 之类的字符串
        base = px(base, PLATFORM_BASE_PX) or PLATFORM_BASE_PX
    m = re.match(r"^(-?[\d.]+)px$", (value or "").strip())
    if m:
        return float(m.group(1))
    m = re.match(r"^(-?[\d.]+)em$", (value or "").strip())
    if m:
        return float(m.group(1)) * float(base or PLATFORM_BASE_PX)
    return None


def lum(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = f(r), f(g), f(b)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_on_white(color):
    c = color.strip().lower().replace(" ", "")
    m = re.match(r"rgba?\((\d+),(\d+),(\d+)(?:,[\d.]+)?\)$", c)
    if m:
        hexc = "#" + "".join(f"{int(m.group(i)):02X}" for i in (1, 2, 3))
    elif re.match(r"^#[0-9a-f]{6}$", c):
        hexc = c
    elif re.match(r"^#[0-9a-f]{3}$", c):
        hexc = "#" + "".join(ch * 2 for ch in c[1:])
    else:
        return None
    l = lum(hexc)
    return round(1.05 / (l + 0.05), 2), hexc


def contrast_pair(fg, bg):
    """前景色对指定底色的对比度；底色未知时按白底算。"""
    hf = to_hex(fg)
    hb = to_hex(bg or "#ffffff")
    if not hf or not hb:
        return None
    l1, l2 = lum(hf), lum(hb)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def is_dark_bg(bg):
    h = to_hex(bg or "")
    return bool(h) and lum(h) < 0.5


def to_hex(color):
    """把 rgb()/rgba()/#rgb/#rrggbb 归一成小写 #rrggbb，用于颜色合规检查。"""
    c = (color or "").strip().lower().replace(" ", "")
    m = re.match(r"rgba?\((\d+),(\d+),(\d+)(?:,[\d.]+)?\)$", c)
    if m:
        return "#" + "".join(f"{int(m.group(i)):02x}" for i in (1, 2, 3))
    if re.match(r"^#[0-9a-f]{6}$", c):
        return c
    if re.match(r"^#[0-9a-f]{3}$", c):
        return "#" + "".join(ch * 2 for ch in c[1:])
    return None


# 允许出现的文字颜色（2026-09 定稿：强调色只有 #021EAA）
# 允许出现的文字颜色（2026-09 定稿：强调色只有 #021EAA）
ALLOWED_TEXT_HEX = {
    "#1a1a1a",    # 正文
    "#021eaa",    # 小标题 / 句内强调 / 往期箭头（唯一强调色）
    "#353535",    # 导语
    "#6b7280",    # 图注与免责声明
    "#0b1c36",    # 墨蓝（封面与深底家族共用的深色）
    "#000000",    # 平台兜底的纯黑
    "#222222",
}

# 只允许出现在深底块上的文字色（L5 深底章节、墨蓝/品牌蓝结论卡）
DARK_BG_TEXT_HEX = {
    "#ffffff",    # 白字：深底块标题与结论卡
    "#e8d91b",    # 品牌黄：深底块上的标签
}


def collect(root):
    """返回每个文字块的生效样式，按字数展开。"""
    runs = []

    def walk(el, inherited):
        if not isinstance(el.tag, str):
            return
        cur = dict(inherited)
        d = decls(el)
        size = cur["font-size"]
        if "font-size" in d:
            v = px(d["font-size"], size)
            if v:
                size = v
        cur["font-size"] = size
        for key in ("line-height", "color", "font-weight"):
            if key in d:
                cur[key] = d[key]
        for key in ("background-color", "background"):
            if key in d:
                v = d[key].strip().lower()
                if v in ("transparent", "none", "inherit") or "gradient" in v or "url(" in v:
                    continue
                cur["bg"] = v
                break
        if "letter-spacing" in d:
            cur["letter-spacing"] = d["letter-spacing"]
            cur["ls_inline"] = True
        tag = el.tag.lower()
        if tag in ("strong", "b") and "font-weight" not in d:
            cur["font-weight"] = "bold"

        own = re.sub(r"\s+", " ", el.text or "").strip()
        if own:
            runs.append({"n": len(own), "size": cur["font-size"], "line-height": cur["line-height"],
                         "letter-spacing": cur["letter-spacing"], "color": cur["color"],
                         "weight": cur["font-weight"], "tag": tag, "text": own[:30],
                         "ls_inline": cur.get("ls_inline", False), "bg": cur.get("bg")})
        for child in el:
            walk(child, cur)
            tail = re.sub(r"\s+", " ", child.tail or "").strip()
            if tail:
                runs.append({"n": len(tail), "size": cur["font-size"], "line-height": cur["line-height"],
                             "letter-spacing": cur["letter-spacing"], "color": cur["color"],
                             "weight": cur["font-weight"], "tag": tag, "text": tail[:30],
                             "ls_inline": cur.get("ls_inline", False), "bg": cur.get("bg")})

    base = dict(PLATFORM)
    base["ls_inline"] = False
    base["bg"] = None
    walk(root, base)
    return [r for r in runs if r["n"] >= 4]


def lh_ratio(value, font_px):
    v = (value or "").strip().lower()
    if v in ("normal", "inherit", "initial", "unset", ""):
        return (1.2 if v == "normal" else None)
    if v.endswith("px"):
        p = px(v, font_px)
        return round(p / font_px, 2) if p and font_px else None
    if v.endswith("em"):
        return float(v[:-2])
    try:
        return float(v)
    except ValueError:
        return None


def margin_bottom_px(value, base):
    """支持 margin-bottom 与 margin 简写（1/2/3/4 值）。"""
    if value is None:
        return None
    parts = [p for p in re.split(r"\s+", value.strip()) if p]
    if not parts:
        return None
    bottom = parts[2] if len(parts) >= 3 else parts[0]
    return px(bottom, base)


def dominant_size(el):
    """元素内占字数最多的字号；用于区分正文段与注释小字。"""
    rr = collect(el)
    if not rr:
        return 17.0
    c = Counter()
    for run in rr:
        c[run["size"]] += run["n"]
    return c.most_common(1)[0][0]


def audit(source, check_media=False):
    html_text, label = load(source)
    doc = LH.fromstring(html_text)
    root, scope = None, ""
    for candidate, scope_name in (("js_content", "文章正文（#js_content）"), ("stage", "草稿正文（#stage）")):
        try:
            root = doc.get_element_by_id(candidate)
        except KeyError:
            root = None
        if root is not None:
            scope = scope_name
            break
    if root is None:
        root = doc.find("body")
        if root is None:
            root = doc
        scope = "整个文档（未找到 #js_content / #stage）"

    runs = collect(root)
    total = sum(r["n"] for r in runs)
    out = {"source": label, "scope": scope, "chars": total, "checks": []}

    def add(level, name, detail, advice=""):
        out["checks"].append({"level": level, "name": name, "detail": detail, "advice": advice})

    # 排版风格标记：元信息里的声明 + md_to_wechat_html.py 写入的生成标记
    declared = re.search(r"排版风格：\s*(L\d)\s*([^\s（(【]*)", html_text)
    generated = re.search(r"排版风格：\s*(L\d)\s*([^\s（(【]*)\s*（由 md_to_wechat_html", html_text)
    if generated:
        out["layout"] = f"{generated.group(1)} {generated.group(2)}".strip()
        add("PASS", "排版风格", f"本篇使用 {out['layout']}（相邻两篇不要重复）")
    elif declared:
        out["layout"] = f"{declared.group(1)} {declared.group(2)}".strip()
        add("PASS", "排版风格", f"本篇标注 {out['layout']}（草稿尚未按风格生成 HTML）")
    if declared and generated and declared.group(1) != generated.group(1):
        add("WARN", "排版风格与元信息不一致",
            f"元信息写的是 {declared.group(1)}，HTML 实际按 {generated.group(1)} 生成",
            "两处改成同一个再发布，否则下一篇的轮换判断会出错")

    if total == 0:
        add("FAIL", "没有正文文字", "解析后没有找到可统计的文字", "确认输入是文章 HTML（草稿或已发布链接）")
        return out

    size_chars = Counter()
    for r in runs:
        size_chars[r["size"]] += r["n"]
    out["font_size_chars"] = {f"{k:g}px": v for k, v in size_chars.most_common()}

    body_runs = [r for r in runs if r["size"] >= 13]
    body_chars = sum(r["n"] for r in body_runs) or total
    body_size = Counter()
    for r in body_runs:
        body_size[r["size"]] += r["n"]
    main_size = body_size.most_common(1)[0][0]
    share = body_size.most_common(1)[0][1] / body_chars
    out["main_body_px"] = main_size
    out["main_body_share"] = round(share, 3)

    if main_size < MIN_BODY_PX - 0.01:
        add("FAIL", "正文字号偏小",
            f"占正文 {share*100:.0f}% 的文字是 {main_size:g}px（本账号标准 14.5px，平台基准 17px，手机每行约 "
            f"{MOBILE_CONTENT_PX/(main_size+0.5):.0f} 字、电脑每行约 {DESKTOP_CONTENT_PX/(main_size+0.5):.0f} 字）",
            f"统一改为 {TARGET_BODY_PX:g}px")
    elif main_size < TARGET_BODY_PX - 0.01:
        add("WARN", "正文字号略小于规格",
            f"主用字号 {main_size:g}px（占 {share*100:.0f}%）", f"本账号标准为 {TARGET_BODY_PX:g}px")
    else:
        add("PASS", "正文字号", f"主用字号 {main_size:g}px（占 {share*100:.0f}%）")

    tiny = sum(v for k, v in size_chars.items() if k < 13)
    out["small_text_share"] = round(tiny / total, 3)
    if tiny / total > 0.2:
        add("WARN", "小字占比偏高", f"小于 13px 的文字占全部文字 {tiny/total*100:.0f}%",
            "小字只用于图注与免责声明，正常应低于 15%")

    bad_lh = sum(r["n"] for r in runs
                 if r["size"] >= 15 and (lh_ratio(r["line-height"], r["size"]) or 9) < 1.5)
    out["line_height_bad_share"] = round(bad_lh / total, 3)
    if bad_lh / total > 0.15:
        add("FAIL", "行高被压平", f"{bad_lh} 字（{bad_lh/total*100:.0f}%）的行高低于 1.5 倍",
            "正文行高统一 1.8，删掉 line-height: normal")
    elif bad_lh / total > 0.05:
        add("WARN", "行高偏低", f"{bad_lh} 字（{bad_lh/total*100:.0f}%）的行高低于 1.5 倍", "统一 1.8")
    else:
        add("PASS", "行高", "正文行高均在 1.5 倍以上")

    ls = Counter(r["letter-spacing"].lower() for r in runs if r["n"] >= 20 and r.get("ls_inline"))
    out["letter_spacing_values"] = ls.most_common(8)
    px_ls = [k for k, _ in ls.items() if k.endswith("px")]
    if not ls:
        add("PASS", "字距", "未显式设置（沿用平台默认）")
    elif len(ls) > 2 or px_ls:
        add("WARN", "字距值不统一", "出现：" + "、".join(f"{k}×{v}" for k, v in ls.most_common(6)),
            "统一 0.02em；px 值通常是复制粘贴残留")
    else:
        add("PASS", "字距", "、".join(f"{k}×{v}" for k, v in ls.most_common(4)))

    gaps = []
    for el in root.iter():
        if not isinstance(el.tag, str) or el.tag.lower() not in ("p", "section", "div"):
            continue
        # 标题容器（内含 h1–h6）不是正文段落，不计入段距
        if el.xpath(".//h1 | .//h2 | .//h3 | .//h4 | .//h5 | .//h6"):
            continue
        text = re.sub(r"\s+", "", "".join(el.itertext()))
        if len(text) < 20:
            continue
        if el.xpath("ancestor::ul | ancestor::ol"):
            continue
        # 排除固定套件与图注：它们本来就该用小字、小间距
        if re.search(r"免责声明|整理来源于网络|仅供参考|知识分享|如有侵权|及时联系删除"
                     r"|截图来源|数据来源|参考来源|往期", text):
            continue
        if dominant_size(el) < 13:
            continue
        d = decls(el)
        v = margin_bottom_px(d.get("margin-bottom"), 17)
        if v is None:
            v = margin_bottom_px(d.get("margin"), 17)
        if v is not None and v > 0:
            gaps.append(v)
        elif el.getparent() is not None and el.getparent().get("class", "").find("autoTypeSetting") >= 0:
            gaps.append(24.0)
    gap_counter = Counter(gaps)
    out["paragraph_gaps_px"] = sorted(gap_counter.items())
    too_tight = sum(c for g, c in gap_counter.items() if g < MIN_PARAGRAPH_GAP_PX)
    if too_tight:
        add("FAIL" if too_tight > 5 else "WARN", "段距过小",
            f"{too_tight} 处段距小于 {MIN_PARAGRAPH_GAP_PX:g}px：" +
            "、".join(f"{g:g}px×{c}" for g, c in sorted(gap_counter.items()) if g < MIN_PARAGRAPH_GAP_PX),
            f"正文段距统一 {TARGET_PARAGRAPH_GAP_PX:g}px")
    if len(gap_counter) > 3:
        add("WARN", "段距档位过多",
            "、".join(f"{g:g}px×{c}" for g, c in sorted(gap_counter.items())), "收敛到 3 档以内")
    if not too_tight and len(gap_counter) <= 3:
        add("PASS", "段距", "、".join(f"{g:g}px×{c}" for g, c in sorted(gap_counter.items())) or "未显式设置")

    spacers = sum(1 for el in root.iter("p")
                  if isinstance(el.tag, str) and not re.sub(r"\s+", "", "".join(el.itertext()))
                  and not any(True for _ in el.iter("img")))
    out["empty_paragraphs"] = spacers
    if spacers > 2:
        add("WARN", "用空段落排空白", f"{spacers} 个空 <p>", "改用段距 margin，不要用空行")
    else:
        add("PASS", "空段落", f"{spacers} 个")

    imgs = []
    local_dir = Path(label).parent if not label.startswith("http") else Path.cwd()
    for img in root.iter("img"):
        if not isinstance(img.tag, str):
            continue
        src = img.get("data-src") or img.get("src") or ""
        w, h = img.get("data-w"), img.get("data-h")
        ratio = img.get("data-ratio")
        try:
            if ratio is None and w and h:
                ratio = f"{float(h)/float(w):.3f}"
            ratio = round(1 / float(ratio), 2) if ratio else None
        except (TypeError, ValueError):
            ratio = None
        # 本地草稿：直接读图片文件的实际像素，核对比例是否统一
        if ratio is None and src and not src.startswith(("http", "data:")):
            try:
                from PIL import Image
                fp = (local_dir / src.replace("/", os.sep)).resolve()
                if fp.exists():
                    with Image.open(fp) as im:
                        ratio = round(im.width / im.height, 2)
            except Exception:
                ratio = None
        style = img.get("style") or ""
        hard = re.search(r"width:\s*(\d+)px", style)
        centered = False
        node = img
        while node is not None and not centered:
            if "text-align: center" in (node.get("style") or "") or "text-align:center" in (node.get("style") or ""):
                centered = True
            node = node.getparent()
        imgs.append({"src": src[:100], "ratio": ratio, "hardcoded": hard.group(1) if hard else None,
                     "centered": centered})
    out["images"] = imgs
    ratios = Counter(i["ratio"] for i in imgs if i["ratio"])
    if len(imgs) >= 3:
        if len(ratios) > 2:
            add("WARN", "正文图片比例不统一",
                "出现：" + "、".join(f"{r}:1×{c}" for r, c in ratios.most_common()),
                "统一到 1.9:1")
        else:
            add("PASS", "图片比例", "、".join(f"{r}:1×{c}" for r, c in ratios.most_common()))
    off = sum(1 for i in imgs if not i["centered"])
    if off:
        add("WARN", "图片未居中", f"{off}/{len(imgs)} 张图片没有居中", "全部居中")
    hard_n = sum(1 for i in imgs if i["hardcoded"])
    if hard_n:
        add("WARN", "图片写死像素宽", f"{hard_n} 张图片写了 width:Npx", "改为 width:100%")

    # 对比度按"文字色 × 所在底色"算：深底块（L5 章节条、结论卡）用实际底色，不是白底
    colors = Counter()
    for r in runs:
        if r["size"] <= 15:
            colors[(r["color"].lower(), (r.get("bg") or "#ffffff").lower())] += r["n"]
    low = []
    for (col, bg), n in colors.most_common(14):
        ratio = contrast_pair(col, bg)
        if ratio and ratio < 4.5:
            low.append((col, ratio, n, bg))
    out["low_contrast"] = low
    if low:
        add("WARN", "文字对比度不足",
            "；".join(f"{c}（{r}:1，{n} 字，底色 {b}）" for c, r, n, b in low),
            "正文小字不低于 4.5:1；深底上的白字/黄字按实际底色核算；红色只做边框/底色")
    else:
        add("PASS", "文字对比度", "参与统计的颜色相对所在底色都在 4.5:1 以上")

    # 文字颜色是否只用规范内的颜色（强调色必须 #021EAA）
    offenders = Counter()
    for r in runs:
        if r["n"] < 20:
            continue
        h = to_hex(r["color"])
        if not h or h in ALLOWED_TEXT_HEX:
            continue
        if h in DARK_BG_TEXT_HEX and is_dark_bg(r.get("bg")):
            continue
        extra = "（不在深底上）" if h in DARK_BG_TEXT_HEX else ""
        offenders[f"{r['color']}（{h}）{extra}"] += r["n"]
    out["off_palette"] = offenders.most_common(8)
    if offenders:
        add("WARN", "文字颜色超出规范",
            "；".join(f"{c}×{nn} 字" for c, nn in offenders.most_common(6)),
            "文字色只用 #021EAA（小标题 / 句内强调 / 往期箭头）、#1A1A1A（正文）、"
            "#353535（导语）、#6B7280（图注与免责）；白字与品牌黄只允许出现在深底块上；"
            "红色只做边框或底色，不做文字色")
    else:
        add("PASS", "文字颜色合规", "强调色只有 #021EAA；深底上的白字/黄字按规则使用")

    text_all = re.sub(r"\s+", "", "".join(root.itertext()))
    has_disclaimer = ("免责声明" in text_all) or ("整理来源于网络" in text_all)
    has_past = ("往期" in text_all)
    has_profile = any(isinstance(e.tag, str) and e.tag.lower() == "mp-common-profile" for e in root.iter())
    out["structure"] = {"disclaimer": has_disclaimer, "past": has_past, "profile": has_profile}
    missing = [n for n, ok in (("免责声明", has_disclaimer), ("往期推荐", has_past)) if not ok]
    if missing:
        add("FAIL", "结尾三件套缺失", "缺少：" + "、".join(missing), "每篇都要有免责声明 + 往期 + 公众号名片")
    elif not has_profile:
        add("WARN", "公众号名片", "没检测到 mp-common-profile（草稿里通常是正常的，发布前确认）")
    else:
        add("PASS", "结尾三件套", "免责声明 / 往期 / 名片齐全")

    out["paste_fingerprint"] = html_text.count("mp-quote") + html_text.count("letter-spacing: 0.034em")
    if html_text.count("mp-quote") or html_text.count("letter-spacing: 0.034em"):
        add("WARN", "存在复制粘贴残留样式",
            f"mp-quote 字族出现 {html_text.count('mp-quote')} 次、0.034em 字距出现 "
            f"{html_text.count('letter-spacing: 0.034em')} 次",
            "清格式后重新套用规格")

    paras = []
    for el in root.iter():
        if not isinstance(el.tag, str) or el.tag.lower() not in ("p", "section"):
            continue
        # 只统计最内层文本块：含子级 p/section 的容器（如导语卡、列表容器）不算一段
        if el.xpath(".//p | .//section"):
            continue
        t = re.sub(r"\s+", " ", "".join(el.itertext())).strip()
        if len(t) >= 20 and not any(True for _ in el.iter("img")):
            paras.append(len(t))
    if paras:
        avg, mx = sum(paras) / len(paras), max(paras)
        out["paragraphs"] = {"count": len(paras), "avg": round(avg, 1), "max": mx}
        if avg > 80 or mx > 150:
            add("WARN", "段落偏长", f"平均 {avg:.0f} 字、最长 {mx} 字", "每段 50–60 字，最长不超过 80 字")
        else:
            add("PASS", "段落长度", f"平均 {avg:.0f} 字、最长 {mx} 字")

    if check_media:
        total_bytes, checked = 0, 0
        for i in imgs[:15]:
            if not i["src"].startswith("http"):
                continue
            try:
                req = urllib.request.Request(i["src"], headers={"User-Agent": UA}, method="HEAD")
                with urllib.request.urlopen(req, timeout=8) as r:
                    total_bytes += int(r.headers.get("Content-Length") or 0)
                    checked += 1
            except Exception:
                pass
        if checked:
            out["media_bytes"] = total_bytes
            if total_bytes > 3 * 1024 * 1024:
                add("FAIL", "图片体积超预算",
                    f"抽查 {checked} 张图片合计 {total_bytes/1048576:.2f}MB", "单篇图片合计 ≤3MB")
            else:
                add("PASS", "图片体积", f"抽查 {checked} 张合计 {total_bytes/1048576:.2f}MB")

    return out


def report(result):
    icons = {"PASS": "PASS", "WARN": "WARN", "FAIL": "FAIL"}
    fails = sum(1 for c in result["checks"] if c["level"] == "FAIL")
    warns = sum(1 for c in result["checks"] if c["level"] == "WARN")
    print("=" * 78)
    print(f"载恩商务 · 排版体检　{result['source']}")
    print(f"范围：{result['scope']}　统计文字：{result['chars']} 字")
    if result.get("layout"):
        print(f"排版风格：{result['layout']}")
    if result.get("main_body_px"):
        pxv = result["main_body_px"]
        print(f"正文主用字号：{pxv:g}px　手机每行约 {MOBILE_CONTENT_PX/(pxv+0.5):.0f} 字　"
              f"电脑每行约 {DESKTOP_CONTENT_PX/(pxv+0.5):.0f} 字")
    print(f"结论：FAIL {fails}　WARN {warns}")
    print("-" * 78)
    for c in sorted(result["checks"], key=lambda c: {"FAIL": 0, "WARN": 1, "PASS": 2}[c["level"]]):
        line = f"[{icons[c['level']]}] {c['name']}: {c['detail']}"
        print(line)
        if c["level"] != "PASS" and c.get("advice"):
            print(f"        → {c['advice']}")
    print("=" * 78)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="载恩商务公众号文章排版体检")
    ap.add_argument("source", help="本地 HTML 路径或文章链接")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--media", action="store_true", help="额外抽查图片体积（较慢）")
    ap.add_argument("--strict", action="store_true", help="有 FAIL 时返回退出码 1")
    args = ap.parse_args()

    result = audit(args.source, check_media=args.media)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        report(result)
    if args.strict and any(c["level"] == "FAIL" for c in result["checks"]):
        sys.exit(1)


if __name__ == "__main__":
    main()
