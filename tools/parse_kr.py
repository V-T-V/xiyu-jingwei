# -*- coding: utf-8 -*-
"""西域经纬 · Phase 1：mandoku 解析（KR2k0137《大唐西域记》十二卷）
输入: data_raw/kr/KR2k0137_000..012.txt（文淵閣四庫全書本，mandoku 格式）
输出: data/intermediate/parsed.json   全卷结构化（净文 + 音注层 + 字数）
      data/vol/vNN.txt                阅读层纯净文本（简体化，一段一行=一卷）
口径:
  · org 头（# 行）与 <pb:…> 页标剔除；行尾 ¶ 剔除；全角空格缩进剔除
  · 注释层：四库本双行小字音注/义注，mandoku digitized as (A/B)(C/) ——
    「/」为原书栏位断处：解码 = 去栏断斜杠 + 相邻括号拼接（(居/勿)(反/)=居勿反）
  · 净文 = 剥离全部（…）注；音注层记 {pos(净文位), text(解码后注文)} 供前端小字渲染
  · 繁→简：opencc t2s + 手工异体补表（𤣥→玄 等 t2s 不覆盖者）；缺字 □ 存疑保留
  · 卷首「X國」计数行与国名目录行保留在 vol.head（build_route 依赖）
"""
import io
import json
import os
import re
import sys

import opencc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KR_DIR = os.path.join(ROOT, "data_raw", "kr")
OUT = os.path.join(ROOT, "data", "intermediate", "parsed.json")
VOL_DIR = os.path.join(ROOT, "data", "vol")
os.makedirs(VOL_DIR, exist_ok=True)

CC = opencc.OpenCC("t2s")
# t2s 不覆盖的异体/避讳/俗字补表（实测收集）
VARIANTS = {
    "𤣥": "玄", "𡨴": "宁", "䖏": "处", "啚": "图", "劒": "剑", "劍": "剑",
    "虵": "蛇", "龍": "龙", "竒": "奇", "嶽": "岳", "歴": "历", "厯": "历",
    "旣": "既", "卽": "即", "兎": "兔", "鷄": "鸡", "觀": "观", "壻": "婿",
    "屛": "屏", "菴": "庵", "皷": "鼓", "峩": "峨", "桞": "柳", "暁": "晓",
    "麤": "粗", "毘": "毗", "䖝": "虫", "亝": "齐", "萬": "万",
    "掲": "揭", "䭾": "驮", "䌸": "缚", "莵": "菟", "菆": "丛", "飱": "餐",
    "拏": "拿", "咤": "咤", "秊": "年", "甞": "尝", "覩": "睹", "觝": "抵",
    "屐": "屐", "毳": "毳", "羶": "膻", "觶": "觯", "賸": "剩", "僃": "备",
    "跱": "峙", "埶": "艺", "菓": "果", "煖": "暖", "晠": "盛", "汭": "汭",
    "髙": "高", "舎": "舍", "壮": "壮", "决": "决",
    chr(0x47E6): "跋",      # 䟦 禄迦
    chr(0x4338): "缚",      # 䌸 伽浪/䌸喝
    chr(0x2239E): "弘", "𫄙": "纠", chr(0x2765E): "驼", chr(0xF911): "崎",
    chr(0x20597): "冥", chr(0x26D6F): "葬", chr(0x26659): "胤",
    chr(0x2871E): "鍮",
}

NUM_CN = "一二三四五六七八九十百千零"


def simplify(s: str) -> str:
    s = CC.convert(s)          # 先 t2s（其少数映射会产出扩展区异体，如 縛→䌸）
    for k, v in VARIANTS.items():
        s = s.replace(k, v)
    return s


def decode_notes(raw: str):
    """org 头剔除 → 页标/¶/空白剔除 → 双行注解码。
    返回 segments: [(kind, text)]，kind ∈ text|note。"""
    lines = []
    for ln in raw.split("\n"):
        if ln.startswith("#"):
            continue                                   # org 头
        ln = re.sub(r"<pb:[^>]*>", "", ln)              # 页标
        ln = ln.replace("¶", "").replace("\u3000", "")
        ln = ln.strip()
        if ln:
            lines.append(ln)
    joined = "".join(lines)
    # 相邻括号拼接（原书栏位断处）：(居/勿)(反/) → (居勿反)
    prev = None
    while prev != joined:
        prev = joined
        joined = re.sub(r"）\s*（", "", joined)
    # 切分 text/note
    segs, buf = [], []
    depth = 0
    for ch in joined:
        if ch == "（" or ch == "(":
            if depth == 0 and buf:
                segs.append(("text", "".join(buf)))
                buf = []
            depth += 1
            buf.append("（")
        elif ch == "）" or ch == ")":
            if depth > 0:
                depth -= 1
                buf.append("）")
                if depth == 0:
                    segs.append(("note", "".join(buf)))
                    buf = []
            # 孤立闭括号（缺字残注）：忽略
        else:
            buf.append(ch)
    if buf:
        segs.append(("text", "".join(buf)))
    return segs


def main():
    vols = []
    for v in range(1, 13):
        raw = io.open(os.path.join(KR_DIR, f"KR2k0137_{v:03d}.txt"),
                      encoding="utf-8").read()
        segs = decode_notes(raw)
        # 注内去栏断斜杠 + 简体化；净文简体化
        clean_parts, notes = [], []
        for kind, txt in segs:
            if kind == "note":
                body = txt[1:-1].replace("/", "")      # / = 原书栏断
                notes.append({"pos": len("".join(clean_parts)),
                              "text": simplify(body)})
            else:
                clean_parts.append(simplify(txt))
        clean = "".join(clean_parts)
        vols.append({"vol": v, "clean": clean, "notes": notes,
                     "chars": len(clean), "noteCount": len(notes)})
        io.open(os.path.join(VOL_DIR, f"v{v:02d}.txt"), "w",
                encoding="utf-8", newline="\n").write(clean + "\n")
    total = sum(v["chars"] for v in vols)
    notes_total = sum(v["noteCount"] for v in vols)
    # 常见标点与汉字占比 sanity（本底本无句读）
    sample = "".join(v["clean"] for v in vols)
    han = sum(1 for c in sample if "\u4e00" <= c <= "\u9fff")
    out = {"vols": vols, "charsTotal": total, "notesTotal": notes_total,
           "hanRatio": round(han / max(total, 1), 4)}
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(
        json.dumps(out, ensure_ascii=False))
    for v in vols:
        print(f"卷{v['vol']:>2}  净文 {v['chars']:>6,} 字  注 {v['noteCount']:>3} 条")
    print(f"合计  净文 {total:,} 字  注 {notes_total} 条  汉字占比 {out['hanRatio']:.1%}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace") if hasattr(
        sys.stdout, "reconfigure") else None
    main()
