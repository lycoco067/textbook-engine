#!/usr/bin/env python3
"""자막이 준비된 영상을 다음 장 번호로 배정한다. 사용: next_batch.py <개수>  → 배정 줄(권\t장\t영상ID\t길이) 출력.
권 폴더가 없으면 만든다(book.conf·목차.md·refs/장_파일표.tsv·stt/·chapters/·assets/·_edit/). 90장씩 한 권."""
import csv, os, shutil, sys
HERE = os.path.abspath(os.environ.get('CENSUS_DIR', 'claudedocs/영상교재/refs')); BASE = os.path.dirname(HERE)
CD = os.path.abspath(os.environ.get('CLAUDEDOCS', 'claudedocs')); REPO = os.path.dirname(CD)
TPL = os.environ.get('TEMPLATE_BOOK', f'{CD}/_템플릿책')  # book.conf·assets/cover_logo.png 를 베껴 올 책
PER = 90
reg_p = f'{HERE}/집필표.tsv'
reg = list(csv.reader(open(reg_p, encoding='utf-8'), delimiter='\t')) if os.path.exists(reg_p) else [['권', '장', '영상ID', '제목', '길이']]
done = {r[2] for r in reg[1:]}
rows = [r for r in csv.DictReader(open(f'{HERE}/영상_전수표.tsv', encoding='utf-8'), delimiter='\t') if r['할일'] in ('새로집필', '전사필요')]
skip = {l.split('\t')[0].strip() for l in open(f'{HERE}/제외.txt') if l.strip()} if os.path.exists(f'{HERE}/제외.txt') else set()

def src_of(r):
    if r['할일'] == '전사필요':
        p = f'{BASE}/stt/{r["영상ID"]}.txt'
    else:
        p = f'{REPO}/' + r['전사본'].split(';')[0]
    return p if os.path.exists(p) else None

def ensure_vol(v):
    root = f'{BASE}/{v}권'
    if os.path.isdir(root):
        return root
    for d in ('stt', 'chapters', 'assets', 'refs', '_edit/before', '_edit/outline', '_edit/proof', '_edit/칠판시안', '_본문만'):
        os.makedirs(f'{root}/{d}', exist_ok=True)
    conf = open(f'{TPL}/book.conf', encoding='utf-8').read() if os.path.exists(f'{TPL}/book.conf') else ''
    conf = conf.replace('녹음 설교 교재화', f'영상 강의 교재화 {v}권').replace('녹음_설교_교재화', f'영상_강의_교재화_{v}권').replace('녹음 설교', '영상 강의')
    open(f'{root}/book.conf', 'w', encoding='utf-8').write(conf)
    shutil.copy(f'{TPL}/assets/cover_logo.png', f'{root}/assets/') if os.path.exists(f'{TPL}/assets/cover_logo.png') else None
    open(f'{root}/목차.md', 'w', encoding='utf-8').write(f'# 영상 강의 교재화 {v}권 (묶기 전 보관본)\n\n유튜브 강의 영상 한 편 = 한 장. 편찬할 때 장 파일째 해당 책으로 옮긴다.\n\n## 제1부 · 영상 강의 — 배정 순\n\n| 장 | 제목 | 영상ID | 길이 |\n|---|---|---|---|\n')
    open(f'{root}/refs/장_파일표.tsv', 'w', encoding='utf-8').write('장\t영상ID\t영상제목\t길이\t원고\t산출\n')
    return root

import re, glob
def norm(t): return re.sub(r'[^가-힣0-9]', '', t)
def grams(t, n=5): return {t[i:i+n] for i in range(len(t)-n+1)}
CH = {}
for f in glob.glob(f'{CD}/*/chapters/[0-9][0-9]_*.md') + glob.glob(f'{CD}/*/*/chapters/[0-9][0-9]_*.md'):
    if '/영상교재/' in f: continue
    t = '\n'.join(l for l in open(f, encoding='utf-8').read().splitlines() if not l.startswith(('>', '#', '|', '-', '!')))
    CH[f.split('claudedocs/')[1]] = grams(norm(t))
def same_as_book(p):  # 장 산문 5-gram 중 전사본에 있는 비율 0.15 이상 = 이미 책에 있는 강의(기준선 0.05, 2026-11-30 종교개혁 16장 0.30)
    T = grams(norm(open(p, encoding='utf-8').read()))
    s, k = max((len(g & T) / max(1, len(g)), k) for k, g in CH.items())
    return f'{k} {s:.2f}' if s >= 0.15 else None
n = int(sys.argv[1]); out = []
for r in rows:
    if len(out) >= n:
        break
    vid = r['영상ID']
    if vid in done or vid in skip:
        continue
    src = src_of(r)
    if not src:
        continue
    if src.endswith('.vtt'):  # 롤링 자막 원본이면 겹침을 걷어 평문으로
        sys.path.insert(0, HERE); import importlib; gs = importlib.import_module('vttclean')
        tmp = f'{BASE}/stt/{vid}.txt'; open(tmp, 'w', encoding='utf-8').write(gs.clean(src)); src = tmp
    dup = same_as_book(src)
    if dup:
        open(f'{HERE}/제외.txt', 'a', encoding='utf-8').write(f'{vid}\t{dup}\n'); skip.add(vid)
        print(f'#제외 {vid} = {dup}', file=sys.stderr); continue
    k = len(reg) - 1; v, ch = k // PER + 1, k % PER + 1
    root = ensure_vol(v); nn = f'{ch:02d}'
    shutil.copy(src, f'{root}/stt/{nn}_{vid}.txt')
    with open(f'{root}/refs/장_파일표.tsv', 'a', encoding='utf-8') as f:
        f.write(f'{ch}\t{vid}\t{r["제목"]}\t{r["길이"]}\tstt/{nn}_{vid}.txt\tchapters/{nn}_<제목>.md\n')
    with open(f'{root}/목차.md', 'a', encoding='utf-8') as f:
        f.write(f'| {ch} | (집필 중) {r["제목"]} | {vid} | {r["길이"]} |\n')
    reg.append([str(v), str(ch), vid, r['제목'], r['길이']]); done.add(vid)
    out.append(f'{v}\t{nn}\t{vid}\t{r["길이"]}\t{r["제목"]}')
csv.writer(open(reg_p, 'w', encoding='utf-8'), delimiter='\t', lineterminator='\n').writerows(reg)
print('\n'.join(out))
