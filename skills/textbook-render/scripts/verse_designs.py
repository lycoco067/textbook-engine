#!/usr/bin/env python3
"""말씀(성경 인용) 블록 디자인 8종 — render_bw.py 가 pandoc 이 뽑은 <blockquote> 를 바꿔 끼운다.

원래 요한복음 3부 디자인 시안(.claude/skills/textbook-design/scripts/common/templates.py)의 m1~m7 이다.
글자는 그대로, 마크업만 바꾼다. CSS 는 assets/bw/verse_designs.css.

book.conf 의 VERSE_DESIGN 으로 고른다:
  ""                  기본 인용 상자 그대로 (기존 책)
  "rotate"            폐기(M2·M5j)를 뺀 6종을 돌려 쓴다 — 같은 디자인이 연달아 안 나오게, 덜 쓴 것부터, 긴 인용엔 큰 글씨형을 피한다
  "M4" / "M5b,M2,M7"  그 디자인만(여럿이면 그 안에서 돌려 쓴다)
장 첫머리 제사(장 제목 바로 뒤 인용)는 기본 상자로 둔다(render_bw 는 규격대로 제사를 아예 빼므로 보통 없다).
rotate 배치 규칙(textbook-design 확정 규격 「배치 빈도」, 2026-11-30 엔진 반영):
  - 한 줄짜리(약 40자 이하)는 M7 고정 — 한 줄짜리끼리 붙어도 M7.
  - 그 밖에는 바로 앞 말씀과 같은 종류를 연달아 쓰지 않는다.
  - M1 은 장마다 최대 1개, M1·M6(큰 디자인)은 한 펼침면에 1개 — 쪽 정보가 없어 앞 큰 디자인과 본문 글자 SPREAD 자 이상 떨어져야 쓴다.
"""
import re

LATIN = "'Bodoni 72', 'Didot', 'Georgia', serif"


def verses(bq):
    """blockquote → 절 목록 + 장절. 마지막 줄이 「— 장절」이면 장절로 뗀다."""
    inner = bq[bq.index('<p>') + 3:bq.rindex('</p>')]
    lines = [l for l in re.split(r'<br\s*/?>\s*\n?|\n', inner) if l.strip()]
    ref = ''
    if lines and re.match(r'\s*[—–-]\s', lines[-1]):
        ref = re.sub(r'^\s*[—–-]\s*', '', lines.pop())
    vs = []
    for l in lines:
        m = re.match(r'\s*<strong>(\d+)</strong>\s?(.*)$', l)
        vs.append((m.group(1), m.group(2)) if m else (None, l.strip()))
    return dict(vs=vs, ref=ref, text='\n'.join(lines))


def vlines(v):
    return ''.join('<p class="v">' + (f'<span class="vn">{n}</span>' if n else '') + f'{t}</p>' for n, t in v['vs'])


def m1(v): return f'<div class="m1 lite"><div class="m1-q">“</div><div class="m1-t">{vlines(v)}</div><div class="m-ref">{v["ref"]}</div></div>'
def m2(v): return f'<div class="m2">{vlines(v)}<div class="m-ref">{v["ref"]}</div></div>'
def m3(v): return f'<div class="m3"><div class="m3-box">{vlines(v)}<div class="m-ref">{v["ref"]}</div></div><div class="m3-q">”</div></div>'
def m4(v): return f'<div class="m4"><div class="m4-h"><span class="m-ref">{v["ref"]}</span><i></i></div>{vlines(v)}</div>'


def m5(big, size):
    return lambda v: (f'<div class="m5"><div class="m5-big" style="font-size:{size}">{big}</div><div class="m5-line"></div>'
                      f'<div class="m5-t"><p class="m-ref">{v["ref"]}</p>{vlines(v)}</div></div>')


def m6(v):
    # 사선 뒤 큰 칸에는 절 숫자 대신 장절(예: 요 6:53)만 넣는다 (사용자 지시 2026-10-21)
    line = ('<svg viewBox="0 0 100 100" preserveAspectRatio="none"><line x1="92" y1="2" x2="58" y2="100" stroke="#000" '
            'stroke-width=".35" vector-effect="non-scaling-stroke"/></svg>')
    return f'<div class="m6">{line}<div class="m6-q">“</div>{vlines(v)}<div class="m6-q2">”</div><div class="m6-num">{v["ref"]}</div></div>'


def m7(v): return f'<div class="m7"><div class="m7-q">“</div>{vlines(v)}<div class="m-ref">{v["ref"]}</div></div>'


# 이름, 함수, 설명 — 돌려 쓰는 순서도 이 순서
DES = [('M5b', m5('“', '120pt'), '큰 따옴표 + 동그라미 세로선'),
       ('M4', m4, '굵은 장절 제목 + 뻗는 가로선, 연회색 바탕'),
       ('M2', m2, '위아래 굵은 줄 + 꽉 찬 굵은 글씨'),
       ('M7', m7, '회색 상자 + 큰 따옴표 + 작은 본문'),
       ('M6', m6, '따옴표 + 기울인 굵은 명조 + 사선 + 큰 장절'),
       ('M3', m3, '검정 상자 흰 글씨 + 아래로 흘러내리는 따옴표'),
       ('M5j', m5('“', '92pt'), '세리프 따옴표(작게) + 동그라미 세로선'),   # 원래 J → 따옴표 (사용자 지시 2026-10-21)
       ('M1', m1, '거대한 따옴표 + 가는 큰 글씨')]
FN = {k: f for k, f, _ in DES}
# 폐기: rotate 에서 쓰지 않는다. M2 = 위아래 굵은 줄(사용자 폐기 2026-10-27), M5j = 세리프 따옴표 동그라미 (카탈로그 제외 2026-10-22). 이름으로 직접 지정하면 쓸 수는 있다.
RETIRED = {'M2', 'M5j'}
LIMIT = {'M6': 80, 'M1': 110, 'M2': 170}   # 이보다 긴 인용(글자 수)엔 쓰지 않는다
ONE_LINE = 40          # 이 글자 수 이하 = 한 줄짜리 → M7
BIG = {'M1', 'M6'}     # 한 펼침면에 1개
SPREAD = 2400          # 펼침면 하나 ≈ 본문 글자 수(12pt·표준 그리드 한 쪽 약 1,200자)

BQ = re.compile(r'<blockquote>\s*<p>.*?</p>\s*</blockquote>', re.S)


def apply(html, mode):
    """mode = book.conf VERSE_DESIGN. 빈 값이면 html 그대로."""
    mode = (mode or '').strip()
    if not mode:
        return html
    names = [k for k, _, _ in DES if k not in RETIRED] if mode == 'rotate' else [x.strip() for x in mode.split(',') if x.strip()]
    bad = [n for n in names if n not in FN]
    assert not bad, ('VERSE_DESIGN 에 없는 디자인', bad, '가능:', list(FN))
    used = {k: 0 for k in names}
    prev = None
    rot = mode == 'rotate'
    st = {'ch': -1, 'm1_ch': None, 'big_at': None}

    def plain_len(a, b):
        return len(re.sub(r'<[^>]+>|\s', '', html[a:b]))

    def sub(m):
        nonlocal prev
        before = html[:m.start()].rstrip()
        if before.endswith('</h1>'):            # 장 제사는 기본 상자
            return m.group(0)
        v = verses(m.group(0))
        if not v['ref']:                         # 장절 없는 인용(성경 아님)은 그대로
            return m.group(0)
        L = len(re.sub(r'<[^>]+>|\s', '', v['text']))
        ch = html.count('<h1', 0, m.start())
        if rot and L <= ONE_LINE and 'M7' in FN:   # 한 줄짜리 = M7 고정(연달아도)
            pick = 'M7'
        else:
            def allowed(k):
                if k == prev and len(names) > 1:
                    return False
                if L > LIMIT.get(k, 10 ** 6):
                    return False
                if rot and k == 'M1' and st['m1_ch'] == ch:
                    return False
                if rot and k in BIG and st['big_at'] is not None and plain_len(st['big_at'], m.start()) < SPREAD:
                    return False
                return True
            ok = [k for k in names if allowed(k)]
            if not ok:
                return m.group(0)
            pick = min(ok, key=lambda k: (used[k], names.index(k)))
        if pick == 'M1':
            st['m1_ch'] = ch
        if pick in BIG:
            st['big_at'] = m.end()
        used[pick] = used.get(pick, 0) + 1; prev = pick
        return f'<div class="vb" data-d="{pick}">' + FN[pick](v) + '</div>'

    out = BQ.sub(sub, html)
    print('[verse] 말씀 디자인', {k: n for k, n in used.items() if n})
    return out
