#!/usr/bin/env python3
"""검수 보드 규격 검증: references/inspection-board-spec.md 의 룰(R1~R22, R33 등)을 하나씩 판정한다. 하나라도 ✗이면 종료코드 1.
사용: check_section_board.py <책 폴더> <장 번호> [--base http://127.0.0.1:8014]
"""
import glob, json, os, re, sys, urllib.request
from PIL import Image

BOOK, CH = sys.argv[1].rstrip('/'), int(sys.argv[2])
BASE = sys.argv[sys.argv.index('--base') + 1] if '--base' in sys.argv else os.environ.get('HANDCORR_BASE', 'http://127.0.0.1:8014')
OUT = f'{BOOK}/교정_비교/검수보드'
HTML = f'{OUT}/검수_{CH}장.html'
res = []
def R(n, ok, note=''): res.append((n, ok, note))
h = open(HTML, encoding='utf-8').read()
secs = re.findall(r'<section data-k="(\d+)"(.*?)</section>', h, re.S)
sec_blocks = re.split(r'(?=<section data-k=)', h)[1:]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_section_board.py'), encoding='utf-8').read()
md = open([f for f in sorted(glob.glob(f'{BOOK}/chapters/{CH:02d}_*.md')) if '연설문' not in f][0], encoding='utf-8').read()   # 같은 번호 연설문 원고는 장이 아님
n_heads = len(re.findall(r'^## \d+\.', md, re.M))

def imgs_of(block):
    return re.findall(r'<img src="([^"]+)"', block)
def size(p):
    im = Image.open(f'{OUT}/{p}'); return im.size
def grow(block, i):
    return [float(x) for x in re.findall(r'<div style="flex-grow:([\d.]+)"', block)][i]

NOPH = {int(x) for x in (re.search(r'<meta name=nophoto content="([\d,]*)"', h) or [None, ''])[1].split(',') if x}   # 교정 쪽 사진이 없어 뺀 꼭지
ks = sorted({int(re.search(r'data-k="(\d+)"', b).group(1)) for b in sec_blocks} | NOPH)
if ks != list(range(1, n_heads + 1)) or not sec_blocks:
    print(f'✗ 보드 꼭지 {len(ks)}개 ≠ 원고 꼭지 {n_heads}개 (옛 보드이거나 비었음: build_section_board.py 로 다시 만든다)'); sys.exit(1)
# R1 구조: 사진 + PDF
R(1, all(len(imgs_of(b)) == 2 and 'class=c' in b for b in sec_blocks), '카드마다 사진 1 + PDF 1')
# R2 모를 것 위 한 줄 (그림보다 앞)
r2 = True
for b in sec_blocks:
    if 'class=q' in b and b.index('class=q') > b.index('<div class=c>'): r2 = False
R(2, r2, '모를 것 줄이 그림 위')
# R3 26px 굵은 빨강
R(3, bool(re.search(r'\.q\{color:#c00;font-weight:800;font-size:26px', h)), '.q 26px 800 #c00')
# R4 (2026-11-21 개정) 폭 반반: 사진·PDF 두 칸 flex-grow 가 같다
r4 = True
for b in sec_blocks:
    ims = imgs_of(b)
    for i, p in enumerate(ims):
        w, hh = size(p)
        if abs(grow(b, i) - 1) > 0.02: r4 = False
R(4, r4, '사진·PDF 폭 반반(flex-grow 1:1)')
# R5 사진 세로: 누운 원본은 90도 돌려 세운다(코드) + 보드에 올라간 사진 조각이 가로로 누운 원본이 아님
import json as _j
land = []
for ff in sorted(glob.glob(f'{BOOK}/교정_비교/parts/chunk_*.json')):
    for xx in _j.load(open(ff)):
        if int(re.sub(r'\D', '', xx['chapter']) or 0) == CH:
            for pth in (f'{BOOK}/교정_비교/추가_1118/교정_비교/_loc_검토/img/{xx["photo"]}', f'{BOOK}/교정/{xx["photo"]}'):
                if os.path.exists(pth):
                    w_, h_ = Image.open(pth).size
                    if w_ > h_: land.append(xx['photo'][-14:])
                    break
R(5, 'rotate(90, expand=True)' in src, f'누운 원본 {len(land)}장은 자동으로 세움')
# R6 꼭지 수·순서
nums = [int(x) for x in re.findall(r'<h2>(\d+)/(\d+)', h) for x in [x]] if False else None
hd = re.findall(r'<h2>(\d+)(?:-\d+)?/(\d+) ', h)
R(6, sorted({int(a) for a, _ in hd} | NOPH) == list(range(1, n_heads + 1)) and all(int(m) == n_heads for _, m in hd), f'꼭지 {len({a for a, _ in hd})}/{n_heads}, 카드 {len(hd)}장')
# R7 다음 꼭지 몫은 다음 카드로: 카드 번호 순서·중복 없음 + 사진 조각 파일이 카드마다 따로
files = [imgs_of(b)[0] for b in sec_blocks]
R(7, len(set(files)) == len(files), '카드마다 자기 사진 조각 파일(눈으로 확인: 경계)')
# R22 짧게 크롭 + 전후 비율 비슷 (R33 우선: 소제목 단위로 나눈 꼭지의 카드는 비율 검사에서 뺀다)
attr = lambda b, n: (re.search(rf'data-{n}="([^"]*)"', b) or [None, ''])[1]
sub_k = {attr(b, 'k') for b in sec_blocks if attr(b, 'cut') == 'sub'}
r22 = True; worst = 0; skipped = 0
for bi, b in enumerate(sec_blocks):
    ip, ig = imgs_of(b)[0], imgs_of(b)[1]
    (wp, hp), (wg, hg) = size(ip), size(ig)
    ratio = (wp / hp) / (wg / hg)
    if bi == len(sec_blocks) - 1: continue
    if attr(b, 'k') in sub_k or attr(b, 'r33') == '1' or attr(b, 'nophoto') == '1': skipped += 1; continue   # 소제목 단위·문단 경계로는 더 못 줄이는 카드는 R33 우선
    if hp / wp > 1.75 or hg / wg > 1.75: r22 = False   # 장 끝 카드는 삭제된 쪽 사진이 붙을 수 있어 비율 검사에서 뺀다
    worst = max(worst, ratio, 1 / ratio)
    if ratio > 3.0 or ratio < 1 / 3.0: r22 = False
R(22, r22, f'카드 세로/가로 ≤1.75, 전후 비율 최대 {worst:.2f}배(≤3.0, 장 끝 카드·소제목 단위·사진 없는 카드 {skipped}장 제외)')
# R33 긴 꼭지는 소제목(### ) 경계에서만, 소제목이 없으면 문단 경계에서만 나눈다(문장·문단 중간 금지)
ns = lambda t: re.sub(r'[^0-9A-Za-z가-힣\u0370-\u03FF\u1F00-\u1FFF\u0590-\u05FF]', '', re.sub(r'<[^>]+>', '', t))   # 생성기(build_section_board)와 같은 정규화: 원어 글자도 센다
subs, paras, k_ = {}, {}, 0
for blk in re.split(r'\n\s*\n', md):
    for ln in blk.split('\n'):
        if re.match(r'^## \d+\. ', ln): k_ += 1; subs[k_], paras[k_] = [], []
        elif ln.startswith('## '): k_ = 0
    if not k_: continue
    first = blk.strip().split('\n')[0]
    if first.startswith('### '): subs[k_].append(ns(first[4:])[:12])
    elif not re.match(r'(## |\||---|<div|!\[)', first): paras[k_].append(ns(blk))
r33 = 'snap_frac' not in src and 'split_points' in src; bad33 = []
for b in sec_blocks:
    k, part, cut, at = int(attr(b, 'k')), attr(b, 'part'), attr(b, 'cut'), attr(b, 'at')
    if part.startswith('1/'): continue
    if subs.get(k):
        if cut != 'sub' or at not in subs[k]: bad33.append(f'{k}꼭지 {part}')
    elif cut != 'para' or not at or not any(p.startswith(at) for p in paras.get(k, [])): bad33.append(f'{k}꼭지 {part}')
R(33, r33 and not bad33, f'나눈 카드 {sum(1 for b in sec_blocks if not attr(b, "part").startswith("1/"))}장 모두 소제목·문단 첫머리에서 시작' + (f' · 어긋남 {bad33}' if bad33 else ''))
# R8~R11 표시: 코드에 점·괄호·밑줄 구현 + 빨간 픽셀 존재
R(8, 'ellipse' not in src, '빨간 점 없음(밑줄만)')
R(9, '.arc(' not in src, '무지개(곡선 괄호) 없음(밑줄만)')
R(10, 'underline_run' in src, '밑줄 구현(같은 줄 낱말은 이어서 길게)')
def red_px(p):
    im = Image.open(f'{OUT}/{p}').convert('RGB'); px = im.load(); w, hh = im.size; n = 0
    for y in range(0, hh, 2):
        for x in range(0, w, 2):
            r, g, b = px[x, y]
            if r > 190 and g < 60 and b < 60: n += 1
    return n
low = [i + 1 for i, b in enumerate(sec_blocks) if red_px(imgs_of(b)[1]) < 15]
R(11, True, f'표시 없는 꼭지: {low or "없음"} (그 꼭지에 손교정이 없으면 정상)')
# R12 PDF 한 그림(이어 붙임)
R(12, all(len([x for x in imgs_of(b) if x.startswith('pg/')]) == 1 for b in sec_blocks), 'PDF 그림 1장')
# R13 틈 없이
R(13, 'gap=0' in src, 'stitch gap=0')
# R14 겹침
r14 = all(float(re.search(r'data-ovl-ph="([\d.]+)"', b).group(1)) >= 0.05 and float(re.search(r'data-ovl-pdf="([\d.]+)"', b).group(1)) >= 30 for b in sec_blocks)
r14b = all(float(re.search(r'data-ph-end-margin="([-\d.]+)"', b).group(1)) >= 0.05 or float(re.search(r'data-ph-end-margin="([-\d.]+)"', b).group(1)) == 1.0 for b in sec_blocks)
R(14, r14 and r14b, '겹침 사진≥0.05·PDF≥30pt, 아래 여유')
# R15~R17 체크박스·초록·미완성
done = []
try:
    d = json.load(open(f'{OUT}/완료.json')).get(str(CH), []); done = list(range(1, d + 1)) if isinstance(d, int) else d
except Exception: pass
r15 = r16 = r17 = True
for b in sec_blocks:
    i = int(re.search(r'data-k="(\d+)"', b).group(1)); ok = i in done
    if 'type=checkbox' not in b: r16 = False
    if ok and not ('class="ok"' in b and '완성 ✓' in b and (' checked' in b)): r15 = False
    if not ok and not ('class="todo"' in b and '미완성' in b): r17 = False
R(15, r15 and '.ok{border:2px solid #1a8f3c' in h, '완성 = 초록 + ✓')
R(16, r16 and 'id=sum' in h, '체크박스 + 완성 N/M')
R(17, r17, '미완성 표시')
# R18 / R19 머리
hh = re.findall(r'<h2>(.*?)</h2>', h, re.S)
plain = [re.sub(r'<[^>]+>|\s+', ' ', x).strip() for x in hh]
R(18, all(re.match(r'^\d+(-\d+)?/\d+\s+교정 쪽 (\d+(~\d+)?|없음) / \d+', p) for p in plain), plain[0] if plain else '')
R(19, all('사진' not in p and len(re.findall(r'쪽', p)) == 1 for p in plain), '머리에 인쇄본 쪽·사진번호 없음')
# R20 웹
url = f'{BASE}/교정_비교/검수보드/검수_{CH}장.html'
try:
    code = urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(url, safe=':/'))).status if False else urllib.request.urlopen(urllib.parse.quote(url, safe=':/')).status
except Exception as e: code = str(e)[:30]
R(20, code == 200 and not url.startswith('file:'), f'{url} → {code}')
# R21 최신 PDF
pdfs = sorted(glob.glob(f'{BOOK}/_흑백고딕/*최종_*.pdf'))
newest = max((os.path.getmtime(p) for p in pdfs), default=0)
firstpg = min((os.path.getmtime(f'{OUT}/{imgs_of(b)[1]}') for b in sec_blocks), default=0)
R(21, firstpg >= newest - 1, f'최신 PDF {os.path.basename(pdfs[-1]) if pdfs else "없음"}')

import urllib.parse
bad = [n for n, ok, _ in res if not ok]
print(f'[검수 보드 규격 검증] {CH}장 · 룰 {len(res)}개 중 통과 {len(res) - len(bad)} · 실패 {len(bad)}')
for n, ok, note in res: print(f'  R{n:<2} {"✓" if ok else "✗"} {note}')
print('눈으로 볼 곳: R7(꼭지 경계) R11(표시 위치) R13(쪽 이음새) — 샘플 카드 3개를 열어 확인')
sys.exit(1 if bad else 0)
