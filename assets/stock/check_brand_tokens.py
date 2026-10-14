#!/usr/bin/env python3
"""品牌色审计：找出所有绕过令牌、直接写死的品牌色值。

为什么需要它
------------
品牌黄 `#E8D91B` 是本技能唯一锁定的品牌常量，但它出现在 6 个 HTML 模板里。
2026-10-14 审计发现 cover-2x1 / cover-1x1 两个封面模板把 `#E8D91B` 写死在 13 处
CSS 值里（没有令牌），意味着换品牌黄要逐个文件手改、必然漏。

规则：品牌色**只允许出现在 `--token:值` 的声明行上**，其余位置一律用 `var(--token)`。
（Python 侧的校验白名单、Markdown 文档、以及注释不受此限——见下面的 ALLOWLIST 与注释处理。）

用法
  python assets/stock/check_brand_tokens.py            # 报告
  python assets/stock/check_brand_tokens.py --strict   # 有违规时退出码 1
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent   # 技能根

BRAND = {
    "#E8D91B": "--yellow / --accent（品牌黄，唯一锁定常量）",
    "#021EAA": "--brand（品牌蓝）",
    "#0B1C36": "--base（墨蓝，深底/深色文字）",
    "#1A1A1A": "正文色",
    "#FF2941": "--red（警示红）",
}
BRAND_HEXES = "|".join(h.lstrip("#") for h in BRAND)

# 严重度：--strict 只对品牌黄失败。
# 品牌黄是**唯一锁定的品牌常量**，换它必须只动一处，所以它零容忍；
# 其余品牌色（品牌蓝 / 墨蓝 / 正文 / 警示红）目前仍有字面量，属已知待办，
# 报告出来但不让 CI 挂——否则 --strict 天天红，就没人看了。
CRITICAL = {"#E8D91B"}

# 该文件里字面量是"校验白名单"，必须保留字面量才有意义
ALLOWLIST = {
    "scripts/audit_article.py",       # 色值白名单：审计就是要拿字面量比对
    "scripts/md_to_wechat_html.py",   # 生成器里的默认色值常量
    "assets/stock/check_brand_tokens.py",
    "assets/stock/stocklib.py",       # 素材配色匹配用的品牌黄参考值
    "assets/article-template.html",   # 见下：公众号正文模板必须内联色值
}
# article-template.html 是给公众号粘贴用的正文骨架，**必须写内联样式**——
# 公众号会剥掉 <style> 标签，走 CSS 变量会直接失效。所以它的色值字面量是刻意的，
# 不是漏改。改它要同步 scripts/md_to_wechat_html.py 的注入值。
SCAN_EXT = {".html", ".js", ".ps1", ".py"}
DECL = re.compile(r"--[a-z0-9-]+\s*:\s*#(?:" + BRAND_HEXES + r")\b", re.I)
COMMENT = re.compile(r"^\s*(/\*|\*|//|#|<!--)")
SKIP_DIRS = ("assets/stock/", "assets/inspiration/", "node_modules/", "__pycache__/")


def scan():
    hits = []
    for p in sorted(ROOT.rglob("*")):
        if p.suffix.lower() not in SCAN_EXT or not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if any(s in rel for s in SKIP_DIRS) or rel in ALLOWLIST:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        in_block = False
        for n, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if in_block:
                if "*/" in line:
                    in_block = False
                continue
            if "/*" in line and "*/" not in line.split("/*", 1)[1]:
                in_block = True
                line = line.split("/*")[0]
            if DECL.search(line) or COMMENT.match(stripped):
                continue
            code = line.split("/*")[0].split("//")[0]
            for m in re.finditer(r"#(" + BRAND_HEXES + r")\b", code, re.I):
                hits.append((rel, n, "#" + m.group(1).upper(), stripped))
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    hits = scan()
    crit = [h for h in hits if h[2] in CRITICAL]
    minor = [h for h in hits if h[2] not in CRITICAL]

    if not hits:
        print("✓ 没有绕过令牌的品牌色字面量；所有品牌色都走 var(--token)")
        return 0

    if crit:
        print(f"✗ 品牌黄（唯一锁定常量）有 {len(crit)} 处写死的字面量——这些必须修：\n")
        for rel, n, hexv, line in crit:
            print(f"  {rel}:{n}  {hexv}")
            print(f"      {line[:100]}")
        print()
    else:
        print("✓ 品牌黄已全部令牌化（换品牌黄只需改 :root 一处）\n")

    if minor:
        by_file = {}
        for rel, n, hexv, line in minor:
            by_file.setdefault(rel, []).append((n, hexv))
        print(f"其余品牌色仍有 {len(minor)} 处字面量（已知待办，不阻塞交付）：")
        for rel, items in sorted(by_file.items()):
            kinds = {}
            for n, hexv in items:
                kinds.setdefault(hexv, []).append(n)
            desc = "，".join(f"{k}×{len(v)}" for k, v in sorted(kinds.items()))
            print(f"  {rel:34s} {desc}")
        print("\n  说明：品牌蓝 / 墨蓝 / 正文色 / 警示红目前仍写死在模板与生成器里。")
        print("  要一并令牌化时，先在模板加 `:root` 变量块，再逐处换 var()——"
              "visual-system 那边已经这么做完了。")
        print()

    return 1 if (args.strict and crit) else 0


if __name__ == "__main__":
    sys.exit(main())
