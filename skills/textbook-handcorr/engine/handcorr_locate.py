"""손교정 사진 위에 항목 위치를 빨간 화살표·번호로 표시한다.

사용: python3 -I handcorr_locate.py <pages.json> <photos_dir> <out_dir> [cache_dir]
  pages.json : handcorr_board_html.py 와 같은 형식의 판독 결과(여러 장 한 파일)
  photos_dir : 원본 사진 폴더. 옆으로 찍힌 사진은 <out_dir>/img/ 의 세운 사본이 있으면 그걸 쓴다(없으면 만든다).
  out_dir    : 주석 이미지는 <out_dir>/annot/ 에, 갱신된 JSON 은 <out_dir>/located.json 에 쓴다.
동작: macOS Vision(ko-KR)으로 인쇄된 줄의 위치를 읽고, 항목의 before(인쇄본 원문)와 가장 겹치는 줄 묶음을 찾아
  그 줄 묶음에 빨간 박스 + 왼쪽 여백에서 들어오는 화살표 + 번호를 그린다. 못 찾은 항목은 loc=null 로 남긴다.
  각 항목에 "n"(번호), 각 쪽에 "annot"(out_dir 기준 상대경로)을 붙인다.
OCR 도구: handcorr_ocr.swift 를 swiftc 로 한 번 컴파일해 둔다(cache_dir/ocr).
"""
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

pages_json, photos, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]
cache = sys.argv[4] if len(sys.argv) > 4 else os.path.join(out_dir, '_ocr')
os.makedirs(cache, exist_ok=True)
os.makedirs(f'{out_dir}/annot', exist_ok=True)
os.makedirs(f'{out_dir}/img', exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))
ocr_bin = os.path.join(cache, 'ocr')
if not os.path.exists(ocr_bin):
    subprocess.run(['swiftc', '-O', os.path.join(here, 'handcorr_ocr.swift'), '-o', ocr_bin], check=True)

RED = (224, 0, 27)
CIRC = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳'
norm = lambda s: re.sub(r'[\s\*\"\'“”‘’.,·—\-~()\[\]<>|=→←:]', '', re.sub(r'<[^>]+>', '', s))


def ocr(path):
    key = hashlib.md5(path.encode()).hexdigest() + '.json'
    cp = os.path.join(cache, key)
    if os.path.exists(cp):
        return json.load(open(cp))
    res = subprocess.run([ocr_bin, path], capture_output=True, text=True, check=True).stdout
    open(cp, 'w').write(res)
    return json.loads(res)


def locate(lines, before):
    """before 와 많이 겹치는 줄들을 모아 {x,y,w,h}(정규화)로 돌려준다. 못 찾으면 None."""
    b = norm(before)
    hit = []
    for ln in lines:
        t = norm(ln['t'])
        if len(t) < 3:
            continue
        sm = difflib.SequenceMatcher(None, t, b, autojunk=False)
        tot = sum(bl.size for bl in sm.get_matching_blocks() if bl.size >= 3)  # OCR 오독으로 끊긴 조각도 합산
        if len(t) <= 8:   # 표 칸·짧은 줄은 거의 통째로 겹쳐야 한다
            ok = tot >= 3 and tot / len(t) >= 0.85
        else:             # 한 줄에 문장이 둘 이상 걸쳐도(줄이 before 보다 길어도) before 를 60% 이상 덮으면 인정
            ok = tot >= 6 and (tot / len(t) >= 0.5 or (tot >= 12 and tot >= 0.45 * len(b)))
        if ok:
            hit.append((ln, tot))
    if not hit:
        return None
    hit.sort(key=lambda h: h[0]['y'])
    # 세로로 이어진 줄 묶음 중 겹친 글자 수가 가장 많은 묶음
    groups, cur = [], [hit[0]]
    for h in hit[1:]:
        if h[0]['y'] - cur[-1][0]['y'] <= cur[-1][0]['h'] * 2.6:
            cur.append(h)
        else:
            groups.append(cur)
            cur = [h]
    groups.append(cur)
    g = max(groups, key=lambda g: sum(s for _, s in g))
    if sum(s for _, s in g) < min(12, max(6, len(b) * 0.55)):
        return None
    x0 = min(l['x'] for l, _ in g)
    y0 = min(l['y'] for l, _ in g)
    x1 = max(l['x'] + l['w'] for l, _ in g)
    y1 = max(l['y'] + l['h'] for l, _ in g)
    return {'x': x0, 'y': y0, 'w': x1 - x0, 'h': y1 - y0, 'y1': g[0][0]['y'] + g[0][0]['h'] / 2}


def font(sz):
    for p in ('/System/Library/Fonts/AppleSDGothicNeo.ttc', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'):
        try:
            return ImageFont.truetype(p, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def arrow(d, x_from, x_to, y, w):
    d.line([(x_from, y), (x_to - w * 2, y)], fill=RED, width=w)
    d.polygon([(x_to, y), (x_to - w * 3.2, y - w * 2.1), (x_to - w * 3.2, y + w * 2.1)], fill=RED)


pages = json.load(open(pages_json))
done = miss = 0
for pg in pages:
    p = os.path.join(photos, pg['photo'])
    im = Image.open(p)
    if im.width > im.height:  # 옆으로 찍힌 사진: 보드와 같은 세운 사본
        r = f'{out_dir}/img/{pg["photo"]}'
        if not os.path.exists(r):
            im.rotate(90, expand=True).save(r, quality=90)
        p = r
        im = Image.open(p)
    im = im.convert('RGB')
    scale = 1500 / im.width if im.width > 1500 else 1.0
    if scale < 1:
        im = im.resize((1500, int(im.height * scale)))
    W, H = im.size
    lines = ocr(p)
    d = ImageDraw.Draw(im)
    lw = max(3, W // 360)
    fnt = font(max(16, W // 48))
    used_y = []
    for i, it in enumerate(pg['items']):
        it['n'] = CIRC[i] if i < len(CIRC) else str(i + 1)
        loc = locate(lines, it['before'])
        it['loc'] = loc
        if not loc:
            miss += 1
            continue
        done += 1
        x0, y0 = loc['x'] * W, loc['y'] * H
        x1, y1 = (loc['x'] + loc['w']) * W, (loc['y'] + loc['h']) * H
        d.rectangle([x0 - 4, y0 - 3, x1 + 4, y1 + 3], outline=RED, width=lw)
        yc = loc['y1'] * H
        # 같은 높이에 번호가 겹치면 아래로 비킨다
        while any(abs(yc - u) < fnt.size * 1.5 for u in used_y):
            yc += fnt.size * 1.5
        used_y.append(yc)
        r = fnt.size * 0.85
        cx = max(r + 3, x0 * 0.5)
        d.ellipse([cx - r, yc - r, cx + r, yc + r], fill=RED)
        d.text((cx, yc), str(i + 1), fill=(255, 255, 255), font=fnt, anchor='mm')
        arrow(d, cx + r, max(cx + r + lw * 5, x0 - 6), yc, lw)
    name = f'{pg["no"]}.jpg'
    im.save(f'{out_dir}/annot/{name}', quality=86)
    pg['annot'] = f'annot/{name}'
json.dump(pages, open(f'{out_dir}/located.json', 'w'), ensure_ascii=False)
print('located', done, 'missed', miss)
