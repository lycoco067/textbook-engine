#!/usr/bin/env python3
"""종말론 수정 2차(2026-12-10) 빨강 모음 보드. green_board.py 복사본, 색·경로만 다름.
손교정 2차 초록 모음 보드: 이번에 넣은 수정 N건만 한 보드에 모은다(카드 = 사진 | 교정 후 PDF 조각, 넣은 말에 초록 밑줄).

사용: green_board.py <책 폴더> [--pdf P] [--port N] [--no-open]
- 목록: 교정_비교/검수보드/초록_건.json
    [{"장": 9, "사진": ["~/Downloads/KakaoTalk_...jpeg", ...], "말": ["초록 밑줄 칠 말", ...], "지시": "사용자 지시 한 줄"}, ...]
  "말"은 원고에 들어간 새 글자 그대로(PDF에서 찾는다). 장 범위 안에서만 찾아 다른 장의 같은 말에 긋지 않는다.
- 같이 갱신: 교정_비교/검수보드/초록표시.json("<장>_문장") — 장별 검수 보드(build_section_board)도 같은 말에 초록 밑줄.
- PDF: 지정이 없으면 _흑백고딕/ 안의 통합 PDF 중 가장 최근 것. 원고를 고쳤으면 렌더를 먼저 돌린다.
- 산출: 교정_비교/검수보드/빨강_모음.html + green/ (사진 p<i>_<j>, 조각 g<i>_<k>.png). 못 찾은 말은 카드에 빨강 한 줄, 끝에 목록 출력.
2026-12-03 마귀론 6곳(손으로 자른 것) → 2026-12-04 계시록 18곳에서 스크립트로 굳혔다.
"""
import glob, html, json, os, re, shutil, subprocess, sys, tempfile, urllib.parse, urllib.request
from PIL import Image, ImageDraw

a = sys.argv[1:]
opt = lambda k: a[a.index(k) + 1] if k in a else None
BOOK = os.path.abspath(a[0].rstrip('/'))
NAME = os.path.basename(BOOK)
PDF = opt('--pdf') or max(glob.glob(f'{BOOK}/_흑백고딕/*통합*.pdf'), key=os.path.getmtime)
BD = f'{BOOK}/교정_비교/수정2차'
DPI = 130; K = DPI / 72; GREEN = (220, 20, 30); PAD = 46   # 조각 위아래 여유(pt): 앞뒤 한 줄씩 보이게
ns = lambda s: re.sub(r'[^0-9A-Za-z가-힣Ͱ-Ͽἀ-῿֐-׿]', '', re.sub(r'<[^>]+>|\*\*', '', s))

items = json.load(open(f'{BD}/빨강_건.json', encoding='utf-8'))

# ---- 초록표시.json 도 같은 말로 맞춘다(장별 검수 보드용)
gj = {}
for it in items:
    for s in it['말']:
        k = f"{it['장']}_문장"
        if s not in gj.setdefault(k, []): gj[k].append(s)


# ---- PDF 낱말 위치
raw = subprocess.run(['pdftotext', '-bbox-layout', PDF, '-'], capture_output=True, text=True).stdout
pages = []
for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', raw, re.S):
    ws = [(float(x0), float(y0), float(x1), float(y1), html.unescape(t)) for x0, y0, x1, y1, t in
          re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', pm.group(3))]
    flat, idx = '', []
    for i, w in enumerate(ws):
        t = ns(w[4]); flat += t; idx += [i] * len(t)
    head = ''.join(w[4] for w in ws[:12])
    pages.append({'W': float(pm.group(1)), 'H': float(pm.group(2)), 'ws': ws, 'flat': flat, 'idx': idx, 'head': head})
N = len(pages)


def ch_range(ch):
    """장 쪽 범위. 목차 쪽에도 '제N장 ·'이 있어 뒤에서부터 찾는다."""
    st = next((i for i in range(N - 1, -1, -1) if re.match(rf'\s*제\s*{ch}\s*장\s*·', pages[i]['head'])), 0)
    nx = next((i for i in range(st + 1, N) if re.match(r'\s*제\s*\d+\s*장\s*·', pages[i]['head'])), N)
    return range(st, nx)


def locate(ch, s):
    """(쪽, 낱말 번호들). 쪽을 넘기면 두 쪽에 나눠 돌려준다. 통째로 못 찾으면 앞 25자로."""
    key = ns(s)
    for k in (key, key[:25]):
        if len(k) < 4: continue
        for p in ch_range(ch):
            pos = pages[p]['flat'].find(k)
            if pos >= 0:
                return [(p, sorted(set(pages[p]['idx'][pos:pos + len(k)])))]
        # 쪽 경계에 걸친 말: 앞쪽 끝 + 뒷쪽 처음
        for p in list(ch_range(ch))[:-1]:
            j = pages[p]['flat'] + pages[p + 1]['flat']; pos = j.find(k)
            if pos >= 0 and pos < len(pages[p]['flat']) < pos + len(k):
                n0 = len(pages[p]['flat'])
                return [(p, sorted(set(pages[p]['idx'][pos:]))), (p + 1, sorted(set(pages[p + 1]['idx'][:pos + len(k) - n0])))]
    # 표 칸 안에서 줄이 꺾이면 옆 칸 글자가 끼어든다: 낱말별로, 앞 낱말 뒤 150자 안에서 차례로 찾는다
    toks = [ns(t) for t in s.split() if ns(t)]
    if len(toks) > 1:
        for p in ch_range(ch):
            f = pages[p]['flat']; pos = f.find(toks[0])
            while pos >= 0:
                got, cur = [(pos, len(toks[0]))], pos + len(toks[0])
                for t in toks[1:]:
                    q = f.find(t, cur, cur + 150 + len(t))
                    if q < 0: break
                    got.append((q, len(t))); cur = q + len(t)
                if len(got) == len(toks):
                    return [(p, sorted({pages[p]['idx'][x] for q, n in got for x in range(q, q + n)}))]
                pos = f.find(toks[0], pos + 1)
    return None


out = f'{BD}/red'
shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
cards, miss = [], []
with tempfile.TemporaryDirectory() as tmp:
    def page_img(p):
        base = f'{tmp}/p{p}'
        if not os.path.exists(base + '.png'):
            subprocess.run(['pdftoppm', '-f', str(p + 1), '-l', str(p + 1), '-r', str(DPI), '-png', '-singlefile', PDF, base], check=True)
            Image.open(base + '.png').convert('RGB').save(base + '.png')
        return base + '.png'
    drawn = {}   # 쪽 → 밑줄 친 그림(같은 쪽 여러 말이 한 그림에 쌓이게)
    for i, it in enumerate(items, 1):
        spans, lost = {}, []
        for s in it['말']:
            hit = locate(it['장'], s)
            if not hit: lost.append(s); continue
            for p, wi in hit: spans.setdefault(p, []).extend(wi)
        crops = []
        for p in sorted(spans):
            pg = pages[p]; ws = [pg['ws'][j] for j in spans[p]]
            im = drawn.get(p) or Image.open(page_img(p)); d = ImageDraw.Draw(im)
            lines = {}
            for w in ws: lines.setdefault(round(w[3]), []).append(w)   # 같은 줄은 한 번에 길게
            for ln in lines.values():
                y = max(w[3] for w in ln) * K + 2
                d.line([(min(w[0] for w in ln) * K, y), (max(w[2] for w in ln) * K, y)], fill=GREEN, width=3)
            drawn[p] = im
            y0 = max(0, min(w[1] for w in ws) - PAD); y1 = min(pg['H'], max(w[3] for w in ws) + PAD)
            crops.append((p, y0, y1))
        names = []
        for k, (p, y0, y1) in enumerate(crops):
            fn = f'red/g{i}_{k}.png'
            drawn[p].crop((0, int(y0 * K), drawn[p].width, int(y1 * K))).save(f'{BD}/{fn}'); names.append(fn)
        phs = []
        for j, ph in enumerate(it['사진']):
            src = os.path.expanduser(ph); fn = f'red/p{i}_{j}{os.path.splitext(src)[1] or ".jpeg"}'
            shutil.copy(src, f'{BD}/{fn}'); phs.append(fn)
        if lost: miss.append((i, it['장'], lost))
        cards.append((i, it, phs, names, lost))

M = len(cards)
css = ('body{font-family:Pretendard,sans-serif;margin:16px;background:#fff;color:#111}h1{font-size:20px;margin:0 0 4px}'
       'section{border:1px solid #ccc;padding:12px;margin:0 0 16px}h2{margin:0 0 4px;font-size:16px}.q{color:#555;font-size:13px;margin:0 0 8px}'
       'section{break-inside:avoid;page-break-inside:avoid}.c>div:first-child{flex:0 0 30%}section.wide .c>div:first-child{flex:0 0 46%}.c>div:last-child{flex:1 1 70%}.miss{color:#d00;font-size:14px;font-weight:700;margin:0 0 8px}.c{display:flex;gap:14px;align-items:flex-start}.c>div{flex:1;min-width:0}'
       'img{width:100%;display:block;border:1px solid #ddd;margin-bottom:6px}@media(max-width:700px){.c{flex-direction:column}}')
body = []
for i, it, phs, names, lost in cards:
    m = f'<p class=miss>못 찾음: {html.escape(" / ".join(lost))}</p>' if lost else ''
    wide = it.get('통째')   # 원본 캡처를 자르지 않고 그대로 넣는 카드: 두 장을 가로로 나란히(세로로 쌓으면 쪽을 넘는다)
    left = ''.join(f'<img src="{x}"' + (' style="width:49%"' if wide else '') + '>' for x in phs)
    left = f'<div style="display:flex;gap:6px;align-items:flex-start">{left}</div>' if wide else f'<div>{left}</div>'
    right = ''.join(f'<img src="{x}">' for x in names)
    body.append(f'<section{" class=wide" if wide else ""}><h2>{i}/{M}</h2><p class=q>{html.escape(it.get("지시", ""))}</p>{m}<div class=c>'
                + left + f'<div>{right}</div></div></section>')
open(f'{BD}/빨강_모음.html', 'w', encoding='utf-8').write(
    f'<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>{NAME} 수정 2차</title>'
    f'<style>{css}</style><h1>{NAME} 수정 2차 (빨강) {M}곳</h1><p>왼쪽 사진 · 오른쪽 교정 후 · {html.escape(os.path.basename(PDF))}</p>' + ''.join(body))
print(f'카드 {M} · 못 찾음 {len(miss)} · PDF {PDF}')
for i, ch, lost in miss: print(f'  못 찾음 {i}/{M} {ch}장: {" / ".join(x[:30] for x in lost)}')

# ---- 책 폴더가 루트인 서버를 찾아 연다(없으면 띄운다). file:// 은 쓰지 않는다.
if '--no-open' in a: sys.exit()
port = None
for p in range(8010, 8060):
    r = subprocess.run(['lsof', '-tiTCP:%d' % p, '-sTCP:LISTEN'], capture_output=True, text=True).stdout.split()
    if r:
        cwd = subprocess.run(['lsof', '-p', r[0], '-a', '-d', 'cwd', '-Fn'], capture_output=True, text=True).stdout.split('\n')
        if any(l == 'n' + BOOK for l in cwd): port = p; break
if opt('--port'): port = int(opt('--port'))
if not port:
    port = next(p for p in range(8010, 8060) if not subprocess.run(['lsof', '-tiTCP:%d' % p, '-sTCP:LISTEN'], capture_output=True, text=True).stdout.strip())
    subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=BOOK, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    import time; time.sleep(1)
url = f'http://127.0.0.1:{port}/교정_비교/수정2차/빨강_모음.html'
code = urllib.request.urlopen(urllib.parse.quote(url, safe=':/')).status
print(url, code)
subprocess.run(['open', url])
