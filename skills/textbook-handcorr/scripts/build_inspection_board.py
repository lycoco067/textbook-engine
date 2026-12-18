#!/usr/bin/env python3
"""검수 보드: 모든 손교정이 끝난 뒤, 쪽마다 [손교정 사진 | 교정 후 PDF 쪽(+표시)] 을 나란히 놓고 잘 됐는지 보는 보드.

사용: build_inspection_board.py <책 폴더> <교정 후 통합 PDF> [--chapters 16-23] [--port 8014]
산출: <책>/교정_비교/검수보드/검수_NN장.html (장마다 하나) + 검수_목차.html, 이미지는 같은 폴더 ph/ pg/
규격(2026-11-19 사용자 확정):
 - 카드 한 장 = 손교정 사진 한 장. 왼쪽 손교정 사진(세로), 오른쪽 교정 후 PDF 쪽. 카드 머리는 순번 N/M만.
 - 모를 것은 카드 맨 위에 빨강 한 줄. 없으면 줄 자체를 두지 않는다.
 - PDF 위 표시 세 가지: 한 줄 고침 = 문장 앞 점(●), 두세 줄 이상 = 문장 앞 세로 곡선 괄호, 단어·표 칸 = 밑줄.
 - 손교정 사진과 PDF 그림은 높이가 같게 폭을 비율로 나눈다(교정 전·후가 같은 높이로 맞는다). 모를 것 한 줄은 크게(26px).
 - 문단이 쪽 경계에 걸려 위아래가 갈리면 PDF 쪽 2장을 위아래로 이어 붙인다(위아래 여백은 겹치고 글자는 안 겹치게).
"""
import argparse, glob, json, os, re, subprocess, sys, html, urllib.parse as up
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('book'); ap.add_argument('pdf')
ap.add_argument('--chapters', default='16-23')
ap.add_argument('--dpi', type=int, default=90)
a = ap.parse_args()
BOOK = a.book.rstrip('/')
lo, hi = [int(x) for x in a.chapters.split('-')]
OUT = f'{BOOK}/교정_비교/검수보드'
os.makedirs(OUT + '/ph', exist_ok=True); os.makedirs(OUT + '/pg', exist_ok=True)

# ---- 새 PDF 쪽별 줄·낱말 좌표
raw = subprocess.run(['pdftotext', '-bbox-layout', a.pdf, '-'], capture_output=True, text=True).stdout
pages = []
for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', raw, re.S):
    W, H, body = float(pm.group(1)), float(pm.group(2)), pm.group(3)
    lines = []
    for lm in re.finditer(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>', body, re.S):
        ws = [(float(x0), float(y0), float(x1), float(y1), html.unescape(t)) for x0, y0, x1, y1, t in
              re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', lm.group(5))]
        if ws: lines.append({'bbox': tuple(map(float, lm.groups()[:4])), 'words': ws, 'text': ''.join(w[4] for w in ws)})
    pages.append({'W': W, 'H': H, 'lines': lines, 'text': ''.join(l['text'] for l in lines)})
N = len(pages)

def grams(s, n=3):
    s = re.sub(r'[^0-9A-Za-z가-힣]', '', s)
    return {s[i:i + n] for i in range(max(0, len(s) - n + 1))}

def score(a_, b_):
    A, B = grams(a_), grams(b_)
    return len(A & B) / max(1, len(A)) if A else 0

# 장 시작 쪽: 제목 줄에서 찾는다(마지막 장들이라 뒤에서부터 본다)
def chapter_start(n):
    for i in range(N - 1, -1, -1):
        if re.match(rf'\s*제\s*{n}\s*장\s*·', pages[i]['text'][:40]): return i
    return None
starts = {c: chapter_start(c) for c in range(lo, hi + 1)}
bounds = {}
cs = sorted((v, k) for k, v in starts.items() if v is not None)
for idx, (s, c) in enumerate(cs):
    bounds[c] = (s, (cs[idx + 1][0] - 1) if idx + 1 < len(cs) else N - 1)

# ---- 판독 JSON
cards = {}
for f in sorted(glob.glob(f'{BOOK}/교정_비교/parts/chunk_1[0-5].json')):
    for x in json.load(open(f)):
        c = int(re.sub(r'\D', '', x['chapter']))
        if lo <= c <= hi: cards.setdefault(c, []).append(x)

def photo_path(name):
    for p in (f'{BOOK}/교정_비교/추가_1118/교정_비교/_loc_검토/img/{name}', f'{BOOK}/교정/{name}'):
        if os.path.exists(p): return p

def upright(name, out):
    im = Image.open(photo_path(name)).convert('RGB')
    if im.width > im.height: im = im.rotate(90, expand=True)
    im.thumbnail((900, 1200)); im.save(out, quality=82)

def render(p, out):
    subprocess.run(['pdftoppm', '-f', str(p + 1), '-l', str(p + 1), '-r', str(a.dpi), '-png', '-singlefile', a.pdf, out[:-4]], check=True)

def best_window(item, p_range):
    tgt = (item.get('after') or '').strip()
    if len(re.sub(r'\s', '', tgt)) < 6: return None
    best = (0, None)
    for p in p_range:
        L = pages[p]['lines']
        for i in range(len(L)):
            txt = ''
            for j in range(i, min(len(L), i + 6)):
                txt += L[j]['text']
                s = score(tgt, txt)
                if s > best[0] + 1e-6 or (abs(s - best[0]) < 1e-6 and best[1] and (j - i) < best[1][2] - best[1][1]):
                    best = (s, (p, i, j))
    return best if best[0] >= 0.30 else None

def draw_marks(img, p, items_marks):
    d = ImageDraw.Draw(img); k = a.dpi / 72
    RED = (214, 0, 0)
    for kind, i, j, ws in items_marks:
        L = pages[p]['lines']
        if kind == 'dot':
            x0, y0, x1, y1 = L[i]['bbox']
            cy = (y0 + y1) / 2 * k; cx = x0 * k - 12
            d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=RED)
        elif kind == 'brk':
            ya = L[i]['bbox'][1] * k; yb = L[j]['bbox'][3] * k; x = min(L[m]['bbox'][0] for m in range(i, j + 1)) * k - 14
            d.arc([x - 14, ya, x + 14, yb], 90, 270, fill=RED, width=5)
        else:  # underline
            for (x0, y0, x1, y1, _) in ws:
                d.line([x0 * k, y1 * k + 1, x1 * k, y1 * k + 1], fill=RED, width=4)

STAMP = re.compile(r'저자 확인')
index = []
for c in range(lo, hi + 1):
    xs = sorted(cards.get(c, []), key=lambda x: x['page'])
    if not xs or c not in bounds: continue
    s0, s1 = bounds[c]; rng = range(s0, s1 + 1)
    html_cards = []
    for n, x in enumerate(xs, 1):
        base = f"c{c}_{x['no']}"
        upright(x['photo'], f'{OUT}/ph/{base}.jpg')
        # 이 쪽 항목들이 가장 많이 들어앉은 PDF 쪽
        votes = {}; marks = {}
        for it in x['items']:
            w = best_window(it, rng)
            if not w: continue
            sc, (p, i, j) = w
            votes[p] = votes.get(p, 0) + sc
            marks.setdefault(p, []).append((it, i, j))
        if not votes:
            html_cards.append((n, base, [], '이 쪽은 교정 후 PDF에서 자리를 못 찾았습니다')); continue
        p0 = max(votes, key=votes.get); use = [p0]
        # 쪽 경계에 걸린 문단이면 이웃 쪽을 붙인다
        for p in list(marks):
            if p == p0: continue
            if abs(p - p0) == 1 and p not in use: use.append(p)
        for (it, i, j) in marks.get(p0, []):
            nl = len(pages[p0]['lines'])
            if j >= nl - 2 and p0 + 1 <= s1 and p0 + 1 not in use: use.append(p0 + 1)
            if i <= 1 and p0 - 1 >= s0 and p0 - 1 not in use: use.insert(0, p0 - 1)
        use = sorted(set(use))[:2]
        imgs = []; ims = []
        for p in use:
            out = f'{OUT}/pg/{base}_{p + 1}.png'; render(p, out)
            im = Image.open(out).convert('RGB'); ms = []
            for (it, i, j) in marks.get(p, []):
                before = (it.get('before') or ''); after = (it.get('after') or '')
                ins = [t for t in re.findall(r'\S+', after) if t not in before and len(re.sub(r'[^가-힣0-9A-Za-z]', '', t)) >= 2]
                short = len(re.sub(r'\s', '', after)) <= 24 or '표 칸' in (it.get('q') or '')
                if short and ins:
                    ws = [w for ln in pages[p]['lines'][i:j + 1] for w in ln['words'] if any(t[:3] in w[4] for t in ins)]
                    ms.append(('ul', i, j, ws or [w for w in pages[p]['lines'][i]['words']]))
                elif j == i: ms.append(('dot', i, j, None))
                else:
                    # 두세 줄 이상: 실제로 바뀐 줄 범위만 (첫 줄~끝 줄)
                    ms.append(('brk', i, j, None) if j - i >= 1 else ('dot', i, j, None))
            draw_marks(im, p, ms)
            ims.append((im, p))
        if len(ims) == 2:   # 쪽이 둘이면 위아래로 이어 붙인다: 위아래 여백은 겹치고 글자는 안 겹친다
            k = a.dpi / 72; parts = []
            for idx, (im, p) in enumerate(ims):
                body = [l for l in pages[p]['lines'] if not re.fullmatch(r'\d{1,3}|교재', l['text'].strip())] or pages[p]['lines']
                top = min(l['bbox'][1] for l in body); bot = max(l['bbox'][3] for l in body)
                y0 = int((top - (10 if idx == 0 else 6)) * k) if idx == 0 else int((top - 6) * k)
                y1 = int((bot + (6 if idx == 0 else 10)) * k)
                parts.append(im.crop((0, max(0, y0), im.width, min(im.height, y1))))
            W2 = parts[0].width; H2 = sum(q.height for q in parts)
            st = Image.new('RGB', (W2, H2), 'white'); yy = 0
            for q in parts: st.paste(q, (0, yy)); yy += q.height
            out = f'{OUT}/pg/{base}_stack.png'; st.thumbnail((900, 2600)); st.save(out)
            imgs = [(f'pg/{base}_stack.png', use[0] + 1)]
        else:
            for im, p in ims:
                out = f'{OUT}/pg/{base}_{p + 1}.png'; im.thumbnail((900, 1300)); im.save(out)
                imgs.append((f'pg/{base}_{p + 1}.png', p + 1))
        unsure = [it.get('q') or '' for it in x['items'] if it.get('q') and not STAMP.search(it['q'])]
        ask = ''
        if unsure:
            q0 = re.sub(r'\s+', ' ', unsure[0])[:70]
            ask = f'모를 것 {len(unsure)}곳 · {q0}'
        html_cards.append((n, base, imgs, ask))
    css = ("body{font:15px/1.5 -apple-system,sans-serif;margin:16px;background:#f4f4f2}.lg{background:#fff;border:1px solid #ddd;padding:8px 12px;margin-bottom:14px}"
           "section{background:#fff;border:1px solid #ddd;margin:0 0 22px;padding:12px}h2{margin:0 0 6px;font-size:17px}"
           ".q{color:#c00;font-weight:800;font-size:26px;line-height:1.35;margin-bottom:10px}"
           ".c{display:flex;gap:14px;align-items:flex-start}.c>div{flex-basis:0;min-width:0}.pdf{display:flex;flex-direction:column;gap:8px}"
           "img{width:100%;height:auto;display:block;border:1px solid #ccc}")
    body = ''
    M = len(html_cards)
    for n, base, imgs, ask in html_cards:
        body += f'<section><h2>{n}/{M}</h2>' + (f'<div class=q>{html.escape(ask)}</div>' if ask else '')
        ar = lambda pth: (lambda im: im.width / im.height)(Image.open(f'{OUT}/{pth}'))
        a_ph = ar(f'ph/{base}.jpg'); a_pdf = ar(imgs[0][0]) if imgs else 0.7   # 가로:세로 비율만큼 폭을 주면 두 그림의 높이가 같아진다
        body += (f'<div class=c><div class=ph style="flex-grow:{a_ph:.3f}"><img src="ph/{base}.jpg"></div>'
                 f'<div class=pdf style="flex-grow:{a_pdf:.3f}">' + ''.join(f'<img src="{u}">' for u, _ in imgs) + '</div></div></section>')
    legend = '<div class=lg><b>표시</b> · 빨간 점 = 한 줄 고침 · 세로 곡선 괄호 = 두세 줄 · 밑줄 = 단어·표 칸 · PDF 쪽이 둘이면 위아래로 이어 붙임</div>'
    open(f'{OUT}/검수_{c}장.html', 'w', encoding='utf-8').write(f'<!doctype html><meta charset=utf-8><title>검수 {c}장</title><style>{css}</style><h1>{c}장 검수 · {M}쪽</h1>{legend}{body}')
    index.append((c, M))
for fp in sorted(glob.glob(f'{OUT}/검수_*장.html')):
    m_ = re.search(r'검수_(\d+)장', fp)
    if m_ and int(m_.group(1)) not in [c for c, _ in index]:
        mm = re.search(r'· (\d+)쪽', open(fp, encoding='utf-8').read()); index.append((int(m_.group(1)), int(mm.group(1)) if mm else 0))
index.sort()
li = ''.join(f'<li><a href="검수_{c}장.html">{c}장 ({m}쪽)</a></li>' for c, m in index)
open(f'{OUT}/검수_목차.html', 'w', encoding='utf-8').write(f'<!doctype html><meta charset=utf-8><title>검수 목차</title><body style="font:16px/1.8 sans-serif;margin:24px"><h1>구원론 검수 보드</h1><ul>{li}</ul>')
print('ok', index)
