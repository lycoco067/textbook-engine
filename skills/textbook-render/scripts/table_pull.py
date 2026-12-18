#!/usr/bin/env python3
"""표 빈칸 메우기 — 표가 통째로 다음 쪽으로 밀려 앞 쪽 아래가 크게 비면, 표 뒤 글을 끌어올려 빈칸을 채운다.

계시록 2026-12-05 사용자: 표는 중간에서 안 잘리게(R8) 통째로 넘기되, "전 장에 쪽 자리가 있는데 넘어가는" 경우만 막자.
글이 표와 떨어지는 건 괜찮다 — 표를 받는 문단에 "(아래 표)"를 붙여 독자가 표를 찾아가게 한다.

규칙:
  - 후보: 표가 다음 쪽 맨 위로 밀려, 앞 쪽 본문 칸의 아래 BLANK_MIN(25%) 이상이 빈 곳.
  - 처리: 표를 뒤따르는 문단(<p>·<ul>·<ol>) 뒤로 하나씩 옮겨 본다. 앞 쪽 빈칸이 BLANK_MIN 아래로 줄어드는 가장 적은 수에서 멈춘다.
  - 넘지 않는 선: 꼭지·소제목(h1~h3), 말씀 블록과 그 여는 문단(p.lead), 그림, 다른 표. 이 앞에서 멈추고, 그래도 못 채우면 그대로 둔다.
  - 표가 옮겨지면 표 바로 앞 문단 끝 마침표 앞에 "(아래 표)"를 붙인다. 앞이 문단이 아니면 붙이지 않는다.
표는 그대로 통째(page-break-inside: avoid)라 중간에서 잘리지 않는다.

사용(엔진 venv 의 python, weasyprint 필요):  python table_pull.py body.html   → body.html 을 고쳐 쓰고 옮긴 표를 출력
"""
import re
import sys

from weasyprint import HTML

BLANK_MIN = 0.25     # 앞 쪽 본문 칸에서 비는 비율이 이 이상일 때만 옮긴다(2026-12-05 사용자 확정). 두 번째 인자로 % 를 주면 그 값
MAX_STEP = 4         # 표 뒤로 넘길 수 있는 블록 수
REF = '(아래 표)'
TABLE = re.compile(r'<table\b.*?</table>', re.S)
# 표 뒤에서 넘을 수 있는 블록: 그림·여는 문단이 아닌 문단, 목록
MOVABLE = re.compile(r'\s*(<p(?![^>]*class="lead")[^>]*>(?:(?!<img|<svg).)*?</p>|<ul\b.*?</ul>|<ol\b.*?</ol>)', re.S)


def mark(h):
    n = 0

    def _t(m):
        nonlocal n
        n += 1
        return f'<div id="tpm{n}" style="height:0"></div><div id="tpw{n}">{m.group(0)}</div><div id="tpe{n}" style="height:0"></div>'
    return TABLE.sub(_t, h), n


def layout(h):
    doc = HTML(string=h).render()
    pos = {}
    for pi, p in enumerate(doc.pages):
        pb = p._page_box
        top = pb.content_box_y()
        bottom = top + pb.height
        for k, v in p.anchors.items():
            if k.startswith('tp'):
                pos[k] = (pi, v[1], top, bottom)
    return pos


def blank(pos, n):
    """표가 다음 쪽으로 밀렸으면 앞 쪽 빈칸 비율, 아니면 0."""
    m, w = pos.get(f'tpm{n}'), pos.get(f'tpw{n}')
    if not m or not w or w[0] != m[0] + 1:
        return 0.0
    _, y, top, bottom = m
    return max(0.0, (bottom - y) / (bottom - top))


def move(h, n, k):
    """표 n 을 뒤따르는 블록 k 개 뒤로 옮긴다. 넘을 블록이 모자라면 None."""
    s = h.index(f'<div id="tpm{n}"')
    e = h.index(f'<div id="tpe{n}"')
    e = h.index('</div>', e) + 6
    block, rest = h[s:e], h[e:]
    at = 0
    for _ in range(k):
        mm = MOVABLE.match(rest, at)
        if not mm:
            return None
        at = mm.end()
    return h[:s] + rest[:at] + block + rest[at:]


def add_ref(h, n):
    """옮긴 표 원래 자리 바로 앞 문단 끝 마침표 앞에 (아래 표)를 붙인다."""
    s = h.index(f'<div id="tpm{n}"')
    m = re.search(r'(<p[^>]*>)((?:(?!</p>).)*)</p>\s*$', h[:s], re.S)
    if not m or REF in m.group(2):
        return h
    inner = m.group(2)
    mm = re.search(r'([.!?。])((?:</[a-z]+>)*)\s*$', inner)
    new = inner[:mm.start()] + REF + inner[mm.start():] if mm else inner + ' ' + REF
    return h[:m.start(2)] + new + h[m.end(2):]


def strip(h):
    h = re.sub(r'<div id="tp[me]\d+" style="height:0"></div>', '', h)
    return re.sub(r'<div id="tpw\d+">(.*?</table>)</div>', r'\1', h, flags=re.S)


def run(path):
    h = open(path, encoding='utf-8').read()
    h, total = mark(h)
    pos = layout(h)
    cands = {n: blank(pos, n) for n in range(1, total + 1)}
    cands = {n: b for n, b in cands.items() if b >= BLANK_MIN}
    print(f'표 {total}개 중 앞 쪽 빈칸 {int(BLANK_MIN * 100)}% 이상 {len(cands)}곳', flush=True)
    base = h
    # 표마다 처음 자리를 기억해 두고, 한 회차에 모든 후보를 k 칸씩 같이 시험한다
    done, step = {}, 1
    left = dict(cands)
    while left and step <= MAX_STEP:
        trial = base
        tried = {}
        for n in left:
            t = move(trial, n, step)
            if t is not None:
                trial, tried[n] = t, step
        if not tried:
            break
        pos = layout(trial)
        for n in list(left):
            if n not in tried:
                print(f'표 보류: 표 {n} 뒤에 끌어올릴 글이 모자람(빈칸 {left[n]:.0%})')
                del left[n]
                continue
            b = blank(pos, n)
            if b < BLANK_MIN:
                done[n] = (cands[n], b, step)
                del left[n]
        # 성공한 표만 기준 원고에 반영한다
        base2 = h
        for n, (_, _, k) in done.items():
            base2 = move(base2, n, k)
        base = base2
        step += 1
    for n in left:
        print(f'표 보류: 표 {n} 블록 {MAX_STEP}개를 넘겨도 빈칸이 {BLANK_MIN:.0%} 이상')
    for n in done:
        base = add_ref(base, n)
    pos = layout(base)
    for n, (b0, _, k) in sorted(done.items()):
        print(f'표 올림: 표 {n} 본문 {pos[f"tpw{n}"][0] + 1}쪽째, 앞 쪽 빈칸 {b0:.0%}→{blank(pos, n):.0%}, 글 {k}블록 앞으로')
    print('표 빈칸 메움', len(done), '곳')
    open(path, 'w', encoding='utf-8').write(strip(base))


if __name__ == '__main__':
    if len(sys.argv) > 2:   # 기준 비율(%) — book.conf BW_TABLE_PULL 이 "1" 이 아닌 숫자면 그 %(계시록 2026-12-05 사용자 "표는 아래로 보내고 글자를 올려" → 10)
        BLANK_MIN = int(sys.argv[2]) / 100
    run(sys.argv[1])
