# -*- coding: utf-8 -*-
"""西域经纬 · 论文插图（docs/figs/，出自 stats.json + route.json）
fig1 路线总览（148 锚点 · 去程/归程双色 · 跳段断线）
fig2 四述分布 + 卷幅双联
"""
import io
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(io.open(os.path.join(ROOT, "data/intermediate/route.json"),
                      encoding="utf-8"))
S = json.load(io.open(os.path.join(ROOT, "docs", "stats.json"),
                      encoding="utf-8"))
FIGS = os.path.join(ROOT, "docs", "figs")
os.makedirs(FIGS, exist_ok=True)
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "sans-serif"]
plt.rcParams["axes.unicode_minus"] = False

C1, C2, BG = "#2f5d70", "#8e2b22", "#f5f2e3"


def fig1():
    fig, ax = plt.subplots(figsize=(9, 6.2), dpi=150)
    ax.set_facecolor(BG)
    for seg, color in [(1, C1), (2, C2)]:
        pts = [a["pos"] for a in R["seq"]
               if a.get("pos") and a["seg"] == seg]
        prev = None
        for a in [x for x in R["seq"] if x.get("pos") and x["seg"] == seg]:
            if prev and not a["jump"]:
                ax.plot([prev[1], a["pos"][1]], [prev[0], a["pos"][0]],
                        color=color, lw=1.6, alpha=.85, zorder=2)
            prev = a["pos"]
        xs = [p[1] for p in pts]
        ys = [p[0] for p in pts]
        ax.scatter(xs, ys, s=14, c=color, edgecolors="#5a4a35",
                   linewidths=.4, zorder=3)
    # 关键地标注记
    for nm, dx, dy in [("高昌", 1.2, .4), ("素叶", 1.2, .4), ("那烂陀", 1.4, -.9),
                       ("京邑", 1.2, .6), ("于阗", -2.6, .3), ("僧伽罗", -2.2, .5)]:
        a = next((x for x in R["seq"] if x["name"].startswith(nm)), None)
        if a and a.get("pos"):
            ax.annotate(nm, (a["pos"][1], a["pos"][0]),
                        xytext=(a["pos"][1] + dx, a["pos"][0] + dy),
                        fontsize=9, color="#3a2a1a",
                        arrowprops=dict(arrowstyle="-", color="#8d8177", lw=.6))
    m = R["meta"]
    ax.set_title(f"玄奘路线：148 锚点 · {m['countries']} 国 · "
                 f"记程 {m['liParsed']:,} 里 ≈ {m['liKm']:,} km（1里={m['li2km']}km）",
                 fontsize=11, color="#3a2a1a")
    ax.set_xlabel("东经", fontsize=9)
    ax.set_ylabel("北纬", fontsize=9)
    ax.grid(alpha=.25, lw=.4)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig1_route.png"), facecolor="white")
    plt.close(fig)


def fig2():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 3.6), dpi=150)
    for ax in (ax1, ax2):
        ax.set_facecolor(BG)
    four = S["four"]
    keys = ["buddhist", "product", "dim", "custom"]
    labels = ["佛教", "物产", "疆里", "风俗"]
    vals = [four[k] for k in keys]
    bars = ax1.bar(labels, vals, color=[C2, "#9a6b3f", C1, "#57805f"],
                   edgecolor="#5a4a35", lw=.6)
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 300, f"{v:,}",
                 ha="center", fontsize=8.5, color="#3a2a1a")
    ax1.set_title(f"四述分布（净文 {S['meta']['chars']:,} 字滑窗归类）",
                  fontsize=10, color="#3a2a1a")
    vc = S["volChars"]
    ax2.bar([f"卷{v['vol']}" for v in vc], [v["chars"] for v in vc],
            color=C1, edgecolor="#5a4a35", lw=.5)
    ax2.set_title("卷幅（净文字数）", fontsize=10, color="#3a2a1a")
    ax2.tick_params(axis="x", labelsize=7.5)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig2_four.png"), facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    fig1()
    fig2()
    print("figs →", os.listdir(FIGS))
