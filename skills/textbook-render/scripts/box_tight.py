#!/usr/bin/env python3
"""말씀 상자 언저리 빈칸 메우기 — 상자 여백·여는 문단 묶음 때문에 글이 다음 쪽으로 밀려 앞 쪽 아래가 비는 곳만 고친다.

계시록 2026-12-05 사용자: "빈칸 뒤에 올 수 있는 글·말씀 상자는 올린다"(66→67쪽 「말씀 박스를 올려」, 33→34쪽 「올려야 하는데」).

세 경우(쪽 하나씩 시험해 올라오면 확정, 아니면 되돌린다):
  A. M3(검정 상자 + 상자 아래로 흘러내리는 큰 따옴표)가 쪽 마지막 블록인데 다음 문단이 다음 쪽으로 넘어감
     → 그 상자만 아래 여백 30mm 를 TIGHT(16mm)로. 따옴표 잉크는 상자 아래 약 10mm 에서 끝난다(본문 139·168·185쪽).
  B. M3 상자 자체가 다음 쪽 맨 위로 밀리고 앞 쪽 아래가 MIN_LINES 줄 이상 빔 → 같은 처리(30mm 여백까지 앞 쪽에 들어가야 해서 밀렸다, 66→67쪽).
  C. 여는 문단(p.lead, 말씀 상자와 묶인 짧은 문단)이 상자와 같이 다음 쪽으로 넘어가 앞 쪽 아래가 LEAD_RELEASE 이상 빔
     → 그 문단만 묶음을 풀어 앞 쪽 끝에 남긴다. 상자는 다음 쪽 맨 위(33→34쪽).
다른 상자·여는 문단은 그대로다(쪽 중간 M3 는 30mm, 여는 문단 묶음 유지).

사용(엔진 venv 의 python, weasyprint 필요):  python box_tight.py body.html   → body.html 을 고쳐 쓰고 고친 곳을 출력
"""
import re
import sys

from weasyprint import HTML

TIGHT = '16mm'
MIN_LINES = 3          # B: 앞 쪽 아래 빈 줄 수
LEAD_RELEASE = 0.15    # C: 앞 쪽 본문 칸에서 비는 비율
LINE_PX = 28.8         # 본문 한 줄(21.6pt)
OPEN = '<div class="vb" data-d="M3"><div class="m3">'
FLOW = ('p', 'ul', 'ol')


def mark(h):
    n = m = 0

    def _b(_):
        nonlocal n
        n += 1
        return f'<div class="vb" data-d="M3" id="btv{n}"><div class="m3">'

    def _l(_):
        nonlocal m
        m += 1
        return f'<p class="lead" id="btl{m}">'
    h = re.sub(re.escape(OPEN), _b, h)
    h = re.sub(r'<p class="lead">', _l, h)
    return h, n, m


def pages(h):
    """쪽마다 ([(태그, id)], 아래 빈칸 px, 본문 칸 높이 px)."""
    out = []
    for p in HTML(string=h).render().pages:
        pb = p._page_box
        body = pb.children[0].children[0]
        kids = [b for b in body.children if getattr(b, 'element', None) is not None]
        bottom = pb.content_box_y() + pb.height
        last = max((b.position_y + b.margin_top + b.border_height() for b in kids), default=bottom)
        out.append(([(b.element_tag, b.element.get('id') or '') for b in kids], bottom - last, pb.height))
    return out


def cands(P):
    """{('m3'|'lead', 번호): (쪽 인덱스, 경우)}"""
    out = {}
    for i in range(len(P) - 1):
        (a, blank, height), (b, _, _) = P[i], P[i + 1]
        if not a or not b:
            continue
        if a[-1][1].startswith('btv') and b[0][0] in FLOW:
            out[('m3', int(a[-1][1][3:]))] = (i, 'A')
        if b[0][1].startswith('btv') and blank >= MIN_LINES * LINE_PX:
            out[('m3', int(b[0][1][3:]))] = (i, 'B')
        if b[0][1].startswith('btl') and blank >= LEAD_RELEASE * height:
            out[('lead', int(b[0][1][3:]))] = (i, 'C')
    return out


def apply(h, keys):
    for kind, n in keys:
        if kind == 'm3':
            h = h.replace(f'id="btv{n}"><div class="m3">', f'id="btv{n}"><div class="m3" style="margin-bottom: {TIGHT}">', 1)
        else:
            h = h.replace(f'<p class="lead" id="btl{n}">', f'<p id="btl{n}">', 1)
    return h


def fixed(P, key, case):
    """시험 배치에서 그 곳이 풀렸나: A 는 상자가 더는 쪽 마지막이 아니거나 다음 쪽이 문단으로 안 시작, B·C 는 더는 쪽 맨 위가 아님."""
    bid = ('btv' if key[0] == 'm3' else 'btl') + str(key[1])
    for i, (ids, _, _) in enumerate(P):
        names = [x[1] for x in ids]
        if bid in names:
            if case == 'A':
                return names[-1] != bid or i + 1 >= len(P) or not P[i + 1][0] or P[i + 1][0][0][0] not in FLOW
            return names[0] != bid
    return False


def run(path):
    h = open(path, encoding='utf-8').read()
    h, nb, nl = mark(h)
    c0 = cands(pages(h))
    print(f'M3 상자 {nb}개·여는 문단 {nl}개 중 빈칸 후보 {len(c0)}곳', flush=True)
    ok = []
    if c0:
        P1 = pages(apply(h, c0))
        for key, (i, case) in sorted(c0.items(), key=lambda kv: kv[1][0]):
            good = fixed(P1, key, case)
            if good:
                ok.append(key)
            what = {'A': 'M3 상자 뒤 문단', 'B': 'M3 상자', 'C': '여는 문단'}[case]
            print(f'상자 빈칸 {"메움" if good else "보류"}: 본문 {i + 1}쪽 아래, {what}' + ('' if good else ' (고쳐도 안 올라옴)'))
    h = apply(h, ok)
    h = re.sub(r' id="bt[vl]\d+"', '', h)
    print('상자 빈칸 메움', len(ok), '곳')
    open(path, 'w', encoding='utf-8').write(h)


if __name__ == '__main__':
    run(sys.argv[1])
