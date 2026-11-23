# -*- coding: utf-8 -*-
"""《西域经纬》研究论文排印 → docs/西域经纬-论文.pdf（学 HHH/XXK build_paper_pdf.py）
数字唯一来源：docs/stats.json——出不了脚本的数字不许出现。
行文结构镜像 docs/ANALYSIS.md（全书与路线/释门名物/四述/条目篇幅/结论提要）；
方法与边界文字自 ANALYSIS.md 原样抽取（md↔PDF 联动，lint 哨兵校验新鲜度）。
配色沿站点沙金 #9a5b2a。"""
import io
import json
import os
import re
import subprocess
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, HRFlowable, Image,
                                PageTemplate, Paragraph, Spacer, Table,
                                TableStyle)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "西域经纬-论文.pdf")
STATS = json.load(io.open(os.path.join(ROOT, "docs", "stats.json"),
                          encoding="utf-8"))
FIGS_DIR = os.path.join(ROOT, "docs", "figs")
NEED_FIGS = ["fig1_route.png", "fig2_four.png"]
if not all(os.path.isfile(os.path.join(FIGS_DIR, f)) for f in NEED_FIGS):
    subprocess.run([sys.executable, "-X", "utf8",
                    os.path.join(ROOT, "tools", "build_paper_figs.py")],
                   check=True)

pdfmetrics.registerFont(TTFont("KaiTi", r"C:\Windows\Fonts\STKAITI.TTF"))
pdfmetrics.registerFont(TTFont("YaHei", r"C:\Windows\Fonts\msyh.ttc",
                               subfontIndex=0))

INK = colors.HexColor("#2e2a26")
INK_MID = colors.HexColor("#5a5049")
GOLD = colors.HexColor("#9a5b2a")
GOLD_D = colors.HexColor("#6e3d18")
LINE = colors.HexColor("#c9b89b")

H1 = ParagraphStyle("H1", fontName="YaHei", fontSize=17, leading=24,
                    textColor=GOLD_D, spaceAfter=6, spaceBefore=4)
H2 = ParagraphStyle("H2", fontName="YaHei", fontSize=12.5, leading=18,
                    textColor=GOLD_D, spaceBefore=10, spaceAfter=4)
BODY = ParagraphStyle("BODY", fontName="KaiTi", fontSize=10.5, leading=17.5,
                      textColor=INK, alignment=TA_JUSTIFY, firstLineIndent=21)
SMALL = ParagraphStyle("SMALL", fontName="KaiTi", fontSize=8.5, leading=13,
                       textColor=INK_MID)
TITLE = ParagraphStyle("TITLE", fontName="YaHei", fontSize=21, leading=30,
                       textColor=GOLD_D, alignment=TA_CENTER, spaceAfter=2)
SUB = ParagraphStyle("SUB", fontName="KaiTi", fontSize=10.5, leading=16,
                     textColor=INK_MID, alignment=TA_CENTER)

M = STATS["meta"]


def md_sections():
    t = io.open(os.path.join(ROOT, "docs", "ANALYSIS.md"),
                encoding="utf-8").read()
    parts = {}
    cur = None
    for ln in t.split("\n"):
        if ln.startswith("## "):
            cur = ln[3:].strip()
            parts[cur] = []
        elif cur is not None:
            parts[cur].append(ln)
    return {k: "\n".join(v).strip() for k, v in parts.items()}


def md_paras(md):
    out = []
    for block in md.split("\n\n"):
        block = block.strip()
        if not block or block.startswith("|") or block.startswith("——"):
            continue
        block = re.sub(r"[*>]", "", block)
        out.append(block.replace("\n", " "))
    return out


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(.5)
    canvas.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm)
    canvas.setFont("KaiTi", 8)
    canvas.setFillColor(INK_MID)
    canvas.drawString(18 * mm, 9.5 * mm, "西域经纬 · 大唐西域记数字人文站")
    canvas.drawRightString(A4[0] - 18 * mm, 9.5 * mm, f"{canvas.getPageNumber()}")
    canvas.restoreState()


def main():
    sec = md_sections()
    doc = BaseDocTemplate(OUT, pagesize=A4,
                          leftMargin=18 * mm, rightMargin=18 * mm,
                          topMargin=16 * mm, bottomMargin=18 * mm)
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height,
                  id="f")
    doc.addPageTemplates([PageTemplate(id="p", frames=[frame],
                                       onPage=footer)])
    st = []
    st.append(Paragraph("西域经纬：玄奘路线的数字人文重建", TITLE))
    st.append(Paragraph("——《大唐西域记》十二卷 138 国 · 方位里数链 · 去归程舆图", SUB))
    st.append(Spacer(1, 2 * mm))
    st.append(HRFlowable(width="100%", thickness=1.1, color=GOLD))
    st.append(Spacer(1, 3 * mm))
    st.append(Paragraph(
        f"语料：文渊阁四库全书本（kanripo KR2k0137）十二卷净文 {M['chars']:,} 字 · "
        f"音义注 {M['notes']} 条；国条目 {M['entries']} 条/{M['countries']} 国；"
        f"方位里数链 {M['legsParsed']} 段计 {M['liParsed']:,} 里≈{M['liKm']:,} km。"
        f"凡数字出自 tools/build_stats.py。", SMALL))
    st.append(Spacer(1, 2 * mm))
    for name in ["一、全书与路线", "二、释门名物频次", "三、四述分布",
                 "四、条目篇幅", "五、结论提要"]:
        md = sec.get(name, "")
        st.append(Paragraph(name, H2))
        for p in md_paras(md):
            st.append(Paragraph(p, BODY))
            st.append(Spacer(1, 1.2 * mm))
        if name == "一、全书与路线":
            st.append(Spacer(1, 2 * mm))
            st.append(Image(os.path.join(FIGS_DIR, "fig1_route.png"),
                            width=doc.width, height=doc.width * 0.68))
            st.append(Paragraph("图 1 · 玄奘路线总览（148 锚点，去程青蓝/归程绛红，"
                                "跳段断线；示意坐标 src=derived）", SMALL))
        if name == "三、四述分布":
            st.append(Spacer(1, 2 * mm))
            st.append(Image(os.path.join(FIGS_DIR, "fig2_four.png"),
                            width=doc.width, height=doc.width * 0.375))
            st.append(Paragraph("图 2 · 四述分布与卷幅（数字出自 stats.json）", SMALL))
    # 附表：同域对照（若桥数据在）
    qg = os.path.join(ROOT, "data", "xref_qg.js")
    if os.path.isfile(qg):
        raw = io.open(qg, encoding="utf-8").read()
        Q = json.loads(re.search(r"window\.XYJ_QG = (\{.*\});",
                                 raw, re.S).group(1))
        st.append(Paragraph("附：宋云—玄奘同域对照（110 年之隔的两条西行路）", H2))
        rows = [["宋云（518–521）", "玄奘（629–645）", "距 km"]]
        for p in Q["pairs"]:
            rows.append([p["sy"]["name"], p["xz"]["name"],
                         str(p["dist"]) if p["dist"] is not None else "概念对"])
        t = Table(rows, colWidths=[doc.width * .42, doc.width * .42,
                                   doc.width * .16])
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "KaiTi"),
            ("FONTNAME", (0, 0), (-1, 0), "YaHei"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("TEXTCOLOR", (0, 0), (-1, 0), GOLD_D),
            ("GRID", (0, 0), (-1, -1), .4, LINE),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#f5f2e3")]),
        ]))
        st.append(t)
    doc.build(st)
    print("PDF →", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
