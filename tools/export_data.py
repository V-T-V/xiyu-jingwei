# -*- coding: utf-8 -*-
"""西域经纬 · 古今对照导出（CSV 带 BOM / KML / GeoJSON）
输出: docs/export/西域经纬-国表.csv / 路线.kml / 路线.geojson
口径: 与 route_data.js 同源（data/intermediate/route.json）；示意坐标逐行注明。
"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(io.open(os.path.join(ROOT, "data/intermediate/route.json"),
                      encoding="utf-8"))
OUT = os.path.join(ROOT, "docs", "export")
os.makedirs(OUT, exist_ok=True)
seq = R["seq"]
m = R["meta"]


def esc(s):
    return (s or "").replace('"', '""')


def main():
    # ── CSV（BOM，Excel 直开） ──
    with io.open(os.path.join(OUT, "西域经纬-国表.csv"), "w",
                 encoding="utf-8-sig", newline="\n") as f:
        f.write("名,类,卷,方位,里数,约km,今地,纬度,经度,置信,src,依据\n")
        for a in seq:
            d = (a["legs"][0]["dir"] if a.get("legs") else "") or ""
            km = round(a["li"] * m["li2km"]) if a.get("li") else ""
            f.write(f'"{esc(a["name"])}","{a["kind"]}",{a["vol"]},"{d}",'
                    f'{a.get("li") or ""},{km},"{esc(a.get("today"))}",'
                    f'{a["pos"][0] if a.get("pos") else ""},'
                    f'{a["pos"][1] if a.get("pos") else ""},'
                    f'{a.get("conf") or ""},{a.get("src") or ""},'
                    f'"{esc(a.get("basis"))}"\n')

    # ── KML ──
    with io.open(os.path.join(OUT, "西域经纬-路线.kml"), "w",
                 encoding="utf-8", newline="\n") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<kml xmlns="http://www.opengis.net/kml/2.2">\n<Document>\n'
                '<name>西域经纬 · 玄奘路线</name>\n'
                '<description>大唐西域记 148 锚点（138 国 + 10 地标）· '
                f'方位里数链 {m["legsParsed"]} 段 {m["liParsed"]} 里≈'
                f'{m["liKm"]}km · 坐标 src=derived 考订示意</description>\n')
        for a in seq:
            if not a.get("pos"):
                continue
            li = f' · {"行".join([])}{a["li"]}里' if a.get("li") else ""
            f.write(f'<Placemark><name>{a["name"]}</name>'
                    f'<description>{a.get("today") or ""}{li} · '
                    f'conf={a.get("conf")}</description>'
                    f'<Point><coordinates>{a["pos"][1]},{a["pos"][0]},0</coordinates>'
                    f'</Point></Placemark>\n')
        # 折线（跳段断线）
        for seg, color in [(1, "502f5d70"), (2, "508e2b22")]:
            run = []
            for a in seq:
                if not a.get("pos") or a["seg"] != seg:
                    continue
                if a.get("jump"):
                    if len(run) > 1:
                        f.write('<Placemark><name>段线</name><Style><LineStyle>'
                                f'<color>{color}</color><width>3</width>'
                                '</LineStyle></Style><LineString><coordinates>' +
                                " ".join(f"{p[1]},{p[0]},0" for p in run) +
                                '</coordinates></LineString></Placemark>\n')
                    run = [a["pos"]]
                else:
                    run.append(a["pos"])
            if len(run) > 1:
                f.write('<Placemark><name>段线</name><Style><LineStyle>'
                        f'<color>{color}</color><width>3</width></LineStyle></Style>'
                        '<LineString><coordinates>' +
                        " ".join(f"{p[1]},{p[0]},0" for p in run) +
                        '</coordinates></LineString></Placemark>\n')
        f.write('</Document>\n</kml>\n')

    # ── GeoJSON（点 FeatureCollection + 路线 MultiLineString） ──
    feats = [{
        "type": "Feature",
        "properties": {"name": a["name"], "kind": a["kind"], "vol": a["vol"],
                       "today": a.get("today"), "conf": a.get("conf"),
                       "src": a.get("src"), "li": a.get("li"),
                       "seg": a.get("seg"), "basis": a.get("basis")},
        "geometry": {"type": "Point",
                     "coordinates": [a["pos"][1], a["pos"][0]]},
    } for a in seq if a.get("pos")]
    lines = []
    for seg in (1, 2):
        run = []
        for a in seq:
            if not a.get("pos") or a["seg"] != seg:
                continue
            if a.get("jump"):
                if len(run) > 1:
                    lines.append(run)
                run = [a["pos"]]
            else:
                run.append(a["pos"])
        if len(run) > 1:
            lines.append(run)
    feats.append({
        "type": "Feature",
        "properties": {"name": "玄奘路线（去程+归程，跳段断线）",
                       "note": "坐标 src=derived 今地考订示意",
                       "liTotal": m["liParsed"], "li2km": m["li2km"],
                       "kmApprox": m["liKm"]},
        "geometry": {"type": "MultiLineString",
                     "coordinates": [[[p[1], p[0]] for p in run] for run in lines]},
    })
    with io.open(os.path.join(OUT, "西域经纬-路线.geojson"), "w",
                 encoding="utf-8", newline="\n") as f:
        json.dump({"type": "FeatureCollection",
                   "name": "西域经纬 · 玄奘路线",
                   "features": feats}, f, ensure_ascii=False, indent=1)

    print(f"导出 {len(seq)} 行国表 · {len(lines)} 段折线 → docs/export/")


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
