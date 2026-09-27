#!/usr/bin/env python3
"""抓取载恩商务公众号的文章语料（标题 / 封面 / 正文样式 / 配图清单）。

来源优先级：专辑(合集)接口 → 文章内的本号链接（往期推荐、正文内链）→ 递归扩展。
输出：<out>/corpus.json（逐篇指标）、<out>/articles/*.html（原始页面）、<out>/covers/*.jpg（封面）。

用法：
    python crawl_account.py --out ./corpus
    python crawl_account.py --out ./corpus --max-articles 60 --delay 1.5
    python crawl_account.py --out ./corpus --albums 1924127478055305217

注意：请保持 --delay ≥1s，这是对目标站点的基本礼貌；脚本对连续失败会自行停止。
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_article import collect, decls, lh_ratio, margin_bottom_px  # noqa: E402

from lxml import html as LH  # noqa: E402

BIZ = "MzI2OTkxMjYzMw=="
ALBUMS = ["1924127478055305217", "2864028926174642177"]
SEEDS = [
    "https://mp.weixin.qq.com/s/8lGi81f55RQI_Do_bqGg9Q",
    "https://mp.weixin.qq.com/s/qHdU2d1NxhNlAKU5YxTSHQ",
    "https://mp.weixin.qq.com/s/4BhUxIEMoyC-9zEkI68XeA",
]
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/125.0 Safari/537.36",
    "Referer": "https://mp.weixin.qq.com/",
}


def get(url, timeout=40, tries=3):
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as e:
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"fetch failed: {url} ({last})")


def canonical(mid, idx, sn, chksm=""):
    """必须带 chksm，否则微信会返回"当前环境异常"校验页。"""
    url = f"https://mp.weixin.qq.com/s?__biz={BIZ}&mid={mid}&idx={idx}&sn={sn}"
    if chksm:
        url += f"&chksm={chksm}"
    return url


def links_in(html_text):
    """页面里的本号文章链接 → {(mid, idx, sn): chksm}；顺带收集专辑 id。"""
    out, albums = {}, set()
    for m in re.finditer(
            r"mp\.weixin\.qq\.com/s\?[^\"'\\<>\s]{0,500}", html_text):
        seg = m.group(0)
        if "__biz=MzI2OTkxMjYzMw" not in seg:
            continue
        mid = re.search(r"mid=(\d+)", seg)
        idx = re.search(r"idx=(\d+)", seg)
        sn = re.search(r"sn=([0-9a-f]{16,})", seg)
        if mid and idx and sn:
            key = (mid.group(1), idx.group(1), sn.group(1))
            chk = re.search(r"chksm=([0-9a-f]{16,})", seg)
            out.setdefault(key, "")
            if chk and not out[key]:
                out[key] = chk.group(1)
    for m in re.finditer(r"album_id=(\d{10,})", html_text):
        albums.add(m.group(1))
    return out, albums


def album_list(album_id):
    """专辑接口分页，返回 [(mid, idx, sn, title, create_time, cover)]"""
    items, seen = [], set()
    begin_msgid, begin_itemidx = "0", "0"
    for _ in range(10):
        url = (f"https://mp.weixin.qq.com/mp/appmsgalbum?action=getalbum&__biz={BIZ}"
               f"&album_id={album_id}&count=20&begin_msgid={begin_msgid}&begin_itemidx={begin_itemidx}"
               f"&is_reverse=0&f=json")
        data = json.loads(get(url).decode("utf-8", "replace"))
        lst = (data.get("getalbum_resp") or {}).get("article_list") or []
        if not lst:
            break
        added = 0
        for it in lst:
            mid, idx = str(it.get("msgid")), str(it.get("itemidx"))
            sn = None
            raw_url = (it.get("url") or "").replace("&amp;", "&")
            msn = re.search(r"sn=([0-9a-f]{16,})", raw_url)
            mchk = re.search(r"chksm=([0-9a-f]{16,})", raw_url)
            if msn:
                sn = msn.group(1)
            key = (mid, idx, sn)
            if not sn or key in seen:
                continue
            seen.add(key)
            items.append({"mid": mid, "idx": idx, "sn": sn, "title": it.get("title", ""),
                          "ct": int(it.get("create_time") or 0),
                          "cover": it.get("cover_img_1_1", ""), "album": album_id,
                          "chksm": mchk.group(1) if mchk else ""})
            added += 1
        if added == 0:
            break
        begin_msgid, begin_itemidx = str(lst[-1].get("msgid")), str(lst[-1].get("itemidx"))
        time.sleep(1.0)
    return items


def parse_article(url, html_text):
    doc = LH.fromstring(html_text)

    def meta(pat, default=""):
        m = re.search(pat, html_text)
        return m.group(1) if m else default

    root = None
    try:
        root = doc.get_element_by_id("js_content")
    except KeyError:
        root = None

    rec = {
        "url": url,
        "title": meta(r'og:title" content="([^"]*)"') or meta(r"var msg_title = '([^']*)'"),
        "ct": int(meta(r'var ct = "(\d+)"', "0") or 0),
        "nick": meta(r'var nickname = htmlDecode\("([^"]*)"\)'),
        "author": meta(r'og:article:author" content="([^"]*)"') or meta(r'var author = "([^"]*)"'),
        "cover": meta(r"cdn_url: '([^']+)'").replace("&amp;", "&"),
        "cover_sq": meta(r"cdn_url_1_1: '([^']+)'").replace("&amp;", "&"),
        "summary": meta(r'og:description" content="([^"]*)"'),
        "album": "",
    }
    if root is None:
        rec["error"] = "no js_content"
        return rec

    runs = collect(root)
    total = sum(r["n"] for r in runs)
    from collections import Counter
    size_chars = Counter()
    for r in runs:
        size_chars[r["size"]] += r["n"]
    body = [r for r in runs if r["size"] >= 13]
    body_size = Counter()
    for r in body:
        body_size[r["size"]] += r["n"]

    imgs = []
    for img in root.iter("img"):
        if not isinstance(img.tag, str):
            continue
        ratio = img.get("data-ratio")
        try:
            ratio = round(1 / float(ratio), 2) if ratio else None
        except (TypeError, ValueError):
            ratio = None
        imgs.append({"src": (img.get("data-src") or img.get("src") or "").replace("&amp;", "&"),
                     "ratio": ratio, "type": img.get("data-type"),
                     "hard": bool(re.search(r"width:\s*\d+px", img.get("style") or ""))})

    gaps = Counter()
    for el in root.iter():
        if not isinstance(el.tag, str) or el.tag.lower() not in ("p", "section", "div"):
            continue
        text = re.sub(r"\s+", "", "".join(el.itertext()))
        if len(text) < 20 or el.xpath("ancestor::ul | ancestor::ol"):
            continue
        if re.search(r"免责声明|整理来源于网络|仅供参考|知识分享|如有侵权|及时联系删除"
                     r"|截图来源|数据来源|参考来源|往期", text):
            continue
        d = decls(el)
        v = margin_bottom_px(d.get("margin-bottom"), 17)
        if v is None:
            v = margin_bottom_px(d.get("margin"), 17)
        if v:
            gaps[v] += 1

    bad_lh = sum(r["n"] for r in runs
                 if r["size"] >= 15 and (lh_ratio(r["line-height"], r["size"]) or 9) < 1.5)
    ls = Counter(r["letter-spacing"].lower() for r in runs if r["n"] >= 20 and r.get("ls_inline"))
    paras = []
    for el in root.iter():
        if not isinstance(el.tag, str) or el.tag.lower() not in ("p", "section"):
            continue
        t = re.sub(r"\s+", " ", "".join(el.itertext())).strip()
        if len(t) >= 20 and not any(True for _ in el.iter("img")):
            paras.append(len(t))

    text_all = re.sub(r"\s+", "", "".join(root.itertext()))
    rec.update({
        "text_len": total,
        "font_size_chars": {f"{k:g}": v for k, v in size_chars.most_common()},
        "main_body_px": (body_size.most_common(1)[0][0] if body_size else None),
        "main_body_share": (round(body_size.most_common(1)[0][1] / sum(body_size.values()), 3)
                            if body_size else None),
        "gap_values": sorted(gaps.items()),
        "line_height_bad_share": round(bad_lh / total, 3) if total else None,
        "letter_spacing_values": ls.most_common(6),
        "images": imgs,
        "image_count": len(imgs),
        "image_ratios": Counter(str(i["ratio"]) for i in imgs).most_common(),
        "hardcoded_images": sum(1 for i in imgs if i["hard"]),
        "paragraph_count": len(paras),
        "avg_para_len": round(sum(paras) / len(paras), 1) if paras else 0,
        "max_para_len": max(paras) if paras else 0,
        "has_disclaimer": ("免责声明" in text_all) or ("整理来源于网络" in text_all),
        "has_past": "往期" in text_all,
        "past_count": len(re.findall(r"▶", text_all)),
        "has_profile": any(isinstance(e.tag, str) and e.tag.lower() == "mp-common-profile"
                           for e in root.iter()),
        "paste_fingerprint": html_text.count("mp-quote") + html_text.count("letter-spacing: 0.034em"),
        "disclaimer_sizes": sorted({r["size"] for r in runs if "免责声明" in r["text"]}),
    })
    return rec


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="抓取载恩商务公众号文章语料")
    ap.add_argument("--out", default="corpus")
    ap.add_argument("--biz", default=BIZ)
    ap.add_argument("--albums", default=",".join(ALBUMS))
    ap.add_argument("--seeds", default=",".join(SEEDS))
    ap.add_argument("--max-articles", type=int, default=90)
    ap.add_argument("--delay", type=float, default=1.2)
    ap.add_argument("--no-covers", action="store_true", help="不下载封面")
    args = ap.parse_args()

    out = Path(args.out).resolve()
    (out / "articles").mkdir(parents=True, exist_ok=True)
    (out / "covers").mkdir(parents=True, exist_ok=True)

    queue = {}          # (mid, idx, sn) -> {"chksm":…, "title":…}
    order = []
    slug_queue = []

    def push(mid, idx, sn, title="", chksm=""):
        key = (mid, idx, sn)
        if key not in queue:
            queue[key] = {"chksm": chksm, "title": title}
            order.append(key)
        elif chksm and not queue[key]["chksm"]:
            queue[key]["chksm"] = chksm

    print("① 读取专辑列表 …")
    album_meta, albums_todo, albums_done = {}, [a for a in args.albums.split(",") if a], set()
    while albums_todo:
        album = albums_todo.pop(0)
        if not album or album in albums_done:
            continue
        albums_done.add(album)
        try:
            items = album_list(album)
        except Exception as e:
            print(f"   专辑 {album} 读取失败：{e}")
            continue
        print(f"   专辑 {album}: {len(items)} 篇")
        for it in items:
            push(it["mid"], it["idx"], it["sn"], it["title"], it.get("chksm", ""))
            album_meta[(it["mid"], it["idx"], it["sn"])] = album

    for s in args.seeds.split(","):
        m = re.search(r"/s/([A-Za-z0-9_\-]+)", s)
        if m and m.group(1) not in slug_queue:
            slug_queue.append(m.group(1))     # slug 形式的种子

    print("② 逐篇抓取 …")
    records, seen = [], set()
    consecutive_fail = 0
    i = 0
    while (i < len(order) or slug_queue) and len(records) < args.max_articles:
        if i < len(order):
            key = order[i]
            i += 1
            mid, idx, sn = key
            info = queue[key]
            url = canonical(mid, idx, sn, info["chksm"])
        else:
            key = ("", "", "")
            mid, idx, sn = "", "", slug_queue.pop(0)
            url = f"https://mp.weixin.qq.com/s/{sn}"
        if url in seen:
            continue
        seen.add(url)
        try:
            raw = get(url)
        except Exception as e:
            consecutive_fail += 1
            print(f"   [{len(records)+1}] 失败 {url[:70]} ({e})")
            if consecutive_fail >= 5:
                print("   连续失败 5 次，停止抓取。")
                break
            continue
        consecutive_fail = 0
        text = raw.decode("utf-8", "replace")
        # 只保留本号文章
        nick = re.search(r'var nickname = htmlDecode\("([^"]*)"\)', text)
        if nick and nick.group(1) not in ("载恩商务",):
            print(f"   [{len(records)+1}] 跳过其他账号：{nick.group(1)}")
            continue

        slug = mid or sn
        Path(out / "articles" / f"{slug}_{idx or '1'}.html").write_text(text, encoding="utf-8")

        rec = parse_article(url, text)
        rec["album"] = album_meta.get(key, "")
        if not rec.get("url"):
            rec["url"] = url
        # 递归发现更多本号文章
        found, more_albums = links_in(text)
        for (m2, i2, s2), chk in found.items():
            push(m2, i2, s2, "", chk)
        for alb in more_albums:
            if alb not in albums_done:
                albums_todo.append(alb)
        # 页内 slug 链接（部分往期推荐用短链）
        for s2 in set(re.findall(r'mp\.weixin\.qq\.com/s/([A-Za-z0-9_\-]{16,})', text)):
            if s2 not in slug_queue:
                slug_queue.append(s2)
        if not args.no_covers and rec.get("cover"):
            try:
                name = rec["cover"].split("/")[-2][:40] + ".jpg"
                cp = out / "covers" / name
                if not cp.exists():
                    cp.write_bytes(get(rec["cover"], timeout=30))
                rec["cover_file"] = str(cp.relative_to(out))
            except Exception:
                rec["cover_file"] = ""
        records.append(rec)
        print(f"   [{len(records)}] {rec.get('title','')[:44]}  队列剩余 {max(0, len(order)-i)}")
        time.sleep(args.delay)

    records.sort(key=lambda r: r.get("ct") or 0, reverse=True)
    (out / "corpus.json").write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n完成：{len(records)} 篇 → {out/'corpus.json'}")


if __name__ == "__main__":
    main()
