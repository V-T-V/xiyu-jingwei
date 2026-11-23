# -*- coding: utf-8 -*-
"""西域经纬 · 文本计量（凡数字出自脚本）
输入: data/intermediate/route.json + parsed.json
输出: docs/stats.json          唯一数字源（论文/README/门户只读）
      data/stats.js            前端计量层 window.XYJSTATS
口径:
  · 四述分类：条目正文句按关键词归类（疆里/风俗/佛教/物产），句级计数，
    一句可跨类（原文无句读——以条目结构关键词就近切句）
  · 释门名物频次：全文净文计数
"""
import io
import json
import os
import re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(io.open(os.path.join(ROOT, "data/intermediate/route.json"),
                      encoding="utf-8"))
P = json.load(io.open(os.path.join(ROOT, "data/intermediate/parsed.json"),
                      encoding="utf-8"))

KW = {
    "dim": ["东西", "南北", "周", "大都城", "疆", "境", "道里", "山川", "川原"],
    "custom": ["气序", "风俗", "人性", "文字", "法度", "法律", "语言", "容貌",
               "衣服", "货用", "俗", "刚", "淳", "贞", "鄙"],
    "buddhist": ["伽蓝", "僧徒", "佛法", "说法", "如来", "菩萨", "窣堵波", "菩提",
                 "寂灭", "天祠", "僧", "法教", "学大乘", "小乘", "舍利"],
    "product": ["土宜", "土产", "宜", "出", "稼穑", "果", "花", "金银", "铜",
                "铁", "蒲萄", "甘蔗", "石蜜", "织", "氎", "毼", "马", "驼"],
}


def four_classify(body):
    """条目正文 → 四类字数（关键词滑窗归属：每个 20 字窗归其命中最多的类）"""
    n = len(body)
    if n == 0:
        return {k: 0 for k in KW}
    counts = {k: 0 for k in KW}
    W = 20
    for i in range(0, n, W):
        win = body[i:i + W]
        hits = {k: sum(win.count(w) for w in ws) for k, ws in KW.items()}
        best = max(hits, key=lambda k: hits[k])
        if hits[best] > 0:
            counts[best] += len(win)
    return counts


def main():
    full = "".join(v["clean"] for v in P["vols"])
    temple = {
        "qielan": full.count("伽蓝"),
        "stupa": full.count("窣堵波"),
        "sengtu": full.count("僧徒"),
        "tiansi": full.count("天祠"),
        "fo": full.count("佛"),
        "ranlai": full.count("如来"),
    }
    four_total = Counter()
    per_entry = []
    for e in R["entries"]:
        c = four_classify(e.get("body", ""))
        per_entry.append({"name": e["name"], "vol": e["vol"], "chars": e["chars"],
                          "four": c})
        for k, v in c.items():
            four_total[k] += v
    chars_total = R["meta"]["chars"]
    four = {k: v for k, v in four_total.items()}
    four_pct = {k: round(v / max(chars_total, 1) * 100, 1) for k, v in four.items()}
    # 卷幅
    vol_chars = [{"vol": v["vol"], "chars": v["chars"]} for v in P["vols"]]
    # 五印度境分布（原文自注 region）
    regions = Counter()
    for a in R["seq"]:
        if a["kind"] == "国":
            regions[a.get("region") or ("西域" if a["vol"] == 1 else "未注")] += 1
    # 条目篇幅 top10
    top10 = sorted(per_entry, key=lambda x: -x["chars"])[:10]
    stats = {
        "meta": R["meta"],
        "temple": temple,
        "four": four, "fourPct": four_pct,
        "volChars": vol_chars,
        "regions": dict(regions),
        "topEntries": [{"name": t["name"], "vol": t["vol"], "chars": t["chars"]}
                       for t in top10],
    }
    io.open(os.path.join(ROOT, "docs/stats.json"), "w", encoding="utf-8",
            newline="\n").write(json.dumps(stats, ensure_ascii=False, indent=1))
    with io.open(os.path.join(ROOT, "data/stats.js"), "w", encoding="utf-8",
                 newline="\n") as f:
        f.write("/* 西域经纬 · 计量数据 · build_stats.py 生成，勿手改 */\n")
        f.write("window.XYJSTATS = " +
                json.dumps(stats, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("寺塔频次:", temple)
    print("四述字数:", four, "占比%:", four_pct)
    print("五印度境分布:", dict(regions))
    print("篇幅前十:", [(t["name"], t["chars"]) for t in top10])


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
