#!/usr/bin/env python3
"""원고의 미확정 글자 표시(전각 ？)를 찾는다. 한 장을 마칠 때 0개여야 한다.

사용: python3 -I handcorr_unsure.py <책 폴더> [장 번호 ...]
표시 규칙: 손글씨 글자를 못 읽으면 그 글자 자리에 전각 ？ 를 쓴다(예: 완？한). 문장 끝 물음표(반각 ?)와 겹치지 않게 전각을 쓴다.
출력: 장·줄 번호·줄. 하나라도 있으면 종료 코드 1.
"""
import glob
import re
import sys

root = sys.argv[1].rstrip('/')
nums = {int(a) for a in sys.argv[2:]}
n = 0
for f in sorted(glob.glob(f'{root}/chapters/[0-9][0-9]_*.md')):
    ch = int(re.match(r'(\d+)_', f.rsplit('/', 1)[-1]).group(1))
    if nums and ch not in nums:
        continue
    for i, line in enumerate(open(f, encoding='utf-8'), 1):
        if '？' in line:
            n += 1
            print(f'{ch}장 {i}줄: {line.strip()[:120]}')
print(f'미확정 ？ {n}곳')
sys.exit(1 if n else 0)
