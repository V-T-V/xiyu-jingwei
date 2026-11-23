# -*- coding: utf-8 -*-
"""西域经纬 · 全站版本 bump（sed 逐文件替换，勿手列清单）
用法: python tools/bump_version.py OLD NEW   （如 python tools/bump_version.py 1 2）
范围: index.html sw.js tests/*.html 中 ?v=OLD → ?v=NEW；sw.js VERSION = "vOLD" → vNEW
"""
import glob
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if len(sys.argv) != 3:
    print(__doc__)
    sys.exit(2)
old, new = sys.argv[1], sys.argv[2]

files = ["index.html", "sw.js", "3d.html"] + sorted(
    glob.glob(os.path.join(ROOT, "tests", "*.html")))
n = 0
for f in files:
    p = f if os.path.isabs(f) else os.path.join(ROOT, f)
    if not os.path.exists(p):
        continue
    t = io.open(p, encoding="utf-8").read()
    t2 = t.replace(f"?v={old}", f"?v={new}")
    if f == "sw.js":
        t2 = t2.replace(f'VERSION = "v{old}"', f'VERSION = "v{new}"')
    if t2 != t:
        io.open(p, "w", encoding="utf-8", newline="\n").write(t2)
        n += 1
        print(f"bumped {os.path.basename(p)}")
print(f"共 {n} 文件 v{old} → v{new}")
