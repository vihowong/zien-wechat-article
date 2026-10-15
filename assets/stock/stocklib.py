#!/usr/bin/env python3
"""Shared helpers for the ZIEN stock-photo system.

Four scripts sit on top of this module:

  fetch_stock.py     curated hand-picked list (Pexels CDN ids + Commons titles)
  expand_stock.py    on-demand expansion: search Openverse for ANY topic
  analyze_stock.py   measure every image, write manifest / credits / contact sheet
  pick_stock.py      pick a fresh, non-repeating set for one issue

Invariants enforced here
  * licence policy  -- only Pexels License and CC0/PDM; share-alike and NC banned
  * perceptual hash -- every accepted image gets a 64-bit dHash; near-duplicates
                       (Hamming distance <= DUP_TOL) are never added twice
"""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

# --------------------------------------------------------------------- paths
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent                 # the skill root
IMG = HERE / "img"
SOURCES = HERE / "sources.json"
MANIFEST = HERE / "manifest.json"
USAGE = HERE / "usage.json"
PAIRINGS = HERE.parent / "inspiration" / "pairings.json"         # 43 组撞色配对（本版色彩体系）

# ------------------------------------------------------------ export settings
MAXW = 1400
QUALITY = 79

# --------------------------------------------------------------- licence rules
PEXELS_LIC = "Pexels License"
CC0_LIC = "CC0"
OK_LICENCES = ("cc0", "pdm", "by")        # Openverse licence codes we accept
BANNED_NOTE = ("CC BY-SA / NC / ND are rejected: a cover with overlaid text and "
               "recolouring is an adaptation, so share-alike would force the brand "
               "cover itself to be released under CC BY-SA.")

# -------------------------------------------------------------- dedupe tuning
DUP_TOL = 6          # Hamming distance on a 64-bit dHash that counts as "same photo"

UA = ("ZIEN-Wechat-Article-Skill/1.6 "
      "(https://github.com/vihowong/zien-wechat-article) "
      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


# ------------------------------------------------------------------ colour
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


# ------------------------------------------------------- perceptual hashing
def dhash(path, hash_size=9):
    """64-bit difference hash. Robust to resize / re-compress / minor crop."""
    im = Image.open(path).convert("L").resize((hash_size, hash_size - 1), Image.LANCZOS)
    px = list(im.getdata())
    bits = 0
    k = 0
    for row in range(hash_size - 1):
        base = row * hash_size
        for col in range(hash_size - 1):
            if px[base + col] < px[base + col + 1]:
                bits |= 1 << k
            k += 1
    return bits


def hamming(a, b):
    return bin(a ^ b).count("1")


def load_hashes(exclude=None):
    """[(slug, dhash)] for everything already in the library."""
    out = []
    for p in sorted(IMG.glob("*.jpg")):
        if exclude and p.stem == exclude:
            continue
        try:
            out.append((p.stem, dhash(p)))
        except Exception:
            pass
    return out


def is_duplicate(h, known, tol=DUP_TOL):
    for slug, kh in known:
        if hamming(h, kh) <= tol:
            return slug
    return None


# ------------------------------------------------------------------ sources
def load_sources():
    if SOURCES.exists():
        return json.loads(SOURCES.read_text(encoding="utf-8"))
    # migrate the first hand-picked batch
    src = {}
    legacy = HERE / "fetched.json"
    if legacy.exists():
        for r in json.loads(legacy.read_text(encoding="utf-8")):
            if r.get("ok"):
                src[r["slug"]] = {"role": r.get("role", ""),
                                  "license": r.get("license", ""),
                                  "credit": r.get("credit", ""),
                                  "source_url": r.get("url", ""),
                                  "origin": "curated"}
        SOURCES.write_text(json.dumps(src, ensure_ascii=False, indent=2), encoding="utf-8")
    return src


def save_sources(src):
    SOURCES.write_text(json.dumps(src, ensure_ascii=False, indent=2), encoding="utf-8")


# ------------------------------------------------------------------ network
def http_json(url, timeout=45, tries=5):
    """GET + JSON, with backoff tuned to Openverse's anonymous limits.

    Measured behaviour (2026-10):
      * page_size > 20 -> HTTP 401 {"detail":"page_size may not exceed 20 ..."}
      * more than ~20 calls in a burst -> HTTP 429, served as a Cloudflare HTML
        challenge page rather than JSON, so the body must not be parsed blindly.
    """
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                       "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
            return json.loads(raw)
        except urllib.error.HTTPError as e:
            last = e
            wait = 45 if e.code == 429 else (8 if e.code == 401 else 3 + 4 * i)
            print(f"      .. HTTP {e.code}, waiting {wait}s")
            time.sleep(wait)
        except Exception as e:
            last = e
            time.sleep(3 + 4 * i)
    raise last


def http_bytes(url, timeout=120, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                       "Accept": "image/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 + 3 * i)


def isorepublic_search(query, pages=2, want=24):
    """ISO Republic -- CC0 (verified on /license/), originals around 2000px.

    The best source found for this skill: no attribution, no share-alike, and
    high enough resolution to use as a full-bleed cover. It is a WordPress site,
    so search is a plain `?s=` query and page 2+ is `/page/N/?s=`.

    WordPress serves `name-WxH.jpg` thumbnails; the original is the same path with
    the size suffix stripped (verified: 450x300 thumbnail -> 2067x1379 original).

    Its search is loose -- `warehouse` also returns an ice-cream sign -- so results
    are gated on the query keywords actually appearing in the file slug.
    """
    kws = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if len(w) > 2]
    # WordPress search here is a strict AND: "hong kong skyline" returns nothing
    # while "hong kong" returns six. So fall back to progressively shorter queries.
    variants = []
    if len(kws) > 2:
        variants.append(" ".join(kws[:2]))
    if len(kws) > 1:
        variants.append(max(kws, key=len))
    variants.append(query)
    out, seen = [], set()
    for q in variants:
        if len(out) >= want:
            break
        for page in range(1, max(1, pages) + 1):
            base = "https://isorepublic.com/"
            if page > 1:
                base += f"page/{page}/"
            url = base + "?s=" + urllib.parse.quote(q)
            try:
                html = http_bytes(url, timeout=45).decode("utf-8", "ignore")
            except Exception:
                break
            thumbs = re.findall(
                r"https://isorepublic\.com/wp-content/uploads/[^\"'\s]+?-\d{2,4}x\d{2,4}\."
                r"(?:jpg|jpeg|png)", html)
            for t in dict.fromkeys(thumbs):
                full = re.sub(r"-\d{2,4}x\d{2,4}(\.(?:jpg|jpeg|png))$", r"\1", t)
                if full in seen:
                    continue
                seen.add(full)
                slug = full.rsplit("/", 1)[-1].rsplit(".", 1)[0].lower()
                if kws and not any(k in slug for k in kws):
                    continue
                out.append({"title": slug.replace("-", " ")[:70],
                            "creator": "ISO Republic", "license": "cc0",
                            "license_version": "1.0", "source": "ISO Republic",
                            "foreign_landing_url": "https://isorepublic.com/",
                            "url": full, "width": 2000, "height": 1333,
                            "ratio": 1.5})
            if len(out) >= want:
                break
    return out[:want]


def openverse(query, page_size=20, min_w=1024):
    """Licence-filtered search across Flickr / Wikimedia / WordPress and others.

    Two measured gotchas:

    * `size=` / `extension=` filters drop most usable frames (the same query returns
      0 with `size=large` and 12+ without it), so filter locally instead.
    * Most hits are capped at **1024px on the long edge** -- that is Flickr's and
      Wikimedia's standard "large" derivative, not the original. Only Commons
      originals come back at 4000px+. So the default floor is 1024, and images are
      tagged `cover_ok` / `content_ok` rather than thrown away:

          1024px  ->  fine for a content image (1080 wide, photo occupies part of it)
          >=1280px ->  safe for a 1276-wide cover without upscaling
    """
    url = ("https://api.openverse.org/v1/images/?q=" + urllib.parse.quote(query)
           + "&license=" + ",".join(OK_LICENCES)
           + "&mature=false&page_size=" + str(page_size))
    j = http_json(url)
    out = []
    for it in j.get("results", []):
        w, h = it.get("width") or 0, it.get("height") or 0
        lic = (it.get("license") or "").lower()
        if lic not in OK_LICENCES or w < min_w or not h:
            continue
        ratio = w / h
        if not (0.55 <= ratio <= 2.70):
            continue
        url_i = it.get("url") or ""
        if not url_i:
            continue
        out.append({"title": (it.get("title") or "")[:70],
                    "creator": (it.get("creator") or "")[:60],
                    "license": lic,
                    "license_version": it.get("license_version") or "",
                    "source": it.get("source") or "",
                    "foreign_landing_url": it.get("foreign_landing_url") or "",
                    "url": url_i, "width": w, "height": h,
                    "ratio": round(ratio, 2)})
    tier = {"cc0": 0, "pdm": 0, "by": 1}
    out.sort(key=lambda c: (tier.get(c["license"], 9), -c["width"]))
    return out


# ------------------------------------------------------------ save an image
def save_final(data, slug):
    """Write bytes to img/<slug>.jpg, downsized and re-encoded. Returns (w, h, bytes)."""
    tmp = HERE / "_incoming.tmp"
    tmp.write_bytes(data)
    im = Image.open(tmp)
    im.verify()
    im = Image.open(tmp).convert("RGB")
    W, H = im.size
    if W > MAXW:
        im = im.resize((MAXW, max(1, int(MAXW * H / W))), Image.LANCZOS)
    out = IMG / f"{slug}.jpg"
    im.save(out, "JPEG", quality=QUALITY, optimize=True, progressive=True)
    tmp.unlink(missing_ok=True)
    return im.size[0], im.size[1], out.stat().st_size


# ------------------------------------------------------------- measurement
ZONES = {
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
AW = 200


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
    return {"mean_luma": round(mean, 1), "std_luma": round(var ** 0.5, 1),
            "edge_density": round(edges / max(1, en), 1)}


def dominant_colours(im, k=4):
    small = im.resize((80, max(1, int(80 * im.size[1] / im.size[0]))))
    q = small.quantize(colors=k, method=Image.Quantize.MEDIANCUT).convert("RGB")
    counts = {c: n for n, c in (q.getcolors(maxcolors=1 << 20) or [])}
    tot = sum(counts.values())
    return [{"hex": hexof(c), "rgb": list(c), "share": round(n / tot, 3)}
            for c, n in sorted(counts.items(), key=lambda kv: -kv[1])]


def recommend(zones, base=(25, 43, 54)):
    def calm(z):
        s = zones[z]
        return s["edge_density"] + s["std_luma"] * 0.55
    side = "left" if calm("left") <= calm("right") else "right"
    quad = min([f"{side}-upper", f"{side}-lower"], key=calm)
    z = zones[quad]
    cw = contrast((255, 255, 255), (z["mean_luma"],) * 3)
    ck = contrast((26, 26, 26), (z["mean_luma"],) * 3)
    ink = "white" if cw >= ck else "dark"
    raw = cw if ink == "white" else ck
    need = None
    for a in range(0, 101, 2):
        eff = blend(base, (z["mean_luma"],) * 3, a / 100.0)
        if contrast((255, 255, 255) if ink == "white" else (26, 26, 26), eff) >= 4.5:
            need = a
            break
    return {"text_side": side, "text_quadrant": quad,
            "contrast_white": round(cw, 2), "contrast_ink": round(ck, 2),
            "ink": ink, "contrast_raw": round(raw, 2),
            "scrim_alpha_needed": None if raw >= 4.5 else (need if need is not None else ">100")}


def analyze_image(path):
    im = Image.open(path).convert("RGB")
    W, H = im.size
    small = im.resize((AW, max(2, int(AW * H / W))))
    w, h = small.size
    px = small.load()
    zones = {k: zone_stats(px, w, h, b) for k, b in ZONES.items()}
    dom = dominant_colours(im)
    return {"src_size": [W, H], "ratio": round(W / H, 2),
            "orientation": "landscape" if W / H > 1.15 else ("portrait" if W / H < 0.87 else "square"),
            "dominant": dom, "zones": zones, "recommend": recommend(zones)}


def load_pairings():
    """The 43 curated clash pairings (see references/pairing-library.md).

    Replaces the old 60-card palette. Each entry already IS a colour scheme:
    B (`base`) is the field colour, A (`main`) is the accent, and the harmony
    metrics were measured from the source cards.
    """
    if not PAIRINGS.exists():
        return []
    raw = json.loads(PAIRINGS.read_text(encoding="utf-8"))
    out = []
    for i, r in enumerate(raw, 1):
        cs = r.get("colors") or []
        if len(cs) < 2:
            continue
        # 面积最大的两个；较暗的当底色、较亮的当主色（与 pairing-library 的表一致）
        a, b = cs[0], cs[1]
        if a["val"] < b["val"]:
            a, b = b, a
        out.append({
            "no": i,
            "series": r.get("series", ""),
            "slide": r.get("slide", ""),
            "main": a["hex"], "main_rgb": a["rgb"],
            "base": b["hex"], "base_rgb": b["rgb"],
            "kind": (r.get("harmony") or {}).get("kind", ""),
            "d_hue": (r.get("harmony") or {}).get("d_hue"),
            "d_val": (r.get("harmony") or {}).get("d_val"),
            "share": [a["share"], b["share"]],
            "all": [c["hex"] for c in cs],
        })
    return out


BRAND_YELLOW = (232, 217, 27)      # #E8D91B -- the one locked brand constant


def is_brand_yellow_family(rgb, tol=110):
    """True if a colour is close enough to the brand yellow to compete with it.

    A field colour in this family would fight the brand accent for attention, so
    such a colour is never offered as a background.
    """
    return dist(rgb, BRAND_YELLOW) < tol


def match_pairings(dom, pairings, topn=3, want_kind=None):
    """Which of the 43 pairings best explains this photo?

    Cost = how far the photo's dominant colours sit from the pairing's two
    colours, weighted by area. Lower is better, exactly like the old matcher --
    but the answer is now a ready-made scheme (field + accent) rather than a
    five-swatch ramp you still have to interpret.
    """
    scored = []
    for p in pairings:
        if is_brand_yellow_family(p["base_rgb"]) or is_brand_yellow_family(p["main_rgb"]):
            continue                      # cannot host the brand accent
        if want_kind and p["kind"] != want_kind:
            continue
        two = [p["main_rgb"], p["base_rgb"]]
        cost = sum(min(dist(d["rgb"], c) for c in two) * d["share"] for d in dom)
        scored.append((round(cost, 1), p))
    scored.sort(key=lambda t: t[0])
    out = []
    for cost, p in scored[:topn]:
        q = dict(p)
        q["cost"] = cost
        out.append(q)
    return out
