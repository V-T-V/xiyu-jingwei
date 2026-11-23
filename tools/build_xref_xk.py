# -*- coding: utf-8 -*-
"""西域经纬 · 霞客行记文体桥（姊妹站 XXK 只读，零写入）
读: D:/W_A_W/XXK/data/text/p01..22.js（霞客全文检索层，只读）
出: data/xref_xk.js —— window.XYJ_XK
  · 行记对读 4 组：同一母题（雪山/沙碛/温泉/河渡），两边引文皆脚本截取验真
  · 文体对照：玄奘「国别体」（一国一志·方位里数链）vs 霞客「日记体」（一日一记·程途琐细）
  · ↗深链：../XXK/#trip=…&d=…（XXK app.js applyHash 语法，trip=t01&d=n）
"""
import io
import json
import os
import re

XXK_TEXT_DIR = r"D:/W_A_W/XXK/data/text"
XXK_TRIP = r"D:/W_A_W/XXK/data/trip_data.js"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(io.open(os.path.join(ROOT, "data/intermediate/route.json"),
                      encoding="utf-8"))


def load_xk_text():
    """XXK 22 片检索层 → (全文, 片起点列表)。格式：(window.XXKTEXT=..)[N]=字符串"""
    parts, offs = [], [0]
    for i in range(1, 23):
        p = os.path.join(XXK_TEXT_DIR, f"p{i:02d}.js")
        t = io.open(p, encoding="utf-8").read()
        m = re.search(r'\[(\d+)\]\s*=\s*(".*")\s*;\s*\r?\s*$', t, re.S)
        parts.append(json.loads(m.group(2)))
        offs.append(offs[-1] + len(parts[-1]))
    return "".join(parts), offs


def find_quote(text, kws, ln=64):
    for k in kws:
        i = text.find(k)
        if i >= 0:
            return text[max(0, i - 12):i + ln - 12]
    return None


# 对读母题（人选题）：关键词两边语料各寻首见句
THEMES = [
    ("雪山历险", ["凝冰积雪", "冰雪", "雪山"], ["雪", "冻"]),
    ("大碛流沙", ["沙碛", "流沙"], ["沙", "碛"]),
    ("温泉灵汤", ["温泉", "温汤"], ["温泉", "汤泉"]),
    ("桥渡江河", ["渡信度河", "渡殑伽河", "津渡"], ["渡", "桥"]),
]


def main():
    xk, xk_offs = load_xk_text()
    full_xz = "".join(io.open(os.path.join(ROOT, f"data/vol/v{v:02d}.txt"),
                              encoding="utf-8").read()
                      for v in range(1, 13))
    raw = io.open(XXK_TRIP, encoding="utf-8").read()
    T = json.loads(re.search(r"const XXK = (\{.*\});", raw, re.S).group(1))
    pairs = []
    for title, xzk, xkk in THEMES:
        q_xz = find_quote(full_xz, xzk)
        q_xk = find_quote(xk, xkk)
        if not q_xz or not q_xk:
            raise SystemExit(f"[FATAL] 母题引文缺失: {title}")
        # 定位霞客引文所在篇（按偏移→片号→trip 编号）
        pos = xk.find(q_xk[:14])
        pi = max(i for i, o in enumerate(xk_offs) if o <= pos)
        trip = T["trips"][pi] if pi < len(T["trips"]) else T["trips"][0]
        pairs.append({
            "title": title,
            "xz": {"quote": q_xz, "href": None},
            "xk": {"quote": q_xk,
                   "href": f"../XXK/#trip={trip['id']}&d=0",
                   "piece": trip["title"]},
            "note": "玄奘国别体（一国之志）× 霞客日记体（一日之记）",
        })
    out = {
        "meta": {"xz": "玄奘《大唐西域记》· 国别体（贞观二十年成书）",
                 "xk": "徐弘祖《徐霞客游记》· 日记体（明末，晚一千年）",
                 "pairs": len(pairs),
                 "source": "XXK data/text + trip_data（只读）× 本站 vol 全文"},
        "pairs": pairs,
    }
    with io.open(os.path.join(ROOT, "data/xref_xk.js"), "w",
                 encoding="utf-8", newline="\n") as f:
        f.write("/* 西域经纬 · 霞客行记文体桥 · build_xref_xk.py 生成（XXK 只读），勿手改 */\n")
        f.write("window.XYJ_XK = " +
                json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(f"对读 {len(pairs)} 组：", [p["title"] for p in pairs])
    for p in pairs:
        print(" ·", p["title"], "| 霞客篇:", p["xk"]["piece"])


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
