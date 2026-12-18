# row4 본문 — ref_본문 01~04 유형으로 여러 부의 본문 쪽(소제목 시작부터)을 만든다.
# 소제목부터 원고 순서 그대로 붓고, 그림 자리만 비켜 다음 쪽까지 이어 흐른다. 쪽 번호·러닝헤드는 실제 책 기준.
import json, math, os, random, sys
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from templates import chrome, runhead_of
from bookpages import folio_of

SUB = 'row4_body'
W, Hh = 1240, 1754; PX = W / 210
PART = {n: k for k, rng in enumerate([(1, 5), (6, 13), (14, 21), (22, 29), (30, 39), (40, 48)], 1) for n in range(rng[0], rng[1] + 1)}
man = []
def add(name, ref, c, j, desc, folios):
    man.append(dict(row=4, ref=ref, file=f'{SUB}/{name}.png', pdf=f'{SUB}/{name}.pdf', ch=c.n, part=PART[c.n], title=c.title, desc=desc,
                    pos=where(c, j), folio=folios))
def F(c, j, spread=False):
    f = folio_of(c.body[j])[1]
    return f - (f % 2) if spread else f          # 펼침면은 왼쪽(짝수) 쪽부터
def two(c, j):
    """펼침면 쪽 번호 + 러닝헤드."""
    f = F(c, j, True); h = runhead_of(c)
    return f, (lambda: chrome(f, h)), (lambda: chrome(f + 1, h))
def gen_column(seed, cx0, amp, w0, w1, bottom_fire=False):
    """세로로 굽이치는 먹(연기·불길) 기둥 — 쪽 크기 회색조 그림 + 글 비킬 마스크."""
    rnd = random.Random(seed)
    acc = np.zeros((Hh, W)); yy, xx = np.mgrid[0:Hh, 0:W]
    for i in range(520):
        y = rnd.uniform(-40, Hh + 40); t = y / Hh
        cx = (cx0 + amp * math.sin(y / (38 * PX)) + amp * .4 * math.sin(y / (15 * PX) + 2)) * PX
        r = (w0 + (w1 - w0) * t) * PX * rnd.uniform(.35, .7)
        x = cx + rnd.gauss(0, r * .35)
        sl = (slice(max(0, int(y - 3 * r)), min(Hh, int(y + 3 * r))), slice(max(0, int(x - 3 * r)), min(W, int(x + 3 * r))))
        acc[sl] += rnd.uniform(.12, .35) * (.6 + .8 * t) * np.exp(-((xx[sl] - x) ** 2 + ((yy[sl] - y) * .4) ** 2) / r ** 2)
    if bottom_fire:                                        # 아래 불씨 — 위로 솟는 날름거리는 혀
        for i in range(90):
            x = cx0 * PX + rnd.gauss(0, 14 * PX); y0 = (282 - rnd.uniform(0, 10)) * PX; hgt = rnd.uniform(15, 45) * PX; r = rnd.uniform(1.5, 4.5) * PX
            for s in range(30):
                yv = y0 - hgt * s / 30; xv = x + math.sin(s / 4 + i) * r * 1.5; rr = r * (1 - s / 34)
                sl = (slice(max(0, int(yv - 2 * rr)), min(Hh, int(yv + 2 * rr))), slice(max(0, int(xv - 2 * rr)), min(W, int(xv + 2 * rr))))
                acc[sl] += .18 * np.exp(-((xx[sl] - xv) ** 2 + (yy[sl] - yv) ** 2) / (rr * rr + 1))
    v = np.clip(acc, 0, 1.3) / 1.3
    tex = np.asarray(Image.effect_noise((W, Hh), 70)).astype(float) / 255
    dark = np.clip(v * (.55 + .6 * tex), 0, .92)
    pg = Image.fromarray((255 - dark * 240).astype('uint8')).filter(ImageFilter.GaussianBlur(1.4))
    mask = Image.fromarray(((dark > .10) * 255).astype('uint8')).filter(ImageFilter.MaxFilter(9))
    return pg, mask

# ── D1 · ref_01 왼쪽 그림 띠 + 뒤에 깔린 큰 글자 + 큰 인용(본문 형광펜 문장) + 두 단 (2부 12장) ──
c = Ch(12)
j = next(k for k in range(len(c.body)) if c.body[k].startswith('<h2') and any('<mark>' in b for b in c.body[k:k + 8]) and k > 6)
pull = re.search(r'<mark>(.*?)</mark>', ''.join(c.body[j:j + 8])).group(1)
C1X, C2X, CW = 38, 116, 70
PQ_Y, PQ_H = 128, 34
bxs = [box(C1X, 25, CW, PQ_Y - 25 - 3, 'd1'), box(C1X, PQ_Y + PQ_H + 3, CW, 272 - PQ_Y - PQ_H - 3, 'd1'), box(C2X, 25, CW, 247, 'd1')]
CSS1 = ('.d1 p { font-size: 10.5pt; line-height: 1.75; text-align: left; } .d1 h2 { font-size: 13pt; margin-top: 1.2em; } '
        '.d1 blockquote p { font-size: 10pt; } .d1 table { font-size: 9pt; }')
bx, rest = flow(bxs, c.body[j:], CSS1)
big = ''.join(f'<div style="font-size:150pt;font-weight:900;line-height:.95;color:#d9d9d9">{ch}</div>' for ch in '심판')
pq = (f'<div style="position:absolute;left:{C1X}mm;top:{PQ_Y}mm;width:{CW + 8}mm;font-size:16.5pt;line-height:1.42;font-weight:900;'
      f'letter-spacing:-.01em;word-break:keep-all;border-top:2.2pt solid #000;padding-top:3mm">{pull}</div>')
f = F(c, j)
pg = page(img('d1_judgement.jpg', 'left:0;top:0;width:23mm;height:297mm;object-fit:cover')
          + f'<div style="position:absolute;left:118mm;top:30mm">{big}</div>' + ''.join(bx) + pq + chrome(f, runhead_of(c))
          + '<div class="cap" style="position:absolute;left:38mm;bottom:5mm;width:80mm">미켈란젤로, 「최후의 심판」(1536–41) 부분</div>')
write(SUB, 'D1_ch12', [pg], CSS1)
add('D1_ch12', 'ref_01', c, j, '왼쪽 그림 띠 + 뒤에 깔린 큰 글자 + 형광펜 문장 큰 인용 + 두 단', [f])

# ── D2 · ref_02 가운데로 굽이쳐 오르는 연기·불길, 양쪽 단이 윤곽을 따라 흐른다 (3부 17장 6번째 소제목) ──
c = Ch(17); j = 36
pg2, mask = gen_column(7, 105, 17, 7, 14, bottom_fire=True)
pg2.convert('RGB').save(f'{IMG}/d2_smoke.png')
wl = mask_widths(mask, 0, 0, 210, 25, 272, 'right', 101, pad=4)
wr = mask_widths(mask, 0, 0, 210, 25, 272, 'left', 109, pad=4)
CSS2 = ('.d2 p { font-size: 10.5pt; line-height: 1.75; text-align: left; } .d2 h2 { font-size: 12.5pt; } '
        '.d2 blockquote { background: none; border: none; padding: 0; } .d2 blockquote p { font-size: 10pt; font-weight: 800; }')
def stairs_h(widths, side):
    return ''.join(f'<div class="xf" style="float:{side};clear:{side};width:{w:.1f}mm;height:{LINE:.2f}mm"></div>' for w in widths)
bx, rest = flow([box(25, 25, 76, 247, 'd2', stairs_h(wl, 'right')), box(109, 25, 76, 247, 'd2', stairs_h(wr, 'left'))], c.body[j:], CSS2)
f = F(c, j)
write(SUB, 'D2_ch17', [page(img('d2_smoke.png', 'left:0;top:0;width:210mm;height:297mm') + ''.join(bx) + chrome(f, runhead_of(c)))], CSS2)
add('D2_ch17', 'ref_02', c, j, '가운데로 굽이쳐 오르는 연기·불길(직접 그림), 양쪽 단이 윤곽을 따라 흐름', [f])

# ── D3a · ref_03 펼침면 ① 위 판화 + 아래 본문 → 다음 쪽 본문 (5부 30장 4번째 소제목) ──
c = Ch(30); j = 20
f, chL, chR = two(c, j)
IH = 100
bx, rest = flow([box(25, 24 + IH + 10, 160, 272 - 24 - IH - 10), STD()], c.body[j:])
write(SUB, 'D3a_ch30', [page(img('d3a_footwash.jpg', f'left:66.7mm;top:24mm;height:{IH}mm;width:76.6mm')
                             + f'<div class="cap" style="position:absolute;left:66.7mm;top:{24 + IH + 1.5}mm">뒤러, 소수난 「발을 씻기심」(1509경) 목판화</div>' + bx[0] + chL()),
                        page(bx[1] + chR())])
add('D3a_ch30', 'ref_03', c, j, '펼침면 ① 위 판화 + 아래 본문, 오른쪽 쪽으로 이어짐', [f, f + 1])

# ── D3c · ref_03 펼침면 ③ 왼쪽 전면 그림 + 오른쪽 본문 (6부 42장 5번째 소제목) ──
c = Ch(42); j = 28
f, chL, chR = two(c, j)
bx, rest = flow([STD()], c.body[j:])
write(SUB, 'D3c_ch42', [page(img('d3c_ecce.jpg', 'left:0;top:0;width:210mm;height:297mm;object-fit:cover')
                             + '<div class="cap" style="position:absolute;left:14mm;bottom:10mm;color:#fff">치세리, 「에케 호모(이 사람을 보라)」(1871) 부분</div>'),
                        page(bx[0] + chR())])
add('D3c_ch42', 'ref_03', c, j, '펼침면 ③ 왼쪽 전면 그림(쪽 번호 없음) + 오른쪽 본문', [f + 1])

# ── D3d · ref_03 펼침면 ④ 왼쪽 본문 + 아래 밀 이삭, 오른쪽 위 그림 + 본문 (2부 9장 4번째 소제목) ──
c = Ch(9); j = 32
f, chL, chR = two(c, j)
WY = 178
bx, rest = flow(around(25, 25, 160, 247, 'left', WY - 25, 40) + [box(25, 25 + 96 + 10, 160, 272 - 131)], c.body[j:])
write(SUB, 'D3d_ch9', [page(bx[0] + bx[1] + img('d3d_wheat.png', f'left:18mm;top:{WY}mm;height:86mm') + chL()),
                       page(img('d3d_gleaners.jpg', 'left:25mm;top:25mm;width:160mm;height:96mm;object-fit:cover')
                            + '<div class="cap" style="position:absolute;left:25mm;top:122.5mm">밀레, 「이삭 줍는 여인들」(1857)</div>' + bx[2] + chR())])
add('D3d_ch9', 'ref_03', c, j, '펼침면 ④ 왼쪽 아래 밀 이삭(쾰러 도감), 오른쪽 위 밀레 그림', [f, f + 1])

# ── D4 · ref_04 텍스트랩: 왼쪽 큰 명조 소제목 + 드롭캡, 오른쪽 위에서 늘어진 뱀 윤곽을 따라 본문 (4부 28장 4번째 소제목) ──
c = Ch(28); j = 26
f, chL, chR = two(c, j)
h = c.body[j]
hn = re.search(r'<span class="hn">(\d+)</span>', h).group(1); ht = re.sub(r'<[^>]+>', '', h.split('</span>', 1)[1])
big_h = (f'<div style="font-family:{SERIF};font-weight:800;font-size:30pt;line-height:1.18;margin:4mm 0 7mm;word-break:keep-all">'
         f'<span style="font-family:{LATIN};font-size:15pt;vertical-align:.5em;margin-right:2mm">{hn}</span>{nw(ht)}</div>')
fp = next(k for k in range(j + 1, len(c.body)) if c.body[k].startswith('<p'))
stream = [big_h] + c.body[j + 1:fp] + [dropcap(c.body[fp], 'float:left;font-family:' + SERIF + ';font-size:50pt;line-height:.9;font-weight:800;margin:1mm 2.5mm 0 0')] + c.body[fp + 1:]
sn = Image.open(f'{IMG}/d4_snake.png').split()[-1]
SX, SY, SW = 128, -6, 58
wsn = mask_widths(sn, SX, SY, SW, 25, 272, 'right', 185, pad=4)
CSS4 = '.d4 p { text-align: left; }'
bx, rest = flow([STD(), STD(cls='d4', pre=stairs('right', wsn))], stream, CSS4)
write(SUB, 'D4_ch28', [page(bx[0] + chL()), page(img('d4_snake.png', f'left:{SX}mm;top:{SY}mm;width:{SW}mm') + bx[1] + chR())], CSS4)
add('D4_ch28', 'ref_04', c, j, '텍스트랩 — 왼쪽 큰 명조 소제목 + 드롭캡, 오른쪽 늘어진 뱀 윤곽 따라 흐름', [f, f + 1])

json.dump(man, open(f'{OUT}/scripts/_man_row4.json', 'w'), ensure_ascii=False, indent=1)
