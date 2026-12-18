"""두 번 읽기 비교: 판독자 A·B가 따로 읽은 표시를 사진 단위로 짝지어 같은 것/다른 것을 가른다.

사용: python3 -I handcorr_cross.py <z_dir> [--max-photos 3] [--max-disputes 25]
입력: <z_dir>/readA*.json, <z_dir>/readB*.json (판독자 산출, 형식은 reading-guide.md 4번)
산출: <z_dir>/cross.json  {"agreed": [...], "disputes": [...], "batches": [...]} , <z_dir>/cross.md
 - agreed  : A·B가 같은 자리·같은 지운 글·같은 손글씨로 읽은 표시(？ 없음) → 그대로 반영 대상
 - disputes: 손글씨가 다름 / 자리가 다름 / 종류가 다름 / 한쪽만 읽음 / 둘 다 같아도 ？가 있음 → 중재 판독 대상
 - batches : 중재 묶음(사진 3장·분쟁 25개 이하, 원리 1·16)
사용자에게 올리지 않는다(원리 4). 중재 판독자가 이 목록만 다시 본다.
"""
import difflib
import glob
import json
import re
import sys

zdir = sys.argv[1].rstrip('/')
argv = sys.argv[2:]
MAXP = int(argv[argv.index('--max-photos') + 1]) if '--max-photos' in argv else 3
MAXD = int(argv[argv.index('--max-disputes') + 1]) if '--max-disputes' in argv else 25
ns = lambda s: re.sub(r'[^0-9A-Za-z가-힣?？]', '', s or '')
r = lambda a, b: difflib.SequenceMatcher(None, ns(a), ns(b), autojunk=False).ratio() if (ns(a) or ns(b)) else 1.0


def load(prefix):
    out = {}
    for f in sorted(glob.glob(f'{zdir}/{prefix}*.json')):
        for z in json.load(open(f, encoding='utf-8')):
            for m in z.get('marks') or []:
                m = dict(m, zone=z.get('zone'))
                lst = out.setdefault(int(z['photo']), [])
                key = (ns(m.get('hand')), ns(m.get('deleted')), ns(m.get('before_ctx'))[-4:], ns(m.get('after_ctx'))[:4])
                if any((ns(x.get('hand')), ns(x.get('deleted')), ns(x.get('before_ctx'))[-4:], ns(x.get('after_ctx'))[:4]) == key for x in lst):
                    continue   # 구역이 겹쳐 같은 표시를 두 구역에 적은 것은 하나로
                lst.append(m)
    return out


A, B = load('readA'), load('readB')
agreed, disputes = [], []
for ph in sorted(set(A) | set(B)):
    a_, b_ = list(A.get(ph, [])), list(B.get(ph, []))
    pairs = []
    for i, x in enumerate(a_):
        for j, y in enumerate(b_):
            s = 0.5 * r(x.get('hand'), y.get('hand')) + 0.3 * r((x.get('before_ctx') or '') + (x.get('after_ctx') or ''), (y.get('before_ctx') or '') + (y.get('after_ctx') or '')) + 0.2 * r(x.get('deleted'), y.get('deleted'))
            pairs.append((s, i, j))
    used_a, used_b = set(), set()
    for s, i, j in sorted(pairs, reverse=True):
        if s < 0.45 or i in used_a or j in used_b:
            continue
        used_a.add(i); used_b.add(j)
        x, y = a_[i], b_[j]
        why = []
        if ns(x.get('hand')) != ns(y.get('hand')):
            why.append('손글씨 다름')
        if r(x.get('deleted'), y.get('deleted')) < 0.9:
            why.append('지운 범위 다름')
        if r((x.get('before_ctx') or '') + (x.get('after_ctx') or ''), (y.get('before_ctx') or '') + (y.get('after_ctx') or '')) < 0.5:
            why.append('자리 다름')
        if (x.get('kind') or '') != (y.get('kind') or ''):
            why.append('종류 다름')
        if re.search(r'[?？]', (x.get('hand') or '') + (y.get('hand') or '')):
            why.append('못 읽은 글자')
        rec = {'photo': ph, 'A': x, 'B': y}
        (disputes if why else agreed).append(dict(rec, why=why) if why else rec)
    for i, x in enumerate(a_):
        if i not in used_a:
            disputes.append({'photo': ph, 'A': x, 'B': None, 'why': ['A만 읽음']})
    for j, y in enumerate(b_):
        if j not in used_b:
            disputes.append({'photo': ph, 'A': None, 'B': y, 'why': ['B만 읽음']})

batches, cur = [], []
for ph in sorted({d['photo'] for d in disputes}):
    n = sum(1 for d in disputes if d['photo'] == ph)
    if cur and (len(cur) >= MAXP or sum(c[1] for c in cur) + n > MAXD):
        batches.append([c[0] for c in cur]); cur = []
    cur.append((ph, n))
if cur:
    batches.append([c[0] for c in cur])
json.dump({'agreed': agreed, 'disputes': disputes, 'batches': batches}, open(f'{zdir}/cross.json', 'w'), ensure_ascii=False, indent=1)
lines = [f'# 두 번 읽기 비교\n\n일치 {len(agreed)} · 중재 {len(disputes)} · 중재 묶음 {batches}\n']
for d in disputes:
    a, b = d['A'] or {}, d['B'] or {}
    lines.append(f'- 사진 {d["photo"]} [{", ".join(d["why"])}] A: {a.get("deleted", "")!r}→{a.get("hand", "")!r} @{a.get("before_ctx", "")}|{a.get("after_ctx", "")} / B: {b.get("deleted", "")!r}→{b.get("hand", "")!r} @{b.get("before_ctx", "")}|{b.get("after_ctx", "")}')
open(f'{zdir}/cross.md', 'w', encoding='utf-8').write('\n'.join(lines))
print(lines[0].strip())
