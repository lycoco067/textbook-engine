"""재판독 수정안 z??/ops_*.json 의 json_ops 를 모아 parts/chunk_*.json 에 합친다(한 번에 하나, 원리 21).
사용: python3 -I merge_json_ops.py <책> <run_dir> [장 ...]
- item_before_head 가 있으면: 같은 사진의 항목 중 before 가 그 머리로 시작하는 것의 after 를 new_after 로, q 에 q_add 를 덧붙인다.
- 비어 있으면: 그 사진에 새 항목 {before: new_before, after: new_after, q: q_add} 를 추가한다.
"""
import glob, json, os, re, sys
book, run = sys.argv[1].rstrip('/'), sys.argv[2].rstrip('/')
chs = [int(x) for x in sys.argv[3:]] or list(range(1, 100))
ns = lambda s: re.sub(r'[^0-9A-Za-z가-힣]', '', re.sub(r'\*\*|<[^>]+>', '', s or ''))
files = sorted(glob.glob(f'{book}/교정_비교/parts/chunk_*.json'))
data = {f: json.load(open(f, encoding='utf-8')) for f in files}
byno = {p['no']: (f, p) for f, d in data.items() for p in d}
done = miss = add = 0; misses = []; prot_upd = []
for ch in chs:
    ops_all = []
    for op_f in sorted(glob.glob(f'{run}/z{ch:02d}/ops_*.json')):
        try: ops_all += json.load(open(op_f, encoding='utf-8')).get('json_ops', [])
        except Exception: pass
    for op in ops_all:
        no = str(op.get('photo', '')).zfill(3)
        if no not in byno: misses.append((ch, no, 'photo')); miss += 1; continue
        f, p = byno[no]
        head = ns(op.get('item_before_head'))[:12]
        if head:
            it = next((x for x in p['items'] if ns(x.get('before')).startswith(head)), None) or \
                 next((x for x in p['items'] if head in ns(x.get('before'))), None)
            if not it: misses.append((ch, no, op.get('item_before_head'))); miss += 1; continue
            old_after = it.get('after', '')
            it['after'] = op.get('new_after', it.get('after'))
            prot_upd.append((ch, p['page'], old_after, it['after']))
            q = it.get('q') or ''
            if op.get('q_add') and op['q_add'] not in q: it['q'] = (q + ' | ' if q else '') + op['q_add']
            done += 1
        else:
            p['items'].append({'before': op.get('new_before', ''), 'after': op.get('new_after', ''), 'q': op.get('q_add', '재판독(2026-12-06): 새 항목')}); add += 1
            prot_upd.append((ch, p['page'], '', op.get('new_after', '')))
for f, d in data.items():
    json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'고침 {done} · 새 항목 {add} · 못 찾음 {miss}')
for m in misses: print('  못 찾음', m)

# 보존 목록(_edit/handcorr_protect/NN.md)도 같은 글자로
pu = 0
for ch, page, old, new in prot_upd:
    pf = f'{book}/_edit/handcorr_protect/{ch:02d}.md'
    if not os.path.exists(pf) or not new: continue
    L = open(pf, encoding='utf-8').read().split('\n')
    k = next((i for i, l in enumerate(L) if old and ns(old) and ns(l).endswith(ns(old)[-30:]) and ns(old)[:15] in ns(l)), None)
    line = f'- [{page}쪽] {new}'
    if k is None: L.append(line)
    else: L[k] = line
    open(pf, 'w', encoding='utf-8').write('\n'.join(L)); pu += 1
print('보존 목록 갱신', pu)
