#!/usr/bin/env python3
"""Objective color-signature extractor for the 4 inspiration images.
Outputs JSON-only facts (no interpretation): dominant quantized colors,
area proportions, brightness split, saturation. Used to distill a
brand-domain color+composition guide without breaking locked brand assets.
"""
import json, sys
from collections import Counter
from pathlib import Path

try:
    from PIL import Image
except Exception as e:
    print(json.dumps({"error": f"Pillow missing: {e}"}))
    sys.exit(1)

ASSETS = Path(__file__).resolve().parent
IMGS = sorted(ASSETS.glob("ref-*.jpg"))

# Brand color domain (locked values) for nearest-match bucketing
BRAND = {
    "brand_blue": (0x02, 0x1E, 0xAA),
    "brand_blue_cover": (0x02, 0x1E, 0xAA),
    "brand_yellow": (0xE8, 0xD9, 0x1B),
    "gold_veil": (0xF7, 0xE4, 0x86),
    "ink_blue": (0x0B, 0x1C, 0x36),
    "body_dark": (0x1A, 0x1A, 0x1A),
    "paper": (0xF5, 0xF6, 0xF8),
    "small_gray": (0x6B, 0x72, 0x80),
    "alert_red": (0xFF, 0x29, 0x41),
    "link_blue": (0x57, 0x6B, 0x95),
}

def to_hsv(r, g, b):
    r, g, b = r/255, g/255, b/255
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d == 0: h = 0
    elif mx == r: h = (60 * ((g-b)/d)) % 360
    elif mx == g: h = (60 * ((b-r)/d) + 120) % 360
    else: h = (60 * ((r-g)/d) + 240) % 360
    s = 0 if mx == 0 else d/mx
    v = mx
    return h, s, v

def brightness_class(v):
    if v >= 0.75: return "light"
    if v <= 0.30: return "dark"
    return "mid"

def classify(r, g, b):
    """Coarse natural palette label for composition bucketing."""
    h, s, v = to_hsv(r, g, b)
    if s < 0.12 and v > 0.85:
        return "white/paper"
    if s < 0.12 and v < 0.20:
        return "near-black"
    if s < 0.15:
        return "neutral-gray"
    # chromatic
    if 40 <= h <= 70:  # yellow/gold band
        return "yellow/gold"
    if h < 25 or h >= 330:
        return "warm/red-orange"
    if 200 <= h <= 260:
        return "blue"
    if 150 <= h <= 200:
        return "green/teal"
    return "other-chromatic"

def analyze(p: Path, step=4):
    im = Image.open(p).convert("RGB")
    w, h = im.size
    px = im.load()
    counter = Counter()
    bright = Counter()
    cls = Counter()
    total = 0
    for y in range(0, h, step):
        for x in range(0, w, step):
            r, g, b = px[x, y]
            counter[(r//24*24, g//24*24, b//24*24)] += 1
            _, s, v = to_hsv(r, g, b)
            bright[brightness_class(v)] += 1
            cls[classify(r, g, b)] += 1
            total += 1
    top = counter.most_common(8)
    out = {
        "file": p.name,
        "size": [w, h],
        "aspect": round(w/h, 3),
        "brightness_split_pct": {k: round(100*v/total, 1) for k, v in bright.items()},
        "composition_buckets_pct": {k: round(100*v/total, 1) for k, v in cls.most_common(10)},
        "dominant_colors": [
            {"rgb": list(rgb), "hex": "#%02X%02X%02X" % rgb,
             "pct": round(100*c/total, 1)}
            for rgb, c in top
        ],
    }
    return out

results = [analyze(p) for p in IMGS]
print(json.dumps(results, ensure_ascii=False, indent=2))
