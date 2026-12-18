"""기존 판독(parts/chunk_*.json before→after)을 두 번 읽기 비교 형식(readB_existing.json)으로 바꾼다.
사용: python3 -I existing_to_read.py <책> <장> <z_dir>
"""
import difflib, glob, json, re, sys
book, ch, z = sys.argv[1].rstrip('/'), int(sys.argv[2]), sys.argv[3].rstrip('/')
strip = lambda s: re.sub(r'\*\*|<[^>]+>', '', s or '')
zones = json.load(open(f'{z}/zones.json', encoding='utf-8'))
pages = [p for f in sorted(glob.glob(f'{book}/교정_비교/parts/chunk_*.json')) for p in json.load(open(f, encoding='utf-8'))
         if re.sub(r'\D', '', str(p.get('chapter', ''))) == str(ch)]
out = {}
for pg in pages:
    zs = [x for x in zones if x['no'] == pg['no']]
    for ii, it in enumerate(pg['items']):
        zone = next((f"{x['no']}_{x['zi'] + 1:02d}" for x in zs if ii in x['items']), f"{pg['no']}_00")
        b, a = strip(it.get('before')), strip(it.get('after'))
        bt, at = b.split(' '), a.split(' ')
        ops = difflib.SequenceMatcher(None, bt, at, autojunk=False).get_opcodes()
        for tag, i1, i2, j1, j2 in ops:
            if tag == 'equal': continue
            pre = ' '.join(bt[:i1]); post = ' '.join(bt[i2:])
            m = {'kind': {'insert': '삽입', 'delete': '지움', 'replace': '교체'}[tag], 'before_ctx': pre[-8:], 'after_ctx': post[:8],
                 'deleted': ' '.join(bt[i1:i2]), 'hand': ' '.join(at[j1:j2]), 'src_item': ii, 'q': it.get('q', '')}
            out.setdefault((pg['no'], zone), []).append(m)
res = [{'photo': no, 'zone': zone, 'marks': ms} for (no, zone), ms in out.items()]
json.dump(res, open(f'{z}/readB_existing.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('기존 판독 표시', sum(len(r['marks']) for r in res), '개 →', f'{z}/readB_existing.json')
