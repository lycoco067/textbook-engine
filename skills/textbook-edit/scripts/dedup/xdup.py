#!/usr/bin/env python3
"""장 사이 중복 후보 뽑기.
1) 말씀 블록 성구가 몇 장에 실렸나 (3장 이상이면 후보)
2) 표 머리줄이 같은 표
3) 문단 문자 6-gram 겹침 (다른 장 문단끼리, 기준 이상)
사용: BOOK_ROOT=<책 폴더> python3 xdup.py [기준=0.35]
"""
import re, sys, glob, os, itertools
ROOT = os.path.abspath(os.environ.get('BOOK_ROOT', '.'))   # 책 폴더
TH = float(sys.argv[1]) if len(sys.argv) > 1 else 0.35
chs = sorted(glob.glob(f'{ROOT}/chapters/[0-9][0-9]_*.md'))

def body(t):
    t = re.sub(r'^---\n.*?\n---\n', '', t, flags=re.S)
    return t.split('## 한눈에 보기')[0]

verse = {}; tables = {}; paras = []
for p in chs:
    n = os.path.basename(p)[:2]; t = body(open(p, encoding='utf-8').read())
    for m in re.finditer(r'^> — (.+)$', t, re.M):
        verse.setdefault(m.group(1).strip(), set()).add(n)
    for m in re.finditer(r'^(\|[^\n]+\|)\n\|[-| :]+\|', t, re.M):
        tables.setdefault(re.sub(r'\s+', '', m.group(1)), []).append(n)
    sec = ''
    for para in re.split(r'\n\s*\n', t):
        s = para.strip()
        if s.startswith('## '): sec = s[3:].split('.')[0]; continue
        if not s or s[0] in '>|#!<-' or len(s) < 80: continue
        z = re.sub(r'<[^>]+>|\*\*|\s', '', s)
        paras.append((n, sec, s[:60], {z[i:i+6] for i in range(len(z) - 5)}))

print('## 말씀 블록 3장 이상')
for v, s in sorted(verse.items(), key=lambda x: -len(x[1])):
    if len(s) >= 3: print(f'- {v}: {", ".join(sorted(s))}')
print('\n## 같은 표 머리(2장 이상)')
for h, s in tables.items():
    if len(set(s)) >= 2: print(f'- {h[:80]}: {", ".join(s)}')
print(f'\n## 문단 겹침 ≥ {TH}')
for a, b in itertools.combinations(paras, 2):
    if a[0] == b[0]: continue
    sc = len(a[3] & b[3]) / max(1, min(len(a[3]), len(b[3])))
    if sc >= TH:
        print(f'- {sc:.2f} {a[0]}§{a[1]} 「{a[2]}」 ↔ {b[0]}§{b[1]} 「{b[2]}」')
