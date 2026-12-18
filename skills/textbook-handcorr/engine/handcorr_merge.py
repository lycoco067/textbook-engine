"""두 번 읽기 최종본 합치기: cross_*.json 의 일치분(A=B)과 중재 final_*.json 을 사진별 한 목록으로.

사용: python3 -I handcorr_merge.py <mediate_dir>
입력: <mediate_dir>/cross_*.json, <mediate_dir>/final_*.json (중재 산출, real=false·dup_of 는 뺀다)
산출: <mediate_dir>/final_all.json → 반영 에이전트 입력(원리 6단계)
"""
import glob
import json
import sys

D = sys.argv[1].rstrip('/')
out = []
for cf in sorted(glob.glob(f'{D}/cross_*.json')):
    for a in json.load(open(cf, encoding='utf-8'))['agreed']:
        m = a['A']
        out.append({'photo': a['photo'], 'src': 'A=B', 'kind': m.get('kind'), 'before_ctx': m.get('before_ctx'), 'after_ctx': m.get('after_ctx'),
                    'deleted': m.get('deleted', ''), 'hand_marked': m.get('hand', ''), 'hand_guess': m.get('hand', ''), 'zone': m.get('zone')})
for ff in sorted(f for f in glob.glob(f'{D}/final_*.json') if not f.endswith('final_all.json')):
    for m in json.load(open(ff, encoding='utf-8')):
        if m.get('real') is False or m.get('dup_of') not in (None, '', False):
            continue   # 오탐·같은 표시(dup_of)는 한 번만
        out.append({'photo': m['photo'], 'src': '중재:' + str(m.get('chosen')), 'kind': m.get('kind'), 'before_ctx': m.get('before_ctx'), 'after_ctx': m.get('after_ctx'),
                    'deleted': m.get('deleted', ''), 'hand_marked': m.get('hand_marked', ''), 'hand_guess': m.get('hand_guess', ''), 'note': m.get('note', '')})
out.sort(key=lambda x: int(x['photo']))
json.dump(out, open(f'{D}/final_all.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), {p: sum(1 for x in out if x['photo'] == p) for p in sorted({x['photo'] for x in out})})
