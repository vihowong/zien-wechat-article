#!/usr/bin/env python3
"""Extract the colour pairings from the 小红书 pairing slides.

Each slide is a "撞色" demo: two or more flat colour fields, sometimes with a
near-black page frame or a caption strip. The job is to recover the *design*
colours and drop the page chrome.

Method
  1. downscale, quantise to a generous palette, then merge perceptually close
     buckets (a real flat field otherwise splits across two quantiser bins);
  2. ignore near-black / near-white when they behave like a frame -- i.e. they
     sit on the outer ring *and* the centre looks different;
  3. keep what is left, ordered by area share, and record harmony metrics.

Writes pairings.json + a contact sheet so the result can be eyeballed.
"""
import json
import warnings
from pathlib import Path

from PIL import Image, ImageDraw

warnings.filterwarnings("ignore")
SRC = Path(r"C:\Users\KOK\Desktop\新建文件夹")
OUT = Path(r"F:\deepseek 测试\_pairings")
OUT.mkdir(exist_ok=True)

MERGE = 46          # merge buckets closer than this (L1 distance)
MIN_SHARE = 0.045   # ignore anything under ~4.5% of the frame


def hsv(rgb):
    r, g, b = (v / 255 for v in rgb)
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
    return h, (0 if mx == 0 else d / mx), mx


def fam(rgb):
    h, s, v = hsv(rgb)
    # 极暗色的饱和度不可靠：s = (max-min)/max 在 max≈10 时会被噪声放大
    # （实测 #0A0A0C 算出 s=0.167，会被误判成有彩色）。所以先按明度截断。
    if v < 0.16:
        return "near-black"
    if v > 0.95 and s < 0.10:
        return "off-white"
    if s < 0.13:
        return "off-white" if v > 0.82 else "neutral-gray"
    if h < 15 or h >= 340:
        return "red"
    if h < 42:
        return "orange"
    if h < 70:
        return "yellow"
    if h < 100:
        return "yellow-green"
    if h < 165:
        return "green"
    if h < 200:
        return "teal"
    if h < 255:
        return "blue"
    if h < 292:
        return "violet"
    return "magenta"


def centre_vs_ring(im):
    """Is the picture a flat field inside a frame? Returns (ring_colour, centre_colour)."""
    W, H = im.size
    px = im.load()
    ring = [(px[x, 3]) for x in range(0, W, 7)]
    ring += [(px[x, H - 4]) for x in range(0, W, 7)]
    ring += [(px[3, y]) for y in range(0, H, 7)]
    ring += [(px[W - 4, y]) for y in range(0, H, 7)]
    ring = [p for p in ring if p is not None]
    if not ring:
        return None
    rr = tuple(sum(c[i] for c in ring) // len(ring) for i in range(3))
    cm = px[W // 2, H // 2]
    return rr, cm


def exact_mode(im_full, target, tol=40):
    """Refine a quantiser bucket to the *exact* modal colour of its region.

    Flat design fields are usually one exact value, but median-cut on a downscale
    shifts them (measured: a true #D81818 came back as #E71923). Re-sampling the
    original and taking the mode recovers the designer's real value.
    """
    small = im_full.resize((220, max(2, int(220 * im_full.size[1] / im_full.size[0]))))
    counts = {}
    for p in small.getdata():
        if sum(abs(a - b) for a, b in zip(p, target)) <= tol:
            counts[p] = counts.get(p, 0) + 1
    if not counts:
        return None, 0
    best = max(counts.items(), key=lambda kv: kv[1])
    return best[0], best[1]


def extract(path):
    im0 = Image.open(path).convert("RGB")
    W, H = im0.size
    im = im0.resize((180, max(2, int(180 * H / W))))
    q = im.quantize(colors=12, method=Image.Quantize.MEDIANCUT).convert("RGB")
    counts = {}
    for p in q.getdata():
        counts[p] = counts.get(p, 0) + 1
    tot = sum(counts.values())

    # merge perceptually close buckets, keeping the heavier one
    items = sorted(counts.items(), key=lambda kv: -kv[1])
    merged = []
    for colour, n in items:
        for m in merged:
            if sum(abs(a - b) for a, b in zip(colour, m["rgb"])) < MERGE:
                m["n"] += n
                break
        else:
            merged.append({"rgb": tuple(colour), "n": n})
    merged.sort(key=lambda m: -m["n"])

    cr = centre_vs_ring(im)
    frame = None
    if cr:
        ring, centre = cr
        if sum(abs(a - b) for a, b in zip(ring, centre)) > 90:
            frame = ring      # the ring is a frame colour, not content

    out = []
    for m in merged:
        share = m["n"] / tot
        if share < MIN_SHARE:
            continue
        rgb = m["rgb"]
        if frame and sum(abs(a - b) for a, b in zip(rgb, frame)) < MERGE:
            continue          # page frame / caption strip
        exact, _ = exact_mode(im0, rgb)
        if exact:
            rgb = exact
        h, s, v = hsv(rgb)
        out.append({"hex": "#%02X%02X%02X" % rgb,
                    "rgb": list(rgb), "share": round(share, 3),
                    "hue": round(h), "sat": round(s, 2), "val": round(v, 2),
                    "family": fam(rgb)})
    return out, frame


def harmony(colors):
    """Describe how the two leading colours relate."""
    if len(colors) < 2:
        return {}
    a, b = colors[0], colors[1]
    dh = abs(a["hue"] - b["hue"])
    dh = min(dh, 360 - dh)
    dv = abs(a["val"] - b["val"])
    ds = abs(a["sat"] - b["sat"])
    if dh <= 20:
        kind = "同类色（靠明度/饱和度拉开）" if dv > 0.25 else "近似色（低对比）"
    elif dh <= 45:
        kind = "邻近色"
    elif dh <= 100:
        kind = "中差色"
    elif dh <= 150:
        kind = "对比色"
    else:
        kind = "互补色（最强撞色）"
    return {"d_hue": round(dh), "d_val": round(dv, 2), "d_sat": round(ds, 2),
            "kind": kind,
            "contrast21": round((max(a["val"], b["val"]) + 0.05) /
                                (min(a["val"], b["val"]) + 0.05), 2)}


def main():
    files = sorted(SRC.glob("*.jpg"))
    rows = []
    for f in files:
        series = f.name.split("_")[0]
        idx = f.name.split("_")[1] if len(f.name.split("_")) > 1 else ""
        col, frame = extract(f)
        if not col:
            print(f"  !! {f.name[:50]} 没提出颜色")
            continue
        rows.append({"file": f.name, "series": series, "slide": idx,
                     "n_colors": len(col), "colors": col,
                     "frame": "#%02X%02X%02X" % frame if frame else None,
                     "harmony": harmony(col)})
        top = " ".join(f"{c['hex']}({c['share']*100:.0f}%)" for c in col[:4])
        print(f"  [{len(rows):2d}] {series[:16]:18s} {idx:>2s}  {top:<52} {rows[-1]['harmony'].get('kind','')}")

    (OUT / "pairings.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                                       encoding="utf-8")

    # contact sheet
    cols, tw, th = 6, 200, 267
    rn = (len(rows) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw + 10, rn * (th + 26) + 10), (18, 18, 20))
    dr = ImageDraw.Draw(sheet)
    for i, r in enumerate(rows):
        im = Image.open(SRC / r["file"]).convert("RGB")
        im.thumbnail((tw - 8, th - 8), Image.LANCZOS)
        x, y = (i % cols) * tw + 6, (i // cols) * (th + 26) + 6
        sheet.paste(im, (x, y))
        for j, c in enumerate(r["colors"][:5]):
            dr.rectangle([x + j * 16, y + th - 2, x + j * 16 + 14, y + th + 14],
                         fill=tuple(c["rgb"]), outline=(60, 60, 60))
        dr.text((x + 84, y + th + 1), r["series"][:14], fill=(200, 200, 200))
    sheet.save(OUT / "pairings-sheet.jpg", quality=88, optimize=True)
    print(f"\n{len(rows)} 张 -> {OUT/'pairings.json'}")
    print(f"contact sheet -> {OUT/'pairings-sheet.jpg'}  {sheet.size}")


if __name__ == "__main__":
    main()
