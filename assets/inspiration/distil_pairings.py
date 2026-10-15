"""Distil the rules behind the 43 pairings: what actually makes them work?"""
import json
from collections import Counter, defaultdict
from pathlib import Path

P = Path(r"F:\deepseek 测试\_pairings\pairings.json")
rows = json.loads(P.read_text(encoding="utf-8"))


def lum(c):
    return c["val"]


print("=" * 78)
print("一、每张卡的两个主角（按面积前二）")
print(f"{'系列':<18}{'slide':>6}  {'A':>8} {'famA':<12} {'B':>8} {'famB':<12} {'ΔH':>4} {'ΔV':>5}  关系")
pairs = []
for r in rows:
    cs = r["colors"]
    if len(cs) < 2:
        continue
    a, b = cs[0], cs[1]
    # 明暗两端更稳定：把亮的放 A
    if a["val"] < b["val"]:
        a, b = b, a
    h = r["harmony"]
    pairs.append((r, a, b, h))
    print(f"{r['series'][:16]:<18}{r['slide']:>6}  {a['hex']:>8} {a['family']:<12} "
          f"{b['hex']:>8} {b['family']:<12} {h.get('d_hue',0):>4} "
          f"{h.get('d_val',0):>5}  {h.get('kind','')}")

print()
print("=" * 78)
print("二、明度关系：撞色靠的是明度差还是色相差？")
dv = [h["d_val"] for _, _, _, h in pairs if "d_val" in h]
dh = [h["d_hue"] for _, _, _, h in pairs if "d_hue" in h]
import statistics as st
print(f"  色相差 ΔH : 中位 {st.median(dh):5.0f}°   范围 {min(dh)}–{max(dh)}°")
print(f"  明度差 ΔV : 中位 {st.median(dv):5.2f}   范围 {min(dv):.2f}–{max(dv):.2f}")
both = sum(1 for _, _, _, h in pairs if h.get("d_hue", 0) >= 60 and h.get("d_val", 0) >= 0.30)
print(f"  色相差≥60° 且 明度差≥0.30 的有 {both}/{len(pairs)} 张 —— "
      f"说明「高级撞色」是色相与明度**同时**拉开，不是只靠其中一个")

print()
print("=" * 78)
print("三、关系类型分布（这是这批卡最直接的结论）")
kc = Counter(r["harmony"].get("kind", "?") for r in rows if r["harmony"])
for k, n in kc.most_common():
    bar = "█" * n
    print(f"  {k:<26} {n:2d}  {bar}")
strong = kc.get("互补色（最强撞色）", 0) + kc.get("对比色", 0)
print(f"\n  强撞色（互补+对比）合计 {strong}/{sum(kc.values())} = {strong/sum(kc.values())*100:.0f}%")
print("  → 这批卡的核心主张就是「撞色」，所以要主动用色相环上距离远的两个色")

print()
print("=" * 78)
print("四、明暗配比：一半亮一半暗，还是双亮/双暗？")
buckets = Counter()
for _, a, b, _ in pairs:
    hi, lo = max(a["val"], b["val"]), min(a["val"], b["val"])
    if hi >= 0.75 and lo <= 0.25:
        buckets["一亮一暗（强对比）"] += 1
    elif hi >= 0.75 and lo >= 0.45:
        buckets["双亮（浅色撞浅色）"] += 1
    elif hi <= 0.45:
        buckets["双暗（深色撞深色）"] += 1
    else:
        buckets["一中一暗/一中一亮"] += 1
for k, n in buckets.most_common():
    print(f"  {k:<22} {n:2d}")

print()
print("=" * 78)
print("五、面积配比：撞色卡里两个色的面积怎么分？")
sa = [a["share"] for _, a, b, _ in pairs]
sb = [b["share"] for _, a, b, _ in pairs]
ratios = [max(x, y) / max(1e-6, min(x, y)) for x, y in zip(sa, sb)]
print(f"  面积比 中位 {st.median(ratios):.2f} : 1   范围 {min(ratios):.2f}–{max(ratios):.2f}")
almost = sum(1 for x in ratios if x <= 1.35)
print(f"  面积接近（≤1.35:1）的 {almost}/{len(ratios)} 张 —— "
      f"撞色卡是**近乎对分**，不是一大一小")

print()
print("=" * 78)
print("六、饱和度：两个色都高饱和，还是一高一低？")
dsc = [abs(a["sat"] - b["sat"]) for _, a, b, _ in pairs]
hisat = sum(1 for _, a, b, _ in pairs if min(a["sat"], b["sat"]) >= 0.55)
print(f"  饱和度差 中位 {st.median(dsc):.2f}")
print(f"  两个色都 ≥0.55 高饱和的 {hisat}/{len(pairs)} 张")
lowsat = sum(1 for _, a, b, _ in pairs if max(a["sat"], b["sat"]) <= 0.45)
print(f"  两个色都 ≤0.45 低饱和的 {lowsat}/{len(pairs)} 张")

print()
print("=" * 78)
print("七、色族共现：哪些色族经常配在一起？")
co = Counter()
for _, a, b, _ in pairs:
    pair = tuple(sorted([a["family"], b["family"]]))
    co[pair] += 1
for (x, y), n in co.most_common(12):
    print(f"  {x:<12} × {y:<12} {n}")

print()
print("=" * 78)
print("八、全部 43 张的两主色清单（供选色用）")
for i, (r, a, b, h) in enumerate(pairs, 1):
    print(f"  {i:2d}. {a['hex']} + {b['hex']}   [{h.get('kind','')}]  "
          f"{r['series'][:14]} #{r['slide']}")
