"""西域经纬 · 回归入口
python run_tests.py
  1) tools/lint.py         确定性静态检查
  2) 数据断言（≥10 项，python 版；与 tests/assert_data.html 同口径）
  3) 浏览器断言页提醒（tests/assert_*.html，需 http://127.0.0.1:10000/ 下验看，title=PASS 即绿）
"""
import io
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
fails = []


def step(name, fn):
    print(f"—— {name} ——")
    try:
        fn()
        print(f"✓ {name} 通过\n")
    except AssertionError as e:
        fails.append(name)
        print(f"✗ {name} 失败：{e}\n")


def lint():
    import os as _os
    env = dict(_os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    r = subprocess.run([sys.executable, "-I", "-X", "utf8",
                        os.path.join(ROOT, "tools", "lint.py")],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env)
    print(r.stdout.strip())
    assert r.returncode == 0, f"lint 未全绿\n{r.stderr[-500:]}"


def load_route():
    rd = io.open(os.path.join(ROOT, "data", "route_data.js"), encoding="utf-8").read()
    return json.loads(re.search(r"const XYJ = (\{.*\});", rd, re.S).group(1))


def data_asserts():
    X = load_route()
    m = X["meta"]
    seq = X["seq"]
    # 1 国数与条目
    assert m["entries"] == 139 and m["countries"] == 138, \
        f"条目 {m['entries']}/国 {m['countries']} ≠ 139/138"
    # 2 摩揭陀跨卷八/九
    mgs = [e for e in X["entries"] if e["name"] == "摩揭陀国"]
    assert len(mgs) == 2 and mgs[0]["vol"] == 8 and mgs[1]["vol"] == 9 \
        and mgs[1].get("cont"), "摩揭陀应分卷八上/卷九下（cont 标记）"
    # 3 链首高昌、链尾京邑
    assert seq[0]["name"].startswith("高昌") and seq[-1]["name"].startswith("京邑"), \
        "链首高昌 / 链尾京邑 不成立"
    # 4 那烂陀在摩揭陀之后、伊烂拏钵伐多之前（卷八末序）
    names = [a["name"] for a in seq]
    i_n, i_m, i_y = names.index("那烂陀（求学地）"), names.index("摩揭陀国"), \
        names.index("伊烂拿钵伐多国")
    assert i_m < i_n < i_y, "那烂陀应在摩揭陀后、伊烂拿前"
    # 5 里程段与总里数
    assert m["legsParsed"] >= 95, f"里程段 {m['legsParsed']} < 95"
    assert 60000 <= m["liParsed"] <= 80000, f"总里数 {m['liParsed']} 越界"
    # 6 km 换算口径
    assert m["liKm"] == round(m["liParsed"] * m["li2km"]), "liKm 换算口径漂移"
    # 7 坐标全量且字段完备
    n_ok = sum(1 for a in seq if a["pos"] and a["today"] and a["basis"]
               and a["conf"] in ("确", "推") and a["src"] == "derived")
    assert n_ok == len(seq), f"字段完备锚点 {n_ok} ≠ {len(seq)}"
    assert m["confQu"] + m["confTui"] == m["anchors"], "置信计数不自洽"
    # 8 关键今地抽验（阿耆尼=焉耆 屈支=库车 飒秣建=撒马尔罕 那烂陀=比哈尔）
    spot = {"阿耆尼国": (42.0, 86.4), "屈支国": (41.6, 82.8),
            "飒秣建国": (39.5, 66.8), "朅盘陀国": (37.7, 75.1),
            "迦毕试国": (34.9, 69.2)}
    for nm, (la, lo) in spot.items():
        a = next(x for x in seq if x["name"] == nm)
        assert abs(a["pos"][0] - la) < 0.6 and abs(a["pos"][1] - lo) < 0.6, \
            f"{nm} 坐标异常 {a['pos']}"
    # 9 阅读层 12 卷齐且条目数=139（含续卷）
    n_items = 0
    for v in range(1, 13):
        p = os.path.join(ROOT, f"data/read/v{v:02d}.js")
        assert os.path.exists(p), f"data/read/v{v:02d}.js 缺失"
        t = io.open(p, encoding="utf-8").read()
        n_items += len(json.loads(
            re.search(r"XYJ_READ\[\d+\] = (\{.*\});", t, re.S).group(1))["items"])
    assert n_items == 139, f"阅读层条目 {n_items} ≠ 139"
    # 10 检索层 12 片齐且字数和 = meta.chars
    tot = 0
    for v in range(1, 13):
        p = os.path.join(ROOT, f"data/text/p{v:02d}.js")
        assert os.path.exists(p), f"data/text/p{v:02d}.js 缺失"
        t = io.open(p, encoding="utf-8").read()
        d = json.loads(re.search(r"XYJTEXT\[\d+\] = (\{.*\});", t, re.S).group(1))
        tot += len(d["t"])
    assert tot == m["chars"], f"检索层字数 {tot} ≠ {m['chars']}"
    # 11 方位里数样例：屈支国入程 西南 900 里（二百+七百两段）
    q = next(a for a in seq if a["name"] == "屈支国")
    assert q["li"] == 900, f"屈支国入程 {q['li']} ≠ 900 里"
    assert q["legs"][0]["dir"] in ("西南", None), f"屈支国方位异常 {q['legs']}"
    # 12 深链样例存在（国名不重复歧义抽验）
    for nm in ("屈支国", "那烂陀（求学地）", "瞿萨旦那国"):
        assert nm in names, f"深链目标缺失: {nm}"


def sums_check():
    r = subprocess.run([sys.executable, "-I", "-X", "utf8",
                        os.path.join(ROOT, "tools", "build_sums.py"), "--check"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    print(r.stdout.strip())
    assert r.returncode == 0, "SHA256SUMS 账目过期"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    step("lint 静态检查", lint)
    step("数据断言（12 项）", data_asserts)
    step("SHA256SUMS 对账", sums_check)
    print("=" * 46)
    if fails:
        print(f"✗ {len(fails)} 项失败：{fails}")
        sys.exit(1)
    print("✓ 全部通过")
    print("（serve 后逐页打开，title=PASS 即绿——http://127.0.0.1:10000/tests/assert_data.html）")


if __name__ == "__main__":
    main()
