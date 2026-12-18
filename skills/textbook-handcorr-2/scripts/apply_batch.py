#!/usr/bin/env python3
"""수정 2차 반영: 병합.json(판독) + 확정_덮어쓰기.py(최종 문장) → chapters/*.md, 빨강_건.json(카드 목록).
원래 문장을 원고에서 찾을 때 띄어쓰기·굵게(**)·표 칸(|)·불릿 기호는 무시하고, 바뀐 가운데만 갈아 끼워 앞뒤 굵은 말은 살린다.
"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
CH = os.path.abspath(f'{HERE}/../../chapters')
sys.path.insert(0, HERE)
from 확정_덮어쓰기 import NEW, BOX_AFTER, BOX_REPLACE, SEVEN, SKIP

items = json.load(open(f'{HERE}/병합.json', encoding='utf-8'))
files = sorted(glob.glob(f'{CH}/[0-9][0-9]_*.md'))
docs = {f: open(f, encoding='utf-8').read() for f in files}
QUO = str.maketrans({'“': '"', '”': '"', '‘': "'", '’': "'"})
DROP = set(' \t\n*|•-#')


def strip(s):
    """(지운 글자열, 원래 위치 목록). 태그 <...> 도 건너뛴다."""
    out, idx, i = [], [], 0
    while i < len(s):
        if s[i] == '<':
            j = s.find('>', i)
            if j > 0 and j - i < 40: i = j + 1; continue
        c = s[i].translate(QUO)
        if c not in DROP: out.append(c); idx.append(i)
        i += 1
    return ''.join(out), idx


def find(old):
    so, _ = strip(old)
    hits = []
    for f, t in docs.items():
        st, ix = strip(t)
        p = st.find(so)
        while p >= 0:
            hits.append((f, ix[p], ix[p + len(so) - 1] + 1)); p = st.find(so, p + 1)
    return hits


def apply(f, a, b, new):
    """원고 f[a:b] 가 old 문장. 바뀐 가운데만 new 로. 가장자리 ** 와 태그는 남기고, 굵게 짝이 깨지면 옆 ** 까지 넣는다."""
    t = docs[f]; old = t[a:b]
    so, oi = strip(old); sn, ni = strip(new)
    p = 0
    while p < min(len(so), len(sn)) and so[p] == sn[p]: p += 1
    s = 0
    while s < min(len(so), len(sn)) - p and so[-1 - s] == sn[-1 - s]: s += 1
    A = a + (oi[p - 1] + 1 if p else 0)
    B = a + (oi[len(so) - s] if s else len(old))
    n0 = ni[p - 1] + 1 if p else 0
    n1 = ni[len(sn) - s] if s else len(new)
    while A < B:
        if t[A:A + 2] == '**': A += 2
        elif t[A] == '<' and '>' in t[A:A + 40]: A = t.index('>', A) + 1
        else: break
    while B > A:
        if t[B - 2:B] == '**': B -= 2
        elif t[B - 1] == '>' and '<' in t[max(A, B - 40):B]: B = t.rindex('<', A, B)
        else: break
    mid_new = new[n0:n1]
    # 새 쪽도 가장자리 공백은 원고 쪽에 맞춘다
    if t[A:B].count('**') % 2:
        if t[A - 2:A] == '**': A -= 2
        elif t[B:B + 2] == '**': B += 2
    if t[A:B].count('<mark>') != t[A:B].count('</mark>'):
        print('  ! mark 짝 깨짐 주의:', t[A:B][:70])
    mid_old = t[A:B]
    u = t[:A] + mid_new + t[B:]
    ps = u.rfind('\n', 0, A) + 1; pe = u.find('\n', A + len(mid_new)); pe = len(u) if pe < 0 else pe
    if u[ps:pe].count('**') % 2:   # 굵게 짝이 깨지면 바뀐 자리 바로 뒤(없으면 앞)의 ** 하나를 뺀다
        q = u.find('**', A + len(mid_new), pe)
        if q < 0: q = u.rfind('**', ps, A)
        u = u[:q] + u[q + 2:]; print('  · 굵게 짝 맞춤:', u[ps:pe][:60])
    u = u[:ps] + re.sub(r'\*\*\*\*', '', u[ps:pe]).replace('  ', ' ') + u[pe:]
    docs[f] = u
    return mid_old, mid_new, new, n0, n1


cards, log, miss = [], [], []
for it in items:
    i = it['id']
    if i in SKIP: continue
    new = NEW.get(i, it.get('바꿀'))
    old = it.get('원래', '')
    red = []
    f = None
    if i == 20:   # 꼭지 제목(## 8.) — PDF 글자와 번호 꼴이 달라 직접
        f = next(ff for ff, t in docs.items() if '## 8. 목 인 — ' in t)
        docs[f] = docs[f].replace('## 8. 목 인 — ', '## 8. 목 인(印) — ', 1); red = ['목 인(印)']
    elif i in BOX_REPLACE:
        key, body, ref = BOX_REPLACE[i]
        h = [(ff, t) for ff, t in docs.items() if key in t]
        if len(h) != 1: miss.append((i, '박스 못 찾음', key)); continue
        f, t = h[0]
        ln = next(l for l in t.split('\n') if key in l and l.startswith('>'))
        docs[f] = t.replace(ln, f'> "{body}" — {ref}', 1)
        red = [body[:40]]
    elif i in BOX_AFTER and i not in NEW:
        anchor, body, ref = BOX_AFTER[i]
        h = [ff for ff, t in docs.items() if anchor in t]
        if len(h) != 1: miss.append((i, '자리 못 찾음', anchor)); continue
        f = h[0]; t = docs[f]; k = t.index(anchor); e = t.find('\n\n', k)
        e = len(t) if e < 0 else e
        docs[f] = t[:e] + f'\n\n> "{body}" — {ref}' + t[e:]
        red = [body[:40]]
    else:
        if not old or new is None: miss.append((i, '원래/바꿀 없음', it['지시원문'][:30])); continue
        h = find(old)
        if len(h) != 1:
            miss.append((i, f'원래 {len(h)}곳', old[:40])); continue
        f, a, b = h[0]
        mo, mn, full, n0, n1 = apply(f, a, b, new)
        seg = mn.strip()
        if len(strip(seg)[0]) < 6:   # 짧은 바뀜·삭제: 앞뒤 낱말까지 붙여 한 곳만 걸리게
            seg = full[max(0, n0 - 10):min(len(full), n1 + 10)].strip()
        red = [seg]
        log.append(f'{i:>3} {os.path.basename(f)[:2]}장  - {mo.strip()[:70]}\n         + {mn.strip()[:110]}')
        if i in BOX_AFTER:
            anchor, body, ref = BOX_AFTER[i]; t = docs[f]; k = t.index(anchor); e = t.find('\n\n', k); e = len(t) if e < 0 else e
            docs[f] = t[:e] + f'\n\n> "{body}" — {ref}' + t[e:]; red.append(body[:40])
        if i == 87:   # 일곱 교회 말씀 박스
            t = docs[f]; k = t.index(new[-20:]); e = t.find('\n\n', k); e = len(t) if e < 0 else e
            q = '\n>\n'.join(f'> {n}) "{v}." — {r}' for n, (r, v) in enumerate(SEVEN, 1))
            docs[f] = t[:e] + '\n\n' + q + t[e:]
            red.append(SEVEN[0][1][:30])
    ch = int(os.path.basename(f)[:2])
    cards.append({'장': ch, '사진': [f'{HERE}/카톡/{it["캡처"].split("~")[0].split("·")[0]}.jpeg'],
                  '말': [r for r in red if r], '지시': f'{it["쪽"]}쪽 · {it["지시원문"][:120]}', 'id': i})

if '--dry' not in sys.argv:
    for f, t in docs.items():
        if t != open(f, encoding='utf-8').read(): open(f, 'w', encoding='utf-8').write(t)
print('\n'.join(log))
print(f'반영 {len(cards)} · 못 함 {len(miss)}')
for m in miss: print('  못 함', m)
json.dump(cards, open(f'{HERE}/빨강_건_본문.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
