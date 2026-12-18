#!/usr/bin/env python3
"""수정 완료 캡처: 검수 보드를 보고 사용자가 고치라고 해 반영한 문장(파란표시.json)만 모아,
최신 흑백 PDF에서 그 줄을 잘라 파란 밑줄을 친 PNG로 만든다. 채팅으로 한 번에 보내는 용도.

사용: blue_shots.py <책 폴더> [--pdf P] [--ch 2,3] [--out DIR]
- 목록: 교정_비교/검수보드/파란표시.json 의 "<장>_문장"(새 문장 그대로)과 "<장>"(찾을 말 → 밑줄 문장)의 값.
- PDF: 지정이 없으면 _흑백고딕/ 안의 통합 PDF 중 가장 최근 것(최종_날짜 사본 포함).
- 산출: 교정_비교/검수보드/수정완료_캡처/NN장_K.png + 목록.md. PDF에서 못 찾은 문장은 마지막에 따로 찍는다.
"""
import glob, html, json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageDraw

a = sys.argv[1:]
opt = lambda k: a[a.index(k) + 1] if k in a else None
BOOK = a[0].rstrip('/')
PDF = opt('--pdf') or max(glob.glob(f'{BOOK}/_흑백고딕/*통합*.pdf'), key=os.path.getmtime)
CHS = {int(x) for x in opt('--ch').split(',')} if opt('--ch') else None
OUT = opt('--out') or f'{BOOK}/교정_비교/검수보드/수정완료_캡처'
DPI = 130; K = DPI / 72; BLUE = (30, 90, 220)
ns = lambda s: re.sub(r'[^0-9A-Za-z가-힣]', '', re.sub(r'<[^>]+>|\*\*', '', s))

# ---- 파란 목록 (장, 문장), 장 순서대로, 겹침 없이
blue = json.load(open(f'{BOOK}/교정_비교/검수보드/파란표시.json', encoding='utf-8'))
items = []
for key, val in blue.items():
    m = re.match(r'^(\d+)(_문장)?$', key)
    if not m: continue
    ch = int(m.group(1))
    if CHS and ch not in CHS: continue
    for s in (val if m.group(2) else list(val.values())):
        if (ch, s) not in items: items.append((ch, s))
items.sort(key=lambda x: x[0])

# ---- PDF 낱말 위치
raw = subprocess.run(['pdftotext', '-bbox-layout', PDF, '-'], capture_output=True, text=True).stdout
pages = []
for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', raw, re.S):
    ws = [(float(x0), float(y0), float(x1), float(y1), html.unescape(t)) for x0, y0, x1, y1, t in
          re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', pm.group(3))]
    flat, idx = '', []
    for i, w in enumerate(ws):
        t = ns(w[4]); flat += t; idx += [i] * len(t)
    pages.append({'W': float(pm.group(1)), 'H': float(pm.group(2)), 'ws': ws, 'flat': flat, 'idx': idx})


def locate(sent):
    """문장이 놓인 (쪽, 낱말 번호들). 쪽을 넘기면 첫 쪽 몫만. 통째로 못 찾으면 앞 25자로."""
    key = ns(sent)
    for k in (key, key[:25]):
        if len(k) < 6: continue
        for p, pg in enumerate(pages):
            pos = pg['flat'].find(k)
            if pos >= 0:
                return p, sorted(set(pg['idx'][pos:pos + len(key)]))
    return None


os.makedirs(OUT, exist_ok=True)
for f in glob.glob(f'{OUT}/*.png'): os.remove(f)
done, miss, seq = [], [], {}
with tempfile.TemporaryDirectory() as tmp:
    for ch, sent in items:
        hit = locate(sent)
        if not hit: miss.append((ch, sent)); continue
        p, wi = hit; pg = pages[p]; ws = [pg['ws'][i] for i in wi]
        y0 = max(0, min(w[1] for w in ws) - 40); y1 = min(pg['H'], max(w[3] for w in ws) + 40)
        base = f'{tmp}/p{p}'
        if not os.path.exists(base + '.png'):
            subprocess.run(['pdftoppm', '-f', str(p + 1), '-l', str(p + 1), '-r', str(DPI), '-png', '-singlefile', PDF, base], check=True)
        im = Image.open(base + '.png').convert('RGB'); d = ImageDraw.Draw(im)
        lines = {}
        for w in ws: lines.setdefault(round(w[3]), []).append(w)   # 같은 줄끼리 한 번에 긋는다
        for ln in lines.values():
            y = max(w[3] for w in ln) * K + 2
            d.line([(min(w[0] for w in ln) * K, y), (max(w[2] for w in ln) * K, y)], fill=BLUE, width=3)
        seq[ch] = seq.get(ch, 0) + 1
        name = f'{ch:02d}장_{seq[ch]}.png'
        im.crop((0, int(y0 * K), im.width, int(y1 * K))).save(f'{OUT}/{name}')
        done.append((ch, name, p + 1, sent))

with open(f'{OUT}/목록.md', 'w', encoding='utf-8') as f:
    f.write(f'# 수정 완료 캡처 · {os.path.basename(PDF)}\n\n')
    for ch, name, p, sent in done: f.write(f'- {name} · PDF {p}쪽 · {sent[:60]}\n')
    for ch, sent in miss: f.write(f'- 못 찾음 · {ch}장 · {sent[:60]}\n')
for ch, name, p, sent in done: print(f'{OUT}/{name}')
print(f'캡처 {len(done)} · 못 찾음 {len(miss)} · PDF {PDF}')
for ch, sent in miss: print(f'  못 찾음 {ch}장: {sent[:50]}')
