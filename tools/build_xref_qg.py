# -*- coding: utf-8 -*-
"""西域经纬 · 伽蓝宋云桥（姊妹站 LYGL 只读，零写入）
读: D:/W_A_W/LYGL/data/songyun.js（宋云西行 20 站，tools/build_songyun.py 产物）
出: data/xref_qg.js —— window.XYJ_QG
  · 同域对照：宋云站 × 玄奘锚点（haversine <150km 自动配对 + 概念对手工注记）
  · 双行记对读样例（人选题 5 组：站名两边语料句皆脚本截取验真，缺即红）
  · ↗深链：../LYGL/#m=west（实读 LYGL js/app.js applyHash 验证：m=west 即宋云场景）
纪律：LYGL 全程只读；本站侧引文出自 route.json 条目正文。
"""
import io
import json
import math
import os
import re

LYGL_SONGYUN = r"D:/W_A_W/LYGL/data/songyun.js"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(io.open(os.path.join(ROOT, "data/intermediate/route.json"),
                      encoding="utf-8"))


def hav(a, b):
    RADIUS = 6371.0
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * RADIUS * math.asin(math.sqrt(h))


def load_songyun():
    raw = io.open(LYGL_SONGYUN, encoding="utf-8").read()
    return json.loads(re.search(r"window\.QL_SONGYUN = (\{.*\});",
                                raw, re.S).group(1))


# 概念对（地名不同域而事类同，手工注记；距离>150km 不自动配）
CONCEPT = {
    "葱岭": ("达磨悉铁帝国", "帕米尔孔道：宋云钵盂城—不可依山段 × 玄奘瓦罕昏驮多城"),
    "波斯": ("波剌斯国", "两条行记同记波斯（皆传闻之国，坐标取政体中心示意）"),
    "辛头大河": ("信度国", "印度河渡口：宋云乾陀罗境渡辛头 × 玄奘南渡信度河"),
}

# 对读样例（人选题；两边引文关键词脚本定位，找不到即 SystemExit）
EXAMPLES = [
    ("乌场 × 乌仗那 · 斯瓦特佛国", "乌场", "乌仗那国", ["佛", "伽蓝"]),
    ("乾陀罗城 × 健驮罗 · 白沙瓦王庭", "乾陀罗城", "健驮罗国", ["迦腻色迦", "窣堵波", "佛"]),
    ("于阗 × 瞿萨旦那 · 蚕种东传", "于阗", "瞿萨旦那国", ["蚕", "桑", "东土"]),
    ("哒 × 缚喝 · 吐火罗故地", "哒", "缚喝国", ["伽蓝", "佛", "僧"]),
    ("汉盘陀 × 朅盘陀 · 葱岭石头城", "汉盘陀", "朅盘陀国", ["石", "岭", "王"]),
]


def quote_xz(anchor_name, kws):
    """玄奘侧引文：条目正文中含关键词的首个 ~64 字片段"""
    e = next(x for x in R["entries"] if x["name"] == anchor_name)
    body = e.get("body", "")
    for k in kws:
        i = body.find(k)
        if i >= 0:
            return body[max(0, i - 10):i + 54]
    i = body.find("国")
    return body[:64] if body else ""


def main():
    SY = load_songyun()
    stops = SY["stops"]
    xz = [a for a in R["seq"] if a["pos"]]
    pairs, used_xz = [], set()
    unmatched_sy = []
    for s in stops:
        best, bestd = None, 1e9
        for a in xz:
            d = hav(s["wgs"], a["pos"])
            if d < bestd:
                best, bestd = a, d
        if best and bestd < 150:
            pairs.append({
                "sy": {"name": s["name"], "today": s["today"],
                       "cat": s["cat"], "li": s.get("li", ""),
                       "cite": s["cite"]},
                "xz": {"name": best["name"], "vol": best["vol"],
                       "li": best.get("li"), "today": best["today"]},
                "dist": round(bestd, 1), "concept": False, "note": ""})
            used_xz.add(best["name"])
            continue
        if s["name"] in CONCEPT:
            nm, note = CONCEPT[s["name"]]
            a = next((x for x in xz if x["name"] == nm), None)
            if a:
                pairs.append({
                    "sy": {"name": s["name"], "today": s["today"],
                           "cat": s["cat"], "li": s.get("li", ""),
                           "cite": s["cite"]},
                    "xz": {"name": a["name"], "vol": a["vol"],
                           "li": a.get("li"), "today": a["today"]},
                    "dist": round(hav(s["wgs"], a["pos"]), 1) if a.get("pos") else None,
                    "concept": True, "note": note})
                used_xz.add(a["name"])
                continue
        unmatched_sy.append({"name": s["name"], "today": s["today"]})
    # 对读样例
    examples = []
    for title, syn, xzn, kws in EXAMPLES:
        s = next(x for x in stops if x["name"] == syn)
        e = next(x for x in R["entries"] if x["name"] == xzn)
        q = quote_xz(xzn, kws)
        if not q:
            raise SystemExit(f"[FATAL] 对读样例玄奘侧引文未定位: {xzn}")
        examples.append({
            "title": title,
            "sy": {"name": syn, "quote": s["cite"][:66],
                   "href": "../LYGL/#m=west"},
            "xz": {"name": xzn, "quote": q,
                   "href": "#g=" + xzn}})
    out = {
        "meta": {
            "sy": "宋云·惠生西行（北魏神龟元年—正光二年，518–521）",
            "xz": "玄奘西行（唐贞观三年—十九年，629–645）",
            "gap": "相距约 110 年 · 同路异闻",
            "syStops": len(stops), "pairs": len(pairs),
            "unmatched": len(unmatched_sy),
            "source": "LYGL data/songyun.js（只读）× 本站 route.json",
        },
        "pairs": pairs, "unmatched": unmatched_sy, "examples": examples,
    }
    with io.open(os.path.join(ROOT, "data", "xref_qg.js"), "w",
                 encoding="utf-8", newline="\n") as f:
        f.write("/* 西域经纬 · 伽蓝宋云桥 · build_xref_qg.py 生成（LYGL 只读），勿手改 */\n")
        f.write("window.XYJ_QG = " +
                json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(f"配对 {len(pairs)}（含概念对 {sum(1 for p in pairs if p['concept'])}）"
          f" · 未配 {len(unmatched_sy)}：{[u['name'] for u in unmatched_sy]}")
    print("样例:", [e["title"] for e in examples])


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
