#!/usr/bin/env python3
"""42 표현 2중 검토용 전/후 쌍 뽑기: 바뀐 단락마다 들어온 말·빠진 말·빠진 굵은 말을 표시한다.

사용: expr_pairs.py <전 폴더 또는 파일> <후 폴더 또는 파일> [--ch 02]
2차 묻는 사람은 이 출력만 받는다(1차가 고친 이유는 받지 않는다). 들어온 말은 원문에 없던 말이라
뜻을 더하지 않았는지(질문 5), 빠진 굵은 말은 핵심어가 사라지지 않았는지 본다.
"""
import difflib, glob, os, re, sys

args = [a for a in sys.argv[1:] if not a.startswith('--')]
ch = sys.argv[sys.argv.index('--ch') + 1] if '--ch' in sys.argv else None
if ch: args = [a for a in args if a != ch]
A, B = args[:2]
words = lambda s: re.findall(r'[0-9A-Za-z가-힣]+', re.sub(r'\*\*', '', s))
bolds = lambda s: set(re.findall(r'\*\*(.+?)\*\*', s))


def files(p):
    if os.path.isfile(p): return {os.path.basename(p): p}
    return {os.path.basename(f): f for f in glob.glob(f'{p}/[0-9][0-9]_*.md') if not ch or os.path.basename(f).startswith(ch)}


fa, fb = files(A), files(B)
n = 0
for name in sorted(set(fa) & set(fb)):
    pa = [p for p in open(fa[name], encoding='utf-8').read().split('\n\n') if p.strip()]
    pb = [p for p in open(fb[name], encoding='utf-8').read().split('\n\n') if p.strip()]
    sm = difflib.SequenceMatcher(None, pa, pb, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != 'replace': continue
        before, after = '\n\n'.join(pa[i1:i2]), '\n\n'.join(pb[j1:j2])
        wa, wb = words(before), words(after)
        added = [w for w in dict.fromkeys(wb) if w not in wa]
        removed = [w for w in dict.fromkeys(wa) if w not in wb]
        lost_bold = sorted(b for b in bolds(before) if b not in after)
        n += 1
        print(f'## 쌍 {n} · {name}\n전: {before}\n후: {after}')
        print(f'들어온 말: {" ".join(added) or "-"}\n빠진 말: {" ".join(removed) or "-"}\n빠진 굵은 말: {" · ".join(lost_bold) or "-"}\n')
print(f'쌍 {n}개')
