#!/usr/bin/env python3
"""전사본이 이미 있는 책 장과 같은 강의인지: 장 본문(성구 블록·제목 뺀 산문)의 글자 5-gram 중 전사본에 있는 비율.
사용: match_chapters.py <전사본.txt>...  → 최고 점수 장 3개."""
import glob, os, re, sys
CD = os.path.abspath(os.environ.get('CLAUDEDOCS', 'claudedocs'))
def norm(s): return re.sub(r'[^가-힣0-9]', '', s)
def grams(s, n=5): return {s[i:i+n] for i in range(len(s)-n+1)}
chs = {}
for f in glob.glob(f'{CD}/*/chapters/[0-9][0-9]_*.md') + glob.glob(f'{CD}/*/*/chapters/[0-9][0-9]_*.md'):
    if '/영상교재/' in f: continue
    t = open(f, encoding='utf-8').read()
    t = '\n'.join(l for l in t.splitlines() if not l.startswith(('>', '#', '|', '-', '!')))
    chs[f.split('claudedocs/')[1]] = grams(norm(t))
for p in sys.argv[1:]:
    T = grams(norm(open(p, encoding='utf-8').read()))
    sc = sorted(((len(g & T) / max(1, len(g)), k) for k, g in chs.items()), reverse=True)[:3]
    print(p.split('/')[-1], ' | '.join(f'{s:.2f} {k}' for s, k in sc))
