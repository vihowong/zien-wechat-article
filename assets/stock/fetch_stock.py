#!/usr/bin/env python3
"""Fetch the curated ZIEN stock-photo set, verify it, and write the licence manifest.

Source policy
-------------
  PEXELS LICENSE   free for commercial use, no attribution required. No share-alike.
                   -> primary source for modern business / urban imagery.
  CC0 / PDM        public-domain dedication: no attribution, no share-alike.
                   -> primary source for Hong Kong landmarks (via Wikimedia/Openverse).
  BANNED           CC BY-SA (share-alike would contaminate brand assets),
                   CC BY-NC (no commercial), CC BY-ND (no derivatives).

Why CC BY-SA is banned even though it is "free": a cover built by recolouring a photo
and laying brand text over it is an *adaptation*, so the resulting cover would have to
be released under CC BY-SA. That is incompatible with a company's brand assets.

Candidates land in a scratch directory OUTSIDE the repo; only the images that survive
analysis are copied into assets/stock/img/.
"""
import json
import urllib.request
from pathlib import Path

from PIL import Image

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
HERE = Path(__file__).resolve().parent
RAW = Path(r"F:\deepseek 测试\_stock_raw")
RAW.mkdir(parents=True, exist_ok=True)

PEXELS_LIC = "Pexels License (free commercial use, no attribution required)"
CC0_LIC = "CC0 / Public Domain (no attribution, no share-alike)"


def px(pid):
    return (f"https://images.pexels.com/photos/{pid}/pexels-photo-{pid}.jpeg"
            "?auto=compress&cs=tinysrgb&w=1800")


# slug, role, licence, credit, list of URLs to try in order
SET = [
    # ---- 香港城市与地标 -------------------------------------------------
    ("hk-skyline-dusk", "公司注册 / 通用封面", PEXELS_LIC, "Pexels", [px(27228741)]),
    ("hk-victoria-harbour", "品牌气质 / 通栏", PEXELS_LIC, "Pexels", [px(16895144)]),
    ("hk-kowloon-skyline", "强题深底 / 风险与税制", PEXELS_LIC, "Pexels", [px(37202910)]),
    ("hk-skyline-night", "深底封面 / 夜景", PEXELS_LIC, "Pexels", [px(36606754)]),
    ("hk-street-cityscape", "通用配图 / 城市", PEXELS_LIC, "Pexels", [px(31310125)]),
    ("hk-central-street", "银行开户 / 中环", PEXELS_LIC, "Pexels", [px(37815942)]),
    ("hk-tram-street", "城市生活 / 通栏", PEXELS_LIC, "Pexels", [px(37815922)]),
    ("star-ferry", "品牌气质 / 维港", PEXELS_LIC, "Pexels", [px(33297390)]),
    ("icc-harbour", "跨境商务 / 地标", CC0_LIC, "Wikimedia Commons (CC0)",
     ["https://upload.wikimedia.org/wikipedia/commons/5/51/"
      "International_Commerce_Centre_on_Victoria_Harbour.jpg"]),
    ("busy-harbour", "深底 / 维港", CC0_LIC, "Wikimedia Commons (CC0)",
     ["https://upload.wikimedia.org/wikipedia/commons/3/3c/"
      "Busy_harbour_Hong_Kong._%2814143972495%29.jpg"]),
    # ---- 物流与贸易 -----------------------------------------------------
    ("port-cranes", "物流与贸易 / 码头", PEXELS_LIC, "Pexels", [px(38424255)]),
    ("port-lively", "物流与贸易 / 码头", PEXELS_LIC, "Pexels", [px(31244440)]),
    ("crane-loading", "物流与贸易 / 装柜", PEXELS_LIC, "Pexels", [px(28438281)]),
    ("cargo-plane", "国际往来 / 空运", PEXELS_LIC, "Pexels", [px(33805265)]),
    ("cargolux", "国际往来 / 货运航空", PEXELS_LIC, "Pexels", [px(33902229)]),
    # ---- 机场与出行 -----------------------------------------------------
    ("hkia-checkin", "跨境出行 / 机场", PEXELS_LIC, "Pexels", [px(37335356)]),
    ("hkia-roof", "商务出行 / 机场建筑", PEXELS_LIC, "Pexels", [px(38347862)]),
    ("hkia-arrival", "商务出行 / 机场", CC0_LIC, "Wikimedia Commons (CC0)",
     ["https://upload.wikimedia.org/wikipedia/commons/d/de/"
      "HK_%E8%B5%A4%E9%B1%B2%E8%A7%92_Chek_Lap_Kok_%E9%A6%99%E6%B8%AF%E5%9C%8B%E9%9A%9B"
      "%E6%A9%9F%E5%A0%B4_Hong_Kong_International_Airport_Terminal_%E5%88%B0%E6%B8%AF"
      "%E8%B7%AF%E5%BE%91_arrival_zone_January_2025_R12S_02.jpg"]),
    ("travel-map", "跨境出行 / 地图", PEXELS_LIC, "Pexels", [px(7662165)]),
    # ---- 商务与办公 -----------------------------------------------------
    ("meeting-agreement", "咨询服务 / 会谈", PEXELS_LIC, "Pexels", [px(6147028)]),
    ("hiring-meeting", "咨询服务 / 洽谈", PEXELS_LIC, "Pexels", [px(5439373)]),
    ("business-people", "团队 / 商务人士", PEXELS_LIC, "Pexels", [px(7414275)]),
    ("office-supplies", "通用配图 / 办公", PEXELS_LIC, "Pexels", [px(5208354)]),
    ("ballpens-notebook", "公司文件 / 文具", PEXELS_LIC, "Pexels", [px(7657385)]),
    ("finance-district", "银行金融 / 金融区", PEXELS_LIC, "Pexels", [px(36685872)]),
    ("hsbc-building", "银行开户 / 银行建筑", PEXELS_LIC, "Pexels", [px(38351398)]),
    ("skyscrapers-up", "封面竖构图 / 仰视", PEXELS_LIC, "Pexels", [px(9602807)]),
    ("highrise-up", "封面 / 仰视高楼", PEXELS_LIC, "Pexels", [px(8758152)]),
]


def fetch(urls, dest):
    last = "no url"
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": UA, "Accept": "image/*"})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            if len(data) < 30000:
                last = f"too small ({len(data)}B)"
                continue
            dest.write_bytes(data)
            return True, len(data)
        except Exception as e:
            last = f"{type(e).__name__}: {str(e)[:70]}"
    return False, last


def main():
    rows = []
    for slug, role, lic, credit, urls in SET:
        dest = RAW / f"{slug}.jpg"
        ok, info = fetch(urls, dest)
        if not ok:
            print(f"[{slug:22s}] FETCH FAIL  {info}")
            rows.append({"slug": slug, "role": role, "license": lic,
                         "credit": credit, "ok": False, "error": str(info)})
            continue
        try:
            im = Image.open(dest)
            w, h = im.size
            im.verify()
        except Exception as e:
            print(f"[{slug:22s}] NOT AN IMAGE  {e}")
            rows.append({"slug": slug, "role": role, "license": lic,
                         "credit": credit, "ok": False, "error": "corrupt"})
            continue
        good = w >= 1400
        print(f"[{slug:22s}] {w}x{h} r={w/h:.2f} {info//1024:5d}KB  "
              f"{'OK' if good else 'TOO SMALL'}  {role}")
        rows.append({"slug": slug, "role": role, "license": lic, "credit": credit,
                     "url": urls[0], "file": dest.name, "width": w, "height": h,
                     "ratio": round(w / h, 2), "bytes": info, "ok": good})

    (HERE / "fetched.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                                       encoding="utf-8")
    good = [r for r in rows if r.get("ok")]
    print(f"\n{len(good)}/{len(rows)} usable (>=1400px) -> {RAW}")


if __name__ == "__main__":
    main()
