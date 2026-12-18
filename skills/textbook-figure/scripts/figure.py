#!/usr/bin/env python3
"""교재 흑백 칠판 그림 7종 생성기 (JSON 한 개 → SVG + PNG).

사용:
  python3 figure.py spec.json --png <책>/assets/NN_이름_칠판.png --svg <책>/_edit/칠판시안/NN_이름_칠판.svg

spec.json 의 "type":
  1 / "timeline"   절기 가로 그래프   (견본 08_세번의목적)
  2 / "contrast"   두 칸 대조         (견본 06_벌집생선)
  3 / "etym"       원어 찾기          (textbook-etym/scripts/etym_figure.py 로 넘김)
  4 / "tree"       계보·갈래 나무     (견본 23_같은교회두사역자)
  5 / "chronology" 연대·족보 막대     (견본 13_에녹동행)
  6 / "three"      세 칸 비교         (견본 21_불쌍한사람세종류)
  7 / "table"      그림 아님. 원고 마크다운 표로 쓴다(references/07_table.md)

좌표·글자 크기 기본값은 2026-12-08 승인 견본 SVG에서 잰 값이다. 바꾸려면 사용자 승인부터.
"""
import argparse, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ETYM = os.path.normpath(os.path.join(HERE, '..', '..', 'textbook-etym', 'scripts', 'etym_figure.py'))

BLACK, DARK, GREY = '#000000', '#333333', '#666666'
W = 960


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def num(v):
    """정수면 정수로, 아니면 소수 한 자리까지 (견본 SVG 좌표 표기와 맞춤)."""
    return str(int(v)) if float(v).is_integer() else f'{v:.1f}'


class Fig:
    def __init__(self, h=600):
        self.h = h
        self.e = []

    def line(self, x1, y1, x2, y2, c=BLACK, w=10, dash=None):
        cap = 'butt' if dash else 'round'
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.e.append(f'<line x1="{num(x1)}" y1="{num(y1)}" x2="{num(x2)}" y2="{num(y2)}" stroke="{c}" '
                      f'stroke-width="{w}" stroke-linecap="{cap}"{d}/>')

    def text(self, x, y, s, size=21, c=GREY):
        if s is None or s == '':
            return
        self.e.append(f'<text x="{num(x)}" y="{num(y)}" text-anchor="middle" font-size="{size}" fill="{c}">{esc(s)}</text>')

    def path(self, d, c=BLACK, w=4, join=False):
        j = ' stroke-linejoin="round"' if join else ''
        self.e.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}"{j} stroke-linecap="round"/>')

    def svg(self):
        h = self.h
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
                f'font-family="\'Apple SD Gothic Neo\',sans-serif" font-weight="700">\n'
                f'<rect x="0" y="0" width="{W}" height="{h}" rx="22" fill="#ffffff"/>\n'
                f'<rect x="16" y="16" width="{W - 32}" height="{h - 32}" rx="16" fill="none" stroke="#444444" stroke-width="8"/>\n')
        return head + '\n'.join(self.e) + '\n</svg>\n'


# ---------------------------------------------------------------- 공통 부품
def cross(f, x, ay, n):
    """십자 눈금. n=1 초림 1/14, 2 재림 7/10, 3 삼림 7/23. 높이 80 < 105 < 130."""
    h = {1: 80, 2: 105, 3: 130}[n]
    c, w = (DARK, 8) if n == 1 else (BLACK, 10)
    top = ay - h
    f.line(x, ay, x, top, c, w)
    for i in range(n):
        y = top + 25 + 22 * i
        f.line(x - 25, y, x + 25, y, c, 8)
    return top


def brace_up(f, x1, x2, y):
    """축 위 중괄호(가운데 뾰족이 위로). y = 괄호 다리 끝(축 쪽)."""
    m = (x1 + x2) / 2
    t = y - 28
    f.path(f'M{num(x1)},{num(y)} Q{num(x1)},{num(t)} {num(x1 + 30)},{num(t)} L{num(m - 30)},{num(t)} '
           f'Q{num(m)},{num(t)} {num(m)},{num(t - 22)} Q{num(m)},{num(t)} {num(m + 30)},{num(t)} '
           f'L{num(x2 - 30)},{num(t)} Q{num(x2)},{num(t)} {num(x2)},{num(y)}')


def brace_down(f, x1, x2, y):
    """축 아래 중괄호(가운데 뾰족이 아래로). y = 다리 끝(축 쪽). 견본 13_에녹동행 모양."""
    m = (x1 + x2) // 2
    b = y + 25
    f.path(f'M{num(x1)},{num(y)} Q{num(x1)},{num(b)} {num(x1 + 35)},{num(b)} L{num(m - 25)},{num(b)} '
           f'Q{num(m)},{num(b)} {num(m)},{num(b + 25)} Q{num(m)},{num(b)} {num(m + 25)},{num(b)} '
           f'L{num(x2 - 35)},{num(b)} Q{num(x2)},{num(b)} {num(x2)},{num(y)}')
    return m


def bracket_up(f, x1, x2, y, d=18):
    f.path(f'M{num(x1)},{num(y + d)} L{num(x1)},{num(y)} L{num(x2)},{num(y)} L{num(x2)},{num(y + d)}', DARK, 5, True)


def bracket_open(f, x1, x2, y, d=18):
    """끝이 열린 기간(세세토록): 왼쪽 다리 + 짧은 선 + 점선."""
    f.path(f'M{num(x1)},{num(y + d)} L{num(x1)},{num(y)} L{num(x1 + 40)},{num(y)}', DARK, 5, True)
    f.line(x1 + 58, y, x2, y, DARK, 5, '14 10')


# ---------------------------------------------------------------- 1. 절기 가로 그래프
def timeline(s):
    f = Fig(s.get('height', 600))
    A = s.get('axis_y', 330)
    x1, x2 = s.get('axis_x', [70, 900])
    f.text(480, s.get('title_y', 82), s.get('title'), 26, DARK)
    f.line(x1, A, x2, A, BLACK, 10)
    marks = {'cross1': 1, 'cross2': 2, 'cross3': 3}
    # 십자 먼저, 작은 눈금 나중 (견본 순서)
    for p in s['points']:
        m = p.get('mark', 'tick')
        if m in marks:
            cross(f, p['x'], A, marks[m])
        elif m == 'big':
            f.line(p['x'], A, p['x'], A - 140, BLACK, 10)
    for p in s['points']:
        if p.get('mark', 'tick') == 'tick':
            f.line(p['x'], A, p['x'], A - p.get('h', 40), DARK, 6)
    for q in s.get('periods', []):
        cx = (q['x1'] + q['x2']) / 2
        style, side = q.get('style', 'brace'), q.get('side', 'up')
        if side == 'down':
            m = brace_down(f, q['x1'], q['x2'], A + 22)
            # 축 아래 괄호는 지점 글자를 above 로 올렸을 때만 쓴다(견본 22_지옥두입성)
            f.text(m, A + 120, q.get('label'), 34, BLACK)
            f.text(m, A + 155, q.get('sub'), 20, GREY)
            continue
        if style == 'brace':
            brace_up(f, q['x1'], q['x2'], A - 16)
            ly = A - 134
        else:
            by = A - 145
            (bracket_open if style == 'open' else bracket_up)(f, q['x1'], q['x2'], by)
            if style == 'open':
                cx = q.get('label_x', q['x1'] + 85)
            ly = by - 47
        f.text(cx, ly, q.get('label'), 26, BLACK)
        f.text(cx, ly + 28, q.get('sub'), 19, GREY)
    for p in s['points']:
        x = p.get('label_x', p['x'])
        # 위 글자(견본 12_두태초 「알파」, 22_지옥두입성): 마지막 줄이 A-150 에 오도록 위로 쌓는다
        ab = p.get('above') or []
        for i, t in enumerate(ab):
            y = A - 150 - 32 * (len(ab) - 1 - i) - (6 if i == 0 and len(ab) > 1 else 0)
            f.text(x, y, t, 34 if i == 0 else 20, BLACK if i == 0 else GREY)
        # 아래 글자: 이름 A+55, 부제 +38, 메모 +35 다음부터 +30 (견본 08). 빈 줄은 당겨 쓴다
        y = A + 55
        f.text(x, y, p.get('name'), 34, BLACK)
        if p.get('sub'):
            y += 38
            f.text(x, y, p.get('sub'), 24, DARK)
        for i, t in enumerate(p.get('notes', [])):
            y += 35 if i == 0 else 30
            f.text(x, y, t, 20, GREY)
    return f


# ---------------------------------------------------------------- 2. 두 칸 대조
def contrast(s):
    f = Fig(s.get('height', 600))
    L, R = s.get('col_x', [255, 705])
    f.text(480, 86, s.get('title'), 34, BLACK)
    f.line(60, 118, 900, 118, BLACK, 5)
    if s.get('divider') == 'dash':
        f.line(480, 140, 480, 556, DARK, 4, '12 10')
    else:
        f.line(480, 140, 480, 556, DARK, 4)
    cols = s['cols']
    for x, c in zip((L, R), cols):
        f.text(x, 174, c.get('head'), 30, BLACK)
        f.text(x, 204, c.get('head_sub'), 19, GREY)
    n = max(len(c['rows']) for c in cols)
    y0 = 270
    step = s.get('row_step', 82 if n >= 4 else min(120, (516 - y0) / max(1, n - 1)))
    for i in range(n):
        y = y0 + i * step
        for x, c in zip((L, R), cols):
            if i >= len(c['rows']):
                continue
            row = c['rows'][i]
            main, sub = (row, None) if isinstance(row, str) else (row[0], row[1] if len(row) > 1 else None)
            f.text(x, y, main, 24, BLACK)
            f.text(x, y + 30, sub, 18, GREY)
    return f


# ---------------------------------------------------------------- 4. 계보·갈래 나무
def tree(s):
    br = s['branches']
    nb = len(br)
    xs = s.get('branch_x') or {2: [250, 710], 3: [180, 480, 780]}[nb]
    nrow = max(len(b['rows']) for b in br)
    row_y = s.get('row_y') or [242, 352, 470]
    while len(row_y) < nrow:
        row_y.append(row_y[-1] + 115)
    sizes = s.get('row_size') or [30, 32, 32]
    while len(sizes) < nrow:
        sizes.append(32)
    h = s.get('height', max(600, row_y[nrow - 1] + 130))
    f = Fig(h)
    f.text(480, 92, s.get('root'), 36, BLACK)
    f.line(480, 122, 480, 168, DARK, 6)
    f.path(f'M{xs[0]},193 L{xs[0]},168 L{xs[-1]},168 L{xs[-1]},193', DARK, 6, True)
    if nb == 3:
        f.line(xs[1], 168, xs[1], 193, DARK, 6)
    bottom = row_y[nrow - 1] + 70
    for i in range(nb - 1):
        dx = (xs[i] + xs[i + 1]) / 2
        f.line(dx, 210, dx, bottom, DARK, 5)
    for x, b in zip(xs, br):
        for i, row in enumerate(b['rows']):
            main, sub = (row, None) if isinstance(row, str) else (row[0], row[1] if len(row) > 1 else None)
            f.text(x, row_y[i], main, sizes[i], BLACK)
            f.text(x, row_y[i] + (30 if i == 0 else 32), sub, 19, GREY)
    return f


# ---------------------------------------------------------------- 5. 연대·족보 막대
def chronology(s):
    f = Fig(s.get('height', 600))
    A = s.get('axis_y', 350)
    f.line(70, A, 900, A, BLACK, 10)
    for t in s['ticks']:
        strong = t.get('strong', False)
        c, w = (BLACK, 10) if strong else (DARK, 8)
        f.line(t['x'], A, t['x'], A - t.get('h', 88), c, w)
        f.text(t['x'], A - 200, t.get('name'), 38, BLACK)
        f.text(t['x'], A - 152, t.get('sub'), 26, DARK)
        f.text(t['x'], A - 110, t.get('note'), 24, GREY)
    sp = s.get('span')
    if sp:
        m = brace_down(f, sp['x1'], sp['x2'], A + 25)
        f.text(m, A + 125, sp.get('label'), 36, BLACK)
        f.text(m, A + 170, sp.get('sub'), 26, DARK)
    return f


# ---------------------------------------------------------------- 6. 세 칸 비교 (오르는 막대)
def three(s):
    f = Fig(s.get('height', 600))
    A = s.get('axis_y', 330)
    items = s['items']
    n = len(items)
    xs = s.get('item_x') or [170 + (790 - 170) * i / (n - 1) for i in range(n)]
    hs = s.get('heights') or [60, 110, 170][:n]
    ws = [8, 10, 14][:n] if n == 3 else [8] + [10] * (n - 2) + [14]
    cs = [DARK] + [BLACK] * (n - 1)
    f.line(70, A, 900, A, BLACK, 10)
    for i, it in enumerate(items):
        x = xs[i]
        f.line(x, A, x, A - hs[i], cs[i], ws[i])
        f.text(x, A + 50, it.get('name'), 30, BLACK)
        for j, t in enumerate(it.get('notes', [])):
            f.text(x, A + 86 + 30 * j, t, 21, GREY)
    f.text(480, 110, s.get('title'), 26, DARK)
    return f


# ---------------------------------------------------------------- 교리 보드 맞춤 점검 (1번)
DATE_MARK = {(1, 14): 'cross1', (7, 10): 'cross2', (7, 23): 'cross3'}
FEAST = {'유월절': (1, 14), '오순절': (3, 6), '나팔절': (7, 1), '대속죄일': (7, 10), '초막절': (7, 15), '제8안식일': (7, 23)}


def point_date(p):
    blob = ' '.join([str(p.get('name', '')), str(p.get('sub', ''))] + [str(t) for t in p.get('notes', [])] + [str(t) for t in p.get('above', [])])
    m = re.search(r'(\d{1,2})\s*(?:월\s*|/)(\d{1,2})', blob)
    if m:
        return int(m.group(1)), int(m.group(2)), blob
    for k, v in FEAST.items():
        if k in blob:
            return v[0], v[1], blob
    return None


def lint_timeline(s):
    warn = []
    prev = None
    for p in sorted(s['points'], key=lambda p: p['x']):
        d = point_date(p)
        if not d:
            continue
        md = (d[0], d[1])
        for name, (fm, fd) in FEAST.items():
            if name in d[2] and (fm, fd) != md:
                warn.append(f'{name}인데 날짜가 {md[0]}/{md[1]} (보드: {fm}/{fd})')
        want = DATE_MARK.get(md)
        got = p.get('mark', 'tick')
        if want and got != want:
            warn.append(f'{md[0]}/{md[1]} 지점은 {want} 이어야 함 (지금 {got})')
        if not want and got in ('cross1', 'cross2', 'cross3'):
            warn.append(f'{md[0]}/{md[1]} 지점에 십자({got})를 썼음. 십자는 1/14·7/10·7/23 만')
        if prev and md < prev:
            warn.append(f'순서 어긋남: {prev[0]}/{prev[1]} 뒤에 {md[0]}/{md[1]}')
        prev = md
    return warn


BUILDERS = {'1': timeline, 'timeline': timeline, '2': contrast, 'contrast': contrast,
            '4': tree, 'tree': tree, '5': chronology, 'chronology': chronology, '6': three, 'three': three}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('spec')
    ap.add_argument('--png')
    ap.add_argument('--svg')
    a = ap.parse_args()
    if a.svg and os.sep + 'assets' + os.sep in os.path.abspath(a.svg):
        sys.exit('SVG를 assets/에 두면 렌더 엔진이 색 칠판으로 보고 바탕을 검게 바꾼다. _edit/칠판시안/에 두라.')
    s = json.load(open(a.spec))
    t = str(s.get('type', '')).strip()
    if t in ('3', 'etym'):
        cmd = [sys.executable, ETYM, a.spec]
        if a.png: cmd += ['--png', a.png]
        if a.svg: cmd += ['--svg', a.svg]
        sys.exit(subprocess.run(cmd).returncode)
    if t in ('7', 'table'):
        sys.exit('7번(표)은 그림이 아니다. 원고에 마크다운 표로 쓴다: references/07_table.md')
    if t not in BUILDERS:
        sys.exit(f'type 을 모르겠음: {t!r} (1~7)')
    if BUILDERS[t] is timeline:
        for w in lint_timeline(s):
            print('교리 보드 점검:', w, file=sys.stderr)
    svg = BUILDERS[t](s).svg()
    tmp = a.svg or (a.png + '.svg')
    os.makedirs(os.path.dirname(os.path.abspath(tmp)), exist_ok=True)
    open(tmp, 'w').write(svg)
    if a.png:
        os.makedirs(os.path.dirname(os.path.abspath(a.png)), exist_ok=True)
        subprocess.run(['rsvg-convert', '-w', '1400', tmp, '-o', a.png], check=True)
    if not a.svg:
        os.remove(tmp)
    print('ok', a.png or '', a.svg or '')


if __name__ == '__main__':
    main()
