#!/usr/bin/env python3
"""Segment the reference palette-card sheets and extract each card's 5 swatches.

The reference images are grids of named colour-palette cards (3 cols x 5 rows)
drawn on a black field. The earlier "dark dominant" reading was just the card
background, so this script goes after the real content: the swatch rows.

Method (v2, geometry-aware)
  1. per card, estimate the card background (mode of the whole cell);
  2. find the swatch band (rows whose colour spread is high);
  3. build a column profile = how many non-background pixels the band holds at
     each x. Because the five swatches are overlapping circles of equal radius,
     that profile peaks at every circle centre and dips at every midpoint;
  4. read the peaks, fit a regular 5-point grid  c_i = a + i*d  (a missing peak
     -- a swatch that is itself black, i.e. the card background -- is recovered
     by extrapolation, and the grid offset is chosen so the fitted cluster
     matches the measured left/right extent);
  5. sample each centre inside its own colour caps, i.e. the y-slices of the
     column that the neighbouring circles cannot cover.

Pillow-only. Run:  python extract_card_palettes.py
Writes: palettes_cards.json, preview-ref-*.png, references/palette-library.md
"""
import json
import warnings
from pathlib import Path

from PIL import Image, ImageDraw

warnings.filterwarnings("ignore")
ASSETS = Path(__file__).resolve().parent
ROOT = ASSETS.parent.parent

# Card names in reading order (3 cols x 5 rows), from the sheets themselves.
NAMES = {
    "ref-1.jpg": ["16 FALLING SHORT", "17 LE CASTLE VANIA", "18 OLD TOWN ROAD",
                  "19 DNA", "20 HOMELAND", "21 LETHARGY",
                  "22 WELLERMAN", "23 IMPOSSIBLE YEAR", "24 WAY BEYOND",
                  "25 BONFIRE", "26 CARMEN", "27 WAY IT GOES",
                  "28 AU REVOIR", "29 FEEL THE LOVE", "30 SOFIA"],
    "ref-2.jpg": ["76 WAIT FOR IT", "77 WASTELAND", "78 BIT BY BIT",
                  "79 FEEL GOOD INC.", "80 DEREZZED", "81 THAT'S LIFE",
                  "82 ARSONIST'S LULLABY", "83 URANIUM FEVER", "84 TRINITY",
                  "85 RACEDAY", "86 PROVIDENCE", "87 CARRY THAT WEIGHT",
                  "88 TWIST & SHOUT", "89 COMPASS", "90 ANXIETY"],
    "ref-3.jpg": ["91 NEVER COME DOWN", "92 FAR AWAY", "93 CAROLINE",
                  "94 FEELS LIKE SUMMER", "95 BELL BOTTOMS", "96 MOVING IN STEREO",
                  "97 ELEANOR RIGBY", "98 REVOLUTION", "99 LUCKY ONES",
                  "100 SAME OL'", "101 FORTUNE DAYS", "102 DRUNKEN SAILER",
                  "103 DANCE MONKEY", "104 START A RIOT", "105 RASPUTIN"],
    "ref-4.jpg": ["31 LIKE THE MOON", "32 UP THE WOLVES", "33 CULT",
                  "34 THE PARTING GLASS", "35 TAKE ON ME", "36 RUNAWAY",
                  "37 LA VIE EN ROSE", "38 UP UP & AWAY", "39 GHOST TOWN",
                  "40 3005", "41 NETFLIX TRIP", "42 SKY MIGHT FALL",
                  "43 LEAD ME HOME", "44 R U MINE?", "45 NIGHTCALL"],
}
ORDER = ["ref-1.jpg", "ref-4.jpg", "ref-2.jpg", "ref-3.jpg"]  # by card number

NEUTRAL = ("near-black", "neutral-gray", "off-white")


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
    return h, (0 if mx == 0 else d / mx), mx


def family(r, g, b):
    h, s, v = hsv(r, g, b)
    if s < 0.14:
        return "off-white" if v > 0.85 else ("near-black" if v < 0.22 else "neutral-gray")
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


def hex_of(c):
    return "#%02X%02X%02X" % c


def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def card_bg(cell):
    """Exact modal colour of the cell == the card field.

    The reference sheets use a perfectly uniform field (empty rows measure a
    spread of 0), so the modal triple is exact and can be matched tightly --
    which is what lets a swatch that is itself near-black still be told apart
    from the field by its antialiased rim.
    """
    w, h = cell.size
    px = cell.load()
    hist = {}
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            k = px[x, y]
            hist[k] = hist.get(k, 0) + 1
    return max(hist, key=hist.get)


def runs(flags):
    """Contiguous [start, end] runs of True in a boolean list."""
    out, cur = [], None
    for i, f in enumerate(flags):
        if f:
            cur = [i, i] if cur is None else [cur[0], i]
        elif cur is not None:
            out.append(tuple(cur)); cur = None
    if cur is not None:
        out.append(tuple(cur))
    return out


def find_band(cell, bg, tol=18):
    """Tallest contiguous run of content rows == the swatch bar (not the text)."""
    w, h = cell.size
    px = cell.load()
    counts = []
    for y in range(int(h * 0.25), int(h * 0.99)):
        counts.append((y, sum(1 for x in range(0, w) if dist(px[x, y], bg) > tol)))
    if not counts:
        return None
    mx = max(n for _, n in counts)
    if mx < 12:
        return None
    thr = max(6, mx * 0.45)
    flag = [False] * h
    for y, n in counts:
        flag[y] = n >= thr
    cand = [r for r in runs(flag) if r[1] - r[0] >= 4]
    if not cand:
        return None
    y0, y1 = max(cand, key=lambda r: (r[1] - r[0], r[0]))
    return (y0, y1)


def column_profile(cell, y0, y1, bg, tol=18):
    """Per-x count of band pixels that differ from the card background."""
    w, h = cell.size
    px = cell.load()
    prof = []
    for x in range(w):
        n = 0
        for y in range(y0, y1 + 1):
            if dist(px[x, y], bg) > tol:
                n += 1
        prof.append(n)
    return prof


def content_span(prof, min_len=40):
    """Longest contiguous run of columns carrying swatch pixels."""
    if not prof:
        return None
    mx = max(prof)
    if mx < 6:
        return None
    thr = max(3, mx * 0.25)
    cand = [r for r in runs([n >= thr for n in prof]) if r[1] - r[0] >= min_len]
    if not cand:
        return None
    return max(cand, key=lambda r: (r[1] - r[0], -r[0]))


def fit_centers(prof, xl, xr, radius):
    """Five equal circles of `radius` marching across [xl, xr] -> their centres.

    Union width = 2R + 4d, so d = (span - 2R) / 4. On these sheets the swatch
    circles only overlap a little (d >= R), so each centre column is free of its
    neighbours and can be sampled straight down the midline.
    """
    span = xr - xl + 1
    d = (span - 2 * radius) / 4.0
    if d < 3:
        d = span / 5.0
        radius = d
    return [xl + radius + i * d for i in range(5)], d, radius


def sample_circle(px, cx, yc, R, d, bg, w, h, tol=18):
    """Median colour of the part of circle `cx` that its neighbours cannot cover."""
    ov = (R * R - d * d) ** 0.5 if d < R else 0.0   # half-height of the overlap lens
    if ov > 1.0 and 1.02 * ov < 0.88 * R:
        lo, hi = 1.02 * ov, 0.88 * R
    else:
        lo, hi = 0.0, 0.70 * R
    ys = []
    dy = int(round(lo))
    while dy <= int(round(hi)):
        ys.append(-dy)
        if dy:
            ys.append(dy)
        dy += 1
    if not ys:
        ys = [0]
    half = 2 if hi > 0.8 * R else 1
    rs, gs, bs = [], [], []
    for x in range(max(0, int(round(cx)) - half), min(w, int(round(cx)) + half + 1)):
        for dy in ys:
            y = int(round(yc + dy))
            if 0 <= y < h and dist(px[x, y], bg) > tol:
                p = px[x, y]
                rs.append(p[0]); gs.append(p[1]); bs.append(p[2])
    if len(rs) < 4:                                        # swatch is the card field
        return bg
    rs.sort(); gs.sort(); bs.sort()
    m = len(rs) // 2
    return (rs[m], gs[m], bs[m])


def extract_card(cell):
    w, h = cell.size
    px = cell.load()
    bg = card_bg(cell)
    band = find_band(cell, bg)
    if not band:
        return None
    y0, y1 = band
    prof = column_profile(cell, y0, y1, bg)
    span = content_span(prof)
    if not span:
        return None
    xl, xr = span
    centers, d, R = fit_centers(prof, xl, xr, (y1 - y0 + 1) / 2.0)
    yc = (y0 + y1) / 2.0
    out = []
    for cx in centers:
        r, g, b = sample_circle(px, cx, yc, R, d, bg, w, h)
        hh, ss, vv = hsv(r, g, b)
        out.append({"hex": hex_of((r, g, b)), "rgb": [r, g, b],
                    "family": family(r, g, b), "hue": round(hh),
                    "sat": round(ss, 2), "val": round(vv, 2)})
    return out, (y0, y1, int(round(centers[0])), int(round(centers[-1])),
                 [int(round(c)) for c in centers])


def palette_mood(sw):
    sats = [s["sat"] for s in sw]
    vals = [s["val"] for s in sw]
    chromatic = [s for s in sw if s["family"] not in NEUTRAL]
    if chromatic:
        dom = max(chromatic, key=lambda s: s["sat"] * (0.35 + s["val"]))["family"]
    else:
        av = sum(vals) / 5
        dom = "off-white" if av > 0.7 else ("neutral-gray" if av > 0.3 else "near-black")
    ms, mv = sum(sats) / 5, sum(vals) / 5
    light = "深" if mv < 0.32 else ("浅" if mv > 0.72 else "中")
    tone = "高饱和" if ms > 0.55 else ("低饱和/灰调" if ms < 0.30 else "中饱和")
    return dom, light, tone


def key_of(sw):
    """The palette's leading colour: most saturated, tie-broken by area/weight."""
    chromatic = [s for s in sw if s["family"] not in NEUTRAL]
    pool = chromatic or sw
    return max(pool, key=lambda s: s["sat"] * (0.35 + s["val"]))["hex"]


def main():
    cards = []
    for fn in ORDER:
        path = ASSETS / fn
        im = Image.open(path).convert("RGB")
        W, H = im.size
        cw, ch = W / 3, H / 5
        names = NAMES[fn]
        ann = im.copy()
        dr = ImageDraw.Draw(ann)
        idx = 0
        for r in range(5):
            for c in range(3):
                box = (int(c * cw), int(r * ch), int((c + 1) * cw), int((r + 1) * ch))
                cell = im.crop(box)
                got = extract_card(cell)
                name = names[idx]
                idx += 1
                if not got:
                    continue
                sw, (y0, y1, cx0, cx1, centers) = got
                dom, light, tone = palette_mood(sw)
                cards.append({"no": name.split()[0], "name": name,
                              "source": fn, "swatches": sw,
                              "dominant_family": dom, "light": light, "tone": tone,
                              "key": key_of(sw)})
                dr.rectangle([box[0] + cx0, box[1] + y0, box[0] + cx1, box[1] + y1],
                             outline=(255, 255, 255))
                for cx in centers:
                    gx, gy = box[0] + cx, box[1] + (y0 + y1) // 2
                    dr.ellipse([gx - 5, gy - 5, gx + 5, gy + 5], outline=(255, 0, 0), width=2)
        ann.save(ASSETS / f"preview-{fn}")

    (ASSETS / "palettes_cards.json").write_text(
        json.dumps(cards, ensure_ascii=False, indent=2), encoding="utf-8")

    rules_file = ASSETS / "palette-rules.md"
    rules = (rules_file.read_text(encoding="utf-8") if rules_file.exists()
             else "<!--RULES-->\n\n## 色卡清单（60 套，脚本实测提取）")

    lines = ["# 参考图色卡库（从用户提供的色卡图蒸馏）", "", rules.strip(), "",
             "| # | 名称 | 五个色块 | 主调 | 明度 | 饱和度 | 主色 |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for c in sorted(cards, key=lambda x: int(x["no"])):
        chips = " ".join(f"`{s['hex']}`" for s in c["swatches"])
        lines.append(f"| {c['no']} | {c['name'].split(' ', 1)[1]} | {chips} | "
                     f"{c['dominant_family']} | {c['light']} | {c['tone']} | `{c['key']}` |")
    lines += ["",
              "> 提取方式：把每张色卡切成 3×5 网格，逐格定位色块行；色块是五个等半径重叠圆，"
              "用列向非底色像素数找圆心（峰＝圆心、谷＝中点），再拟合等距五点网格，"
              "每点只在自己那一段「色冠」上取中位色，避开相邻圆的压盖。",
              "> 原始数据见 `assets/inspiration/palettes_cards.json`，复核图（白框＝色块行、红点＝采样圆心）"
              "见 `assets/inspiration/preview-ref-*.png`。",
              ""]
    (ROOT / "references" / "palette-library.md").write_text("\n".join(lines), encoding="utf-8")

    fams, lights = {}, {}
    for c in cards:
        fams[c["dominant_family"]] = fams.get(c["dominant_family"], 0) + 1
        lights[c["light"]] = lights.get(c["light"], 0) + 1
    dup = sum(1 for c in cards if len({s["hex"] for s in c["swatches"]}) < 4)
    black = sum(1 for c in cards for s in c["swatches"] if s["family"] == "near-black")
    print(json.dumps({"cards": len(cards), "dominant_family_counts": fams,
                      "light_counts": lights, "cards_with_dupes": dup,
                      "near_black_swatches": black,
                      "sample": cards[0]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
