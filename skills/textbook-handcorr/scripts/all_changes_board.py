"""오늘(2026-12-06) 종말론에 고친 것 전부를 한 보드로: 사용자 지시(파란표시.json) + 사진 재판독 수정(zNN/ops_*.json) + 직접 고친 곳.
사용: python3 all_changes_board.py <책> <run_dir>
산출: <책>/교정_비교/검수보드/전체_수정.html + 전체수정/NN_K.png (고친 말에 파란 밑줄)
"""
import glob, html, json, os, re, subprocess, sys, tempfile, difflib
from PIL import Image, ImageDraw

BOOK, RUN = sys.argv[1].rstrip('/'), sys.argv[2].rstrip('/')
PDF = os.environ.get('PDF') or sorted(glob.glob(f'{BOOK}/_흑백고딕/*_흑백고딕_통합.pdf'))[0]   # 최신 흑백 통합본
BD = f'{BOOK}/교정_비교/검수보드'; OUT = f'{BD}/전체수정'
DPI = 110; K = DPI / 72; BLUE = (30, 90, 220)
ns = lambda s: re.sub(r'[^0-9A-Za-z가-힣]', '', re.sub(r'<[^>]+>|\*\*', '', s or ''))
plain = lambda s: re.sub(r'<[^>]+>|\*\*', '', s or '')

# ---- PDF 낱말 위치와 장 범위
raw = subprocess.run(['pdftotext', '-bbox-layout', PDF, '-'], capture_output=True, text=True).stdout
pages = []
for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', raw, re.S):
    ws = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in
          re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', pm.group(3))]
    flat, idx = '', []
    for i, w in enumerate(ws):
        t = ns(w[4]); flat += t; idx += [i] * len(t)
    pages.append({'H': float(pm.group(2)), 'ws': ws, 'flat': flat, 'idx': idx, 'text': ''.join(w[4] for w in ws[:12])})
starts = {}
for p, pg in enumerate(pages):
    m = re.match(r'\s*제\s*(\d+)\s*장', pg['text'])
    if m and int(m.group(1)) not in starts: starts[int(m.group(1))] = p
starts = {c: max(p for p, pg in enumerate(pages) if re.match(rf'\s*제\s*{c}\s*장', pg['text'])) for c in starts}
def prange(ch):
    s = starts.get(ch, 0); nxt = [v for k, v in starts.items() if v > s]
    return range(s, (min(nxt) if nxt else len(pages)))

def locate(ch, full, mark):
    """full(찾을 글)이 있는 쪽과, 그 안에서 mark(밑줄 칠 부분)에 해당하는 낱말 번호."""
    key = ns(full); mk = ns(mark) or key
    for k in (key, key[:40], key[-40:], mk):
        if len(k) < 4: continue
        for p in prange(ch):
            pg = pages[p]; pos = pg['flat'].find(k)
            if pos < 0: continue
            seg = pg['flat'][pos:pos + len(k)]
            off = seg.find(mk) if mk in seg else (0 if k == mk else -1)
            if off < 0: off, L = 0, len(k)
            else: L = len(mk)
            wi = sorted(set(pg['idx'][pos + off:pos + off + L]))
            ctx = sorted(set(pg['idx'][pos:pos + len(k)]))
            return p, wi, ctx
    return None

# ---- 목록 만들기: (장, 종류, 찾을 글, 밑줄 칠 글, 설명)
items = []
blue = json.load(open(f'{BD}/파란표시.json', encoding='utf-8'))
for key, val in blue.items():
    m = re.match(r'^(\d+)_문장$', key)
    if not m: continue
    for s in val: items.append((int(m.group(1)), '지시', s, s, '보드 보고 불러 주신 수정'))
for of in sorted(glob.glob(f'{RUN}/z*/ops_*.json')):
    ch = int(re.search(r'z(\d+)', of).group(1))
    try: ops = json.load(open(of, encoding='utf-8'))
    except Exception: continue
    for e in ops.get('edits', []):
        old, new = plain(e.get('old')), plain(e.get('new'))
        ow, nw = old.split(' '), new.split(' ')
        ins = [' '.join(nw[j1:j2]) for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ow, nw, autojunk=False).get_opcodes() if tag in ('insert', 'replace')]
        mark = max(ins, key=len) if ins else new
        items.append((ch, '재판독 · ' + (e.get('type') or ''), new or old, mark if new else old, f"사진 {e.get('photo')} · {e.get('why', '')}"))
MANUAL = [
    (9, '직접', '부활도 둘, 지옥 입성도 둘', '부활도 둘, 지옥 입성도 둘', '11/4 이후 통째로 빠져 있던 꼭지를 손교정 17곳 넣어 되살림(원리 8)'),
    (9, '직접', '성전 안의 지성소 바위산 자리입니다', '바위산', '저자가 넣은 "바위산" 누락 복원'),
    (9, '직접', '셋째 화 곧 후 3년 반(재앙)을 시작합니다', '(재앙)', '"후 3년 반(환난)" → "(재앙)"'),
    (7, '직접', '이단에 빠진 자가 무슨 말을 하든지 무조건 안 듣듯', '무슨 말을 하든지', '저자 손글씨 복원(교정 과정에서 다른 말로 바뀌어 있었음)'),
    (6, '직접', '미리 받아 대비해서 받아야 전할 수 있습니다', '받아 대비해서', '저자 손글씨 "대비해서" 복원'),
    (21, '직접', '그래서 이때 후 3년 반은 하나님께서', '이때', '여백 손글씨 "이때" 추정 자리에 넣음'),
    (22, '직접', '증거를 마칠 때 죽고', '마칠 때 죽고', '근거 없던 "회" 한 글자 뺌(자리 불명)'),
]
items += MANUAL

os.makedirs(OUT, exist_ok=True)
for f in glob.glob(f'{OUT}/*.png'): os.remove(f)
done, miss, seq = [], [], {}
with tempfile.TemporaryDirectory() as tmp:
    for ch, kind, full, mark, why in sorted(items, key=lambda x: x[0]):
        hit = locate(ch, full, mark)
        if not hit: miss.append((ch, kind, full, why)); continue
        p, wi, ctx = hit; pg = pages[p]
        cw = [pg['ws'][i] for i in ctx]; mw = [pg['ws'][i] for i in wi] or cw
        y0 = max(0, min(w[1] for w in cw) - 30); y1 = min(pg['H'], max(w[3] for w in cw) + 30)
        base = f'{tmp}/p{p}'
        if not os.path.exists(base + '.png'):
            subprocess.run(['pdftoppm', '-f', str(p + 1), '-l', str(p + 1), '-r', str(DPI), '-png', '-singlefile', PDF, base], check=True)
        im = Image.open(base + '.png').convert('RGB'); d = ImageDraw.Draw(im)
        lines = {}
        for w in mw: lines.setdefault(round(w[3]), []).append(w)
        for ln in lines.values():
            y = max(w[3] for w in ln) * K + 2
            d.line([(min(w[0] for w in ln) * K, y), (max(w[2] for w in ln) * K, y)], fill=BLUE, width=3)
        seq[ch] = seq.get(ch, 0) + 1
        name = f'{ch:02d}_{seq[ch]}.png'
        im.crop((0, int(y0 * K), im.width, int(y1 * K))).save(f'{OUT}/{name}', optimize=True)
        done.append((ch, kind, name, p + 1, why))

n = len(done); body = ''; k = 0
cnt = {}
for ch, kind, *_ in done: cnt.setdefault(ch, {}).setdefault(kind.split(' ')[0], 0); cnt[ch][kind.split(' ')[0]] += 1
for ch in sorted({d[0] for d in done}):
    c = cnt[ch]
    body += f'<h2 id="c{ch}">{ch}장 · ' + ' · '.join(f'{a} {b}' for a, b in c.items()) + '</h2>'
    for d_ in [d for d in done if d[0] == ch]:
        k += 1
        body += (f'<section><div class=h><b>{k}/{n}</b> <span class="t t{d_[1][:2]}">{html.escape(d_[1])}</span> '
                 f'<span class=pn>PDF {d_[3]}쪽 · {html.escape(d_[4])}</span></div><img loading=lazy src="전체수정/{d_[2]}" alt=""></section>')
nav = ' '.join(f'<a href="#c{c}">{c}장</a>' for c in sorted(cnt))
missh = ''.join(f'<li>{c}장 · {html.escape(kd)} · {html.escape(f[:60])} · {html.escape(w[:60])}</li>' for c, kd, f, w in miss)
css = ('body{font:15px/1.5 -apple-system,sans-serif;margin:16px;background:#f4f4f2;max-width:960px}h1{font-size:22px}h2{font-size:18px;margin:26px 0 8px}'
       'section{background:#fff;border:1px solid #ddd;margin:0 0 12px;padding:10px 12px}.h{margin:0 0 6px}.pn{color:#666;margin-left:6px}'
       'img{width:100%;height:auto;display:block;border:1px solid #eee}.lg,.nav{background:#fff;border:1px solid #ddd;padding:8px 12px;margin-bottom:12px}'
       '.nav a{margin-right:8px}.t{font-weight:700;margin-left:6px}.t지시{color:#1e5adc}.t재판{color:#555}.t직접{color:#a05a00}')
open(f'{BD}/전체_수정.html', 'w', encoding='utf-8').write(
    f'<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>전체 수정</title><style>{css}</style>'
    f'<h1>종말론 오늘 고친 것 전체 · {n}건</h1><div class=lg>파란 밑줄 = 고친 말(최신 흑백 PDF). 종류: <b class="t t지시">지시</b> = 보드 보고 불러 주신 것 · '
    f'<b class="t t재판">재판독</b> = 사진을 다시 읽어 고친 것(자리이동·빠짐·오독·지움안됨) · <b class="t t직접">직접</b> = 그 밖에 제가 고친 것</div>'
    f'<div class=nav>{nav}</div>{body}' + (f'<h2>PDF에서 못 찾은 것 {len(miss)}건(이후 다시 고쳐진 문장 등)</h2><ul>{missh}</ul>' if miss else ''))
print(f'카드 {n} · 못 찾음 {len(miss)}')
for c, kd, f, w in miss[:40]: print('  못 찾음', c, kd, f[:50])
