#!/usr/bin/env python3
"""맥락 점검 보드: 서브가 찾은 "맥락상 이상한 문장" 목록(JSON)을 최신 흑백 PDF에서 찾아 줄을 잘라
주황 밑줄을 긋고, 장·꼭지 순으로 한 장의 HTML 보드로 모은다. 검수 목차 맨 끝에 링크를 단다.

사용: context_board.py <책 폴더> <json...> [--pdf P] [--title T] [--name 맥락_12_21]
JSON 항목: {"ch":12,"sec":3,"quote":"원고 그대로 25자 이상","why":"한 줄","fix":"한 줄"}
"""
import glob, html, json, os, re, subprocess, sys
from PIL import Image, ImageDraw

a = sys.argv[1:]
opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
BOOK = a[0].rstrip('/')
skip = {opt('--pdf'), opt('--title'), opt('--name')}
JS = [x for x in a[1:] if x.endswith('.json') and x not in skip]
PDF = opt('--pdf') or max(glob.glob(f'{BOOK}/_흑백고딕/*통합*.pdf'), key=os.path.getmtime)
NAME = opt('--name', '맥락_12_21'); TITLE = opt('--title', '12~21장 맥락 이상한 부분')
OUT = f'{BOOK}/교정_비교/검수보드'; IMG = f'{OUT}/{NAME}'
DPI = 130; K = DPI / 72; ORANGE = (235, 120, 0)
ns = lambda s: re.sub(r'[^0-9A-Za-z가-힣]', '', re.sub(r'<[^>]+>|\*\*', '', s))

items = [it for j in JS for it in json.load(open(j, encoding='utf-8'))]
items.sort(key=lambda x: (int(x['ch']), int(x.get('sec') or 0)))

raw = subprocess.run(['pdftotext', '-bbox', PDF, '-'], capture_output=True, text=True).stdout
pages = []
for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', raw, re.S):
    ws = [(float(x0), float(y0), float(x1), float(y1), html.unescape(t)) for x0, y0, x1, y1, t in
          re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', pm.group(3))]
    ws = [w for w in ws if not (re.fullmatch(r'\d{1,3}', w[4]) and (w[0] < 30 or w[2] > float(pm.group(1)) - 30 or w[1] > float(pm.group(2)) - 50))]
    flat, idx = '', []
    for i, w in enumerate(ws):
        t = ns(w[4]); flat += t; idx += [i] * len(t)
    pages.append({'H': float(pm.group(2)), 'ws': ws, 'flat': flat, 'idx': idx})


def locate(q):
    key = ns(q)
    for k in (key, key[:30], key[-30:]):
        if len(k) < 8: continue
        for p, pg in enumerate(pages):
            pos = pg['flat'].find(k)
            if pos >= 0: return p, sorted(set(pg['idx'][pos:pos + len(k)]))
    return None


os.makedirs(IMG, exist_ok=True)
for f in glob.glob(f'{IMG}/*.png'): os.remove(f)
cards, miss = [], []
for n, it in enumerate(items, 1):
    hit = locate(it['quote'])
    img = ''
    if hit:
        p, wi = hit; pg = pages[p]; ws = [pg['ws'][i] for i in wi]
        y0 = max(0, min(w[1] for w in ws) - 60); y1 = min(pg['H'], max(w[3] for w in ws) + 60)
        base = f'{IMG}/_p{p}'
        if not os.path.exists(base + '.png'):
            subprocess.run(['pdftoppm', '-f', str(p + 1), '-l', str(p + 1), '-r', str(DPI), '-png', '-singlefile', PDF, base], check=True)
        im = Image.open(base + '.png').convert('RGB'); d = ImageDraw.Draw(im)
        lines = {}
        for w in ws: lines.setdefault(round(w[3]), []).append(w)
        for ln in lines.values():
            y = max(w[3] for w in ln) * K + 2
            d.line([(min(w[0] for w in ln) * K, y), (max(w[2] for w in ln) * K, y)], fill=ORANGE, width=3)
        img = f'{n:02d}.png'; im.crop((0, int(y0 * K), im.width, int(y1 * K))).save(f'{IMG}/{img}')
        it['page'] = p + 1
    else:
        miss.append(it)
    cards.append((n, it, img))
for f in glob.glob(f'{IMG}/_p*.png'): os.remove(f)

css = ('body{font:15px/1.7 -apple-system,sans-serif;margin:24px;max-width:960px}h1{font-size:22px}'
       '.c{border:1px solid #ddd;border-radius:8px;padding:12px 16px;margin:16px 0}.h{font-weight:700}'
       '.c img{width:100%;border:1px solid #eee;margin:8px 0}.w{color:#555}.f{background:#fff6e5;padding:6px 10px;border-radius:6px}')
body = ''.join(
    f'<div class=c id="c{n}"><div class=h>{n}. {it["ch"]}장 {it.get("sec") or "?"}번 꼭지'
    f'{" · PDF " + str(it["page"]) + "쪽" if it.get("page") else " · PDF에서 못 찾음"} · <a href="검수_{it["ch"]}장.html">{it["ch"]}장 보드</a></div>'
    f'{f"<img src={chr(34)}{NAME}/{img}{chr(34)}>" if img else "<p>" + html.escape(it["quote"]) + "</p>"}'
    f'<div class=w>왜: {html.escape(it["why"])}</div><div class=f>제안: {html.escape(it["fix"])}</div></div>'
    for n, it, img in cards)
open(f'{OUT}/{NAME}.html', 'w', encoding='utf-8').write(
    f'<!doctype html><meta charset=utf-8><title>{TITLE}</title><style>{css}</style><h1>{TITLE} · {len(cards)}곳</h1>'
    f'<p><a href="검수_목차.html">← 검수 목차</a></p>{body}')

toc = f'{OUT}/검수_목차.html'
t = open(toc, encoding='utf-8').read()
link = f'<p><a href="{NAME}.html">{TITLE} ({len(cards)}곳)</a></p>'
t = re.sub(rf'<p><a href="{NAME}\.html">.*?</a></p>', '', t)
t = t.replace('</ul>', '</ul>' + link, 1) if '</ul>' in t else t + link
open(toc, 'w', encoding='utf-8').write(t)
print(f'{len(cards)}곳 · 못 찾음 {len(miss)} · {OUT}/{NAME}.html')
for it in miss: print('  못 찾음', it['ch'], it.get('sec'), it['quote'][:40])
