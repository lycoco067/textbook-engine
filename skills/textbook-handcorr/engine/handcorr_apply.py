"""손교정 판독 결과(before→after)를 chapters 원고에 일괄 반영한다.

사용: python3 -I handcorr_apply.py <책 폴더> '<parts_glob>' [--dry]
  책 폴더   : claudedocs/<책> (chapters/NN_*.md 가 대상. `연설문`·`.bak` 파일은 제외)
  parts_glob: 판독 JSON들 (handcorr_board.py 와 같은 형식, 항목에 "mark":"박스"|"괄호" 선택)
동작: 쪽 순서대로 항목마다 before 를 그 장 원고에서 찾아 after 로 바꾼다.
  - 정확히 1곳이면 바로 바꾼다. 공백·줄바꿈 차이는 무시하고 한 번 더 찾는다.
  - 0곳이거나 2곳 이상, 또는 mark=박스(말씀 박스 추가)는 바꾸지 않고 `_edit/handcorr_apply_report.json` 의 fail/box 에 남긴다.
  - after 가 빈 문자열이면 삭제(남는 빈 줄은 정리).
  - q 가 달린 항목은 바꾸되 report 의 q 목록에 남긴다.
--dry 면 파일을 쓰지 않고 보고서만 만든다.
"""
import glob
import json
import os
import re
import sys

root, src = sys.argv[1], sys.argv[2]
dry = '--dry' in sys.argv
chdir = os.path.join(root, 'chapters')
files = {}
for f in sorted(os.listdir(chdir)):
    m = re.match(r'(\d\d)_.*\.md$', f)
    if m and '연설문' not in f:
        files[int(m.group(1))] = f
text = {n: open(os.path.join(chdir, f)).read() for n, f in files.items()}

pages = [x for f in sorted(glob.glob(src)) for x in json.load(open(f))]
pages.sort(key=lambda x: (x.get('page') or 9999, x.get('no', '')))


def loose(before):
    toks = before.split()
    return re.compile(r'\s+'.join(re.escape(t) for t in toks))


rep = {'applied': [], 'fail': [], 'box': [], 'q': []}
for pg in pages:
    m = re.match(r'(\d+)', pg['chapter'])
    n = int(m.group(1)) if m else None
    for i, it in enumerate(pg['items']):
        tag = {'no': pg['no'], 'page': pg['page'], 'chapter': pg['chapter'], 'i': i, 'before': it['before'][:80]}
        if it.get('mark') == '박스':
            rep['box'].append({**tag, 'after': it['after'], 'q': it.get('q', '')})
            continue
        if n not in text:
            rep['fail'].append({**tag, 'why': '장 파일 없음'})
            continue
        t, b, a = text[n], it['before'], it['after']
        if t.count(b) == 1:
            t = t.replace(b, a)
        else:
            hits = list(loose(b).finditer(t))
            if len(hits) == 1:
                s, e = hits[0].span()
                t = t[:s] + a + t[e:]
            else:
                rep['fail'].append({**tag, 'why': f'원고에서 {t.count(b) or len(hits)}곳 일치', 'after': a})
                continue
        if not a.strip():
            t = re.sub(r'[ \t]+\n', '\n', t)
            t = re.sub(r'\n{3,}', '\n\n', t)
        text[n] = t
        rep['applied'].append(tag)
        if it.get('q'):
            rep['q'].append({**tag, 'q': it['q']})

if not dry:
    for n, f in files.items():
        open(os.path.join(chdir, f), 'w').write(text[n])
os.makedirs(os.path.join(root, '_edit'), exist_ok=True)
json.dump(rep, open(os.path.join(root, '_edit', 'handcorr_apply_report.json'), 'w'), ensure_ascii=False, indent=1)
print({k: len(v) for k, v in rep.items()}, 'dry' if dry else 'written')
