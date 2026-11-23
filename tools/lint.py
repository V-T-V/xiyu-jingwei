# -*- coding: utf-8 -*-
"""西域经纬 · lint（确定性检查，失败即红）
用法: python tools/lint.py
类别（承霞客经纬 lint 哲学——文字指令与 lint 冲突时 lint 是对的）：
  1  版本一致性   index/sw/js 的 ?v= 全等于 sw.js VERSION
  2  资源存在性   index.html 引用的 script/css 存在；sw SHELL_FILES 全部存在
  3  数据哨兵     国 138（139 条目·摩揭陀跨卷）· 锚点 148 全有坐标 ·
                 里程段≥95 · 里数 6-8 万 · 字数 9.5-11 万 · 跳段≤12
  4  禁用模式     map.fire("click") / innerHTML.indexOf 验证 / window._ft / git mv -q / || true
  5  Worker 纯净  ftworker.js 不引用 document/window
  6  深链一致     app.js 深链语法（#g=/#r=/#m=）
  7  manifest     icons 存在
  8  锚点字段完备 pos/today/basis/conf/src 逐条非空（国条目）
  9  阅读层       data/read/v01..12.js 与 data/text/p01..12.js 齐
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails, checks = [], 0


def ok(cond, msg):
    global checks
    checks += 1
    if not cond:
        fails.append(msg)


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    # ── 1 版本一致性 ──
    sw = read("sw.js")
    mver = re.search(r'VERSION = "v(\d+)"', sw)
    ok(mver, "sw.js 缺 VERSION 常量")
    ver = mver.group(1) if mver else ""
    files = ["index.html", "sw.js"] + \
            ["js/" + x for x in os.listdir(os.path.join(ROOT, "js")) if x.endswith(".js")]
    for f in files:
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            continue
        t = open(p, encoding="utf-8").read()
        for bad in set(re.findall(r"\?v=(\d+)", t)):
            ok(bad == ver, f"{f} 含过期版本 ?v={bad}（当前 v{ver}）——bump 用脚本全站替换")

    # ── 2 资源存在性 ──
    idx = read("index.html")
    for src in re.findall(r'(?:src|href)="([^"#?]+)(?:\?[^"]*)?"', idx):
        if src.startswith(("http", "data:")):
            continue
        ok(os.path.exists(os.path.join(ROOT, src)), f"index.html 引用缺失: {src}")
    for m2 in re.finditer(r'"(\./[^"]+?)(?:\?[^"]*)?"', sw):
        rel = m2.group(1)[2:]
        ok(os.path.exists(os.path.join(ROOT, rel)), f"sw SHELL_FILES 缺失: {rel}")

    # ── 3 数据哨兵 ──
    rd = read("data/route_data.js")
    X = json.loads(re.search(r"const XYJ = (\{.*\});", rd, re.S).group(1))
    m = X["meta"]
    ok(m["countries"] == 138, f"国数 {m['countries']} ≠ 138（139 条目，摩揭陀跨卷八/九）")
    ok(m["entries"] == 139, f"条目 {m['entries']} ≠ 139（四库卷首名册）")
    ok(m["anchors"] == 148, f"锚点 {m['anchors']} ≠ 148")
    ok(m["anchoredCoord"] == m["anchors"], "存在无坐标锚点——补 gazetteer")
    ok(m["legsParsed"] >= 95, f"里程段 {m['legsParsed']} < 95")
    ok(60000 <= m["liParsed"] <= 80000, f"里数 {m['liParsed']} 越界 6-8 万")
    ok(95000 <= m["chars"] <= 110000, f"字数 {m['chars']} 越界 9.5-11 万")
    ok(m["confQu"] + m["confTui"] == m["anchors"], "置信计数与锚点数不一致")
    ok(m["confQu"] >= 50, f"确级坐标 {m['confQu']} < 50")
    ok(m["jumps"] <= 12, f"跳段 {m['jumps']} > 12")
    # 路线链首尾
    ok(X["seq"][0]["name"].startswith("高昌"), "链首应为高昌（行程起点）")
    ok(X["seq"][-1]["name"].startswith("京邑"), "链尾应为京邑长安（归抵）")

    # ── 8 锚点字段完备 ──
    for a in X["seq"]:
        ok(a.get("src") == "derived" and a.get("basis") and
           a.get("conf") in ("确", "推") and a.get("today") and a.get("pos"),
           f"锚点字段不完备: {a.get('name')}")

    # ── 4 禁用模式 ──
    banned = [
        (r'map\.fire\(\s*["\']click', "map.fire(click) 委托分发不可靠——用 canvas.dispatchEvent"),
        (r'innerHTML\.indexOf\(', "innerHTML.indexOf 验证会因 & 序列化失效——用 textContent"),
        (r'window\._ft', "闭包 let 量不在 window 上——用存取函数"),
        (r'git mv -q', "git mv 无 -q flag"),
        (r'\|\|\s*true', "|| true 兜底吞错（教训 20）"),
    ]
    jss = ["js/" + x for x in os.listdir(os.path.join(ROOT, "js")) if x.endswith(".js")]
    for f in jss:
        t = open(os.path.join(ROOT, f), encoding="utf-8").read()
        for pat, why in banned:
            ok(not re.search(pat, t), f"{f} 触禁：{why}")

    # ── 5 Worker 纯净 ──
    w = read("js/ftworker.js")
    ok("document" not in w and "window" not in w, "ftworker.js 引用 DOM（Worker 无 DOM）")

    # ── 6 深链一致 ──
    app = read("js/app.js")
    rdr = read("js/reader.js")
    ok('get("g")' in app and 'get("r")' in app and 'get("m")' in app,
       "app.js 深链应支持 #g= / #r= / #m=")
    ok("#g=" in app and ("writeHash(`r=" in rdr or "#r=" in app),
       "深链写回应含 #g=（app）/ #r=（reader 或 app）")

    # ── 7 manifest ──
    mf = read("manifest.json")
    for ico in re.findall(r'"icons/[^"]+"', mf):
        ok(os.path.exists(os.path.join(ROOT, ico.strip('"'))), f"manifest 图标缺失: {ico}")

    # ── 9 阅读层/检索层 ──
    for i in range(1, 13):
        ok(os.path.exists(os.path.join(ROOT, f"data/read/v{i:02d}.js")),
           f"data/read/v{i:02d}.js 缺失")
        ok(os.path.exists(os.path.join(ROOT, f"data/text/p{i:02d}.js")),
           f"data/text/p{i:02d}.js 缺失")

    print(f"lint：{checks} 项检查，{'全绿 ✓' if not fails else str(len(fails)) + ' 项红 ✗'}")
    for f in fails:
        print("  ✗", f)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
