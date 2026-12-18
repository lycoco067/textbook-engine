"""손교정 사진을 인쇄 단락(구역)으로 나눠 구역별로 펜 표시 ↔ 판독 항목 ↔ 원고 반영을 대조한다.

사용: python3 -I handcorr_zones.py <책 폴더> <장 번호> <out_dir> [cache_dir]
산출: <out_dir>/zones.json, <out_dir>/plan.json(읽기 대상 구역·판독 묶음), <out_dir>/zones/<사진번호>_<구역>.jpg(구역 확대 사본), <out_dir>/report.md
구역 = OCR 글줄을 줄 사이 틈으로 묶은 인쇄 단락(6줄을 넘으면 4줄씩 쪼갬). 구역 위·아래 여백 두 줄 높이까지 펜 영역으로 본다.
구역마다: 펜 잉크 조각 수(인쇄 글줄 칸을 뺀 어두운 덩어리), 이 구역에 배정된 판독 항목 수, 항목 삽입문 중 원고에 없는 것.
플래그: ① 펜 조각이 있는데 판독 항목 0 ② 판독 항목의 삽입문이 원고에 없음(원고 미반영).
한계: 펜 조각 수는 잉크 덩어리 수라 표시 개수와 같지 않다. 플래그가 붙은 구역만 눈으로 다시 읽는 용도다.
"""
import difflib
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

import cv2
import numpy as np

book, ch, out = sys.argv[1].rstrip('/'), int(sys.argv[2]), sys.argv[3]
cache = sys.argv[4] if len(sys.argv) > 4 else os.path.expanduser('~/.cache/handcorr_ocr')
os.makedirs(f'{out}/zones', exist_ok=True); os.makedirs(f'{out}/img', exist_ok=True); os.makedirs(cache, exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))
ocr_bin = os.path.join(cache, 'ocr')
if not os.path.exists(ocr_bin):
    subprocess.run(['swiftc', '-O', os.path.join(here, 'handcorr_ocr.swift'), '-o', ocr_bin], check=True)
ns = lambda s: re.sub(r'[^0-9A-Za-z가-힣]', '', re.sub(r'<[^>]+>', '', s))


def ocr(path):
    cp = os.path.join(cache, hashlib.md5(path.encode()).hexdigest() + '.json')
    if os.path.exists(cp):
        return json.load(open(cp))
    res = subprocess.run([ocr_bin, path], capture_output=True, text=True, check=True).stdout
    open(cp, 'w').write(res)
    return json.loads(res)


md_path = [f for f in sorted(glob.glob(f'{book}/chapters/{ch:02d}_*.md')) if '연설문' not in f][0]   # 같은 번호 연설문 원고는 장이 아님
md = ns(open(md_path, encoding='utf-8').read())
pages = []
for f in sorted(glob.glob(f'{book}/교정_비교/parts/chunk_*.json')):
    for p in json.load(open(f, encoding='utf-8')):
        if re.sub(r'\D', '', str(p.get('chapter', ''))) == str(ch):
            pages.append(p)

report = [f'# {ch}장 구역 검증\n']
allz = []
for pg in pages:
    src = next((c for c in (os.path.join(book, '교정_비교', 'img', pg['photo']), os.path.join(book, '교정', pg['photo']),
                            os.path.join(book, '교정_비교', '추가_1118', '교정_비교', '_loc_검토', 'img', pg['photo']), os.path.join(book, '교정_비교', pg['photo']))
                if os.path.exists(c)), '')
    im = cv2.imread(src)
    if im is None:
        report.append(f'- {pg["no"]}: 사진 없음 {pg["photo"]}'); continue
    if im.shape[1] > im.shape[0]:
        im = cv2.rotate(im, cv2.ROTATE_90_COUNTERCLOCKWISE)
    sc = 1500 / im.shape[1] if im.shape[1] > 1500 else 1.0
    if sc < 1:
        im = cv2.resize(im, (1500, int(im.shape[0] * sc)))
    H, W = im.shape[:2]
    rp = f'{out}/img/{pg["no"]}.jpg'
    cv2.imwrite(rp, im)
    lines = sorted([l for l in ocr(rp) if len(l['t'].strip()) >= 2 and 0.05 < l['x'] < 0.9], key=lambda l: l['y'])
    if not lines:
        report.append(f'- {pg["no"]}: OCR 글줄 없음'); continue
    # 구역: 줄 사이 틈이 평균 줄높이의 1.7배를 넘으면 새 구역, 6줄 넘으면 4줄씩
    hs = np.median([l['h'] for l in lines])
    zones, cur = [], [lines[0]]
    for l in lines[1:]:
        if l['y'] - (cur[-1]['y'] + cur[-1]['h']) > hs * 1.7:
            zones.append(cur); cur = [l]
        else:
            cur.append(l)
    zones.append(cur)
    zz = []
    for z in zones:
        while len(z) > 6:
            zz.append(z[:4]); z = z[4:]
        zz.append(z)
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    ink = cv2.adaptiveThreshold(cv2.GaussianBlur(gray, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 41, 14)
    printed = np.zeros_like(ink)
    for l in lines:
        x0, y0, x1, y1 = int(l['x'] * W) - 3, int(l['y'] * H) - 3, int((l['x'] + l['w']) * W) + 3, int((l['y'] + l['h']) * H) + 3
        printed[max(0, y0):y1, max(0, x0):x1] = 255
    pen = cv2.bitwise_and(ink, cv2.bitwise_not(printed))
    pen[:, :int(W * 0.06)] = 0; pen[:, int(W * 0.9):] = 0
    pen = cv2.morphologyEx(pen, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    pen = cv2.dilate(pen, np.ones((3, 9), np.uint8))   # 같은 글씨의 획을 한 덩어리로
    for zi, z in enumerate(zz):
        y0 = max(0, int((min(l['y'] for l in z) - 2 * hs) * H)); y1 = min(H, int((max(l['y'] + l['h'] for l in z) + 2 * hs) * H))
        n, _, st, _ = cv2.connectedComponentsWithStats(pen[y0:y1], connectivity=8)
        pieces = sum(1 for s_ in st[1:] if s_[4] >= 120 and s_[2] >= 18)
        ztext = ''.join(l['t'] for l in z)
        allz.append({'no': pg['no'], 'zi': zi, 'y0': y0, 'y1': y1, 'text': ztext, 'pen': pieces, 'items': [], 'lost': []})
        cv2.imwrite(f'{out}/zones/{pg["no"]}_{zi + 1:02d}.jpg', im[y0:y1, :])
    zs = [z for z in allz if z['no'] == pg['no']]
    for ii, it in enumerate(pg['items']):
        b, a = it.get('before') or '', it.get('after') or ''
        best = max(zs, key=lambda z: difflib.SequenceMatcher(None, ns(z['text']), ns(b), autojunk=False).ratio() if ns(b) else 0)
        best['items'].append(ii)
        bt, at = re.findall(r'\S+', b), re.findall(r'\S+', a)
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, bt, at, autojunk=False).get_opcodes():
            if tag in ('insert', 'replace'):
                ph = ns(''.join(at[j1:j2]))
                if len(ph) >= 3:
                    cov = sum(m.size for m in difflib.SequenceMatcher(None, md, ph, autojunk=False).get_matching_blocks()) / len(ph)
                    if cov < 0.85:
                        best['lost'].append({'item': ii, 'text': ' '.join(at[j1:j2]), 'cov': round(cov, 2)})

flag_a = [z for z in allz if z['pen'] >= 2 and not z['items']]
flag_b = [z for z in allz if z['lost']]
report.append(f'구역 {len(allz)}개 · 펜 조각 있는데 판독 0: {len(flag_a)}개 · 원고 미반영 삽입이 있는 구역: {len(flag_b)}개 (미반영 삽입 {sum(len(z["lost"]) for z in flag_b)}곳)\n')
for z in allz:
    if z in flag_a or z in flag_b:
        report.append(f'## 사진 {z["no"]} 구역 {z["zi"] + 1} · 펜 조각 {z["pen"]} · 판독 항목 {z["items"]}\n> {z["text"][:90]}')
        for l in z['lost']:
            report.append(f'- 원고 미반영(항목 {l["item"]}, 일치 {l["cov"]}): {l["text"][:80]}')
        if z in flag_a:
            report.append('- 펜 표시가 있는데 판독 항목이 없음: 구역 사진을 열어 다시 읽는다')
        report.append(f'- 구역 사진: zones/{z["no"]}_{z["zi"] + 1:02d}.jpg\n')
# 읽기 대상 = 펜 조각이 있는 구역(원리 13), 판독 묶음 = 사진 3장·구역 30개 이하(원리 1·16)
targets = [z for z in allz if z['pen'] >= 1 or z['items']]
batches, cur, curz = [], [], 0
for no in sorted({z['no'] for z in targets}, key=int):
    zl = [f'{z["no"]}_{z["zi"] + 1:02d}' for z in targets if z['no'] == no]
    if cur and (len(cur) >= 3 or curz + len(zl) > 30):
        batches.append({'id': len(batches) + 1, 'photos': [c[0] for c in cur], 'zones': [x for c in cur for x in c[1]]}); cur, curz = [], 0
    cur.append((no, zl)); curz += len(zl)
if cur:
    batches.append({'id': len(batches) + 1, 'photos': [c[0] for c in cur], 'zones': [x for c in cur for x in c[1]]})
json.dump({'skipped_zones': len(allz) - len(targets), 'read_zones': len(targets), 'batches': batches}, open(f'{out}/plan.json', 'w'), ensure_ascii=False, indent=1)
report.append(f'읽기 대상 구역 {len(targets)}개(표시 없는 {len(allz) - len(targets)}개 제외) · 판독 묶음 {len(batches)}개: ' + ', '.join(f'#{b["id"]}=사진 {"/".join(map(str, b["photos"]))}' for b in batches))
json.dump(allz, open(f'{out}/zones.json', 'w'), ensure_ascii=False, indent=1)
open(f'{out}/report.md', 'w', encoding='utf-8').write('\n'.join(report))
print(report[1])
