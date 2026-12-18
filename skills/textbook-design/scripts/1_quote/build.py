# row1 말씀 — ref_quote-design ref_01~07 유형을 책 여러 장의 실제 인용 블록에 입힌다(한 쪽씩).
# 목표 인용이 들어 있는 소제목부터 원고 순서대로 한 쪽을 채운다. 그 쪽의 다른 인용도 같은 디자인.
import json, sys, os
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from templates import *
from bookpages import folio_of
CSS = DESIGN_CSS

SUB = 'row1_quote'
PART = {n: k for k, rng in enumerate([(1, 5), (6, 13), (14, 21), (22, 29), (30, 39), (40, 48)], 1) for n in range(rng[0], rng[1] + 1)}

def starts(c, i):
    """목표 인용이 쪽 안에 드는 시작점 후보 — 그 앞 소제목, 그 앞 소제목 바로 뒤 문단들."""
    hs = [k for k in range(i + 1) if c.body[k].startswith('<h2')]
    cand = [hs[-1]] + [k for k in range(hs[-1] + 1, i) if c.body[k].startswith('<p')][:4]
    if len(hs) > 1: cand.append(hs[-2])
    return cand

JOBS = [  # (파일명, ref 번호, 장, 목표 인용 위치, 디자인, 설명)
    ('M1_ch47', 'ref_01', 47, 71, 'm1', '거대한 따옴표 + 가는 큰 글씨 + 그림(카라바조 「의심하는 도마」)'),
    ('M2_ch16', 'ref_02', 16, 9, m2, '위아래 굵은 줄 + 꽉 찬 굵은 글씨'),
    ('M3_ch24', 'ref_03', 24, 17, m3, '검정 상자 흰 글씨 + 아래로 흘러내리는 따옴표'),
    ('M4_ch36', 'ref_04', 36, 10, m4, '굵은 장절 제목 + 뻗는 가로선, 연회색 바탕'),
    ('M5b_ch1', 'ref_05', 1, 21, m5('“', '120pt'), 'b · 큰 따옴표 + 동그라미 세로선 (선호안)'),
    ('M5j_ch38', 'ref_05', 38, 16, m5('J', '92pt'), 'j · 세리프 J + 동그라미 세로선'),
    ('M6_ch8', 'ref_06', 8, 52, m6, '따옴표 + 기울인 굵은 명조 + 사선 + 큰 절 숫자'),
    ('M7_ch44', 'ref_07', 44, 40, m7, '회색 상자 + 큰 따옴표 + 작은 본문'),
]
man = []
for name, ref, n, ti, fn, desc in JOBS:
    if only := os.environ.get('ONLY'):
        if name not in only.split(','): continue
    c = Ch(n)
    out, first = [], True
    for b in c.body:
        if is_verse(b):
            v = verses(b)
            if fn == 'm1':
                out.append(m1(v, ('m1_thomas.jpg', '카라바조, 「의심하는 도마」(1601–02) 부분') if first and b == c.body[ti] else None))
            else:
                out.append(fn(v))
            first = first and b != c.body[ti]
        else:
            out.append(b)
    best = None
    for j in starts(c, ti):
        bx, (rest, used) = flow([STD()], out[j:], CSS, measure=True)
        inside = len(out) - len(rest) > ti
        print('    start', j, 'used', round(used[0], 1), 'target in' if inside else 'target OUT')
        if inside and (best is None or used[0] > best[0] + 1): best = (used[0], bx, j)
        if inside and used[0] > 238: break
    bx, j = best[1], best[2]
    F = folio_of(c.body[j])[1]
    write(SUB, name, [page(bx[0] + chrome(F, runhead_of(c)))], CSS)
    man.append(dict(row=1, ref=ref, file=f'{SUB}/{name}.png', pdf=f'{SUB}/{name}.pdf', ch=n, part=PART[n], title=c.title, desc=desc, pos=where(c, ti), folio=[F]))
mf = f'{OUT}/scripts/_man_row1.json'
old = json.load(open(mf)) if os.path.exists(mf) and os.environ.get('ONLY') else []
keep = {m['file'] for m in man}
json.dump([m for m in old if m['file'] not in keep] + man, open(mf, 'w'), ensure_ascii=False, indent=1)
