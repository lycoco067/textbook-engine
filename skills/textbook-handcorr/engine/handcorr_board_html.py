"""손교정 사진 → 장별 이동 링크가 있는 3칸(사진 | 교정 전 | 교정 후) 화면용 통합 보드 HTML.

사용: python3 -I handcorr_board_html.py <parts_glob> <photos_dir> <out.html> [책이름] [--no-before] [--big-after] [--head=<위 막대 굵은 글 HTML>] [--title=<탭 제목>] [--of=<쪽 제목 분모>]
  parts_glob : 판독 결과 JSON들 (handcorr_board.py와 같은 형식, 항목에 "mark":"괄호"|"박스" 선택)
  photos_dir : 원본 사진 폴더. out.html 기준 상대경로로 건다. 옆으로 찍힌 사진은 <out 폴더>/img/ 에 세운 사본을 만든다.
쪽(page) 순으로 정렬하고 강/장(chapter)마다 앵커를 건다. 빠진 말 = 분홍 취소선, 들어온 말 = 노랑 형광펜,
q = 빨간 [판독 확인], mark = [괄호]/[박스] 배지, dup = 같은 쪽 중복 사진.
sev = 빨간 [심각] 배지 + "왜 심각" 사유 한 줄(textbook-handcorr 스킬의 검토 보드가 쓴다).
"""
import difflib
import glob
import html
import json
import os
import subprocess
import re
import sys
import urllib.parse

from PIL import Image

NOB = '--no-before' in sys.argv
BIG = '--big-after' in sys.argv   # 교정 후 글자 3배(본문 28.5pt), 메모는 14pt
OPT = {a[2:].split('=', 1)[0]: a.split('=', 1)[1] for a in sys.argv if a.startswith('--') and '=' in a}  # --head=위 막대 굵은 글, --title=탭 제목
argv = [a for a in sys.argv if a not in ('--no-before', '--big-after') and not (a.startswith('--') and '=' in a)]
src, photos, out = argv[1], argv[2], argv[3]
book = argv[4] if len(argv) > 4 else '교재'
outdir = os.path.dirname(os.path.abspath(out))
pages = [x for f in sorted(glob.glob(src)) for x in json.load(open(f))]
pages.sort(key=lambda x: (x.get('page') or 9999, x.get('no', '')))
total = len(pages)
os.makedirs(f'{outdir}/img', exist_ok=True)

OCR_BIN = os.path.expanduser('~/.cache/handcorr_ocr/ocr')
ORIENT = f'{outdir}/img/_oriented.json'  # 방향을 확인한 세운 사본 목록 (다시 돌릴 때 OCR 생략)
oriented = json.load(open(ORIENT)) if os.path.exists(ORIENT) else {}


def upside_down(path, page):
    """쪽번호가 사진 위쪽에서 읽히면 거꾸로 선 사진이다 (반대 방향으로 옆으로 찍은 사진, 2026-11-10 계시록)."""
    if not page or not os.path.exists(OCR_BIN):
        return False
    try:
        lines = json.loads(subprocess.run([OCR_BIN, path], capture_output=True, text=True, check=True).stdout)
    except (subprocess.CalledProcessError, ValueError):
        return False
    ys = [ln['y'] for ln in lines if ln['t'].strip() == str(page)]
    return bool(ys) and min(ys) < 0.5


for x in pages:
    p = os.path.join(photos, x['photo'])
    im = Image.open(p)
    r = f'{outdir}/img/{x["photo"]}'
    if im.width > im.height:  # 옆으로 찍힌 사진: 대개 페이지 아래쪽이 왼쪽에 온다
        if not os.path.exists(r):
            im.rotate(90, expand=True).save(r, quality=90)
        p = r
    if x['photo'] not in oriented:
        flip = upside_down(p, x.get('page'))
        if flip:  # 거꾸로 선 사진은 180도 돌린 사본을 쓴다
            Image.open(p).rotate(180).save(r, quality=90)
            p = r
        oriented[x['photo']] = 'flip' if flip else 'ok'
    elif oriented[x['photo']] == 'flip' or os.path.exists(r):
        p = r
    x['img'] = urllib.parse.quote(x['annot']) if x.get('annot') else urllib.parse.quote(os.path.relpath(p, outdir))
json.dump(oriented, open(ORIENT, 'w'), ensure_ascii=False)


def toks(s):
    return re.findall(r'\s+|[^\s]+', s)


def md(s):
    return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)


def mark(a, b):
    A, B = toks(a), toks(b)
    L, R = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        x, y = ''.join(A[i1:i2]), ''.join(B[j1:j2])
        if op == 'equal':
            L.append(x)
            R.append(y)
        else:
            if x.strip():
                L.append('\x01' + x + '\x02')
            if y.strip():
                R.append('\x03' + y + '\x04')
    f = lambda t: md(html.escape(''.join(t))).replace('\x01', '<del>').replace('\x02', '</del>').replace('\x03', '<mark>').replace('\x04', '</mark>')
    return f(L), f(R)


css = """body{font-family:'Pretendard','Apple SD Gothic Neo',sans-serif;font-size:9.5pt;line-height:1.75;color:#111;margin:0}
.top{position:sticky;top:0;background:#fff;border-bottom:2px solid #333;padding:8px 24px;z-index:9;font-size:10pt}
.top a{margin-right:8px;white-space:nowrap}
.pg{max-width:1600px;margin:0 auto 48px;padding:24px 24px 48px;border-bottom:3px solid #999}
h2{font-size:11pt;margin:0 0 6mm;border-bottom:1px solid #999;padding-bottom:2mm}
.cols{display:flex}.col{width:30%;padding:0 5mm;box-sizing:border-box}.col+.col{border-left:1.5px solid #333}
.ph img{width:100%;max-height:1100px;object-fit:contain}
.lab{font-weight:700;font-size:10pt;margin-bottom:3mm}
p{margin:0 0 4mm}del{background:#ffc4d6;text-decoration:line-through}mark{background:#fff27a}
.no{display:inline-block;background:#e0001b;color:#fff;font-size:9pt;font-weight:700;min-width:1.5em;text-align:center;border-radius:1em;padding:0 4px;margin-right:6px}.no.nl{background:#999;border-radius:3px}.ap{margin:-3mm 0 6mm;padding:2mm 3mm;border-left:3px solid #666;background:#f3f3f3;font-size:.8em}.nt{color:#555;font-size:9pt}.q{color:#b00;font-size:9pt}.tag{display:inline-block;background:#333;color:#fff;font-size:8.5pt;padding:0 5px;margin-right:4px}.tag.sevt{background:#e0001b}.sv{color:#b00;font-weight:700;font-size:9.5pt;margin:-3mm 0 5mm}"""

if BIG:
    css += ".after p{font-size:28.5pt;line-height:1.55;margin:0 0 10mm}.after .q,.after .nt{font-size:14pt}.after .no{font-size:20pt}.after .tag{font-size:16pt}.after .sv{font-size:15pt}.after .lab{font-size:14pt}"

chs = []
for pg in pages:
    c = pg['chapter']
    if c not in chs:
        chs.append(c)

n_items = sum(len(p['items']) for p in pages)
n_box = sum(1 for p in pages for i in p['items'] if i.get('mark') == '박스')
n_brk = sum(1 for p in pages for i in p['items'] if i.get('mark') == '괄호')
nav = ' · '.join(f'<a href="#ch{re.sub(r"[^0-9A-Za-z가-힣]", "", c)}">{html.escape(c)}</a>' for c in chs)
of = OPT.get('of', total)   # 쪽 제목의 "사진 003/N" 에서 N. 걸러낸 보드는 전체 사진 수를 넘긴다
head = OPT.get('head') or f'<b>총 {total}장 · 항목 {n_items} (괄호 {n_brk} · 박스 {n_box})</b>'
h = [f'<html><head><meta charset=utf-8><title>{html.escape(OPT.get("title") or book + " 손교정 통합")}</title><style>{css}</style></head><body>',
     f'<div class=top>{head}<br>{nav}</div>']
seen = set()
for seq, pg in enumerate(pages, 1):
    c = pg['chapter']
    anchor = ''
    if c not in seen:
        seen.add(c)
        anchor = f' id="ch{re.sub(r"[^0-9A-Za-z가-힣]", "", c)}"'
    L, R = [], []
    for k, it in enumerate(pg['items'], 1):
        l, r = mark(it['before'], it['after'])
        no = ''
        if pg.get('annot'):
            no = f'<span class=no>{k}</span>' if it.get('loc') else '<span class="no nl">위치 못 찾음</span>'
        L.append(f'<p>{no}{l}</p>')
        tag = f'<span class=tag>{html.escape(it["mark"])}</span>' if it.get('mark') else ''
        sv = ''
        if it.get('sev'):   # 심각 라벨 + 사유 한 줄(뜻이 깨졌거나 원고에 못 넣은 것)
            tag += '<span class="tag sevt">심각</span>'
            sv = f'<div class=sv>왜 심각: {html.escape(it["sev"])}</div>'
        q = f' <span class=q>[판독 확인: {html.escape(it["q"])}]</span>' if it.get('q') else ''
        ap = ''
        if it.get('applied'):
            a = it['applied']
            at, fr = html.escape(a['text']), html.escape(a['frag'])
            ap = f'<div class=ap><span class=tag>원고</span>…{at.replace(fr, "<mark>" + fr + "</mark>", 1)}…</div>'
        if it.get('note'):   # 위치·적용 메모(헷갈림 아님)
            q += f' <span class=nt>[점검: {html.escape(it["note"])}]</span>'
        if it.get('ask'):    # 사용자 결정이 필요한 것
            q += f' <span class=q>[결정: {html.escape(it["ask"])}]</span>'
        R.append(f'<p>{no}{tag}{r}{q}</p>{sv}{ap}')
    if not L:
        msg = f'같은 쪽 중복 사진 ({pg["dup"]}번)' if pg.get('dup') else '손교정 없음'
        L = R = [f'<p class=q>{msg}</p>']
    h.append(f'<div class=pg{anchor}><h2>{seq}/{len(pages)}</h2><div class=cols>'
             f'<div class="col ph" style="width:{50 if NOB else 40}%"><div class=lab>교정 사진</div><img src="{pg["img"]}"></div>'
             + ('' if NOB else f'<div class=col><div class=lab>교정 전</div>{"".join(L)}</div>')
             + f'<div class="col after" style="width:{50 if NOB else 30}%"><div class=lab>교정 후</div>{"".join(R)}</div></div></div>')
open(out, 'w').write(''.join(h) + '</body></html>')
print(out, total, n_items)
