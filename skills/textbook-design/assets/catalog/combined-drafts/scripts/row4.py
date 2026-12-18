# row4 본문 — ref_본문 01~04 유형으로 여러 부의 본문 쪽(소제목 시작부터)을 만든다.
# 소제목부터 원고 순서 그대로 붓고, 그림 자리만 비켜 다음 쪽까지 이어 흐른다. 쪽 번호·러닝헤드는 실제 책 기준.
import json, math, os, random, sys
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

# ── D1 · ref_01 그림 띠 + 형광펜 문장 큰 인용 + 한 단(표준 그리드). 띠는 바깥 가장자리 — 짝수 쪽 왼쪽(D1L), 홀수 쪽 오른쪽(D1R) ──
BAND = 13                                                   # 띠 폭(mm) — 본문 상자(25~185mm)와 12mm 띄움
def d1(name, n, k, pic, cap):
    c = Ch(n)
    j = next(i for i, b in enumerate(c.body) if b.startswith('<h2') and f'<span class="hn">{k}</span>' in b)
    pull = re.sub(r'<[^>]+>', '', re.search(r'<mark>(.*?)</mark>', ''.join(c.body[j:j + 8])).group(1))   # 굵은 어절 태그만 걷음(글자 그대로)
    PQ_Y, PQ_H = 128, 24
    bx, rest = flow([box(25, 25, 160, PQ_Y - 25 - 3), box(25, PQ_Y + PQ_H + 3, 160, 272 - PQ_Y - PQ_H - 3)], c.body[j:])
    pq = (f'<div style="position:absolute;left:25mm;top:{PQ_Y}mm;width:160mm;font-size:16.5pt;line-height:1.42;font-weight:900;'
          f'letter-spacing:-.01em;word-break:keep-all">{pull}</div>')   # 위 굵은 줄 뺌(레퍼런스에 없음)
    f = F(c, j); right = f % 2 == 1                         # 홀수 쪽 = 오른쪽 쪽 → 띠도 오른쪽 가장자리
    band = img(pic, f'{"right" if right else "left"}:0;top:0;width:{BAND}mm;height:297mm;object-fit:cover')
    capd = ('' if right else
            '')
    write(SUB, name, [page(band + ''.join(bx) + pq + chrome(f, runhead_of(c)) + capd)])
    add(name, 'ref_01', c, j, f'{"오른쪽" if right else "왼쪽"} 그림 띠({BAND}mm, {"홀수" if right else "짝수"} 쪽) + 형광펜 문장 큰 인용 + 한 단(표준 그리드)', [f])
d1('D1L_ch13', 13, 3, 'd1l_martyrs.jpg', '그림 캡션 견본')
d1('D1R_ch12', 12, 4, 'd1_judgement.jpg', '그림 캡션 견본')

# ── D2 · ref_02 가운데로 굽이쳐 오르는 연기·불길, 양쪽 단이 윤곽을 따라 흐른다 (3부 17장 6번째 소제목) ──
c = Ch(17); j = 36
pg2, mask = gen_column(7, 105, 17, 7, 14, bottom_fire=True)
pg2.convert('RGB').save(f'{IMG}/d2_smoke.png')
wl = mask_widths(mask, 0, 0, 210, 25, 272, 'right', 101, pad=4)
wr = mask_widths(mask, 0, 0, 210, 25, 272, 'left', 109, pad=4)
CSS2 = ('.d2 p { font-size: 10.5pt; line-height: 1.75; text-align: left; } '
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
                             + '' + bx[0] + chL()),
                        page(bx[1] + chR())])
add('D3a_ch30', 'ref_03', c, j, '펼침면 ① 위 판화 + 아래 본문, 오른쪽 쪽으로 이어짐', [f, f + 1])

# ── 펼침면 ②⑤ 새떼 — 호이테마 석판화의 새 세 마리를 오려 크기·기울기·농도를 바꿔 흩뿌린다 ──
BIRDS = [Image.open(f'{IMG}/d3_bird{i}.png').convert('LA') for i in (1, 2, 3)]
def flock_png(name, birds):
    """birds = [(새 번호 0~2, 가운데 x mm, 가운데 y mm, 폭 mm, 기울기°, 농도 0~1, 좌우 뒤집기)] → 쪽 크기 투명 PNG."""
    S = 10; can = Image.new('LA', (210 * S, 297 * S), (0, 0))
    for i, x, y, w, rot, tone, fl in birds:
        b = BIRDS[i].transpose(Image.FLIP_LEFT_RIGHT) if fl else BIRDS[i]
        b = b.resize((int(w * S), int(w * S * b.height / b.width)), Image.LANCZOS).rotate(rot, expand=True, resample=Image.BICUBIC)
        L, A = b.split(); A = A.point(lambda v: int(v * tone))
        layer = Image.new('LA', can.size, (0, 0)); layer.paste(Image.merge('LA', (L, A)), (int(x * S - b.width / 2), int(y * S - b.height / 2)))
        can = Image.alpha_composite(can.convert('RGBA'), layer.convert('RGBA')).convert('LA')
    can.save(f'{IMG}/{name}')
    return img(name, 'left:0;top:0;width:210mm;height:297mm')
HOYTEMA = '그림 캡션 견본'

# ── D3b · ref_03 펼침면 ② 왼쪽 위 새떼 + 아래 본문, 오른쪽 위 본문 + 아래 새떼 (1부 3장 3번째 소제목) ──
c = Ch(3); j = 21
f, chL, chR = two(c, j)
bx, rest = flow([box(25, 122, 160, 150), box(25, 25, 160, 158)], c.body[j:])
left = flock_png('d3b_flockL.png', [(1, 40, 52, 30, 8, .55, 0), (0, 64, 38, 22, -6, .8, 0), (2, 86, 62, 20, 4, .45, 0), (1, 108, 44, 34, 2, 1, 0),
                                     (0, 132, 30, 18, -12, .6, 0), (2, 150, 58, 26, -4, .85, 0), (1, 176, 40, 22, 10, .5, 0), (0, 160, 86, 16, -18, .9, 0),
                                     (2, 118, 92, 14, 6, .4, 0), (1, 52, 84, 16, 14, .35, 0)])
right = flock_png('d3b_flockR.png', [(2, 176, 212, 22, -6, .9, 0), (0, 150, 238, 30, -10, 1, 0), (1, 124, 222, 18, 6, .45, 0), (2, 172, 258, 16, 2, .55, 0),
                                      (1, 96, 252, 20, -4, .35, 0), (0, 64, 214, 14, -16, .5, 0)])
write(SUB, 'D3b_ch3', [page(left + bx[0] + chL()),
                       page(right + bx[1] + '' + chR())])
add('D3b_ch3', 'ref_03', c, j, '펼침면 ② 왼쪽 위 새떼 + 아래 본문, 오른쪽 위 본문 + 아래 새떼(호이테마 석판화)', [f, f + 1])

# ── D3e · ref_03 펼침면 ⑤ 왼쪽 위 본문 + 아래 새떼, 오른쪽 위 작은 새떼 + 본문 (4부 25장 5번째 소제목) ──
c = Ch(25); j = 33
f, chL, chR = two(c, j)
bx, rest = flow([box(25, 25, 160, 150), box(25, 84, 160, 188)], c.body[j:])
left = flock_png('d3e_flockL.png', [(2, 36, 210, 26, 6, 1, 0), (1, 62, 236, 30, -4, .5, 0), (0, 92, 206, 18, -10, .8, 0), (2, 74, 262, 16, 12, .4, 0),
                                     (1, 30, 254, 18, 2, .65, 0), (0, 112, 238, 14, -20, .45, 0), (2, 128, 214, 12, 8, .3, 0)])
right = flock_png('d3e_flockR.png', [(1, 150, 42, 18, 12, .55, 0), (0, 172, 30, 14, -8, .9, 0), (2, 132, 60, 12, 4, .4, 0), (1, 176, 62, 12, 18, .7, 0)])
write(SUB, 'D3e_ch25', [page(left + bx[0] + '' + chL()),
                        page(right + bx[1] + chR())])
add('D3e_ch25', 'ref_03', c, j, '펼침면 ⑤ 왼쪽 위 본문 + 아래 새떼, 오른쪽 위 작은 새떼 + 본문(호이테마 석판화)', [f, f + 1])

# ── D3c · ref_03 펼침면 ③ 왼쪽 전면 그림 + 오른쪽 본문 (6부 42장 5번째 소제목) ──
c = Ch(42); j = 28
f, chL, chR = two(c, j)
bx, rest = flow([STD()], c.body[j:])
write(SUB, 'D3c_ch42', [page(img('d3c_ecce.jpg', 'left:0;top:0;width:210mm;height:297mm;object-fit:cover')
                             + ''),
                        page(bx[0] + chR())])
add('D3c_ch42', 'ref_03', c, j, '펼침면 ③ 왼쪽 전면 그림(쪽 번호 없음) + 오른쪽 본문', [f + 1])

# ── D3d · ref_03 펼침면 ④ 왼쪽 본문 + 아래 밀 이삭, 오른쪽 위 그림 + 본문 (2부 9장 4번째 소제목) ──
c = Ch(9); j = 32
f, chL, chR = two(c, j)
WY = 178
bx, rest = flow(around(25, 25, 160, 247, 'left', WY - 25, 40) + [box(25, 25 + 96 + 10, 160, 272 - 131)], c.body[j:])
write(SUB, 'D3d_ch9', [page(bx[0] + bx[1] + img('d3d_wheat.png', f'left:18mm;top:{WY}mm;height:86mm') + chL()),
                       page(img('d3d_gleaners.jpg', 'left:25mm;top:25mm;width:160mm;height:96mm;object-fit:cover')
                            + '' + bx[2] + chR())])
add('D3d_ch9', 'ref_03', c, j, '펼침면 ④ 왼쪽 아래 밀 이삭(쾰러 도감), 오른쪽 위 밀레 그림', [f, f + 1])

# ── D4 · ref_04 텍스트랩: 왼쪽 큰 명조 소제목 + 드롭캡, 오른쪽 위에서 늘어진 뱀 윤곽을 따라 본문 (4부 28장 4번째 소제목) ──
c = Ch(28); j = 26
f, chL, chR = two(c, j)
h = c.body[j]
hn = re.search(r'<span class="hn">(\d+)</span>', h).group(1); ht = re.sub(r'<[^>]+>', '', h.split('</span>', 1)[1])
big_h = (f'<div style="font-family:{SERIF};font-weight:800;font-size:30pt;line-height:1.18;margin:4mm 0 7mm;word-break:keep-all">'
         f'<span style="font-family:{LATIN};font-size:15pt;vertical-align:.5em;margin-right:2mm">{hn}</span>{nw(ht)}</div>')
fp = next(k for k in range(j + 1, len(c.body)) if c.body[k].startswith('<p'))
stream = [h] + c.body[j + 1:fp]                     # 꼭지는 책 전체 기본 꼴(엔진 h2) — 큰 명조 소제목(big_h) 안 씀
stream = stream + [dropcap(c.body[fp], 'float:left;font-family:' + SERIF + ';font-size:50pt;line-height:.9;font-weight:800;margin:1mm 2.5mm 0 0')] + c.body[fp + 1:]
sn = Image.open(f'{IMG}/d4_snake.png').split()[-1]
SX, SY, SW = 128, -6, 58
wsn = mask_widths(sn, SX, SY, SW, 25, 272, 'right', 185, pad=4)
CSS4 = '.d4 p { text-align: left; }'
bx, rest = flow([STD(), STD(cls='d4', pre=stairs('right', wsn))], stream, CSS4)
write(SUB, 'D4_ch28', [page(bx[0] + chL()), page(img('d4_snake.png', f'left:{SX}mm;top:{SY}mm;width:{SW}mm') + bx[1] + chR())], CSS4)
add('D4_ch28', 'ref_04', c, j, '텍스트랩 — 드롭캡 + 오른쪽 늘어진 뱀 윤곽 따라 흐름(꼭지는 기본 꼴)', [f, f + 1])

json.dump(man, open(f'{OUT}/scripts/_man_row4.json', 'w'), ensure_ascii=False, indent=1)
