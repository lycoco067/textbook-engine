# row3 속표지 다음 장 — ref_속표지다음장 01~05 유형으로 여러 부의 장 첫 쪽을 만든다.
# 장 제목·첫 성구·본문을 원고 순서 그대로 붓고, 그림 자리만 비켜 흐른다.
import json, math, os, random, sys
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from templates import chrome
from bookpages import folio_of
FO = lambda c: folio_of(c.body[0])[1]

SUB = 'row3_after-part-title'
P = {p['k']: p for p in parts()}
W, Hh = 1240, 1754; PX = W / 210
man = []
def add(name, ref, n, k, title, desc, pos='장 첫 쪽'):
    man.append(dict(row=3, ref=ref, file=f'{SUB}/{name}.png', pdf=f'{SUB}/{name}.pdf', ch=n, part=k, title=title, desc=desc, pos=pos, folio=[FO(Ch(n))]))
def epi_html(c, align='center', w='', size='9.5pt'):
    return (f'<div style="text-align:{align};font-family:{SERIF};font-size:{size};line-height:1.75;transform:skewX(-9deg);color:#222;margin:0 {w} 6mm">'
            f'{c.epi_q}<div style="margin-top:1.5mm;font-size:8.5pt;font-weight:700">— {c.epi_src}</div></div>')
FLOAT_DC = 'float:left;font-size:46pt;line-height:.92;font-weight:900;margin:1mm 2.5mm 0 0'
INLINE_DC = 'font-size:34pt;line-height:0;font-weight:900;vertical-align:-.08em;margin-right:1mm'
def first_p(c):
    return next(i for i, b in enumerate(c.body) if b.startswith('<p'))

# ── C1 · ref_01 왼쪽 가장자리를 타고 내려오는 먹 번짐 + 비둘기, 본문이 번짐 윤곽을 따라 흐른다 (1부 2장) ──
def ink_column(seed=3):
    rnd = random.Random(seed)
    acc = np.zeros((Hh, W))
    yy, xx = np.mgrid[0:Hh, 0:W]
    for i in range(260):
        y = rnd.uniform(-50, Hh + 50)
        cx = 140 + 70 * math.sin(y / 230 + 1) + 35 * math.sin(y / 83)
        r = rnd.uniform(16, 56) * (1.15 if 600 < y < 1200 else 1)
        x = cx + rnd.gauss(0, 28)
        sub = (slice(max(0, int(y - 3 * r)), min(Hh, int(y + 3 * r))), slice(max(0, int(x - 3 * r)), min(W, int(x + 3 * r))))
        d2 = ((xx[sub] - x) ** 2 + ((yy[sub] - y) * .55) ** 2) / r ** 2
        acc[sub] += rnd.uniform(.15, .55) * np.exp(-d2)
    for i in range(160):                                   # 튄 먹
        y = rnd.uniform(0, Hh); cx = 170 + 95 * math.sin(y / 230 + 1)
        x = cx + rnd.gauss(0, 110); r = rnd.uniform(1.5, 7)
        sub = (slice(max(0, int(y - 3 * r)), min(Hh, int(y + 3 * r))), slice(max(0, int(x - 3 * r)), min(W, int(x + 3 * r))))
        acc[sub] += 1.2 * (((xx[sub] - x) ** 2 + (yy[sub] - y) ** 2) < r * r)
    v = np.clip(acc, 0, 1.4) / 1.4
    tex = np.asarray(Image.effect_noise((W, Hh), 60)).astype(float) / 255
    dark = np.clip(v * (0.75 + 0.5 * tex), 0, 1)
    pg = Image.fromarray((255 - dark * 235).astype('uint8')).filter(ImageFilter.GaussianBlur(1.2))
    mask = Image.fromarray(((dark > .12) * 255).astype('uint8')).filter(ImageFilter.MaxFilter(9))
    return pg, mask

c = Ch(2)
pg, mask = ink_column()
dove = Image.open(f'{IMG}/c1_dove.png'); DX, DY, DW = 6, 150, 50
dpx = dove.resize((int(DW * PX), int(DW * PX * dove.height / dove.width)))
pg.paste(Image.new('L', dpx.size, 0), (int(DX * PX), int(DY * PX)), dpx.split()[1])
mask.paste(255, (int(DX * PX), int(DY * PX)), dpx.split()[1].point(lambda v: 255 if v > 30 else 0).filter(ImageFilter.MaxFilter(15)))
pg.convert('RGB').save(f'{IMG}/c1_inkpage.png')
BY = 90
ws = mask_widths(mask, 0, 0, 210, BY, 272, 'left', 25, pad=4)
head = (f'<div style="position:absolute;left:85mm;top:26mm;width:100mm;text-align:right">'
        f'<div style="font-family:{SERIF};font-size:22pt;letter-spacing:.3em;color:#333">{c.num}</div>'
        f'<div style="font-family:{SERIF};font-size:13pt;line-height:1.6;transform:skewX(-10deg);margin-top:3mm;color:#333;word-break:keep-all">{nw(c.title)}</div>'
        f'<div style="font-family:{SERIF};font-size:9pt;line-height:1.7;margin-top:6mm;color:#333;transform:skewX(-9deg)">{c.epi_q}<br>— {c.epi_src}</div></div>')
body = [dropcap(c.body[0], INLINE_DC)] + c.body[1:]
bx, rest = flow([box(25, BY, 160, 272 - BY, 'c1', stairs('left', ws))], body, '.c1 p { text-align: left; } .c1 > p:first-of-type { padding-top: 3.5mm; } .c1 blockquote { background: none; border: none; padding: 0; margin-left: 0; } .c1 blockquote p { font-weight: 800; }')
write(SUB, 'C1_ch2', [page(img('c1_inkpage.png', 'left:0;top:0;width:210mm;height:297mm') + head + bx[0] + chrome(FO(c)))], '.c1 p { text-align: left; } .c1 > p:first-of-type { padding-top: 3.5mm; } .c1 blockquote { background: none; border: none; padding: 0; margin-left: 0; } .c1 blockquote p { font-weight: 800; }')
add('C1_ch2', 'ref_01', 2, 1, c.title, '먹 번짐 + 비둘기 선화(PSF), 오른쪽 정렬 제목, 번짐 윤곽 따라 흐르는 본문')

# ── C2 · ref_02 판화 소품 아래 가운데 제목 + 드롭캡 (5부 34장) ──
c = Ch(34)
head = (f'<div style="text-align:center;margin-bottom:5mm"><div style="font-size:10pt;font-weight:900;letter-spacing:.45em">{c.num}</div>'
        f'<div style="font-size:21pt;font-weight:900;line-height:1.35;margin:2mm 8mm 0;word-break:keep-all">{nw(c.title)}</div>'
        f'<div style="font-size:9pt;font-weight:700;margin-top:1.5mm">{c.title_ref}</div></div>' + epi_html(c, w='14mm'))
fp = first_p(c)
body = [head] + c.body[:fp] + [dropcap(c.body[fp], FLOAT_DC)] + c.body[fp + 1:]
bx, rest = flow([box(25, 92, 160, 180)], body)
write(SUB, 'C2_ch34', [page(img('c2_vine.png', 'left:76mm;top:22mm;width:58mm;height:66mm;object-fit:contain') + bx[0] + chrome(FO(c)))])
add('C2_ch34', 'ref_02', 34, 5, c.title, '쾰러 도감 포도나무 판화 소품 + 가운데 제목 + 드롭캡')

# ── C3 · ref_03 큰 기울인 제목 + 물결 덩어리 속 판화, 본문이 덩어리 가장자리를 따라 (4부 26장) ──
c = Ch(26)
blobs = [(30, 150, 46), (78, 196, 34), (32, 238, 44), (96, 262, 30), (10, 290, 30)]   # (cx, cy, r) mm
alpha = Image.new('L', (W, Hh), 0); dr = ImageDraw.Draw(alpha)
for cx, cy, r in blobs: dr.ellipse([(cx - r) * PX, (cy - r) * PX, (cx + r) * PX, (cy + r) * PX], fill=255)
for cx, cy, r in blobs[1:]:                                 # 덩어리 사이 흰 물결 띠
    dr.arc([(cx - r) * PX, (cy - r) * PX, (cx + r) * PX, (cy + r) * PX], 150, 330, fill=0, width=int(2.4 * PX))
laz = Image.open(f'{IMG}/c3_lazarus.jpg').convert('L')
lw = int(125 * PX); laz = laz.resize((lw, int(lw * laz.height / laz.width)))
canvas = Image.new('L', (W, Hh), 255); canvas.paste(laz, (int(-8 * PX), int(98 * PX)))
out = Image.merge('LA', (canvas, alpha)); out.save(f'{IMG}/c3_blobpage.png')
BY = 102
ws = mask_widths(alpha.filter(ImageFilter.MaxFilter(3)), 0, 0, 210, BY, 272, 'left', 25, pad=5)
head = (f'<div style="position:absolute;left:25mm;top:30mm;width:62mm;font-family:{SERIF};font-size:9pt;line-height:1.7;transform:skewX(-9deg)">'
        f'{c.epi_q}<div style="font-weight:700;margin-top:1.5mm">— {c.epi_src}</div></div>'
        f'<div style="position:absolute;left:84mm;top:24mm;width:101mm;text-align:right">'
        f'<div style="font-family:{SERIF};font-size:11pt;font-weight:800">{c.num} <span style="font-size:9pt">{c.title_ref}</span></div>'
        f'<div style="font-size:27pt;font-weight:900;line-height:1.12;transform:skewX(-10deg);margin-top:2mm;letter-spacing:-.02em;word-break:keep-all">{nw(c.title)}</div></div>')
body = [dropcap(c.body[0], INLINE_DC)] + c.body[1:]
bx, rest = flow([box(25, BY, 160, 272 - BY, 'c3', stairs('left', ws))], body, '.c3 p { text-align: left; } .c3 > p:first-of-type { padding-top: 3.5mm; } .c3 blockquote { background: none; border: none; padding: 0; margin-left: 0; } .c3 blockquote p { font-weight: 800; }')
write(SUB, 'C3_ch26', [page(img('c3_blobpage.png', 'left:0;top:0;width:210mm;height:297mm') + head + bx[0]
                            + '<div class="cap" style="position:absolute;left:150mm;top:278mm">렘브란트, 「나사로를 살리심」(1632경)</div>' + chrome(FO(c)))], '.c3 p { text-align: left; } .c3 > p:first-of-type { padding-top: 3.5mm; } .c3 blockquote { background: none; border: none; padding: 0; margin-left: 0; } .c3 blockquote p { font-weight: 800; }')
add('C3_ch26', 'ref_03', 26, 4, c.title, '큰 기울인 제목 + 물결 덩어리 속 렘브란트 동판화, 덩어리 따라 흐르는 본문')

# ── C4 · ref_04 왼쪽 부 표시(회색 띠·세로줄), 오른쪽 검정 꼬리표 장 번호 + 검정 띠 소제목 + 드롭캡 (3부 14장) ──
c = Ch(14); p = P[3]
left = ('<div style="position:absolute;left:0;top:0;width:210mm;height:297mm;background:#3b3b3b"></div>'
        '<div style="position:absolute;left:150mm;top:0;width:60mm;height:297mm;background:#2a2a2a"></div>'
        '<div style="position:absolute;left:22mm;top:0;width:1.6mm;height:297mm;background:#e6e6e6"></div>'
        '<div style="position:absolute;left:0;top:132mm;width:210mm;height:20mm;background:#cfcfcf"></div>'
        f'<div style="position:absolute;left:32mm;top:100mm;color:#ddd;font-size:15pt;font-weight:300;letter-spacing:.2em">{p["no"]}</div>'
        f'<div style="position:absolute;left:32mm;top:108mm;color:#eee;font-size:40pt;font-weight:900;line-height:1">{p["k"]:02d}</div>'
        f'<div style="position:absolute;left:32mm;top:136.5mm;width:170mm;font-size:17pt;font-weight:900;color:#111;white-space:nowrap">{p["title"]}</div>'
        f'<div style="position:absolute;left:32mm;top:160mm;width:110mm;color:#ccc;font-size:9pt;line-height:1.9;font-weight:500;word-break:keep-all">{p["sub"]}</div>')
head = (f'<div style="display:inline-block;background:#000;color:#fff;font-size:10pt;font-weight:300;letter-spacing:.25em;padding:1.2mm 4mm;border-radius:0 2mm 2mm 0">{c.num}</div>'
        f'<div style="font-size:21pt;font-weight:900;line-height:1.3;margin:3mm 0 6mm;word-break:keep-all">{nw(c.title)} <span style="font-size:11pt">{c.title_ref}</span></div>'
        + epi_html(c, w='16mm'))
fp = first_p(c)
body = [head] + c.body[:fp] + [dropcap(c.body[fp], FLOAT_DC)] + c.body[fp + 1:]
CSS4 = '.c4 h2 { background:#000; color:#fff; border:none; padding:1.2mm 3mm; font-size:12pt; } .c4 h2 .hn { background:#fff; color:#000; }'
bx, rest = flow([box(25, 30, 160, 242, 'c4')], body, CSS4)
write(SUB, 'C4_ch14', [page(left), page(bx[0] + chrome(FO(c)))], CSS4)
add('C4_ch14', 'ref_04', 14, 3, c.title, '왼쪽 부 표시(띠·세로줄), 오른쪽 검정 꼬리표 장 번호 + 검정 띠 소제목', '장 첫 쪽 펼침면(왼쪽 = row2 속표지와 택1)')

# ── C5 · ref_05 왼쪽 위 검정 반쪽 + 경계의 부 이름 상자, 오른쪽 "40|" 숫자형 제목 + 굵은 짧은 막대 (6부 40장) ──
c = Ch(40); p = P[6]
swash = ('<svg viewBox="0 0 200 40" style="position:absolute;left:75mm;top:176mm;width:60mm">'
         '<path d="M10,22 C40,2 70,40 100,20 C130,0 160,36 190,18" fill="none" stroke="#000" stroke-width="3.2" stroke-linecap="round"/>'
         '<path d="M40,28 C70,40 120,6 160,26" fill="none" stroke="#000" stroke-width="1.2"/></svg>')
left = ('<div style="position:absolute;left:0;top:0;width:210mm;height:150mm;background:#111"></div>'
        f'<div style="position:absolute;left:55mm;top:138mm;width:100mm;text-align:center"><span style="display:inline-block;background:#fff;border:1.2pt solid #000;'
        f'outline:1pt solid #000;outline-offset:1.2mm;padding:2.5mm 7mm;font-family:{SERIF};font-weight:800;font-size:20pt">{p["no"]}</span></div>'
        f'<div style="position:absolute;left:40mm;top:196mm;width:130mm;text-align:center;font-family:{SERIF};font-size:13pt;font-weight:800;word-break:keep-all">{p["title"]}</div>'
        f'<div style="position:absolute;left:40mm;top:208mm;width:130mm;text-align:center;font-size:9pt;font-weight:700">{p["range"]}</div>' + swash)
num = re.sub(r'\D', '', c.num)
head = (f'<div style="display:flex;align-items:flex-start;gap:3mm"><div style="font-family:{LATIN};font-weight:700;font-size:44pt;line-height:.9">{num}</div>'
        f'<div style="border-left:1.6pt solid #000;height:15mm;margin-top:1mm"></div>'
        f'<div style="font-family:{SERIF};font-weight:800;font-size:19pt;line-height:1.3;padding-top:1mm;word-break:keep-all">{nw(c.title)}</div></div>'
        '<div style="width:18mm;height:2.6mm;background:#111;margin:4mm 0 6mm"></div>'
        f'<div style="font-family:{SERIF};font-size:9.5pt;line-height:1.75;transform:skewX(-9deg);margin:0 10mm 1mm">{c.epi_q}</div>'
        f'<div style="text-align:right;font-size:9pt;font-weight:900;margin:0 0 6mm">{c.epi_src}</div>')
fp = first_p(c)
body = [head] + c.body[:fp] + [dropcap(c.body[fp], FLOAT_DC)] + c.body[fp + 1:]
bx, rest = flow([box(25, 30, 160, 242)], body)
write(SUB, 'C5_ch40', [page(left), page(bx[0] + chrome(FO(c)))])
add('C5_ch40', 'ref_05', 40, 6, c.title, '왼쪽 위 검정 반쪽 + 경계 부 이름 상자, 오른쪽 "40|" 숫자형 제목', '장 첫 쪽 펼침면(왼쪽 = row2 속표지와 택1)')

json.dump(sorted(man, key=lambda m: m['ref']), open(f'{OUT}/scripts/_man_row3.json', 'w'), ensure_ascii=False, indent=1)
