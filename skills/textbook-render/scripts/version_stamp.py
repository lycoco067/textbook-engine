#!/usr/bin/env python3
"""종합본 버전 도장 — 책 전체를 렌더할 때마다 버전 번호를 PDF에 찍고 <책>/종합본/ 에 쌓는다.

2026-12-10 사용자: "우리 관리 시스템에 pdf 버전 표기를 진입해서 할 때마다 버전 표시하게 만들어",
"종합본 PDF도 하나의 폴더로 관리". 종말론 수정 2차 종합본을 목사님께 보낼 때 PDF 안에 판 표시가 없었다.

- 버전 N = <책>/종합본/ 안 `<책>_종합본_vN_YYYYMMDD.pdf` 의 가장 큰 N + 1.
- 도장: "<책> 종합본 vN · YYYY-MM-DD HH:MM" 을 반표제지(3쪽, BW_HALFTITLE) 아래쪽에 작게 회색으로. 반표제지가 없으면 맨 끝 쪽.
- 도장 찍힌 PDF 로 원래 합본을 덮어쓰고, 같은 것을 종합본/ 에 복사, 종합본/버전기록.md 에 한 줄.
- 부분 렌더(BW_ONLY·BW_BODY_ONLY·BW_OUT_PDF)에는 찍지 않는다. render_bw.py 가 쪽 관문 통과 뒤 부른다.

사용: python3 version_stamp.py <책 폴더> <합본 PDF> [--halftitle 0|1] [--backfill]
  --backfill: 렌더 없이, _흑백고딕/ 의 기존 합본들(이름에 「통합」)을 날짜순으로 v1, v2 … 로 종합본/ 에 옮겨 담고 가장 새것에만 도장.
"""
import datetime
import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

from pypdf import PdfReader, PdfWriter

WEASY = os.environ.get('WEASY') or shutil.which('weasyprint') or 'weasyprint'


def versions(dst, name):
    out = []
    for f in glob.glob(f'{dst}/{name}_종합본_v*_*.pdf'):
        m = re.search(r'_v(\d+)_', os.path.basename(f))
        if m:
            out.append(int(m.group(1)))
    return out


def stamp(pdf, text, halftitle):
    r = PdfReader(pdf)
    idx = 2 if (halftitle and len(r.pages) > 3) else len(r.pages) - 1
    pg = r.pages[idx]
    w_pt, h_pt = float(pg.mediabox.width), float(pg.mediabox.height)
    with tempfile.TemporaryDirectory() as tmp:
        html = (f'<html><head><meta charset="utf-8"><style>@page{{size:{w_pt}pt {h_pt}pt;margin:0}}body{{margin:0}}'
                f'.v{{position:absolute;left:0;right:0;bottom:12mm;text-align:center;font:7.5pt "Pretendard","Apple SD Gothic Neo",sans-serif;color:#888}}'
                f'</style></head><body><div class=v>{text}</div></body></html>')
        open(f'{tmp}/s.html', 'w', encoding='utf-8').write(html)
        subprocess.run([WEASY, f'{tmp}/s.html', f'{tmp}/s.pdf'], check=True, capture_output=True)
        pg.merge_page(PdfReader(f'{tmp}/s.pdf').pages[0])
        w = PdfWriter()
        for p in r.pages:
            w.add_page(p)
        w.write(f'{tmp}/o.pdf')
        shutil.move(f'{tmp}/o.pdf', pdf)
    return idx + 1


def log(dst, line):
    f = f'{dst}/버전기록.md'
    if not os.path.exists(f):
        open(f, 'w', encoding='utf-8').write('# 종합본 버전 기록\n\n| 버전 | 만든 때 | 쪽수 | 파일 | 메모 |\n|---|---|---|---|---|\n')
    open(f, 'a', encoding='utf-8').write(line + '\n')


def git_head(book):
    try:
        return subprocess.run(['git', '-C', book, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
    except Exception:
        return ''


def new_version(book, pdf, halftitle, memo='렌더'):
    name = os.path.basename(os.path.abspath(book))
    dst = f'{book}/종합본'
    os.makedirs(dst, exist_ok=True)
    n = max(versions(dst, name), default=0) + 1
    now = datetime.datetime.now()
    text = f'{name} 종합본 v{n} · {now:%Y-%m-%d %H:%M}'
    at = stamp(pdf, text, halftitle)
    fn = f'{name}_종합본_v{n}_{now:%Y%m%d}.pdf'
    shutil.copy(pdf, f'{dst}/{fn}')
    pages = len(PdfReader(pdf).pages)
    log(dst, f'| v{n} | {now:%Y-%m-%d %H:%M} | {pages} | {fn} | {memo} (도장 {at}쪽, 커밋 {git_head(book)}) |')
    print(f'[버전] {text} → 종합본/{fn}')
    return n


def backfill(book, halftitle):
    """기존 합본들을 날짜순 v1… 로 옮겨 담는다(원래 파일은 그대로 둔다). 가장 새것에만 도장."""
    name = os.path.basename(os.path.abspath(book))
    dst = f'{book}/종합본'
    os.makedirs(dst, exist_ok=True)
    if versions(dst, name):
        print(f'[버전] {name}: 이미 종합본/ 에 버전이 있다 — 건너뜀')
        return
    fs = [f for f in glob.glob(f'{book}/_흑백고딕/*.pdf') if '통합' in os.path.basename(f)]
    seen, uniq = set(), []
    for f in sorted(fs, key=lambda f: (re.search(r'_(20\d{6})', os.path.basename(f)).group(1) if re.search(r'_(20\d{6})', os.path.basename(f)) else datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime('%Y%m%d'), os.path.getmtime(f))):
        h = hashlib.md5(open(f, 'rb').read()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        uniq.append(f)
    if not uniq:
        print(f'[버전] {name}: 합본 PDF 없음')
        return
    for i, f in enumerate(uniq, 1):
        t = datetime.datetime.fromtimestamp(os.path.getmtime(f))
        m = re.search(r'_(20\d{6})', os.path.basename(f))   # 이름에 날짜가 있으면 그 날짜(옛 판은 나중에 복사돼 수정 시각이 늦다)
        if m:
            t = datetime.datetime.strptime(m.group(1), '%Y%m%d')
        fn = f'{name}_종합본_v{i}_{t:%Y%m%d}.pdf'
        shutil.copy2(f, f'{dst}/{fn}')
        last = i == len(uniq)
        if last:   # 지금 쓰는 판에만 도장(옛 판은 받은 그대로 보관)
            at = stamp(f'{dst}/{fn}', f'{name} 종합본 v{i} · {t:%Y-%m-%d %H:%M}', halftitle)
        log(dst, f'| v{i} | {t:%Y-%m-%d %H:%M} | {len(PdfReader(f).pages)} | {fn} | 기존 {os.path.basename(f)} 옮겨 담음'
                 + (f', 도장 {at}쪽' if last else ', 도장 없음(옛 판)') + ' |')
    print(f'[버전] {name}: {len(uniq)}개 → 종합본/ (최신 v{len(uniq)})')


if __name__ == '__main__':
    a = sys.argv[1:]
    book = os.path.abspath(a[0])
    ht = a[a.index('--halftitle') + 1] == '1' if '--halftitle' in a else True
    if '--backfill' in a:
        backfill(book, ht)
    else:
        new_version(book, os.path.abspath(a[1]), ht)
