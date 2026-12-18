"""필수 보드: 검토 보드 항목 중 [심각]·[결정]만 골라, 사진은 해당 부분만 잘라 한 장씩 보여 준다.

사용: python3 -I must_board.py claudedocs/<책> [--port 8014] [--no-open] [--tier 헷갈림]
--tier 헷갈림: 심각·결정이 아닌 헷갈림 항목만 같은 형식으로 모은다(<책>_헷갈림보드.html, 2026-11-10 사용자 "심각 아래 단계 헷갈림도 모아봐").
입력: <책>/교정_비교/_loc_검토/located.json (build_review_board.py 가 만든 것 — 먼저 그걸 돌린다)
출력: <책>/교정_비교/_loc_검토/<책>_필수보드.html, 잘라 낸 사진은 같은 폴더 crop/
카드 머리는 검토 순서(1/16), 본문은 질문(빨강) + 교정 후(들어온 말 노랑, 빠진 말 분홍 취소선).
'왜 심각' 줄과 회색 '원고' 줄은 싣지 않는다(2026-11-05 사용자 요청).
"""
import argparse
import difflib
import functools
import html
import json
import os
import re
import subprocess
import urllib.parse
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('book')
ap.add_argument('--port', type=int, default=8014)
ap.add_argument('--no-open', action='store_true')
ap.add_argument('--tier', choices=['심각', '헷갈림', '자리'], default='심각')
ap.add_argument('--plain', default='', help='빨간 박스 없는 사진으로 자를 카드 순번, 쉼표 구분 (예: 23,25)')
a = ap.parse_args()
book = os.path.abspath(a.book)
name = os.path.basename(book)
out = os.path.join(book, '교정_비교', '_loc_검토')
os.makedirs(os.path.join(out, 'crop'), exist_ok=True)

items = []
for p in json.load(open(os.path.join(out, 'located.json'))):
    for k, it in enumerate(p['items']):
        must = bool(it.get('sev') or it.get('ask'))
        if a.tier == '자리':  # 삽입 자리 추정·불확실만 (2026-11-10 사용자 "자리 추정·자리 불확실만 모아")
            if re.search(r'자리|위치', it.get('q') or '') and '저자 확인' not in (it.get('q') or ''):
                items.append((p, k, it))
        elif must == (a.tier == '심각'):
            items.append((p, k, it))


OCR_BIN = os.path.expanduser('~/.cache/handcorr_ocr/ocr')


@functools.lru_cache(maxsize=None)
def upside_down(src, page):
    """쪽번호가 사진 위쪽에 읽히면 거꾸로 세운 사진이다(세운 사본이 180도 뒤집힌 경우)."""
    if not os.path.exists(OCR_BIN):
        return False
    try:
        lines = json.loads(subprocess.run([OCR_BIN, src], capture_output=True, text=True, check=True).stdout)
    except (subprocess.CalledProcessError, ValueError):
        return False
    ys = [ln['y'] for ln in lines if ln['t'].strip() == str(page)]
    return bool(ys) and min(ys) < 0.5


PLAIN = {int(x) for x in a.plain.split(',') if x.strip()}


def crop(p, k, it, num=0):
    src = os.path.join(out, p['annot']) if p.get('annot') else os.path.join(book, '교정', p['photo'])
    if num in PLAIN:  # 빨간 박스가 필기를 가리면 세운 원본 사진으로 (2026-11-10 사용자 "빨간박스 지우고 줘봐")
        up_img = os.path.join(out, 'img', p['photo'])
        src = up_img if os.path.exists(up_img) else os.path.join(book, '교정', p['photo'])
    im = Image.open(src)
    W, H = im.size
    flip = upside_down(src, p['page'])
    loc = it.get('loc')
    if loc:
        # 손글씨는 여백·줄 사이·쪽 아래에 적히므로 가로는 쪽 전체, 세로는 읽는 방향으로 아래를 더 넓게 (2026-11-10 사용자 "필기까지는 보이게")
        up, down = (0.26, 0.12) if flip else (0.12, 0.26)
        y0, y1 = max(0, loc['y'] - up), min(1, loc['y'] + loc['h'] + down)
        im = im.crop((0, int(y0 * H), W, int(y1 * H)))
    if flip:
        im = im.rotate(180)
    f = f'crop/{ {"헷갈림": "h_", "자리": "z_"}.get(a.tier, "")}{p["no"]}_{k}.jpg'
    im.convert('RGB').save(os.path.join(out, f), quality=88)
    return f


def plain(s):
    return re.sub(r'\*\*', '', s)


def diff_html(b, a_):
    b, a_ = plain(b), plain(a_)
    if not a_.strip():
        return f'<del>{html.escape(b)}</del>'
    o = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, b, a_, autojunk=False).get_opcodes():
        if op == 'equal':
            o.append(html.escape(a_[j1:j2]))
        else:
            if i2 > i1:
                o.append(f'<del>{html.escape(b[i1:i2])}</del>')
            if j2 > j1:
                o.append(f'<ins>{html.escape(a_[j1:j2])}</ins>')
    return ''.join(o).replace('\n', '<br>')


n = len(items)
title, head, fname = {'심각': ('필수 보드', '꼭 정할 것', '필수보드'), '헷갈림': ('헷갈림 보드', '헷갈림', '헷갈림보드'), '자리': ('자리 보드', '삽입 자리 추정·불확실', '자리보드')}[a.tier]
cards = []
for i, (p, k, it) in enumerate(items, 1):
    tag = a.tier if a.tier in ('헷갈림', '자리') else ('결정' if it.get('ask') and not it.get('sev') else '심각')
    ask = it.get('ask') or it.get('q', '')
    ask = re.sub(r'\s*\|\s*저자 확인.*$', '', ask)
    cards.append(f'''<section class="card">
<div class="head"><span class="no">{i}/{n}</span><span class="tag">[{tag}]</span><span class="meta">{p["page"]}쪽 · {html.escape(p["chapter"])}</span></div>
<img src="{crop(p, k, it, i)}" alt="">
<p class="ask">{html.escape(ask)}</p>
<p class="after">{diff_html(it["before"], it["after"])}</p>
</section>''')

page = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{name} {title}</title><style>
body {{ margin: 0; background: #f4f4f2; color: #1a1a1a; font: 14px/1.6 "Apple SD Gothic Neo", sans-serif; }}
header {{ position: sticky; top: 0; background: #1a1a1a; color: #fff; padding: 10px 16px; font-weight: 700; }}
main {{ max-width: 980px; margin: 0 auto; padding: 16px; }}
.card {{ background: #fff; border: 1px solid #ddd; margin-bottom: 18px; padding: 12px 14px; }}
.head {{ display: flex; gap: 10px; align-items: baseline; margin-bottom: 8px; }}
.no {{ font-size: 20px; font-weight: 800; }}
.tag {{ color: #c00; font-weight: 700; }}
.meta {{ color: #888; }}
img {{ display: block; max-width: 100%; border: 1px solid #eee; }}
.ask {{ color: #c00; margin: 10px 0 6px; }}
.after {{ font-size: 13px; margin: 0; }}
ins {{ background: #fff3a0; text-decoration: none; }}
del {{ background: #fde0e6; color: #a33; }}
</style></head><body><header>{name} {head} {n}개 · 번호(1/{n})로 답 주세요</header><main>
{"".join(cards)}
</main></body></html>'''
dst = os.path.join(out, f'{name}_{fname}.html')
open(dst, 'w').write(page)
url = f'http://127.0.0.1:{a.port}/' + urllib.parse.quote(os.path.relpath(dst, book))
print(n, '항목 →', url)
if not a.no_open:
    subprocess.run(['open', url])
