# -*- coding: utf-8 -*-
"""西域经纬 · Phase 0 抓取（kanripo KR2k0137《大唐西域记》十二卷）
数据源: https://github.com/kanripo/KR2k0137
  文淵閣四庫全書本《大唐西域記》——唐·玄奘譯述·辯機撰，十二卷。
  _000 提要 · _001.._012 卷一至卷十二。
输出: data_raw/kr/KR2k0137_NNN.txt   mandoku 原文（UTF-8 原样存档，不进 git）
用法: python tools/fetch_kr.py            # 断点续抓（已存在且非空跳过）
      python tools/fetch_kr.py --force
（范式承 XXK fetch_kr.py：重试 5 次指数退避 + 限速 ≥0.5s + UA 自报家门）
"""
import os
import sys
import time

import requests

BASE = "https://raw.githubusercontent.com/kanripo/KR2k0137/master"
FILES = [f"KR2k0137_{i:03d}" for i in range(0, 13)]     # _000.._012

SESSION = requests.Session()
SESSION.trust_env = False        # 环境代理不可靠——直连
HEADERS = {
    "User-Agent": "XYJ-Jingwei/0.1 (datang-xiyuji digital-humanities site build; "
                  "kanripo archival fetch; contact: local builder)",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "data_raw", "kr")
os.makedirs(OUT_DIR, exist_ok=True)


def fetch_one(fid: str, force: bool) -> str:
    path = os.path.join(OUT_DIR, f"{fid}.txt")
    if not force and os.path.exists(path) and os.path.getsize(path) > 200:
        return "缓存"
    url = f"{BASE}/{fid}.txt"
    last = None
    for attempt in range(5):
        try:
            r = SESSION.get(url, headers=HEADERS, timeout=40)
            r.raise_for_status()
            r.encoding = "utf-8"
            if len(r.text) < 500:
                raise RuntimeError(f"过短（{len(r.text)} 字节），疑路径变动")
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(r.text)
            return f"{len(r.text):,}B"
        except Exception as e:
            last = e
            if attempt == 4:
                raise
            wait = 4 * (attempt + 1)          # 4/8/12/16s 指数退避
            print(f"  重试 {fid}（第{attempt + 1}次）: {e} —— {wait}s 后再试")
            time.sleep(wait)
    raise last


def main():
    force = "--force" in sys.argv
    for fid in FILES:
        tag = fetch_one(fid, force)
        print(f"[{tag if tag in ('缓存',) else '抓取 ' + tag}] {fid}")
        if tag not in ("缓存",):
            time.sleep(1.0)                    # 礼貌限速（≥0.5s）
    total = sum(os.path.getsize(os.path.join(OUT_DIR, f + ".txt")) for f in FILES)
    print(f"\n{len(FILES)} 文件 · 共 {total:,} 字节 → data_raw/kr/")


if __name__ == "__main__":
    main()
