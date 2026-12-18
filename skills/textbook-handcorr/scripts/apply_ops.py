"""재판독 수정안(z??/ops_*.json 의 edits)을 원고에 한 번에 하나씩 넣는다(원리 14: 원고 수정은 하나씩).
사용: python3 -I apply_ops.py <책> <run_dir> <장...> [--dry]
- old 가 원고에 정확히 1곳이면 new 로 바꾼다. 0곳이면 new 가 이미 있으면 '이미', 아니면 실패. 2곳 이상이면 실패.
- 결과: <run_dir>/apply_log.md, 실패 목록은 <run_dir>/apply_fail.json
"""
import glob, json, os, re, sys
book, run = sys.argv[1].rstrip('/'), sys.argv[2].rstrip('/')
dry = '--dry' in sys.argv
chs = [int(x) for x in sys.argv[3:] if x.isdigit()]
log, fails = [], []
for ch in chs:
    md = [f for f in sorted(glob.glob(f'{book}/chapters/{ch:02d}_*.md')) if '연설문' not in f][0]
    t = open(md, encoding='utf-8').read(); n_ok = n_already = 0
    for of in sorted(glob.glob(f'{run}/z{ch:02d}/ops_*.json'), key=lambda p: int(re.findall(r'ops_(\d+)', p)[0])):
        try: ops = json.load(open(of, encoding='utf-8'))
        except Exception as e: fails.append({'ch': ch, 'file': of, 'err': f'JSON 깨짐 {e}'}); continue
        for e in ops.get('edits', []):
            old, new = e.get('old', ''), e.get('new', '')
            c = t.count(old) if old else 0
            if c == 1:
                t = t.replace(old, new); n_ok += 1
                log.append(f'- {ch}장 사진 {e.get("photo")} · {e.get("type")} · {old[:50]!r} → {new[:70]!r}')
            elif c == 0 and new and new in t:
                n_already += 1
            else:
                fails.append({'ch': ch, 'file': os.path.basename(of), 'count': c, **e})
    if not dry: open(md, 'w', encoding='utf-8').write(t)
    log.insert(0, f'## {ch}장: 넣음 {n_ok} · 이미 {n_already} · ？ {t.count("？")}')
    print(f'{ch}장: 넣음 {n_ok} · 이미 {n_already} · 실패 {sum(1 for f in fails if f["ch"] == ch)} · ？ {t.count("？")}')
open(f'{run}/apply_log.md', 'w', encoding='utf-8').write('\n'.join(log))
json.dump(fails, open(f'{run}/apply_fail.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('실패 합계', len(fails))
