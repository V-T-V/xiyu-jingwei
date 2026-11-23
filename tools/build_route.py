# -*- coding: utf-8 -*-
"""西域经纬 · Phase 2 路线构建（国条目切分 + 方位里程链 + 坐标 + 前端产物）
输入: data/intermediate/parsed.json（parse_kr.py 产物）· tools/gazetteer.py
输出: data/intermediate/route.json   全量结构化（stats/tests 用）
      data/route_data.js             前端轻量层 const XYJ
      data/read/vNN.js               循行阅读层（12 卷懒加载，XYJ_READ[n]）
      data/text/pNN.js               全文检索层（12 片懒加载，XYJTEXT[n]）
方法:
  · 卷首国名目录 = 条目名册（139 条，摩揭陀分卷八上/卷九下 → 138 国）
  · 条目正文头 = 名册名在正文中的复现（去音注净文上匹配；异体等价类
    罗/逻·寔/实·剌/刺·祗/祇·磨/摩·拏/拿·叉/义 消解四库本内部不一致）
  · 方位里程链 = 「(方位)行N里…至X」句 → 边（legs[{dir,li}]，句内累计）
  · 里程换算 1 唐里 ≈ 0.53 km（约）；跳段(直线>600km)虚线不计入
  · 坐标全标 src:"derived"：今地考订依季羡林《大唐西域记校注》等通行
    定位 + 地文学常识，置信分级 确/推，逐条含依据字段
"""
import io
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gazetteer import GAZ, LANDS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = os.path.join(ROOT, "data", "intermediate", "parsed.json")
LI2KM = 0.53
JUMP_KM = 600.0

# 异体等价类（四库本名册与正文用字不一致，仅用于名称匹配，不改文本）
EQ = [{"罗", "逻"}, {"寔", "实"}, {"剌", "刺"}, {"祗", "祇"}, {"磨", "摩"},
      {"拏", "拿"}, {"叉", "义"}, {"侘", "侳"}, {"沙", "砂"}, {"耽", "躭"},
      {"点", "㸃"}, {"绁"}]


def name_regex(name):
    out = []
    for ch in name:
        cls = next((c for c in EQ if ch in c), None)
        out.append("[" + "".join(sorted(cls)) + "]" if cls else re.escape(ch))
    return "".join(out)


def cn2i(x):
    r = num = 0
    for ch in x:
        if ch in "一二三四五六七八九":
            num = "一二三四五六七八九".index(ch) + 1
        elif ch == "十":
            r += (num or 1) * 10
            num = 0
        elif ch == "百":
            r += (num or 1) * 100
            num = 0
    return r + num


def li2num(s):
    """中文里程数（如 二百 / 千二三百 / 百四五十 / 百 / 千）→ 数值区间中值"""
    s = s.replace("余", "")
    if "千" in s:
        m = re.match(r"([一二三四五六七八九十]*)千([一二三四五六七八九十]*)", s)
        k = cn2i(m.group(1)) if m and m.group(1) else 1
        rest = cn2i(m.group(2)) if m and m.group(2) else 0
        return int(round((k * 1000 + rest) / 100.0) * 100)
    if "百" in s:
        m = re.match(r"([一二三四五六七八九十]*)百([一二三四五六七八九十]*)", s)
        base = (cn2i(m.group(1)) if m and m.group(1) else 1) * 100
        rest = cn2i(m.group(2)) if m and m.group(2) else 0
        if rest:  # 「二百六七十」取 260-270 中值
            return int(round((base + rest) / 10.0) * 10)
        return base if rest == 0 and not m.group(2) else base + rest
    return cn2i(s)


def hav(a, b):
    R = 6371.0
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(h))


VERBS = "至曰入到渡逾届之"
# 条目正文起笔特征（名后紧跟）：尺寸/故地/风气类；名册与故事提及皆无此形
BODY_OPEN = re.compile(
    r"^(周[一二三四五六七八九十百千万]+|东西[一二三四五六七八九十百千万]+"
    r"|南北[一二三四五六七八九十百千万]+|睹货[逻罗]国故地|城郭|气序|土地"
    r"|容貌|风俗|文字|都城|山川|川原|国大都)")
LEG = re.compile(       # 填料不含方位字（防吞方位），行/度前后均可隔字
    r"([东西南北]{1,2})?[^。东西南北]{0,8}?[行度]"
    r"[^。东西南北]{0,8}?([一二三四五六七八九十百千]+)余?里")
LEG2 = re.compile(          # 「西南三百余里至X」无「行」式（后随至/渡/入）
    r"([东西南北]{1,2})([一二三四五六七八九十百千]+)余?里(?=[至渡入越逾度])")
LEG3 = re.compile(r"([东西南北]{1,2})行(?![一二三四五六七八九十百千])")  # 东行入雪山
# 卷首条目因卷间总述隔断而抓不到过渡者，手工登记（句出原文）
MANUAL = {
    "滥波国": {"legs": [{"dir": "东", "li": 600}],
              "cite": "自此东行六百余里山谷接连峰岩峭峻越黑岭入北印度境至滥波国（卷一末）"},
}
# 四库本名册与正文用字不同的别名（正文异写，按序尝试）
ALIAS = {
    "钵逻耶伽国": ["钵逻耶伽国", "钵逻那伽国"],
    "羯罗拿苏伐刺那国": ["羯罗拿苏伐刺那国", "羯罗拏苏伐剌那国"],
    "摩醯湿伐罗补罗国": ["摩醯湿伐罗补罗国", "摩酰湿伐罗补罗国"],
    "阿㸃婆翅罗国": ["阿㸃婆翅罗国", "阿点婆翅罗国"],
    "呾刺健国": ["呾刺健国", "呾剌健国"],
}


def main():
    data = json.load(io.open(IN, encoding="utf-8"))
    vols = data["vols"]

    # ── 1. 名册 + 条目切分 ──────────────────────────────
    entries = []
    rosters = {}
    for v in vols:
        t = v["clean"]
        m = re.search(r"撰([一二三四五六七八九十百]+)国", t)
        n = cn2i(m.group(1))
        start = m.end()
        seg = t[start:]
        names, pos = [], 0
        while len(names) < n:
            mm = re.match(r"([^国，。；]{1,12}国)", seg[pos:])
            if not mm:
                break
            names.append(mm.group(1))
            pos += mm.end()
        roster_end = start + pos
        rosters[v["vol"]] = names
        prev = roster_end - 1
        for name in names:
            cands = ALIAS.get(name, [name])
            head = None
            for cand in cands:
                rx = re.compile(name_regex(cand))
                occs = [mm.start() for mm in rx.finditer(t)]
                # 三级：①紧邻复现（至X国X国）或名后正文起笔特征，且非过渡句
                # ②非过渡句的首现 ③任何首现（防漏）
                for p in occs:
                    if p <= prev or p < roster_end:
                        continue
                    if t[p - 1] in VERBS:
                        continue
                    dbl = cand in t[max(0, p - len(cand)):p]
                    bo = BODY_OPEN.match(t, p + len(cand))
                    if dbl or bo:
                        head = p
                        break
                if head is None:
                    for p in occs:
                        if p > prev and p >= roster_end and t[p - 1] not in VERBS:
                            head = p
                            break
                if head is None:
                    for p in occs:
                        if p > prev:
                            head = p
                            break
                if head is not None:
                    break
            if head is None:
                raise SystemExit(f"[FATAL] 条目头未定位: 卷{v['vol']} {name}")
            entries.append({"vol": v["vol"], "name": name, "head": head,
                            "len": len(name)})
            prev = head
    # 条目正文 = head → 下一 head（跨卷取卷尾）
    for i, e in enumerate(entries):
        nxt = entries[i + 1] if i + 1 < len(entries) else None
        end = nxt["head"] if (nxt and nxt["vol"] == e["vol"]) else len(
            vols[e["vol"] - 1]["clean"])
        e["end"] = end
        e["body"] = vols[e["vol"] - 1]["clean"][e["head"] + e["len"]:end]
        e["chars"] = e["end"] - e["head"]
    # 摩揭陀 卷八/卷九 续卷标记
    for i in range(1, len(entries)):
        a, b = entries[i - 1], entries[i]
        if a["name"] == b["name"] and b["vol"] == a["vol"] + 1:
            b["cont"] = True

    # ── 2. 音注/义注挂接（条目首现注：旧名/唐言/五印度境） ──
    for e in entries:
        v = vols[e["vol"] - 1]
        near = [nt for nt in v["notes"]
                if e["head"] - 26 <= nt["pos"] <= e["head"] + e["len"] + 6]
        for nt in near:
            txt = nt["text"]
            rm = re.match(r"^旧曰?(.+)$", txt) or re.match(r"^旧谓(.+)$", txt)
            if rm and "旧" not in e:
                e["old"] = rm.group(1)[:10]
            tm = re.match(r"^唐言(.+)$", txt)
            if tm and "tang" not in e:
                e["tang"] = tm.group(1)[:10]
            zm = re.search(r"(北|中|东|南|西)印度境", txt)
            if zm and "region" not in e:
                e["region"] = zm.group(1) + "印度"
        e.setdefault("region", None)

    # ── 3. 方位里程链：至<名册名/地标> 句 ────────────────
    full = "".join(v["clean"] for v in vols)
    voloff = []
    off = 0
    for v in vols:
        voloff.append((off, off + len(v["clean"])))
        off += len(v["clean"])
    all_names = {e["name"]: e for e in entries if not e.get("cont")}
    # 地标（路线上的城/山/池，非国条目）；vol 限定则只在指定卷内首次出现
    land_specs = []
    for key, disp, pat, today, lat, lng, conf, basis, cat, vol in LANDS:
        if vol:
            scope = vols[vol - 1]["clean"]
            rxp = re.compile(name_regex(pat))
            m2 = rxp.search(scope)
            p = voloff[vol - 1][0] + m2.start() if m2 else None
        else:
            p = re.compile(name_regex(pat)).search(full)
        if p is not None:
            land_specs.append({"name": disp, "pos": p, "pat": key,
                               "today": today, "lat": lat, "lng": lng,
                               "conf": conf, "basis": basis, "cat": cat,
                               "vol": vol})
    # 每个锚点（国条目 or 地标）取其「至X」句 → legs
    anchors = []
    for e in entries:
        if e.get("cont"):
            continue
        anchors.append({"kind": "国", "entry": e,
                        "pos": voloff[e["vol"] - 1][0] + e["head"]})
    for L in land_specs:
        anchors.append({"kind": L["cat"], "land": L, "pos": L["pos"]})
    anchors.sort(key=lambda a: a["pos"])

    def transition_for(target_pos, target_rx, target_name):
        """在 target_pos 前找「至X」式提及（X 前是 至/曰/入/届/到/渡/逾，
        或 方位+至）；legs 取该动词紧前方 60 字尾窗内，窗内再截去更早的
        至/曰/届（属前一子行程/叙事）"""
        best = None
        for m in target_rx.finditer(full, max(0, target_pos - 200),
                                    target_pos + len(target_name) + 2):
            i = m.start()
            if i == 0 or target_pos - i > 200:
                continue
            c1 = full[i - 1]
            c2 = full[i - 2] if i >= 2 else ""
            hit = (c1 in "至曰入届到渡逾") or (
                c1 in "东西南北" and c2 in "至曰入届到渡逾")
            if hit:
                best = m          # 取最靠近条目头的一个
        if best is None:
            mh = MANUAL.get(target_name)
            return (mh["legs"], mh["cite"]) if mh else (None, None)
        i = best.start()
        verb_at = i - 2 if (full[i - 1] in "东西南北" and
                            full[i - 2:i - 1] in "至曰入届到渡逾") else i - 1
        tail = full[max(0, verb_at - 60):verb_at]
        cut = max(tail.rfind("。") + 1, tail.rfind("至") + 1,
                  tail.rfind("曰") + 1, tail.rfind("届") + 1)
        seg = tail[cut:]
        legs = []
        for lm in LEG.finditer(seg):
            legs.append({"dir": lm.group(1), "li": li2num(lm.group(2))})
        if not legs:                       # 「西南三百余里至X」无行式
            for lm in LEG2.finditer(seg):
                legs.append({"dir": lm.group(1), "li": li2num(lm.group(2))})
        if not legs:                       # 「东行入雪山」无里数式
            m3 = LEG3.search(seg)
            if m3:
                legs.append({"dir": m3.group(1), "li": None})
        if legs and legs[0]["dir"] is None and len(legs) > 1:
            legs[0]["dir"] = next(
                (l["dir"] for l in legs[1:] if l["dir"]), legs[0]["dir"])
        raw = seg + full[verb_at:best.end()]
        mh = MANUAL.get(target_name)
        if mh and not (legs and any(l["li"] for l in legs)):
            return mh["legs"], mh["cite"]
        return legs, raw[:70]

    for a in anchors:
        nm = a["entry"]["name"] if a["kind"] == "国" else a["land"]["name"]
        cands = ALIAS.get(nm, [nm]) if a["kind"] == "国" else [nm]
        rx = re.compile("|".join("(?:" + name_regex(c) + ")" for c in cands))
        legs, raw = transition_for(a["pos"], rx, nm)
        a["legs"] = legs
        a["li"] = sum(l["li"] for l in legs
                      if l["li"]) if legs else None
        a["trans"] = raw

    # ── 4. 坐标挂接 + 跳段 ──────────────────────────────
    seq = []
    for a in anchors:
        if a["kind"] == "国":
            g = GAZ.get(a["entry"]["name"])
            if g:
                today, lat, lng, conf, cat, basis = g
                geo = {"today": today, "pos": [lat, lng], "conf": conf,
                       "cat": cat, "basis": basis, "src": "derived"}
            else:
                geo = {"today": None, "pos": None, "conf": None, "cat": "国",
                       "basis": None, "src": "derived"}
            rec = {"name": a["entry"]["name"], "kind": "国",
                   "vol": a["entry"]["vol"],
                   "region": a["entry"].get("region")}
            rec.update(geo)
        else:
            L = a["land"]
            rec = {"name": L["name"], "kind": L["cat"], "vol": L["vol"],
                   "today": L["today"], "pos": [L["lat"], L["lng"]],
                   "conf": L["conf"], "cat": L["cat"], "basis": L["basis"],
                   "src": "derived"}
        rec["legs"] = a["legs"]
        rec["li"] = a["li"]
        rec["trans"] = a["trans"]
        rec["ei"] = entries.index(a["entry"]) if a["kind"] == "国" else None
        seq.append(rec)
    # 归程分段：卷十二首条起 seg=2（归程）
    seg1_len = 0
    for r in seq:
        if r["vol"] >= 12:
            break
        seg1_len += 1
    for i, r in enumerate(seq):
        r["seg"] = 1 if i < seg1_len else 2
        r["idx"] = i
    # 跳段（直线距离）
    prev_pos = None
    for r in seq:
        r["jump"] = False
        if r["pos"] and prev_pos:
            d = hav(prev_pos, r["pos"])
            if d > JUMP_KM:
                r["jump"] = True
        if r["pos"]:
            prev_pos = r["pos"]

    li_parsed = sum(r["li"] for r in seq if r["li"])
    legs_parsed = sum(1 for r in seq if r["li"])
    km_total = round(li_parsed * LI2KM)
    conf_qu = sum(1 for r in seq if r["conf"] == "确")
    conf_tui = sum(1 for r in seq if r["conf"] == "推")
    no_coord = [r["name"] for r in seq if not r["pos"]]

    meta = {
        "vols": 12, "entries": len(entries), "countries":
            len({e["name"] for e in entries}),
        "chars": data["charsTotal"], "notes": data["notesTotal"],
        "anchors": len(seq), "anchoredCoord": len(seq) - len(no_coord),
        "liParsed": li_parsed, "liKm": km_total,
        "confQu": conf_qu, "confTui": conf_tui,
        "jumps": sum(1 for r in seq if r["jump"]),
        "legsParsed": legs_parsed,
        "noCoord": no_coord, "li2km": LI2KM,
    }
    out = {"meta": meta, "entries": entries, "seq": seq, "rosters": rosters}
    io.open(os.path.join(ROOT, "data", "intermediate", "route.json"), "w",
            encoding="utf-8", newline="\n").write(
        json.dumps(out, ensure_ascii=False))

    # ── 5. 前端产物 ─────────────────────────────────────
    js_meta = {k: v for k, v in meta.items() if k != "noCoord"}
    js_meta["noCoordNames"] = no_coord
    slim = []
    for r in seq:
        slim.append({k: r[k] for k in
                     ("idx", "name", "kind", "cat", "vol", "ei", "pos", "today",
                      "basis", "conf", "src", "legs", "li", "trans", "jump",
                      "seg", "region") if k in r})
    eslim = [{k: e.get(k) for k in ("vol", "name", "head", "chars", "old",
                                    "tang", "region", "cont")}
             for e in entries]
    with io.open(os.path.join(ROOT, "data", "route_data.js"), "w",
                 encoding="utf-8", newline="\n") as f:
        f.write("/* 西域经纬 · 路线结构数据 · build_route.py 生成，勿手改 */\n")
        f.write("const XYJ = " + json.dumps(
            {"meta": js_meta, "seq": slim, "entries": eslim},
            ensure_ascii=False, separators=(",", ":")) + ";\n")
        f.write("window.XYJ = XYJ;\n")

    # 阅读层：净文 + 〔注〕注入，按条目切分
    for v in vols:
        notes = sorted(v["notes"], key=lambda n: n["pos"])
        buf, off = [], 0
        for nt in notes:
            buf.append(v["clean"][off:nt["pos"]])
            buf.append("〔" + nt["text"] + "〕")
            off = nt["pos"]
        buf.append(v["clean"][off:])
        ann = "".join(buf)
        # 注入后偏移：注在 clean 位 p 前插入 → annotated 位 = p + 之前注入量
        offs = []
        add = 0
        pts = []
        for nt in notes:
            pts.append(nt["pos"] + add)
            add += len(nt["text"]) + 2
        def ann_pos(p):
            i = 0
            while i < len(notes) and notes[i]["pos"] <= p:
                i += 1
            return p + (pts[i - 1] - notes[i - 1]["pos"] if i else 0)
        items = []
        for e in entries:
            if e["vol"] != v["vol"]:
                continue
            a0, a1 = ann_pos(e["head"]), ann_pos(min(e["end"], len(v["clean"])))
            body = ann[a0:a1]
            # 排版分段：纯视觉断段（每 ~340 字在句号后断），文本不改
            paras, cur = [], ""
            for ch in body:
                cur += ch
                if ch == "。" and len(cur) > 330:
                    paras.append(cur)
                    cur = ""
            if cur:
                paras.append(cur)
            items.append({"ei": entries.index(e), "name": e["name"],
                          "chars": e["chars"], "paras": paras,
                          "cont": bool(e.get("cont"))})
        with io.open(os.path.join(ROOT, "data", "read", f"v{v['vol']:02d}.js"),
                     "w", encoding="utf-8", newline="\n") as f:
            f.write(f"/* 西域经纬 · 循行阅读层 卷{v['vol']} · 勿手改 */\n")
            f.write("window.XYJ_READ = window.XYJ_READ || {};\n")
            f.write(f"XYJ_READ[{v['vol']}] = " +
                    json.dumps({"vol": v["vol"], "items": items},
                               ensure_ascii=False, separators=(",", ":")) + ";\n")
        with io.open(os.path.join(ROOT, "data", "text", f"p{v['vol']:02d}.js"),
                     "w", encoding="utf-8", newline="\n") as f:
            f.write(f"/* 西域经纬 · 检索层 卷{v['vol']} · 勿手改 */\n")
            f.write("window.XYJTEXT = window.XYJTEXT || {};\n")
            f.write(f"XYJTEXT[{v['vol']}] = " +
                    json.dumps({"n": v["vol"], "t": v["clean"]},
                               ensure_ascii=False, separators=(",", ":")) + ";\n")

    # ── 6. 报告 ─────────────────────────────────────────
    print(f"条目 {len(entries)}（国 {meta['countries']}，摩揭陀跨卷八/九）")
    print(f"锚点 {len(seq)}  有坐标 {meta['anchoredCoord']}  "
          f"确 {conf_qu} / 推 {conf_tui}  无坐标 {no_coord}")
    print(f"里程句解析 {sum(1 for r in seq if r['li'])} 段 · 合计 {li_parsed:,} 里"
          f" ≈ {km_total:,} km（1里={LI2KM}km）")
    print(f"跳段 {meta['jumps']} 处")
    chained = [r for r in seq if r["li"]]
    print("样例：", "; ".join(
        f"{r['legs'][-1]['dir'] or '?'}行{r['li']}里→{r['name']}"
        for r in chained[:6]))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
