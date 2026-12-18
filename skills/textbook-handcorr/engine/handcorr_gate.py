#!/usr/bin/env python3
"""장 마감 게이트(원리 11): 셋 다 통과해야 보드를 연다.

사용: python3 -I handcorr_gate.py <책 폴더> <장 번호> [z_dir]
 1. 원고 미확정 ？ 0곳 (handcorr_unsure.py)
 2. 판독 삽입이 원고에 다 들어감 (handcorr_zones.py 의 '원고 미반영' 0곳; 예외는 <책>/교정_비교/검수보드/미반영_예외.json {"<장>": ["사진-항목", ...]})
 3. 검수 보드 규격 검증 통과 (handcorr/scripts/check_section_board.py)
하나라도 실패하면 종료 코드 1.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

book, ch = sys.argv[1].rstrip('/'), sys.argv[2]
zdir = sys.argv[3] if len(sys.argv) > 3 else tempfile.mkdtemp(prefix=f'gate{ch}_')
here = os.path.dirname(os.path.abspath(__file__))
ok = True

r = subprocess.run([sys.executable, '-I', f'{here}/handcorr_unsure.py', book, ch], capture_output=True, text=True)
print('1.', r.stdout.strip().splitlines()[-1], '✓' if r.returncode == 0 else '✗'); ok &= r.returncode == 0

subprocess.run([sys.executable, '-I', f'{here}/handcorr_zones.py', book, ch, zdir], capture_output=True, text=True)
try:
    ex = set(json.load(open(f'{book}/교정_비교/검수보드/미반영_예외.json', encoding='utf-8')).get(str(ch), []))
except Exception:
    ex = set()
lost = [(z['no'], l['item'], l['text']) for z in json.load(open(f'{zdir}/zones.json', encoding='utf-8')) for l in z['lost']
        if f'{z["no"]}-{l["item"]}' not in ex]
print(f'2. 원고 미반영 삽입 {len(lost)}곳', '✓' if not lost else '✗')
for no, it, t in lost[:30]:
    print(f'   - {no}-{it}: {t[:70]}')
ok &= not lost

r = subprocess.run([sys.executable, os.path.join(here, '..', 'scripts', 'check_section_board.py'), book, ch], capture_output=True, text=True)
head = next((l for l in r.stdout.splitlines() if '통과' in l), r.stdout.strip()[:120])
bad = [l for l in r.stdout.splitlines() if '✗' in l]
print('3.', head.strip(), '✓' if not bad else '✗'); ok &= not bad
print('게이트', '통과' if ok else '실패')
sys.exit(0 if ok else 1)
