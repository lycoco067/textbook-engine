#!/usr/bin/env python3
"""검수 보드(꼭지 단위): 한 장을 꼭지(## N.) 단위로 잘라 [손교정 사진 조각 | 교정 후 PDF 조각] 을 나란히 놓는다.

사용: build_section_board.py <책 폴더> <교정 후 통합 PDF> <장 번호>
산출: <책>/교정_비교/검수보드/검수_NN장.html (쪽 단위 보드는 검수_NN장_쪽.html 로 옮겨 둔다)
규격(2026-11-19 사용자 확정):
 - 카드 한 장 = 꼭지 하나. 다음 꼭지 첫머리는 일부러 겹쳐 붙여 아래가 잘리지 않게 한다(사진 0.07쪽·PDF 40pt: 손교정 글씨가 안 잘릴 만큼만). 꼭지가 사진 두 장·PDF 두 쪽에 걸치면 이어 붙이고, 다음 꼭지 몫은 잘라서 다음 카드로 넘긴다.
 - 카드 머리는 순번 N/M만, 검수를 끝낸 꼭지(`검수보드/완료.json` 예 {"16": 3})는 초록 테두리와 끝에 ✓. 모를 것은 맨 위 빨강 한 줄(26px). 왼쪽 사진과 오른쪽 PDF는 높이가 같게.
 - PDF 표시(R34): 빨간 밑줄 = 저자가 손교정으로 넣은 말 글자에만(지우기만 한 표시·원래 문장은 밑줄 없음), 파란 밑줄 = 보드를 본 뒤 사용자가 고치라고 해 적용한 말(2차).
 - R33(2026-11-22): 긴 꼭지는 소제목(### ) 경계에서만 카드를 나눈다(첫 조각 = 꼭지 제목~첫 소제목 앞, 다음 조각 = 소제목~다음 소제목 앞).
   소제목이 없는 긴 꼭지만 문단 경계(빈 줄 틈)에서 나누고, 문장·문단 중간에서 자르지 않는다. 사진도 같은 소제목·문단 위치에서 자른다.
사진 속 꼭지 제목·소제목 위치는 OCR 캐시(~/.cache/handcorr_ocr)로 찾고, 못 찾으면 인쇄본 PDF 위치 비율로 대신한다.
"""
import tempfile, difflib, math, glob, hashlib, html, json, os, re, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

BOOK, PDF, CH = sys.argv[1].rstrip('/'), sys.argv[2], int(sys.argv[3])
OUT = f'{BOOK}/교정_비교/검수보드'; os.makedirs(OUT + '/ph', exist_ok=True); os.makedirs(OUT + '/pg', exist_ok=True)
DPI = 100; K = DPI / 72
OVERLAP_PH = 0.07   # 사진: 다음 꼭지 제목 아래로 이만큼(쪽 높이 비율) 더 붙인다
OVERLAP_PDF = 40    # PDF: 다음 꼭지 제목 아래로 이만큼(pt) 더 붙인다
PRINT = (glob.glob(f'{BOOK}/_흑백고딕/*_인쇄본_*.pdf') or [''])[0]   # 사진 속 원본(저자가 펜으로 고친 인쇄본)
try: CONF = json.load(open(f'{BOOK}/교정_비교/검수보드/설정.json', encoding='utf-8'))   # 책마다: {"쪽_더하기": 인쇄 쪽 → PDF 쪽, "묶음": [[1,15],[16,999]]}
except Exception: CONF = {}
POFF = CONF.get('쪽_더하기', 5) - 1   # 인쇄 쪽 번호 + POFF = 인쇄본 PDF 쪽 인덱스(구원론 기본 +5)
CACHE = os.path.expanduser('~/.cache/handcorr_ocr')
ns = lambda s: re.sub(r'[^0-9A-Za-z가-힣\u0370-\u03FF\u1F00-\u1FFF\u0590-\u05FF]', '', s)   # 원어 글자도 센다 — 빼면 낱말 안 글자 위치 비율이 어긋나 밑줄이 옆으로 밀렸다(18장 마르튀레오)

def grams(s, n=3):
    s = ns(s); return {s[i:i + n] for i in range(max(0, len(s) - n + 1))}
def score(a, b):
    A, B = grams(a), grams(b); return len(A & B) / max(1, len(A)) if A else 0

def bbox_pages(pdf):
    raw = subprocess.run(['pdftotext', '-bbox-layout', pdf, '-'], capture_output=True, text=True).stdout
    out = []
    for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', raw, re.S):
        W, H = float(pm.group(1)), float(pm.group(2)); L = []
        for lm in re.finditer(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>', pm.group(3), re.S):
            ws = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in
                  re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', lm.group(5))]
            if ws: L.append({'bbox': tuple(map(float, lm.groups()[:4])), 'words': ws, 'text': ''.join(w[4] for w in ws)})
        out.append({'W': W, 'H': H, 'lines': L, 'text': ''.join(l['text'] for l in L)})
    return out

pages = bbox_pages(PDF); N = len(pages)
# ---- 장 범위(새 PDF)
start = next(i for i in range(N - 1, -1, -1) if re.match(rf'\s*제\s*{CH}\s*장\s*·', pages[i]['text'][:40]))
nxt = [i for i in range(start + 1, N) if re.match(r'\s*제\s*\d+\s*장\s*·', pages[i]['text'][:40])]
end = (nxt[0] - 1) if nxt else next((i - 1 for i in range(start + 1, N) if re.match(r'\s*(EPILOGUE|APPENDIX|맺\s*음\s*말|부록)', pages[i]['text'][:40])), N - 1)   # 마지막 장은 맺음말·부록 앞에서 끊는다
# ---- 꼭지
md = open([f for f in sorted(glob.glob(f'{BOOK}/chapters/{CH:02d}_*.md')) if '연설문' not in f][0], encoding='utf-8').read().split('\n')   # 같은 번호 연설문 원고는 장이 아님
secs = [(int(m.group(1)), m.group(2)) for l in md for m in [re.match(r'^## (\d+)\. (.+)', l)] if m]
if not secs: sys.exit('꼭지(## N.)가 없는 장')
tkey = lambda t: ns(t)[:4]

def find_pdf_heads():
    heads = []; cur = (start, -1)
    for num, title in secs:
        key = tkey(title); found = None
        for p in range(cur[0], end + 1):
            for li, l in enumerate(pages[p]['lines']):
                if (p, l['bbox'][1]) <= (cur[0], cur[1]): continue
                if ('—' not in title or '—' in l['text']) and key in ns(l['text']) and len(ns(l['text'])) < len(ns(title)) + 6: found = (p, l['bbox'][1]); break
            if found: break
        if not found: sys.exit(f'PDF에서 꼭지 제목을 못 찾음: {num}. {title}')
        heads.append(found); cur = found
    return heads
pheads = find_pdf_heads()

# ---- 판독 JSON
photos = []
for f in sorted(glob.glob(f'{BOOK}/교정_비교/parts/chunk_*.json')):
    for x in json.load(open(f)):
        if int(re.sub(r'\D', '', x['chapter']) or 0) == CH: photos.append(x)
photos.sort(key=lambda x: x['page'])
STAGE = os.path.abspath(f'{BOOK}/교정_비교/추가_1118')
def photo_file(name):
    first = (f"{BOOK}/{CONF['사진폴더']}/{name}",) if CONF.get('사진폴더') else ()   # 책별 설정: 바로 세운 사진 폴더 먼저(계시록 = 교정_비교/img)
    for p in first + (f'{STAGE}/교정_비교/_loc_검토/img/{name}', f'{BOOK}/교정/{name}', f'{BOOK}/교정_비교/img/{name}'):
        if os.path.exists(p): return p
def ocr_lines(name):
    try:
        if Image.open(photo_file(name)).width > Image.open(photo_file(name)).height: return []   # 누운 사진은 OCR 좌표가 안 맞는다 → 인쇄본 위치 비율로
    except Exception: pass
    for pth in (f'{STAGE}/교정/{name}', f'{STAGE}/교정_비교/_loc_검토/img/{name}', os.path.abspath(f'{BOOK}/교정/{name}'), os.path.abspath(f'{BOOK}/교정_비교/img/{name}')):
        p = os.path.join(CACHE, hashlib.md5(pth.encode()).hexdigest() + '.json')
        if os.path.exists(p): return json.load(open(p))
    return []

# ---- 사진 속 꼭지 위치
PR = bbox_pages(PRINT)   # 인쇄본(사진 속 원본) 글줄
def photo_heads():
    # 인쇄본 PDF 위치 비율(대비책)
    pr = PR
    res = []; cur = (0, -1.0); lastpp = -1; prev_unshot = False   # lastpp: 바로 앞 꼭지 제목이 있던 인쇄본 쪽
    for num, title in secs:
        key = tkey(title); best = None
        # 인쇄본에서 이 꼭지 제목이 있는 쪽(번호+제목 앞 글자). 찾으면 OCR은 그 쪽 사진에서만 받는다(엉뚱한 쪽의 비슷한 글줄을 제목으로 잡지 않게)
        t8 = ns(title.split('—')[0])[:8]
        exp = next((pp for pp in range(max(0, lastpp), len(pr)) for l in pr[pp]['lines']
                    if re.match(r'\s*\d{1,2}\s*\.', l['text']) and ns(re.sub(r'^\s*\d{1,2}\s*\.', '', l['text'])).startswith(t8)), None) if len(t8) >= 4 else None
        for i, x in enumerate(photos):
            if exp is not None and x['page'] + POFF != exp: continue
            for l in ocr_lines(x['photo']):
                if (i, l['y']) <= cur: continue
                s = score(f'{num}. {title}'.split('—')[0], l['t'])
                if s >= 0.45 and (best is None or s > best[0]): best = (s, i, l['y'])
        if best: res.append(('ocr', best[1], max(0.0, best[2] - 0.012))); cur = (best[1], best[2]); lastpp = photos[best[1]]['page'] + POFF; prev_unshot = False; continue
        # 대비책: 인쇄본 쪽에서 제목 위치 비율
        got = None; src_ = 'photo'
        for i, x in enumerate(photos):
            pp = x['page'] + POFF
            if pp >= len(pr): continue
            body = [l for l in pr[pp]['lines'] if not re.fullmatch(r'\d{1,3}', l['text'].strip())]
            if not body: continue
            top, bot, H = min(l['bbox'][1] for l in body), max(l['bbox'][3] for l in body), pr[pp]['H']
            for l in body:
                if ('—' not in title or '—' in l['text']) and ns(l['text']).startswith(str(num) + key[:3]) and len(ns(l['text'])) < len(ns(title)) + 6 and (i, l['bbox'][1] / H) > (cur[0], cur[1]):
                    got = (i, max(0.0, (l['bbox'][1] / H) - 0.012), l['bbox'][1] / H); break
            if got: break
        if not got:   # 꼭지 번호가 인쇄본과 달라진 경우(중복 제거로 앞 꼭지가 빠짐): 번호를 빼고 제목 글자로 찾는다
            k6 = ns(title)[:6]
            for i, x in enumerate(photos):
                pp = x['page'] + POFF
                if pp >= len(pr): continue
                for l in pr[pp]['lines']:
                    t_ = ns(re.sub(r'^\s*\d{1,2}\s*\.', '', l['text']))
                    if re.match(r'\s*\d{1,2}\s*\.', l['text']) and (t_.startswith(k6) or difflib.SequenceMatcher(None, t_[:12], ns(title)[:12]).ratio() >= 0.75) and (i, l['bbox'][1] / pr[pp]['H']) > (cur[0], cur[1]):
                        got = (i, max(0.0, l['bbox'][1] / pr[pp]['H'] - 0.012), l['bbox'][1] / pr[pp]['H']); break
                if got: break
        if not got:   # 꼭지가 찍히지 않은 인쇄본 쪽에 있음(사진이 장 일부만 있는 책): 그 쪽 뒤 첫 사진 맨 위에 둔다
            src_ = 'unshot'; t12 = ns(title)[:12]
            hp = next((pp for pp in range(max(0, lastpp), len(pr)) for l in pr[pp]['lines'] if re.match(r'\s*\d{1,2}\s*\.', l['text'])
                       and difflib.SequenceMatcher(None, ns(re.sub(r'^\s*\d{1,2}\s*\.', '', l['text']))[:12], t12).ratio() >= 0.6), None)
            if os.environ.get('HD_DEBUG'): print('hp', num, hp, lastpp, file=sys.stderr)
            if hp is not None:
                lastpp = hp
                nx = next((i for i, x in enumerate(photos) if x['page'] + POFF > hp), None)
                got = (nx, 0.0, 0.0) if nx is not None and (nx, 0.0) >= cur else (len(photos) - 1, 1.0, 1.0)
                if got[:2] < cur: got = (cur[0], cur[1] + 0.001, cur[1] + 0.001)
        if not got:   # 인쇄본에 없던 꼭지(교정 때 새로 나눔): 앞 꼭지 사진에 이어 붙인다
            src_ = 'none'
            print(f'경고: 사진에서 꼭지를 못 찾아 앞 꼭지 사진에 잇는다: {num}. {title}', file=sys.stderr)
            got = (cur[0], cur[1] + 0.001, cur[1] + 0.001)
        if src_ == 'photo': lastpp = max(lastpp, photos[got[0]]['page'] + POFF)
        if src_ == 'photo' and prev_unshot and got[0] == cur[0] and cur[1] <= 0.0 and got[1] < 0.12: got = (got[0], 0.0, 0.0)   # 앞 꼭지는 안 찍힌 쪽에 있고 이 꼭지 제목이 쪽 맨 위 = 사진이 쪽 위를 빼고 찍힌 것, 사진 전체가 이 꼭지 몫
        prev_unshot = src_ == 'unshot'
        res.append(('print', got[0], got[1])); cur = (got[0], got[2])
    return res
hd = photo_heads()
if os.environ.get("HD_DEBUG"): print(hd, file=sys.stderr)

def load_up(name):
    im = Image.open(photo_file(name)).convert('RGB')
    return im.rotate(90, expand=True) if im.width > im.height else im

def up_size(name):
    w, h = Image.open(photo_file(name)).size
    return (h, w) if w > h else (w, h)

# ---- R33: 긴 꼭지는 소제목(### ) 경계에서만, 소제목이 없으면 문단 경계에서만 자른다
strip_md = lambda s: re.sub(r'<[^>]+>', '', s)
def md_blocks():
    """꼭지마다 원고 블록 [(종류, 글)]: sub = 소제목(### ), para = 문단, table = 표, other = 구분선·html 등."""
    out = [[] for _ in secs]; k = -1; on = False; buf = []
    for l in md + ['']:
        m = re.match(r'^## \d+\. ', l)
        if m or l.startswith('## ') or l.startswith('### ') or not l.strip():
            if on and buf:
                t = ' '.join(buf)
                kd = 'table' if buf[0].lstrip().startswith('|') else 'other' if (re.match(r'\s*(<div|<!--|<hr|---|!\[)', buf[0]) or len(ns(strip_md(t))) < 8) else 'para'
                out[k].append((kd, t))
            buf = []
            if m: k += 1; on = True
            elif l.startswith('### '):
                if on: out[k].append(('sub', l[4:].strip()))
            elif l.startswith('## '): on = False
            continue
        buf.append(l)
    return out
BLK = md_blocks()

def pdf_locate(k):
    """꼭지 k 의 원고 블록(소제목·문단)이 교정 후 PDF 어디서 시작하는지 (쪽, y). 못 찾으면 None."""
    lo = pheads[k]; hi = pheads[k + 1] if k + 1 < len(pheads) else (end + 1, 0)
    cur = lo; res = []
    for kind, txt in BLK[k]:
        pos = None; key = ns(strip_md(txt))
        if kind in ('sub', 'para'):
            for p in range(cur[0], min(hi[0], end) + 1):
                for l in pages[p]['lines']:
                    y = l['bbox'][1]; t = ns(l['text'])
                    if (p, y) <= cur or (p, y) >= hi: continue
                    if kind == 'sub': ok = key[:8] in t and ('—' not in txt or '—' in l['text']) and len(t) < len(key) + 6
                    else: ok = t.startswith(key[:10])
                    if ok: pos = (p, y); break
                if pos: break
        if pos: cur = pos
        res.append(pos)
    return res

_rows = {}
def ocr_rows(name):
    """OCR 글줄을 같은 높이끼리 한 줄로 합친다(소제목이 두 토막으로 읽힌 경우 대비)."""
    if name in _rows: return _rows[name]
    rows = []
    for l in sorted(ocr_lines(name), key=lambda l: l['y']):
        if rows and abs(l['y'] - rows[-1]['ps'][0]['y']) < 0.008: rows[-1]['ps'].append(l)
        else: rows.append({'ps': [l]})
    for r in rows:
        r['ps'].sort(key=lambda l: l['x']); r['t'] = ' '.join(l['t'] for l in r['ps'])
        r['y'] = min(l['y'] for l in r['ps']); r['b'] = max(l['y'] + l['h'] for l in r['ps'])
    _rows[name] = rows; return rows

def print_body(i):
    pp = photos[i]['page'] + POFF
    if pp >= len(PR): return [], 1.0
    return [l for l in PR[pp]['lines'] if not re.fullmatch(r'\d{1,3}', l['text'].strip())], PR[pp]['H']

def photo_sub(title, lo, hi):
    """소제목 글줄의 사진 위치 (i, y): OCR 캐시에서 찾고, 못 찾으면 인쇄본 PDF 위치 비율."""
    last = hi[0] if hi else len(photos) - 1; best = None
    for i in range(lo[0], last + 1):
        for r in ocr_rows(photos[i]['photo']):
            if not (lo < (i, r['y']) and (hi is None or (i, r['y']) < hi)): continue
            s = score(title, r['t'])
            if s >= 0.6 and (best is None or s > best[0]): best = (s, i, r['y'])
    if best: return best[1], best[2]
    key = ns(title)
    for i in range(lo[0], last + 1):
        body, H = print_body(i)
        for l in body:
            y = l['bbox'][1] / H
            if lo < (i, y) and (hi is None or (i, y) < hi) and ('—' not in title or '—' in l['text']) and ns(l['text']).startswith(key[:6]) and len(ns(l['text'])) < len(key) + 6: return i, y
    return None

def photo_paras(k, lo, hi):
    """문단 시작 → 인쇄본 글줄(글자 맞춤) → 사진 위치. 블록마다 (i, y, 인쇄본에서도 문단 첫머리인가) 또는 None."""
    i0, i1 = lo[0], (hi[0] if hi else len(photos) - 1)
    P = ''; starts = []; info = []
    for i in range(i0, i1 + 1):
        body, H = print_body(i); prev = None
        for l in body:
            r = l['bbox'][1] / H
            if (i == i0 and r < lo[1] - 0.05) or (hi and i == i1 and r > hi[1] + 0.05): prev = l; continue
            gap = (l['bbox'][1] - prev['bbox'][3]) if prev else None
            starts.append(len(P)); info.append((i, l, H, gap, max(x['bbox'][2] for x in body))); P += ns(l['text']); prev = l
    res = []
    for kind, t in BLK[k]:
        if kind != 'para' or not P: res.append(None); continue
        key = ns(strip_md(t))[:24]
        m = difflib.SequenceMatcher(None, P, key, autojunk=False).find_longest_match(0, len(P), 0, len(key))
        if m.size < 7: res.append(None); continue
        po = m.a   # 원고 첫머리에 새로 넣은 말(인쇄본에 없는 말)이 있으면 맞은 데부터 센다
        li = max(0, next((j for j in range(len(starts)) if starts[j] > po), len(starts)) - 1)
        i, l, H, gap, rx = info[li]
        prev_short = li > 0 and info[li - 1][0] != i and info[li - 1][1]['bbox'][2] < 0.9 * info[li - 1][4]   # 앞 쪽 끝 줄이 짧게 끝났다 = 문단 끝
        clean = po - starts[li] <= max(2, m.b) and ((gap is not None and gap >= 11) or (gap is None and prev_short))
        r0 = l['bbox'][1] / H; y = r0; best = 0.3   # 손글씨가 겹쳐 OCR이 흐려도 같은 줄이 가장 높게 맞는다
        for r in ocr_rows(photos[i]['photo']):
            if abs(r['y'] - r0) > 0.15: continue
            s = score(l['text'], r['t'])
            if s >= best: best, y = s, r['y']
        res.append((i, y, clean))
    return res

_ink = {}
def quiet_y(i, y, lo, hi):
    """사진에서 lo~hi 사이 글자·손글씨가 가장 적은 가로줄(글줄을 가르지 않는 자리). 같으면 y 에 가까운 줄."""
    name = photos[i]['photo']
    if name not in _ink:
        im = load_up(name).convert('L'); w = 300; im = im.resize((w, max(1, int(im.height * w / im.width))))
        px = im.tobytes(); x0, x1 = int(w * 0.15), int(w * 0.85)
        _ink[name] = [sum(1 for p in px[r * w + x0:r * w + x1] if p < 120) for r in range(im.height)]
    prof = _ink[name]; H = len(prof)
    a, b = max(0, int(max(0.0, lo) * H)), min(H - 1, int(min(1.0, hi) * H))
    if b <= a: return y
    return min(range(a, b + 1), key=lambda r: (prof[r], abs(r / H - y))) / H

def photo_segments(a, nxt, snap=False):
    """사진 조각: a = (사진 i, y) 부터 nxt(다음 꼭지·조각 시작) 아래로 OVERLAP_PH 만큼 겹쳐 붙인 데까지. nxt 가 없으면 장 끝까지."""
    a_i, a_y = a
    if nxt:
        b_i, b_y = nxt[0], nxt[1] + OVERLAP_PH   # 다음 꼭지 첫머리까지 겹쳐 붙여 아래가 잘리지 않게
        if b_y > 1.0 and b_i + 1 < len(photos): b_i, b_y = b_i + 1, min(1.0, b_y - 1.0 + 0.05)
        b_y = min(1.0, b_y)
        if snap: b_y = quiet_y(b_i, b_y, b_y - 0.02, b_y + 0.03)   # R33: 소제목·문단 조각 끝은 글줄·손글씨를 가르지 않게
    else: b_i, b_y = len(photos) - 1, 1.0
    segs = []
    for i in range(a_i, b_i + 1):
        y0 = a_y if i == a_i else 0.0
        y1 = b_y if i == b_i else 1.0
        if y1 - y0 > 0.02: segs.append((i, y0, y1))
    return segs

SEAM = (176, 186, 200)   # 부드러운 회색 파랑: 이어 붙인 자리·다음 꼭지 시작 자리를 표시하는 선(눈에 안 띄게, 빨강 금지)

def soft_line(im, y, dash=True):
    d = ImageDraw.Draw(im); y = int(y)
    for x in range(0, im.width, 10 if dash else im.width):
        d.line([x, y, min(im.width, x + 6 if dash else im.width), y], fill=SEAM, width=2)

def stitch(parts, width, gap=6):
    ps = [p.resize((width, int(p.height * width / p.width))) for p in parts]
    out = Image.new('RGB', (width, sum(p.height for p in ps) + gap * (len(ps) - 1)), 'white'); y = 0; seams = []
    for n_, p in enumerate(ps):
        out.paste(p, (0, y)); y += p.height
        if n_ + 1 < len(ps): seams.append(y + gap // 2); y += gap
    for s_ in seams: soft_line(out, s_)   # 쪽·사진 이음새에 연한 점선(잘려서 빠진 것처럼 보이지 않게)
    return out

# ---- 교정 후 PDF 쪽 그림 + 표시
def window_best(it, prange):
    tgt = (it.get('after') or '').strip()
    if len(ns(tgt)) < 6: return None
    best = (0, None)
    for p in prange:
        L = pages[p]['lines']
        for i in range(len(L)):
            txt = ''
            for j in range(i, min(len(L), i + 6)):
                txt += L[j]['text']; s = score(tgt, txt)
                if s > best[0] + 1e-6: best = (s, (p, i, j))
    return best if best[0] >= 0.30 else None
imgs = {}
for p in range(start, end + 1):
    subprocess.run(['pdftoppm', '-f', str(p + 1), '-l', str(p + 1), '-r', str(DPI), '-png', '-singlefile', PDF, f'{OUT}/pg/_t'], check=True)
    imgs[p] = Image.open(f'{OUT}/pg/_t.png').convert('RGB')

def underline_run(d, flat, idxs, color, width=3):
    """같은 줄에 이어진 낱말은 한 줄로 길게 긋는다(낱말마다 끊지 않음). 줄이 바뀔 때만 새로 긋는다."""
    runs = []
    for h_ in sorted(idxs):
        x0, y0, x1, y1 = flat[h_][1][:4] if isinstance(flat[h_][1], (tuple, list)) and len(flat[h_]) == 2 else flat[h_][:4]
        if runs and abs(runs[-1][3] - y1) < 3 and x0 - runs[-1][2] < 40: runs[-1][2] = max(runs[-1][2], x1)
        else: runs.append([x0, y0, x1, y1])
    for x0, y0, x1, y1 in runs: d.line([x0 * K, y1 * K + 1, x1 * K, y1 * K + 1], fill=color, width=width)

RED0 = (214, 0, 0); BLUE = (30, 90, 220)
try: BLUE_KW = json.load(open(f'{BOOK}/교정_비교/검수보드/파란표시.json', encoding='utf-8')).get(str(CH), {})   # {"18": {"찾을 말": "밑줄 칠 문장 전체"}} 이 말이 든 수정만 파란, 문장 전체에 밑줄
except Exception: BLUE_KW = {}
def ins_spans(before, after):
    """R34: 저자가 넣은 말 = after 에 새로 생긴 글자 덩어리 [(s, e)]. 낱말 비교 뒤, 바뀐 낱말 안은 글자 비교로 좁힌다(원래 있던 글자는 빼고)."""
    clean = lambda t: re.sub(r'\*\*|</?mark>', '', t or '')
    b, a = clean(before), clean(after)
    bw, aw = list(re.finditer(r'\S+', b)), list(re.finditer(r'\S+', a))
    sp = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [m.group() for m in bw], [m.group() for m in aw], autojunk=False).get_opcodes():
        if tag == 'insert': sp.append([aw[j1].start(), aw[j2 - 1].end()])
        elif tag == 'replace':
            bs, as_, o = b[bw[i1].start():bw[i2 - 1].end()], a[aw[j1].start():aw[j2 - 1].end()], aw[j1].start()
            sm = difflib.SequenceMatcher(None, bs, as_, autojunk=False)
            if sm.ratio() < 0.4: sp.append([o, o + len(as_)]); continue
            sp += [[o + y1, o + y2] for t2, x1, x2, y1, y2 in sm.get_opcodes() if t2 in ('insert', 'replace')]
    # R34: 자리만 옮긴 말(원래 문장에 있던 낱말)은 넣은 말이 아니다 — 조사를 뗀 낱말 몸이 원래 문장에 그대로 있으면 그 낱말은 밑줄에서 뺀다(2026-12-01 2차 검증: 인쇄 글자까지 밑줄이 번짐)
    nb, sp2 = ns(b), []
    _core = lambda x: re.sub(r'(으로|에서|에게|까지|부터|처럼|보다|[을를이가은는의에도로과와만])$', '', ns(x))
    from collections import Counter
    cb, ca = Counter(_core(x) for x in b.split()), Counter(_core(x) for x in a.split())
    bws = {c for c in cb if ca[c] <= cb[c]}   # 원래 문장에서 그만큼 있던 낱말만 '자리 옮김'으로 본다 — 저자가 같은 낱말을 하나 더 써넣었으면(개수가 늘면) 넣은 말이다
    _bl, _al = [_core(x) for x in b.split()], [_core(x) for x in a.split()]
    _pm = lambda c, coll: sum(1 for x in coll if min(len(x), len(c)) >= 2 and (x.startswith(c) or c.startswith(x)))
    for c in set(_al):   # 어미만 바뀐 같은 낱말(천년왕국이요→천년왕국의)도 원래 있던 낱말로 본다 — 앞글자가 겹치는 낱말 개수로 판정
        if c not in bws and len(c) >= 2 and 0 < _pm(c, _al) <= _pm(c, _bl): bws.add(c)
    for s0, s1 in sp:
        for m in re.finditer(r'\S+', a[s0:s1]):
            w = ns(m.group()); core = _core(m.group())
            if w and core in bws:   # 낱말 몸은 원래 문장에 있던 것: 저자가 붙인 조사(으로·을 등)만 밑줄, 몸은 뺀다
                if w == core: continue
                n_, cut = 0, m.start()
                for i_, ch in enumerate(m.group()):
                    if ns(ch): n_ += 1
                    if n_ == len(core): cut = m.start() + i_ + 1; break
                sp2.append([s0 + cut, s0 + m.end()]); continue
            sp2.append([s0 + m.start(), s0 + m.end()])
    sp = sp2
    out = []
    for s_ in (s_ for s_ in sp if ns(a[s_[0]:s_[1]])):
        if out and not ns(a[out[-1][1]:s_[0]]): out[-1][1] = s_[1]   # 사이가 띄어쓰기·문장부호뿐이면 한 덩어리
        else: out.append(list(s_))
    return a, out

def locate(cat, a, s_, e_, before=''):
    """넣은 말 자리: 앞 글자(없으면 뒤 글자)를 붙여 PDF 글자열에서 찾는다. 넣은 말만 돌려준다."""
    ph, L_, R_ = ns(a[s_:e_]), ns(a[:s_]), ns(a[e_:])
    for k in (8, 5, 3):
        if L_ and (L_[-k:] + ph) in cat: p0 = cat.find(L_[-k:] + ph) + len(L_[-k:]); return p0, p0 + len(ph)
        if R_ and (ph + R_[:k]) in cat: p0 = cat.find(ph + R_[:k]); return p0, p0 + len(ph)
    if len(ph) >= 4 and cat.count(ph) == 1: p0 = cat.find(ph); return p0, p0 + len(ph)
    if 2 <= len(ph) < 4 and cat.count(ph) == 1 and ph not in ns(before): p0 = cat.find(ph); return p0, p0 + len(ph)   # 표 칸의 두세 글자 넣은 말(천상·성부·개역): 근처에 딱 한 번, 원래 문장에 없던 말이면
    # 넣은 말이 뒤 교정(존댓말·문장 나누기)으로 어미·순서가 바뀐 경우: 넣은 말 낱말 조각(3글자 이상)이 좁은 자리에 60% 이상 모여 있으면 그 조각들에만 밑줄
    if len(ph) >= 4:
        nb = ns(before)
        bl = [b for b in difflib.SequenceMatcher(None, cat, ph, autojunk=False).get_matching_blocks() if b.size >= 4 and cat[b.a:b.a + b.size] not in nb]   # 원래 인쇄돼 있던 글자와 같은 조각은 넣은 말이 아니다
        if bl and sum(b.size for b in bl) >= 0.6 * len(ph) and (bl[-1].a + bl[-1].size - bl[0].a) <= 1.6 * len(ph) + 10:
            return [(b.a, b.a + b.size) for b in bl]

def draw_chars(d, flat, cidx, coff, p0, p1, color, width=3):
    """글자 p0~p1 만 밑줄(낱말 일부면 그 글자 몫만). 같은 줄은 한 줄로 길게."""
    segs = {}
    for c in range(p0, p1):
        wi = cidx[c]; x0, y0, x1, y1 = flat[wi][1][:4]; n = max(1, len(ns(flat[wi][0])))
        segs.setdefault(wi, [x0 + (x1 - x0) * coff[c] / n, x0 + (x1 - x0) * (coff[c] + 1) / n, y1])
        segs[wi][1] = x0 + (x1 - x0) * (coff[c] + 1) / n
    runs = []
    for wi in sorted(segs):
        xa, xb, yb = segs[wi]
        if runs and abs(runs[-1][2] - yb) < 3 and xa - runs[-1][1] < 6: runs[-1][1] = max(runs[-1][1], xb)   # 띄어쓰기 한 칸 거리만 잇는다 — 40pt로 잇자 넣은 말 두 개 사이의 인쇄 낱말까지 밑줄이 이어졌다(2026-12-01 검증)
        else: runs.append([xa, xb, yb])
    for xa, xb, yb in runs: d.line([xa * K, yb * K + 1, xb * K, yb * K + 1], fill=color, width=width)

MISS = []
for x in photos:
    for it in x['items']:
        w = window_best(it, range(start, end + 1))
        if not w: continue
        _, (p, i, j) = w; L = pages[p]['lines']; d = ImageDraw.Draw(imgs[p])
        before, after = it.get('before') or '', it.get('after') or ''
        bkw = next((kw for kw in BLUE_KW if ns(kw) in ns(after) or ns(kw) in ns(before)), None)
        flat = [(w[4], w) for li in range(max(0, i - 2), min(len(L) - 1, j + 2) + 1) if not re.match(r'\s*제\s*\d+\s*장', L[li]['text']) for w in L[li]['words']]   # 장 제목 줄은 밑줄 후보에서 뺀다
        cat, cidx, coff = '', [], []
        for fi_, fw_ in enumerate(flat):
            t_ = ns(fw_[0]); cat += t_; cidx += [fi_] * len(t_); coff += list(range(len(t_)))
        if bkw:   # 구원론 2차: 찾을 말이 든 수정은 요구한 문장 전체를 파란 밑줄
            k_ = ns(BLUE_KW[bkw]); q_ = cat.find(k_)
            if q_ >= 0: draw_chars(d, flat, cidx, coff, q_, q_ + len(k_), BLUE)
            continue
        a_, spans = ins_spans(before, after)
        for s_, e_ in spans:   # R34: 빨간 밑줄은 저자가 넣은 말 글자에만. 지우기만 한 표시·원래 문장은 밑줄 없음
            r_ = locate(cat, a_, s_, e_, before); F_ = (flat, cidx, coff)
            if not r_:   # 판독 항목 자리 근처 글줄에 없으면 같은 쪽 전체에서 한 번 더(표 칸·쪽 안 다른 줄로 옮겨 간 넣은 말)
                pf = [(w[4], w) for l_ in L if not re.match(r'\s*제\s*\d+\s*장', l_['text']) for w in l_['words']]
                pc, pi, po = '', [], []
                for fi_, fw_ in enumerate(pf):
                    t_ = ns(fw_[0]); pc += t_; pi += [fi_] * len(t_); po += list(range(len(t_)))
                r_ = locate(pc, a_, s_, e_, before); F_ = (pf, pi, po)
            if len(ns(a_[s_:e_])) >= 30 and (not r_ or isinstance(r_, list)):   # 긴 넣은 말이 쪽을 넘어간 경우(한쪽 쪽에서 조각만 찾은 경우 포함): 이 쪽과 다음 쪽에서 각자 몫(4글자 이상 조각, 합 25자 이상)만 긋는다
                ph_ = ns(a_[s_:e_]); hit_ = False
                for pp_ in (p - 1, p, p + 1):   # 판독 항목 자리가 다음 쪽으로 잡혀도 앞 쪽 몫까지
                    if pp_ > end or pp_ < start: continue
                    pf = [(w[4], w) for l_ in pages[pp_]['lines'] for w in l_['words']]
                    pc, pi, po = '', [], []
                    for fi_, fw_ in enumerate(pf):
                        t_ = ns(fw_[0]); pc += t_; pi += [fi_] * len(t_); po += list(range(len(t_)))
                    bl = [b for b in difflib.SequenceMatcher(None, pc, ph_, autojunk=False).get_matching_blocks() if b.size >= 4 and pc[b.a:b.a + b.size] not in ns(before)]
                    if bl and sum(b.size for b in bl) >= 25 and (bl[-1].a + bl[-1].size - bl[0].a) <= 1.6 * len(ph_):
                        dd_ = ImageDraw.Draw(imgs[pp_])
                        for b in bl: draw_chars(dd_, pf, pi, po, b.a, b.a + b.size, RED0)
                        hit_ = True
                if hit_: continue
            if r_:
                for q0, q1 in (r_ if isinstance(r_, list) else [r_]): draw_chars(d, *F_, q0, q1, RED0)
            else: MISS.append(f"{x['no']} {a_[s_:e_].strip()}")
if MISS: print(f'못 찾은 넣은 말 {len(MISS)}곳(밑줄 없음): ' + ' / '.join(MISS), file=sys.stderr)

# ---- 빨간 밑줄 수동 지정(검수보드/밑줄_수동.json): 기계가 못 잡은 넣은 말은 "빨강"에 넣어 긋고, 원래 인쇄된 말에 잘못 그은 것은 "빼기"로 지운다.
#      항목 꼴 = "앞말|대상|뒷말"(앞·뒤는 자리 찾기용, 밑줄은 대상만) 또는 "대상". 장 안 모든 자리에 적용(2026-12-01 계시록 2차 검증 잔여분)
try: MAN = json.load(open(f'{BOOK}/교정_비교/검수보드/밑줄_수동.json', encoding='utf-8')).get(str(CH), {})
except Exception: MAN = {}
if MAN:
    for p in range(start, end + 1):
        pf = [(w[4], w) for l_ in pages[p]['lines'] if not re.match(r'\s*제\s*\d+\s*장', l_['text']) for w in l_['words']
              if not (re.fullmatch(r'\d{1,2}', w[4]) and (w[0] < 30 or w[2] > pages[p]['W'] - 30))]  # 옆 탭 장 번호는 글줄에서 뺀다
        pc, pi, po = '', [], []
        for fi_, fw_ in enumerate(pf):
            t_ = ns(fw_[0]); pc += t_; pi += [fi_] * len(t_); po += list(range(len(t_)))
        d = ImageDraw.Draw(imgs[p])
        for kind, color, width in (('빼기', (255, 255, 255), 6), ('빨강', RED0, 3)):
            for ent in MAN.get(kind, []):
                pre, tgt, post = (ent.split('|') + ['', ''])[:3] if '|' in ent else ('', ent, '')
                key = ns(pre) + ns(tgt) + ns(post); off = len(ns(pre)); q = pc.find(key)
                while q >= 0 and ns(tgt):
                    draw_chars(d, pf, pi, po, q + off, q + off + len(ns(tgt)), color, width)
                    q = pc.find(key, q + len(key))

# ---- 그림(칠판·도식 PNG) 안의 넣은 말: 글자 층이 없어 위 방식으로 못 찾는다 → 쪽 그림을 OCR해 그 글자 칸 아래에 긋는다.
#      밑줄_수동.json "그림": ["앞|대상|뒤" …] (앞·뒤는 같은 OCR 줄 안에서 자리 찾기용). 2026-12-01 계시록 12장 16번·14장 8번 도식
if MAN.get('그림'):
    _ocr = os.path.expanduser('~/.cache/handcorr_ocr/ocr')
    for p in range(start, end + 1):
        _tmp = os.path.join(tempfile.gettempdir(), f'hc_fig_{CH}_{p}.png'); imgs[p].save(_tmp)
        try: rows = json.loads(subprocess.run([_ocr, _tmp], capture_output=True, text=True).stdout or '[]')
        except Exception: rows = []
        d = ImageDraw.Draw(imgs[p]); IW, IH = imgs[p].size
        for ent in MAN['그림']:
            pre, tgt, post = (ent.split('|') + ['', ''])[:3] if '|' in ent else ('', ent, '')
            for r in rows:
                t = r['t']; ch_ = [c for c in t]; flat = ''.join(ns(c) for c in ch_)
                key = ns(pre) + ns(tgt) + ns(post); q = flat.find(key)
                if q < 0 or not ns(tgt): continue
                a = q + len(ns(pre)); b = a + len(ns(tgt))
                pos = [i for i, c in enumerate(ch_) if ns(c)]           # 글자 칸 비율로 x 자리
                x0 = IW * (r['x'] + r['w'] * pos[a] / len(ch_)); x1 = IW * (r['x'] + r['w'] * (pos[b - 1] + 1) / len(ch_))
                y = IH * (r['y'] + r['h']) + 2
                d.line([(x0, y), (x1, y)], fill=RED0, width=3)

# ---- 저자가 이번에 고치라고 한 문장은 전부 파란 밑줄(파란표시.json 의 "<장>_문장" 목록: 새 문장 그대로)
try:
    _bj = json.load(open(f'{BOOK}/교정_비교/검수보드/파란표시.json', encoding='utf-8'))
    BLUE_PH = _bj.get(f'{CH}_문장', []) + [x for x in _bj.get(f'{CH:02d}_문장', []) if f'{CH:02d}' != f'{CH}']  # 키가 "2_문장"·"02_문장" 어느 쪽이어도 읽음
except Exception: BLUE_PH = []
GREEN = (20, 150, 60)
try:
    _gj = json.load(open(f'{BOOK}/교정_비교/검수보드/초록표시.json', encoding='utf-8'))
    GREEN_PH = _gj.get(f'{CH}_문장', []) + [x for x in _gj.get(f'{CH:02d}_문장', []) if f'{CH:02d}' != f'{CH}']
except Exception: GREEN_PH = []
for p in range(start, end + 1):
    L = pages[p]['lines']; ws = [w for l in L for w in l['words']]
    cat = ''; idx = []
    for wi, w in enumerate(ws):
        s_ = ns(w[4]); cat += s_; idx += [wi] * len(s_)
    d = ImageDraw.Draw(imgs[p])
    for ph_ in BLUE_PH:
        key = ns(ph_); pos = cat.find(key)
        while pos >= 0 and key:
            underline_run(d, ws, sorted(set(idx[pos:pos + len(key)])), BLUE)
            pos = cat.find(key, pos + len(key))
    for ph_ in GREEN_PH:   # 이번 회차에 바꾼 것만 초록(초록표시.json, 파란표시와 같은 형식)
        key = ns(ph_); pos = cat.find(key)
        while pos >= 0 and key:
            underline_run(d, ws, sorted(set(idx[pos:pos + len(key)])), GREEN)
            pos = cat.find(key, pos + len(key))


_ink = {}
def ink_box(p):
    """쪽 그림에서 잉크(회색 200 미만)가 있는 영역(pt). 옆 탭(좌우 30pt)·쪽번호(아래 45pt)는 뺀다. 글줄보다 큰 그림만 의미가 있다."""
    if p in _ink: return _ink[p]
    W, H = pages[p]['W'], pages[p]['H']
    g = imgs[p].convert('L').crop((int(30 * K), int(20 * K), int((W - 30) * K), int((H - 45) * K))).point(lambda v: 255 if v < 200 else 0)
    bb = g.getbbox()
    _ink[p] = None if not bb else (30 + bb[0] / K, 20 + bb[1] / K, 30 + bb[2] / K, 20 + bb[3] / K)
    return _ink[p]

def pdf_range(a, nxt, from_top, snap=False):
    """교정 후 PDF 조각: a = (쪽, y) 부터 nxt(다음 꼭지·조각 시작) 아래로 OVERLAP_PDF 만큼. from_top 이면 쪽 맨 위(장 제목)부터(R29).
    돌려주는 geo = [(쪽, 위 y, 그림 안 시작 높이, 배율)] — 조각 위치를 그림 높이 비율로 셀 때 쓴다."""
    p0, y0 = a
    p1, y1 = nxt if nxt else (end, None)
    parts = []; geo = []; off = 0
    for p in range(p0, p1 + 1):
        body = [l for l in pages[p]['lines'] if not re.fullmatch(r'\d{1,3}|교재', l['text'].strip())]
        ink = ink_box(p)   # 그림(칠판 PNG 등)은 글줄이 없으므로 쪽 안 잉크 영역을 글줄 하나로 더한다(옆 탭·쪽번호 제외)
        if ink and not any(l['bbox'][1] <= ink[1] + 2 and l['bbox'][3] >= ink[3] - 2 for l in body): body = body + [{'bbox': ink, 'text': '', 'words': []}]
        body = body or [{'bbox': (0, 0, pages[p]['W'], pages[p]['H']), 'text': '', 'words': []}]   # 아무것도 없는 쪽은 쪽 전체
        top = y0 - 6 if (p == p0 and not from_top) else min(l['bbox'][1] for l in body) - 2
        if p == p1 and y1 is not None:
            bot = min(y1 + OVERLAP_PDF, max(l['bbox'][3] for l in body) + 8)
            if snap:   # R33: 조각 끝은 겹침 안에 다 들어오는 마지막 글줄 바로 아래(글줄·그림 조각을 가르지 않게)
                ls = [l['bbox'][3] for l in body if l['bbox'][1] >= y1 - 1 and l['bbox'][3] <= bot]
                if ls: bot = max(ls) + 4
        else: bot = max(l['bbox'][3] for l in body) + 2
        if bot - top > 14:
            xs0 = max(0, min(l['bbox'][0] for l in body) - 34); xs1 = min(pages[p]['W'], max(l['bbox'][2] for l in body) + 14)   # 좌우 빈 여백은 잘라 사진과 비율을 맞춘다(괄호 자리만 남김)
            c = imgs[p].crop((int(xs0 * K), max(0, int(top * K)), int(xs1 * K), min(imgs[p].height, int(bot * K)))); sc = 800 / c.width   # 쪽 밖까지 자르면 검은 띠가 생긴다
            if p == p1 and y1 is not None and 0 < (y1 - 6 - top) * K < c.height: soft_line(c, (y1 - 6 - top) * K)   # 다음 꼭지 시작 자리
            geo.append((p, top, off, sc)); parts.append(c); off += c.height * sc
    return stitch(parts, 800, gap=0), geo

def photo_stitch(segs, ovl=None):
    parts = []
    for i, y0, y1 in segs:
        im = load_up(photos[i]['photo']); H = im.height
        c = im.crop((0, int(y0 * H), im.width, int(y1 * H)))
        if ovl and ovl[0] == i and y0 < ovl[1] < y1: soft_line(c, (ovl[1] - y0) * H)   # 다음 꼭지 시작 자리
        parts.append(c)
    if not parts:   # 이 꼭지 자리는 손교정 사진이 없다(찍힌 쪽만 사진이 있는 책)
        im = Image.new('RGB', (900, 160), 'white'); d = ImageDraw.Draw(im)
        try: fnt = ImageFont.truetype('/System/Library/Fonts/AppleSDGothicNeo.ttc', 30)
        except Exception: fnt = None
        d.text((30, 60), '손교정 사진 없음', fill=(120, 120, 120), font=fnt); return im
    return stitch(parts, 900)

def pdf_off(geo, pos):
    for p, top, off, sc in geo:
        if p == pos[0]: return off + (pos[1] - top) * K * sc

def ph_off(segs, pos):
    off = 0
    for i, y0, y1 in segs:
        W, H = up_size(photos[i]['photo']); sc = 900 / W
        if i == pos[0] and y0 <= pos[1] <= y1: return off + (pos[1] - y0) * H * sc
        off += (y1 - y0) * H * sc + 6

def split_points(k, n, segs, ph_h, geo, pd_h, a_ph, n_ph, a_pd):
    """R33: 꼭지를 나눌 자리 [(사진 위치, PDF 위치, 'sub'|'para', 소제목·문단 첫머리)].
    소제목이 있으면 소제목마다(내용 없는 바로 앞 자리는 건너뜀), 없으면 n 조각에 가깝게 문단 경계에서만 고른다."""
    blocks = BLK[k]; pdp = pdf_locate(k); cuts = []
    if any(kd == 'sub' for kd, _ in blocks):
        lo_ph, lo_pd, content = a_ph, a_pd, False
        for bi, (kd, t) in enumerate(blocks):
            if kd != 'sub': content = content or kd in ('para', 'table'); continue
            php = photo_sub(t, lo_ph, n_ph)
            if not content or pdp[bi] is None or php is None:
                if content: print(f'  ! {k + 1}꼭지 소제목 위치를 못 찾아 앞 조각에 붙임: {t}')
                continue
            php = (php[0], max(0.0, quiet_y(php[0], php[1] - 0.012, php[1] - 0.03, php[1] - 0.003)))   # 소제목 바로 위 빈 줄에서 자른다
            if php <= lo_ph or pdp[bi] <= lo_pd: continue
            cuts.append((php, pdp[bi], 'sub', t)); lo_ph, lo_pd, content = php, pdp[bi], False
        return cuts
    php_all = photo_paras(k, a_ph, n_ph); cands = []
    for bi, (kd, t) in enumerate(blocks):
        if kd != 'para' or pdp[bi] is None or php_all[bi] is None: continue
        i, y, clean = php_all[bi]; php = (i, max(0.0, quiet_y(i, y - 0.012, y - 0.03, y - 0.003)))   # 문단 첫 줄 바로 위 빈 줄에서 자른다
        if not (a_ph < php and (n_ph is None or php < n_ph)): continue
        fd, fp = pdf_off(geo, pdp[bi]), ph_off(segs, php)
        if fd is None or fp is None: continue
        cands.append((fd / pd_h, fp / ph_h, clean, php, pdp[bi], t))
    last = (0.0, 0.0, None, a_ph, a_pd)
    for j in range(1, n):
        ok = [c for c in cands if c[0] > last[0] + 0.12 and c[1] > last[1] + 0.12 and c[0] < 0.88 and c[1] < 0.88 and c[3] > last[3] and c[4] > last[4]]
        if not ok: break
        c = min(ok, key=lambda c: abs(c[0] - j / n) + abs(c[1] - j / n) + (0 if c[2] else 0.15) + (0.1 if c[5].lstrip().startswith('>') else 0))   # 인쇄본에서도 문단 첫머리인 자리, 인용 블록보다 본문 문단을 먼저
        cuts.append((c[3], c[4], 'para', c[5])); last = c
    return cuts

# ---- 모를 것: 사진 안 위치(loc)로 꼭지 배정
loc = {}
lp = f'{STAGE}/교정_비교/_loc_검토/located.json'
if os.path.exists(lp):
    for pg in json.load(open(lp)): loc[pg['no']] = pg
def section_of(i, y):
    k = 0
    for kk, (_, hi_, hy) in enumerate(hd):
        if (i, y) >= (hi_, hy): k = kk
    return k
unsure = {k: [] for k in range(len(secs))}
for i, x in enumerate(photos):
    L = loc.get(x['no'], {}).get('items', [])
    for n, it in enumerate(x['items']):
        q = it.get('q') or ''
        if not q or '저자 확인' in q or '두 번 읽기' in q: continue   # 두 번 읽기·중재로 AI가 정한 항목은 사용자에게 올리지 않는다(원리 4)
        y = (L[n].get('loc') or {}).get('y') if n < len(L) else None
        unsure[section_of(i, y if y is not None else 0.5)].append(re.sub(r'\s+', ' ', q))

css = ("body{font:15px/1.5 -apple-system,sans-serif;margin:16px;background:#f4f4f2}.lg{background:#fff;border:1px solid #ddd;padding:8px 12px;margin-bottom:14px}"
       "section{background:#fff;border:1px solid #ddd;margin:0 0 22px;padding:12px}h2{margin:0 0 6px;font-size:17px}"
       ".q{color:#c00;font-weight:800;font-size:26px;line-height:1.35;margin-bottom:10px}"
       ".ok{border:2px solid #1a8f3c;background:#f3fbf5}.ok h2{color:#1a8f3c}.pn{font-weight:400;color:#555;margin-left:10px}.ckl{font-weight:600;margin-left:14px;font-size:16px;cursor:pointer}.ck{width:20px;height:20px;vertical-align:-4px;cursor:pointer}#sum{font-weight:700;margin:0 0 12px}.st{font-weight:700;margin-left:10px;color:#c60}.ok .st{color:#1a8f3c}.c{display:flex;gap:14px;align-items:flex-start}.c>div{flex-basis:0;min-width:0}img{width:100%;height:auto;display:block;border:1px solid #ccc}")
body = ''; M = len(secs)
TOTAL = 0; OFFSET = 0   # 전체 손교정 쪽(사진) 수와, 이 장 앞에 있는 사진 수
G0, G1 = next((tuple(g) for g in CONF.get('묶음', [[1, 15], [16, 999]]) if g[0] <= CH <= g[1]), (0, 999))   # 교정 쪽 번호 묶음(구원론: 1~15장 1차 손교정 / 16장~ 2차)
for ff in sorted(glob.glob(f'{BOOK}/교정_비교/parts/chunk_*.json')):
    for xx in json.load(open(ff)):
        c_ = int(re.sub(r'\D', '', xx['chapter']) or 0)
        if G0 <= c_ <= G1: TOTAL += 1
        if G0 <= c_ < CH: OFFSET += 1
try:
    _d = json.load(open(f'{OUT}/완료.json')).get(str(CH), [])   # 검수를 끝낸 꼭지: 숫자 N(앞에서 N개) 또는 번호 목록 [1,2,3,9]
    DONE = set(range(1, _d + 1)) if isinstance(_d, int) else set(_d)
except Exception: DONE = set()
for f_ in glob.glob(f'{OUT}/ph/s{CH}_*.jpg') + glob.glob(f'{OUT}/pg/s{CH}_*.png'): os.remove(f_)   # 이 장의 옛 조각 그림은 지우고 새로 만든다
NOPH = []
for k in range(M):
    a_ph = (0, 0.0) if k == 0 else (hd[k][1], hd[k][2]); n_ph = (hd[k + 1][1], hd[k + 1][2]) if k + 1 < len(hd) else None
    a_pd = (start, 0.0) if k == 0 else pheads[k]; n_pd = pheads[k + 1] if k + 1 < len(pheads) else None   # 첫 꼭지는 장 첫 쪽(제목·머리말)부터 — 1꼭지가 다음 쪽에서 시작하면 머리말 쪽이 빠졌다(R29, 계시록 18장)
    gap_ = n_ph is not None and a_ph is not None and a_ph[0] == n_ph[0] and abs(n_ph[1] - a_ph[1]) < 0.01   # 같은 사진에서 1% 미만 = 꼭지가 사진 없는 쪽에 있어 자리만 잡아 둔 것
    segs = photo_segments(a_ph, n_ph) if a_ph != n_ph and not gap_ else []   # 앞뒤 꼭지 자리가 같다 = 이 꼭지 쪽은 사진이 없다
    if (k + 1) in CONF.get('사진없음', {}).get(str(CH), []): segs = []   # 설정.json "사진없음": {"장": [꼭지]} = 손교정 사진이 없는데 옆 쪽 사진이 잘못 붙는 꼭지(계시록 1장 3꼭지, 2026-12-01)
    if not segs: NOPH.append(k + 1); continue   # 교정 쪽(손교정 사진)이 없는 꼭지는 보드에 싣지 않는다(2026-11-23 사용자 지시)
    ph = photo_stitch(segs, n_ph)
    pd_, geo = pdf_range(a_pd, n_pd, k == 0)
    n0 = max(1, math.ceil(pd_.height / 1250), math.ceil(ph.height / (ph.width * 1.6)))   # 이만큼 길면 나눈다(R22)
    best_ = None   # 문단 경계로만 자르므로 조각 수를 몇 가지 해 보고 R22(세로/가로 ≤1.75, 사진·PDF 비율 ≤3배)를 가장 잘 지키는 것을 고른다
    for extra in range(4 if segs else 0):
        n = n0 + extra
        cuts = split_points(k, n, segs, ph.height, geo, pd_.height, a_ph, n_ph, a_pd) if n > 1 else []   # R33: 소제목 경계, 없으면 문단 경계
        if cuts and any(not str(c[2]).startswith('para') for c in cuts): best_ = (0, cuts); break   # 소제목 단위는 R33 우선
        _ap = [a_ph] + [c[0] for c in cuts] + [n_ph]; _ad = [a_pd] + [c[1] for c in cuts] + [n_pd]
        bad = 0.0
        for i in range(len(_ad) - 1):
            last_ = i == len(_ad) - 2
            hd_ = pdf_range(_ad[i], _ad[i + 1], k == 0 and i == 0, snap=not last_)[0].height / 800 if cuts else pd_.height / 800
            hp_ = photo_stitch(photo_segments(_ap[i], _ap[i + 1], snap=not last_), _ap[i + 1]).height / 900 if cuts else ph.height / 900
            bad += max(0, hd_ - 1.75) + max(0, hp_ - 1.75) + max(0, max(hd_ / max(hp_, 1e-3), hp_ / max(hd_, 1e-3)) - 3.0)
        if best_ is None or bad < best_[0] - 1e-6: best_ = (bad, cuts)
        if bad == 0: break
        if n > 1 and not cuts: break
    if best_ is None: best_ = (0, [])
    cuts = best_[1]; r33_only = best_[0] > 0   # 문단 경계로는 R22를 못 맞춤 → R33 우선(검사에서 비율 제외)
    anc_ph = [a_ph] + [c[0] for c in cuts] + [n_ph]; anc_pd = [a_pd] + [c[1] for c in cuts] + [n_pd]
    n = len(cuts) + 1
    if cuts: print(f'  {k + 1}꼭지 {n}조각 ·', ' | '.join(f'{c[2]}:{strip_md(c[3])[:16]}' for c in cuts))
    u = unsure[k]; ask = f'모를 것 {len(u)}곳 · {u[0][:70]}' if u else ''
    ok = (k + 1) in DONE
    state = '완성 ✓' if ok else '미완성'
    for pi in range(n):
        last = pi + 1 == n
        if n == 1: sg, a_phi, a_pdi = segs, ph, pd_
        else:
            sg = photo_segments(anc_ph[pi], anc_ph[pi + 1], snap=not last)
            a_phi = photo_stitch(sg, anc_ph[pi + 1]); a_pdi, _ = pdf_range(anc_pd[pi], anc_pd[pi + 1], k == 0 and pi == 0, snap=not last)
        idx = [s_[0] for s_ in sg if s_[2] - s_[1] >= 0.15] or [s_[0] for s_ in sg]   # 걸친 폭이 작은 쪽은 쪽 수에 넣지 않는다
        pno = (lambda i: int(photos[i]['no'])) if CONF.get('쪽번호') == '사진' else (lambda i: OFFSET + i + 1)   # 마귀론: 사진 번호가 곧 교정 쪽 번호
        pr = (f'{pno(min(idx))}' + (f'~{pno(max(idx))}' if max(idx) != min(idx) else '')) if idx else '없음'
        nxt_h = anc_ph[pi + 1]
        end_margin = (round((sg[-1][2] - nxt_h[1]) if sg[-1][0] == nxt_h[0] else 1.0, 3)) if nxt_h and sg and nxt_h[1] < 1.0 else 1.0   # 다음 꼭지가 이 사진 뒤(안 찍힌 쪽)면 끝까지 붙였으니 여유 1.0
        cut, at = (cuts[pi - 1][2], ns(strip_md(cuts[pi - 1][3]))[:12]) if pi > 0 else ('', '')
        a_phi.save(f'{OUT}/ph/s{CH}_{k + 1}_{pi + 1}.jpg', quality=82); a_pdi.save(f'{OUT}/pg/s{CH}_{k + 1}_{pi + 1}.png')
        body += (f'<section data-k="{k + 1}" data-part="{pi + 1}/{n}" data-r33="{1 if r33_only else 0}" data-nophoto="{0 if sg else 1}" data-cut="{cut}" data-at="{at}" data-ph-end-margin="{end_margin}" data-ovl-ph="{OVERLAP_PH}" data-ovl-pdf="{OVERLAP_PDF}" class="{"ok" if ok else "todo"}"><h2>{(f'{k + 1}-{pi + 1}' if n > 1 else str(k + 1))}/{M} <span class=pn>교정 쪽 {pr} / {TOTAL}</span> '
                 f'<label class=ckl><input type=checkbox class=ck data-k="{k + 1}"{" checked" if ok else ""}> 완성</label> <span class=st>{state}</span></h2>') + (f'<div class=q>{html.escape(ask)}</div>' if ask and pi == 0 else '')
        body += (f'<div class=c><div style="flex-grow:1"><img src="ph/s{CH}_{k + 1}_{pi + 1}.jpg"></div>'
                 f'<div style="flex-grow:1"><img src="pg/s{CH}_{k + 1}_{pi + 1}.png"></div></div></section>')   # 사진·PDF 폭 반반(R4 개정 2026-11-21)
old = f'{OUT}/검수_{CH}장.html'
if os.path.exists(old) and '꼭지' not in open(old, encoding='utf-8').read()[:400]: shutil.move(old, f'{OUT}/검수_{CH}장_쪽.html')
legend = '<div class=lg><b>꼭지 단위</b> · 빨간 밑줄 = 저자가 손교정으로 넣은 말 · 파란 밑줄 = 보드를 보고 고치라고 하신 것(2차)' + (' · <b style="color:#14963c">초록 밑줄 = 이번에 바꾼 것</b>' if GREEN_PH else '') + '</div>'
js = '''<script>
const KEY='insp%d'; let S={}; try{S=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){}
function apply(c){const s=c.closest('section'); s.classList.toggle('ok',c.checked); s.classList.toggle('todo',!c.checked); s.querySelector('.st').textContent=c.checked?'완성 ✓':'미완성'}
function sum(){const a=[...document.querySelectorAll('input.ck')].filter(c=>c.closest('section').dataset.part.startsWith('1/')); document.getElementById('sum').textContent='완성 '+a.filter(c=>c.checked).length+' / '+a.length+' (체크는 이 브라우저에 저장됩니다)'}
document.querySelectorAll('input.ck').forEach(c=>{const id=c.dataset.k; if(id in S) c.checked=S[id]; apply(c); c.onchange=()=>{S[id]=c.checked; try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}; document.querySelectorAll('input.ck[data-k="'+id+'"]').forEach(x=>{x.checked=c.checked; apply(x)}); sum()}}); sum();
</script>''' % CH
open(old, 'w', encoding='utf-8').write(f'<!doctype html><meta charset=utf-8><title>검수 {CH}장 꼭지</title><meta name=nophoto content="{','.join(map(str, NOPH))}"><style>{css}</style><h1>{CH}장 검수 · 꼭지 {M - len(NOPH)}개</h1><div id=sum></div>{legend}{body}{js}')
print('ok', M, [h[0] for h in hd])
