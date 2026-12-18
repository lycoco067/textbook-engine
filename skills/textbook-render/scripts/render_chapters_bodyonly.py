#!/usr/bin/env python3
"""장마다 본문만 PDF 하나씩 뽑는다 (표지·반표제지·머리말·목차·속표지·맺음말·뒷장 없음).

2026-11-30 사용자 「내용만 쓰고 앞뒤 맺음 속표지 등등은 다 빼서, 영상 있는 거 다 이런 식으로」.
render_bw.py 를 BW_BODY_ONLY·BW_ONLY·BW_WORK 로 장마다 따로 돌린다(작업 폴더가 달라 동시에 돌려도 안 섞인다).

사용: render_chapters_bodyonly.py <BOOK_ROOT> <OUT_DIR> [-j N] [--only 01,02] [--prefix 책이름_]
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent


def one(root, out_dir, md, prefix):
    nn = os.path.basename(md).split('_')[0]
    name = prefix + os.path.basename(md)[:-3] + '.pdf'
    work = tempfile.mkdtemp(prefix=f'bo_{nn}_')
    env = dict(os.environ, BOOK_ROOT=root, BW_BODY_ONLY='1', BW_ONLY=nn, BW_WORK=work, BW_OUT_PDF=name)
    r = subprocess.run([sys.executable, str(HERE / 'render_bw.py')], env=env, capture_output=True, text=True)
    src = os.path.join(work, name)
    if r.returncode or not os.path.exists(src):
        shutil.rmtree(work, ignore_errors=True)
        return nn, None, (r.stderr or r.stdout).strip().splitlines()[-1:] or ['?']
    shutil.move(src, os.path.join(out_dir, name))
    shutil.rmtree(work, ignore_errors=True)
    return nn, name, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('root'); ap.add_argument('out')
    ap.add_argument('-j', type=int, default=max(1, (os.cpu_count() or 4) // 2))
    ap.add_argument('--only', default='')
    ap.add_argument('--prefix', default='')
    a = ap.parse_args()
    root = os.path.abspath(a.root); os.makedirs(a.out, exist_ok=True)
    mds = sorted(f for f in glob.glob(f'{root}/chapters/[0-9][0-9]_*.md') if '연설문' not in f)
    if a.only:
        keep = set(a.only.split(','))
        mds = [f for f in mds if os.path.basename(f).split('_')[0] in keep]
    fails = []
    with ThreadPoolExecutor(a.j) as ex:
        for nn, name, err in ex.map(lambda f: one(root, a.out, f, a.prefix), mds):
            print(('OK  ' + name) if name else f'FAIL {nn} {err}', flush=True)
            if err:
                fails.append(nn)
    print(f'완료 {len(mds) - len(fails)}/{len(mds)}' + (f' 실패 {",".join(fails)}' if fails else ''))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
