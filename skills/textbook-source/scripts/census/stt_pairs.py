import glob, os, re, itertools
def norm(s): return re.sub(r'[^가-힣0-9]', '', s)
def g(s, n=6): return {s[i:i+n] for i in range(0, len(s)-n+1, 2)}
S = {}
for p in glob.glob('stt/*.txt') + glob.glob('*권/stt/*.txt'):
    vid = os.path.basename(p)[:-4].split('_', 1)[-1] if '권/' in p else os.path.basename(p)[:-4]
    if vid not in S: S[vid] = g(norm(open(p, encoding='utf-8').read()))
out = []
for a, b in itertools.combinations(S, 2):
    A, B = S[a], S[b]
    if not A or not B: continue
    c = len(A & B) / min(len(A), len(B))
    if c >= 0.3: out.append((c, a, b))
for c, a, b in sorted(out, reverse=True): print(f'{c:.2f}\t{a}\t{b}')
