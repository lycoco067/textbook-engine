#!/usr/bin/env python3
"""권 폴더에서 다 쓴 장(chapters/NN_*.md 헤딩 있음)의 목차 줄을 실제 제목으로 채우고, 본문만 PDF가 없는 장을 렌더한다.
사용: finish_done.py <권번호>..."""
import glob, os, re, subprocess, sys
BASE = os.path.dirname(os.path.abspath(os.environ.get('CENSUS_DIR', 'claudedocs/영상교재/refs')))
R = os.path.abspath('.claude/skills/textbook-render/scripts/render_chapters_bodyonly.py')
for v in sys.argv[1:]:
    root = f'{BASE}/{v}권'; toc = open(f'{root}/목차.md', encoding='utf-8').read(); todo = []
    for md in sorted(glob.glob(f'{root}/chapters/[0-9][0-9]_*.md')):
        nn = os.path.basename(md)[:2]
        m = re.search(r'^# 제(\d+)장 · (.+)$', open(md, encoding='utf-8').read(), re.M)
        if not m: continue
        toc = re.sub(rf'^\| {int(nn)} \| [^|]+ \|', f'| {int(nn)} | {m.group(2).strip()} |', toc, flags=re.M)
        if not os.path.exists(f'{root}/_본문만/{os.path.basename(md)[:-3]}.pdf'):
            todo.append(nn)
    open(f'{root}/목차.md', 'w', encoding='utf-8').write(toc)
    if todo:
        subprocess.run([sys.executable, R, root, f'{root}/_본문만', '-j', '4', '--only', ','.join(todo)])
