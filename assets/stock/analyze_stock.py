#!/usr/bin/env python3
"""Measure every stock photo so text placement is decided by data, not by eye.

For each image this computes, per candidate text zone:

  * mean / std of relative luminance           -> how calm the zone is
  * edge density (mean |grad| )                -> how busy the zone is
  * WCAG contrast for white text and for ink   -> can type live there at all
  * the scrim alpha a brand base tone needs    -> to lift contrast to 4.5:1

It then picks the calmer horizontal half as the type side, decides ink colour,
and matches the photo against the 60 palette cards so the base tone is *related*
to the picture rather than arbitrary.

Outputs
  assets/stock/manifest.json    machine-readable record + licence + measurements
  assets/stock/CREDITS.md       human-readable licence table
  assets/stock/img/*.jpg        the exported, web-sized finals
  assets/stock/contact-sheet.png  one-page overview of the whole set
"""
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RAW = Path(r"F:\deepseek 测试\_stock_raw")
IMG = HERE / "img"
IMG.mkdir(parents=True, exist_ok=True)
MAXW, QUALITY = 1400, 80
AW = 200                      # analysis working width


# ---------------------------------------------------------------- colour maths
def srgb_to_lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rel_luma(rgb):
    r, g, b = (srgb_to_lin(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(rgb1, rgb2):
    l1, l2 = rel_luma(rgb1), rel_luma(rgb2)
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def blend(base, photo, alpha):
    return tuple(int(round(alpha * b + (1 - alpha) * p)) for b, p in zip(base, photo))


def hexof(c):
    return "#%02X%02X%02X" % tuple(int(round(v)) for v in c)


def dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


# ---------------------------------------------------------------- zone analysis
ZONES = {                      # name -> (x0f, y0f, x1f, y1f) as fractions
    "left":        (0.00, 0.00, 0.50, 1.00),
    "right":       (0.50, 0.00, 1.00, 1.00),
    "top":         (0.00, 0.00, 1.00, 0.40),
    "bottom":      (0.00, 0.60, 1.00, 1.00),
    "left-upper":  (0.00, 0.00, 0.55, 0.55),
    "left-lower":  (0.00, 0.45, 0.55, 1.00),
    "right-upper": (0.45, 0.00, 1.00, 0.55),
    "right-lower": (0.45, 0.45, 1.00, 1.00),
    "centre":      (0.25, 0.30, 0.75, 0.70),
}


def zone_stats(px, w, h, box):
    x0, y0, x1, y1 = (int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h))
    x1, y1 = max(x1, x0 + 2), max(y1, y0 + 2)
    lum, edges, n, en = [], 0.0, 0, 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, g, b = px[x, y]
            lum.append(0.2126 * r + 0.7152 * g + 0.0722 * b)
            n += 1
            if x + 1 < x1 and y + 1 < y1:
                r2, g2, b2 = px[x + 1, y + 1]
                edges += (abs(r - r2) + abs(g - g2) + abs(b - b2)) / 3.0
                en += 1
    mean = sum(lum) / n
    var = sum((v - mean) ** 2 for v in lum) / n
    return {"mean_luma": round(mean, 1),
            "std_luma": round(var ** 0.5, 1),
            "edge_density": round(edges / max(1, en), 1)}


def dominant_colours(im, k=4):
    small = im.resize((80, max(1, int(80 * im.size[1] / im.size[0]))))
    q = small.quantize(colors=k, method=Image.Quantize.MEDIANCUT).convert("RGB")
    counts = {c: n for n, c in (q.getcolors(maxcolors=1 << 20) or [])}
    tot = sum(counts.values())
    out = [{"hex": hexof(c), "rgb": list(c), "share": round(n / tot, 3)}
           for c, n in sorted(counts.items(), key=lambda kv: -kv[1])]
    return out


def load_cards():
    p = HERE.parent / "inspiration" / "palettes_cards.json"
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8"))


def match_cards(dom, cards, topn=3):
    """Which palette card's five swatches best explain this photo's colours?"""
    scored = []
    for c in cards:
        sw = [s["rgb"] for s in c["swatches"]]
        total = 0.0
        for d in dom:
            best = min(dist(d["rgb"], s) for s in sw)
            total += best * d["share"]
        scored.append((round(total, 1), c["no"], c["name"].split(" ", 1)[1], c["key"],
                       [s["hex"] for s in c["swatches"]]))
    scored.sort()
    return [{"no": s[1], "name": s[2], "key": s[3], "swatches": s[4], "cost": s[0]}
            for s in scored[:topn]]


def recommend(zones):
    """Pick the type side, ink colour and scrim from the measurements."""
    def calm(z):
        s = zones[z]
        return s["edge_density"] * 1.0 + s["std_luma"] * 0.55

    side = "left" if calm("left") <= calm("right") else "right"
    # prefer an upper/lower quadrant inside that side, matching a Z reading path
    quads = [f"{side}-upper", f"{side}-lower"]
    quad = min(quads, key=calm)
    z = zones[quad]
    cw = contrast((255, 255, 255), tuple([z["mean_luma"]] * 3))
    ck = contrast((26, 26, 26), tuple([z["mean_luma"]] * 3))
    ink = "white" if cw >= ck else "dark"
    raw = cw if ink == "white" else ck
    # the base tone a cover would scrim with; #192B36 is the sample card colour
    base = (25, 43, 54)
    need = None
    for a in range(0, 101, 2):
        eff = blend(base, tuple([z["mean_luma"]] * 3), a / 100.0)
        c = contrast((255, 255, 255) if ink == "white" else (26, 26, 26), eff)
        if c >= 4.5:
            need = a
            break
    return {"text_side": side, "text_quadrant": quad,
            "contrast_white": round(cw, 2), "contrast_ink": round(ck, 2),
            "ink": ink, "contrast_raw": round(raw, 2),
            "scrim_alpha_needed": None if raw >= 4.5 else (need if need is not None else ">100")}


def main():
    cards = load_cards()
    rows = []
    for p in sorted(RAW.glob("*.jpg")):
        slug = p.stem
        im = Image.open(p).convert("RGB")
        W, H = im.size
        small = im.resize((AW, max(2, int(AW * H / W))))
        w, h = small.size
        px = small.load()

        zones = {k: zone_stats(px, w, h, b) for k, b in ZONES.items()}
        dom = dominant_colours(im)
        rec = recommend(zones)
        rows.append({
            "slug": slug, "src_size": [W, H], "ratio": round(W / H, 2),
            "orientation": "landscape" if W / H > 1.15 else ("portrait" if W / H < 0.87 else "square"),
            "dominant": dom,
            "zones": zones,
            "recommend": rec,
            "card_matches": match_cards(dom, cards),
        })

    # ---- export finals at web size -----------------------------------------
    for r in rows:
        src = RAW / f"{r['slug']}.jpg"
        im = Image.open(src).convert("RGB")
        W, H = im.size
        if W > MAXW:
            im = im.resize((MAXW, max(1, int(MAXW * H / W))), Image.LANCZOS)
        out = IMG / f"{r['slug']}.jpg"
        im.save(out, "JPEG", quality=QUALITY, optimize=True, progressive=True)
        r["file"] = f"img/{r['slug']}.jpg"
        r["out_size"] = list(im.size)
        r["out_bytes"] = out.stat().st_size

    fetched = {}
    fp = HERE / "fetched.json"
    if fp.exists():
        for f in json.loads(fp.read_text(encoding="utf-8")):
            fetched[f["slug"]] = f
    for r in rows:
        f = fetched.get(r["slug"], {})
        r["role"] = f.get("role", "")
        r["license"] = f.get("license", "")
        r["credit"] = f.get("credit", "")
        r["source_url"] = f.get("url", "")

    rows.sort(key=lambda r: r["slug"])
    (HERE / "manifest.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                                        encoding="utf-8")

    # ---- licence table ------------------------------------------------------
    L = ["# 素材授权清单（assets/stock）", "",
         "本目录下所有图片都是**可商用**的，按授权分两类：", "",
         "| 授权 | 含义 | 需要署名 | 传染性 |", "| --- | --- | --- | --- |",
         "| **Pexels License** | 免费商用、可修改 | 不需要 | 无 |",
         "| **CC0 / Public Domain** | 公有领域奉献 | 不需要 | 无 |", "",
         "**已排除的授权**：CC BY-SA（传染性——在照片上叠字改色属于演绎作品，"
         "封面会被要求以 CC BY-SA 发布，与品牌资产冲突）、CC BY-NC（禁商用）、"
         "CC BY-ND（禁演绎）。", "",
         "| 文件 | 用途 | 授权 | 来源 | 尺寸 |", "| --- | --- | --- | --- | --- |"]
    for r in rows:
        L.append(f"| `{r['file']}` | {r['role']} | {r['license']} | {r['credit']} | "
                 f"{r['out_size'][0]}×{r['out_size'][1]} |")
    L += ["", "> 抓取脚本 `harvest_stock.py`（检索）与 `fetch_stock.py`（下载）；",
          "> 客观测量见 `analyze_stock.py` 与 `manifest.json`；",
          "> 一比一总览见 `contact-sheet.png`。", ""]
    (HERE / "CREDITS.md").write_text("\n".join(L), encoding="utf-8")

    # ---- contact sheet ------------------------------------------------------
    cols, tw, th = 5, 300, 190
    rows_n = (len(rows) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows_n * (th + 34) + 10), (17, 17, 19))
    dr = ImageDraw.Draw(sheet)
    for i, r in enumerate(rows):
        cx, cy = (i % cols) * tw, (i // cols) * (th + 34)
        t = Image.open(IMG / f"{r['slug']}.jpg").convert("RGB")
        t.thumbnail((tw - 8, th - 8), Image.LANCZOS)
        sheet.paste(t, (cx + 4, cy + 4))
        side = r["recommend"]["text_side"]
        bx = cx + 4 if side == "left" else cx + 4 + (tw - 8) // 2
        dr.rectangle([bx, cy + 4, bx + (tw - 8) // 2 - 1, cy + th - 4],
                     outline=(232, 217, 27), width=2)
        dr.text((cx + 6, cy + th + 2),
                f"{r['slug']}  {r['out_size'][0]}x{r['out_size'][1]}", fill=(240, 240, 240))
        dr.text((cx + 6, cy + th + 16),
                f"type:{side} ink:{r['recommend']['ink']} "
                f"c={r['recommend']['contrast_raw']} scrim>={r['recommend']['scrim_alpha_needed']}",
                fill=(150, 200, 255))
    sheet.save(HERE / "contact-sheet.png", optimize=True)

    # ---- console summary ----------------------------------------------------
    print(f"{'slug':22s} {'size':11s} {'orient':9s} {'type':6s} {'ink':6s} "
          f"{'c_raw':6s} {'scrim':6s} top-card")
    for r in rows:
        rec, m = r["recommend"], r["card_matches"][0]
        print(f"{r['slug']:22s} {str(r['out_size'][0])+'x'+str(r['out_size'][1]):11s} "
              f"{r['orientation']:9s} {rec['text_side']:6s} {rec['ink']:6s} "
              f"{rec['contrast_raw']:<6} {str(rec['scrim_alpha_needed']):6s} "
              f"#{m['no']} {m['name'][:18]} ({m['cost']})")
    tot = sum(r["out_bytes"] for r in rows)
    print(f"\n{len(rows)} images, {tot/1024/1024:.2f} MB total in assets/stock/img/")


if __name__ == "__main__":
    main()
