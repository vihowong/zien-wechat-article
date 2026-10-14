#!/usr/bin/env python3
"""Extract the distinct colour palettes from the reference images and build a
swatch-preview PNG, so the palette library is distilled from data, not guessed.

Pillow-only (no numpy) so it runs on any bundled runtime.

Run:   python extract_palettes.py
Writes: palettes.json, palette-preview.png  (next to this script)
"""
import json
from collections import Counter, OrderedDict
from pathlib import Path

from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parent
IMGS = sorted(ASSETS.glob("ref-*.jpg"))


def hsv(r, g, b):
    r, g, b = r / 255, g / 255, b / 255
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d == 0:
        h = 0
    elif mx == r:
        h = (60 * ((g - b) / d)) % 360
    elif mx == g:
        h = (60 * ((b - r) / d) + 120) % 360
    else:
        h = (60 * ((r - g) / d) + 240) % 360
    s = 0 if mx == 0 else d / mx
    return h, s, mx


def family(r, g, b):
    """Coarse hue family, used to group swatches into a usable library."""
    h, s, v = hsv(r, g, b)
    if s < 0.14:
        if v > 0.85:
            return "off-white"
        if v < 0.22:
            return "near-black"
        return "neutral-gray"
    if h < 15 or h >= 340:
        return "red"
    if h < 40:
        return "orange/brown"
    if h < 70:
        return "yellow/gold"
    if h < 100:
        return "yellow-green"
    if h < 160:
        return "green"
    if h < 200:
        return "teal/cyan"
    if h < 250:
        return "blue"
    if h < 290:
        return "indigo/violet"
    return "magenta/pink"


def extract(path, n=22):
    im = Image.open(path).convert("RGB")
    size = im.size
    small = im.copy()
    small.thumbnail((320, 320))
    q = small.quantize(colors=n, method=Image.MEDIANCUT).convert("RGB")
    cnt = Counter(q.getdata())
    tot = sum(cnt.values())
    rows = []
    for rgb, c in cnt.most_common():
        r, g, b = rgb
        h, s, v = hsv(r, g, b)
        rows.append({
            "hex": "#%02X%02X%02X" % rgb,
            "rgb": [r, g, b],
            "pct": round(100 * c / tot, 2),
            "family": family(r, g, b),
            "hue": round(h),
            "sat": round(s, 2),
            "val": round(v, 2),
        })
    return {"file": path.name, "size": list(size),
            "field": rows[0], "swatches": rows[1:]}


def build_preview(result):
    cell_w, cell_h, header = 150, 112, 46
    cols = max(len(r["swatches"]) for r in result) + 1
    W = cols * cell_w + 10
    H = header + len(result) * cell_h + 10
    board = Image.new("RGB", (W, H), (250, 250, 250))
    d = ImageDraw.Draw(board)
    d.text((10, 12), "ZIEN — reference palette extraction (field + swatches)", fill=(10, 10, 10))
    for i, img in enumerate(result):
        y = header + i * cell_h
        d.text((10, y - 16), f'{img["file"]}   field {img["field"]["hex"]}', fill=(10, 10, 10))
        items = [img["field"]] + img["swatches"]
        for j, s in enumerate(items):
            x = 5 + j * cell_w
            d.rectangle([x, y, x + cell_w - 8, y + cell_h - 30], fill=tuple(s["rgb"]))
            d.text((x + 3, y + cell_h - 26), f'{s["hex"]}  {s["pct"]}%', fill=(10, 10, 10))
    board.save(ASSETS / "palette-preview.png")


def main():
    result = [extract(p) for p in IMGS]
    (ASSETS / "palettes.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    build_preview(result)

    agg = Counter()
    hexes = OrderedDict()
    for img in result:
        for s in img["swatches"]:
            agg[s["family"]] += s["pct"]
            e = hexes.setdefault(s["hex"], {"hex": s["hex"], "pct": 0.0,
                                            "family": s["family"], "rgb": s["rgb"]})
            e["pct"] += s["pct"]
    top = sorted(hexes.values(), key=lambda x: -x["pct"])[:28]
    print(json.dumps({
        "per_image": [{"file": i["file"], "field": i["field"]["hex"],
                       "top_swatches": [(s["hex"], s["pct"]) for s in i["swatches"][:8]]}
                      for i in result],
        "family_totals": dict(agg.most_common()),
        "union_palette": top,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
