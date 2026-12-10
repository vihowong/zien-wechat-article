#!/usr/bin/env python3
"""把公众号粘贴版里的本地图片引用全部换成 base64 内联。

用法：python3 inline_images.py [项目目录]
  - 项目目录缺省为当前工作目录；在项目目录下跑，或把项目目录当第一个命令行参数传入。
  - 原地工作：先把相对路径原版备份到 <项目目录>/_工作文件/公众号粘贴版_相对路径备份.html，
    再把 <项目目录>/公众号粘贴版.html 里的 `配图/*.png` 引用全部换成 base64 内联，
    完成后相对路径应为 0 条。只替换 `配图/*.png` 引用，不碰其他图片引用。
"""
import base64
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
HTML = ROOT / "公众号粘贴版.html"
BACKUP = ROOT / "_工作文件" / "公众号粘贴版_相对路径备份.html"

IMG_RE = re.compile(r'src="(配图/[^"]+\.png)"')


def main():
    shutil.copy2(HTML, BACKUP)
    print(f"已备份相对路径原版：{BACKUP.name}")
    text = HTML.read_text(encoding="utf-8")
    refs = sorted(set(IMG_RE.findall(text)))
    print(f"相对路径图片引用：{len(refs)} 条")
    for ref in refs:
        data = (ROOT / ref).read_bytes()
        b64 = base64.b64encode(data).decode("ascii")
        text = text.replace(f'src="{ref}"', f'src="data:image/png;base64,{b64}"')
        print(f"  内联 {ref}（{len(data)//1024}KB）")
    HTML.write_text(text, encoding="utf-8")
    left = IMG_RE.findall(HTML.read_text(encoding="utf-8"))
    print(f"内联后相对路径残留：{len(left)} 条；文件大小 {HTML.stat().st_size//1024}KB")


if __name__ == "__main__":
    main()
