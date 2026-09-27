#!/usr/bin/env python3
"""把本地 HTML 渲染成指定像素尺寸的 PNG（公众号封面、示意图、版式预览）。

用法：
    python render_html.py cover-2x1.html out.png --width 1276 --height 544
    python render_html.py diagram.html chart.png --width 1080 --height 570 --scale 2

输出尺寸 = --width/--height × --scale。封面固定用 --scale 1。

渲染优先用系统里的 Chrome / Edge（headless 截图）；都没有时自动退回 Playwright。
两条路都走不通才报错，错误信息里会写清楚缺什么、怎么补。
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

WINDOWS_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]
UNIX_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/microsoft-edge",
]


def find_browser(explicit=None):
    if explicit:
        p = Path(explicit)
        if p.exists():
            return str(p)
        raise SystemExit(f"找不到浏览器：{explicit}")
    for cand in WINDOWS_CANDIDATES + UNIX_CANDIDATES:
        if Path(cand).exists():
            return cand
    for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    return None


def render_with_playwright(src, out, width, height, scale, wait_ms):
    """没有 Chrome / Edge 时的兜底渲染。装没装 Playwright 都能安全调用。"""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False, "python -m pip install playwright && python -m playwright install chromium"

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(
                viewport={"width": width, "height": height},
                device_scale_factor=scale,
            )
            page.goto(src.as_uri())
            page.wait_for_timeout(wait_ms)
            page.screenshot(path=str(out))
            browser.close()
    except Exception as exc:  # noqa: BLE001 —— 兜底路径失败要继续往上抛原因
        return False, f"Playwright 渲染失败：{exc}"

    return out.exists(), ""


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="HTML → PNG，尺寸精确可控")
    ap.add_argument("html", help="本地 HTML 文件路径")
    ap.add_argument("out", help="输出的 PNG 路径")
    ap.add_argument("--width", type=int, required=True, help="画布宽度（CSS px）")
    ap.add_argument("--height", type=int, required=True, help="画布高度（CSS px）")
    ap.add_argument("--scale", type=float, default=1.0, help="像素倍率，默认 1")
    ap.add_argument("--wait", type=int, default=4000, help="渲染等待毫秒数，默认 4000")
    ap.add_argument("--browser", help="Chrome / Edge 可执行文件路径")
    args = ap.parse_args()

    src = Path(args.html).resolve()
    if not src.exists():
        raise SystemExit(f"找不到输入文件：{src}")
    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    browser = find_browser(args.browser)
    browser_error = ""
    if browser:
        url = "file:///" + str(src).replace("\\", "/")
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--disable-extensions",
            f"--force-device-scale-factor={args.scale:g}",
            f"--virtual-time-budget={args.wait}",
            f"--window-size={args.width},{args.height}",
            f"--screenshot={out}",
            url,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        if not out.exists():
            browser_error = (res.stderr or res.stdout or "")[-1500:]

    if not out.exists():
        ok, hint = render_with_playwright(
            src, out, args.width, args.height, args.scale, args.wait
        )
        if not ok:
            detail = f"\n浏览器报错：{browser_error}" if browser_error else ""
            raise SystemExit(
                "渲染失败：Chrome / Edge 不可用，Playwright 兜底也没成功。\n"
                f"补一条路即可：{hint}{detail}"
            )

    print(f"已生成 {out}  ({args.width * args.scale:g}×{args.height * args.scale:g}, {out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
