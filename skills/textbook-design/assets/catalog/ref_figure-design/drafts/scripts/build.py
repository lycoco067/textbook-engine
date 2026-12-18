# 그림 배치 시안 B1~B6 — 견본 장 하나의 본문을 ref_01~06 유형으로 펼침면에 앉힌다.
# 본문 블록은 text.py 가 원본 md 에서 교재 빌드와 같은 규칙으로 뽑는다(글자 변경 없음).
# 3차(2026-10-20): 그림 자리만 피해 본문이 원고 순서대로 계속 흐른다(fit.py 가 상자마다 채움), * * * 없음,
#                  B4 찢긴 종이는 펼침면 전체를 가로로 잇는다.
# 사용: python3 -P build.py <시안 폴더>
import json, math, os, random, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from text import blocks

OUT = sys.argv[1]
IMG = OUT + '/img'
CSS = os.path.expanduser('.claude/skills/textbook-render/assets/bw/style_bw-gothic.css')
VENV = os.path.dirname(sys.executable)
WEASY = VENV + '/weasyprint'
B = [b.replace('../assets/', os.environ.get('BOOK_ROOT', 'claudedocs/예시책') + '/_흑백고딕/assets_gray/') for b in blocks()]
H1 = B[0][B[0].index('>') + 1:B[0].rindex('</h1>')]      # 장 제목 안쪽 HTML (글자 그대로)
H1_NUM, H1_REST = H1.split(' · ', 1)
EPI = B[1]
EPI_IN = EPI[EPI.index('<p>') + 3:EPI.rindex('</p>')]
EPI_Q, EPI_SRC = EPI_IN.split('\n', 1)                    # 인용 / "— 출처"
BODY = B[2:]                                             # 장 제목·첫 성구 다음부터 원고 순서
SERIF = "'Nanum Myeongjo', 'AppleMyungjo', serif"     # style="..." 안에 들어가므로 홑따옴표
HAND = "'Nanum Pen Script', 'Nanum Brush Script', cursive"

BASE = f'''<link rel="stylesheet" href="file://{CSS}"><style>
@page {{ size: A4; margin: 0; @bottom-center {{ content: none; }} }}
html, body {{ margin: 0; padding: 0; }}
.pg {{ width: 210mm; height: 297mm; position: relative; overflow: hidden; page-break-after: always; }}
.pg:last-child {{ page-break-after: auto; }}
.folio {{ position: absolute; bottom: 12mm; left: 0; right: 0; text-align: center; font-size: 12pt; font-weight: 900; }}
.cap {{ font-size: 8pt; font-weight: 700; color: #555; line-height: 1.4; }}
h1 {{ font-size: 24pt; line-height: 1.5; margin-top: 0; }}
.box > :first-child, .box > .xf + :not(.xf) {{ margin-top: 0; }}
.nw {{ white-space: nowrap; }}
.cut {{ text-align-last: justify; }} .cont {{ margin-top: 0 !important; }}
.xf {{ margin: 0; padding: 0; }}
/* 검정 면 위 글자 — 같은 규칙을 흰색으로 뒤집기만 한다 */
.inv, .inv p, .inv strong, .inv b, .inv h1, .inv h2 {{ color: #fff; }}
.inv mark {{ background: #fff; color: #000; }} .inv mark strong, .inv mark em {{ color: #000; }}
.inv blockquote {{ background: #222; border-left-color: #fff; color: #eee; }}
.inv h1 {{ border-bottom-color: #fff; }} .inv h2 {{ border-bottom-color: #fff; }} .inv h2 .hn {{ background: #fff; color: #000; }}
.inv hr {{ border-top-color: #666; }}
.onGrey blockquote {{ background: #c9c9c9; }}
em.ref {{ border: none !important; padding: 0 !important; background: none !important; }}
</style>'''
HEAD = '<!doctype html><html lang="ko"><head><meta charset="utf-8">' + BASE

def page(inner): return f'<div class="pg">{inner}</div>'
def write(name, pages, extra_css=''):
    html = f'{HEAD}<title>{name}</title><style>{extra_css}</style></head><body>{"".join(pages)}</body></html>'
    p = f'{OUT}/{name}'
    open(p + '.html', 'w').write(html)
    subprocess.run([WEASY, '-e', 'utf-8', p + '.html', p + '.pdf'], check=True, capture_output=True)
    subprocess.run(['pdftoppm', '-r', '80', '-png', p + '.pdf', p + '_pg'], check=True)
    pgs = sorted(f for f in os.listdir(OUT) if f.startswith(name + '_pg'))
    subprocess.run(['magick', *[f'{OUT}/{f}' for f in pgs], '-bordercolor', '#999', '-border', '1', '+append', p + '.png'], check=True)
    for f in pgs: os.remove(f'{OUT}/{f}')

# ── 글상자 ──
def box(x, y, w, h, cls='', pre=''):
    return dict(x=x, y=y, w=w, h=h, cls='box ' + cls, pre=pre)
def excl(side, top, w, h, boxh=247):
    """상자 안 그림 자리(상자 기준 mm) — 글이 이 자리만 비켜 간다. 상자 밖으로 넘치면 상자 자체가 안 맞으므로 자른다."""
    h = min(h, boxh - top - 0.5)
    sp = f'<div class="xf" style="float:{side};clear:{side};width:0.01mm;height:{top:.2f}mm"></div>' if top > 0 else ''
    return sp + f'<div class="xf" style="float:{side};clear:{side};width:{w:.2f}mm;height:{h:.2f}mm"></div>'
def flow(boxes, stream, extra_css=''):
    job = f'{OUT}/_fit_job.json'; res = f'{OUT}/_fit_out.json'
    json.dump(dict(head=HEAD + f'<style>{extra_css}</style>', stream=stream,
                   boxes=[dict(w=b['w'], h=b['h'], cls=b['cls'], pre=b['pre']) for b in boxes]), open(job, 'w'), ensure_ascii=False)
    subprocess.run([VENV + '/python', '-P', HERE + '/fit.py', job, res], check=True, cwd='/tmp')
    r = json.load(open(res)); os.remove(res)
    if os.environ.get('KEEPJOB'): os.replace(job, f'{OUT}/_job_{len(os.listdir(OUT))}.json')
    elif os.path.exists(job): os.remove(job)
    return [f'<div class="{b["cls"]}" style="position:absolute;left:{b["x"]}mm;top:{b["y"]}mm;width:{b["w"]}mm;height:{b["h"]}mm;overflow:hidden">{b["pre"]}{c}</div>'
            for b, c in zip(boxes, r['boxes'])], r['rest']
STD = lambda **k: box(25, 25, 160, 247, **k)
def around(x, y, w, h, side, top, ew, cls=''):
    """상자 기준 top(mm)부터 아래로 side 쪽 ew(mm)를 그림이 차지 — 위는 전폭, 아래는 좁은 단으로 이어 붓는다."""
    lo = box(x + (ew if side == 'left' else 0), y + top, w - ew, h - top, cls)
    return [box(x, y, w, top, cls), lo]

def nw(h):
    """어절 단위로만 줄을 바꾸게 태그 밖 띄어쓰기마다 nowrap 덩어리로 묶는다(글자는 그대로)."""
    out, depth = ['<span class="nw">'], 0
    for tok in re.split(r'(<[^>]+>)', h):
        if tok.startswith('<'):
            depth += -1 if tok.startswith('</') else (0 if tok.endswith('/>') else 1); out.append(tok)
        else:
            out.append(tok.replace(' ', '</span> <span class="nw">') if depth == 0 else tok)
    return ''.join(out) + '</span>'
def bird(x, y, s, r):
    return (f'<g transform="translate({x},{y}) rotate({r}) scale({s})"><path d="M0,0 C6,-9 14,-10 20,-2 C26,-11 36,-11 44,-4 '
            f'C36,-6 28,-3 22,4 C20,6 19,6 18,4 C13,-3 7,-3 0,0Z" fill="#000"/></g>')
def flock(lst): return ''.join(bird(*b) for b in lst)
svg = lambda g: f'<svg viewBox="0 0 595 842" style="position:absolute;left:0;top:0;width:210mm;height:297mm">{g}</svg>'
img = lambda f, st: f'<img src="{IMG}/{f}" style="position:absolute;margin:0;border-radius:0;max-height:none;{st}">'
folio = lambda n, c='#000': f'<div class="folio" style="color:{c}">{n}</div>'
LINE = 12 * 1.8 * 0.3528                                  # 본문 한 줄 높이(mm)

# ── B1 · ref_01 포스터형: 사진 | 세로선 | 제목 + 세로 성구 + 본문(오른쪽 단에서 이어짐) ──
PT, PB, PL, PR = 52, 222, 16, 100
LX = PR + 4
title1 = (f'<div style="margin-bottom:5mm"><div style="font-size:11pt;font-weight:900;letter-spacing:.35em">{H1_NUM}</div>'
          f'<div style="font-size:24pt;font-weight:900;line-height:1.28;margin-top:2.5mm">{nw(H1_REST)}</div>'
          f'<div style="border-top:1px solid #000;margin-top:4mm"></div></div>')
VQ = 85
vq = (f'<div style="float:left;position:relative;width:20mm;height:{VQ}mm;margin:1mm 4mm 2mm 0">'
      f'<div style="position:absolute;left:0;top:{VQ}mm;width:{VQ}mm;transform-origin:0 0;transform:rotate(-90deg);font-size:9pt;line-height:1.5;font-weight:700">'
      f'{EPI_Q}<br>{EPI_SRC}</div></div>')
bx, rest = flow([box(LX + 6, PT - 2, 196 - LX - 6, 272 - PT + 2), STD()], [title1, vq] + BODY)
b1 = page(img('b1_face.png', f'left:{PL}mm;top:{PT}mm;width:{PR - PL}mm;height:{PB - PT}mm;object-fit:cover')
          + f'<div class="cap" style="position:absolute;left:{PL}mm;top:{PB + 2.5}mm;width:{PR - PL}mm">그림 캡션 견본</div>'
          + f'<div style="position:absolute;left:{LX}mm;top:30mm;height:242mm;border-left:1px solid #000"></div>' + bx[0] + folio(96))
write('B1', [b1, page(bx[1] + folio(97))])

# ── B2 · ref_02 다섯 펼침면 — 그림 자리만 비켜 원고가 열 쪽에 걸쳐 이어진다 ──
CX, CW = 32, 146
cb = lambda y=25, h=None, pre='': box(CX, y, CW, h or 272 - y, pre=pre)
b2_pages = [[cb(116)],                                                # 1L 판화 아래
            [cb()],                                                    # 1R
            [cb(72)],                                                  # 2L 새떼 아래
            around(CX, 25, CW, 247, 'right', 186, 76),                 # 2R 아래 오른쪽 새
            around(CX, 25, CW, 247, 'right', 206, 36),                 # 3R 오른쪽 아래 잎 (3L 은 전면 그림)
            around(CX, 25, CW, 247, 'left', 170, 20),                  # 4L 왼쪽 아래 이삭
            [cb(112)],                                                 # 4R 사진 아래
            around(CX, 25, CW, 247, 'left', 214, 54),                  # 5L 왼쪽 아래 새
            [cb(pre=excl('right', 0, 42, 20))]]                        # 5R 오른쪽 위 새 (맨 위 float 는 받침이 없어 괜찮다)
bx, rest = flow([b for pg in b2_pages for b in pg], [B[0], EPI] + BODY)
it = iter(bx); pg = [''.join(next(it) for _ in p) for p in b2_pages]
write('B2-1', [page(img('b2_1_engr.jpg', 'left:52mm;top:24mm;width:106mm') + pg[0] + folio(96)), page(pg[1] + folio(97))])
write('B2-2', [page(svg(flock([(120, 150, 1.0, -6), (160, 128, .7, 8), (205, 160, 1.2, -12), (250, 120, .8, 4), (290, 150, 1.1, -4), (330, 112, .7, 10),
                               (370, 140, .9, -8), (410, 118, 1.3, 6), (448, 160, .8, -10), (230, 95, .6, 12), (350, 175, .6, -2)])) + pg[2] + folio(98)),
               page(svg(flock([(330, 640, .9, -8), (380, 615, .7, 6), (420, 660, 1.0, -4), (300, 690, .6, 10), (450, 700, .7, -12)])) + pg[3] + folio(99))])
write('B2-3', [page(img('b2_3_full.jpg', 'left:0;top:0;width:210mm;height:297mm;object-fit:cover')),
               page(pg[4] + img('b2_leaf.png', 'right:20mm;bottom:22mm;width:44mm') + folio(101))])
write('B2-4', [page(pg[5] + img('b2_wheat.png', 'left:16mm;bottom:20mm;height:78mm') + folio(102)),
               page(img('b2_4_photo.jpg', 'left:52mm;top:24mm;width:106mm') + pg[6] + folio(103))])
write('B2-5', [page(pg[7] + svg(flock([(110, 700, .7, -6), (150, 720, .5, 8), (185, 690, .8, -10), (220, 730, .5, 4)])) + folio(104)),
               page(svg(flock([(400, 80, .7, -8), (440, 110, .5, 6), (470, 70, .6, -4)])) + pg[8] + folio(105))])

# ── B3 · ref_03 장 시작: 가벼운 기울인 명조 제목 + 새떼(오른쪽 위로 넘어감), 그 아래로 본문이 이어진다 ──
epi3 = (f'<div style="text-align:center;font-family:{SERIF};font-weight:400;font-size:10pt;line-height:1.7;transform:skewX(-10deg);'
        f'color:#222;margin:0 18mm 7mm">{EPI_Q}<div style="margin-top:2mm;font-size:9pt">{EPI_SRC}</div></div>')
bx, rest = flow([box(25, 142, 160, 130), box(25, 100, 160, 172)], [epi3] + BODY)
b3 = page(svg(flock([(300, 285, 1.7, -10), (360, 240, 1.3, 8), (250, 235, 1.5, -4), (400, 300, 1.6, 14), (440, 190, 1.2, -8), (500, 140, 1.0, 6)]))
          + f'''<div style="position:absolute;left:33mm;top:92mm;width:120mm;transform:skewX(-11deg);font-family:{SERIF};font-weight:400;color:#222">
  <div style="font-size:30pt;line-height:1.2">{H1_NUM}</div>
  <div style="font-size:15pt;line-height:1.55;margin-top:2mm;width:90mm">{nw(H1_REST)}</div></div>''' + bx[0] + folio(96))
b3r = page(svg(flock([(60, 200, .9, -12), (110, 160, 1.2, 6), (170, 125, 1.0, -6), (230, 85, 1.4, 4), (290, 60, 1.0, -10), (205, 190, .8, 10)])) + bx[1] + folio(97))
write('B3', [b3, b3r])

# ── B4 · ref_04 찢어진 종이 — 펼침면 전체를 가로지르는 한 장의 연회색 종이, 검정 면 ──
W, Hh = 1240, 1754                                     # 쪽당 150dpi
def rough(p0, p1, n, amp, seed):
    rnd = random.Random(seed); pts = []; walk = 0
    for i in range(n + 1):
        t = i / n; x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t
        walk = max(-amp, min(amp, walk + rnd.gauss(0, amp * 0.35)))
        nx, ny = -(p1[1] - p0[1]), (p1[0] - p0[0]); L = math.hypot(nx, ny) or 1
        d = walk + rnd.uniform(-5, 5) + (rnd.random() < .08) * rnd.uniform(-12, 12)
        pts.append((x + nx / L * d, y + ny / L * d))
    return pts
# 펼침면 좌표(가로 0~2 = 왼쪽 쪽·오른쪽 쪽). 위 가장자리는 두 쪽을 가로로 잇고, 아래 가장자리는 오른쪽에서 띠로 가다가 접지선을 넘어 왼쪽 쪽에서 크게 흘러내린다.
top_e = [(-.02, .05), (.4, .03), (.8, .07), (1.0, .05), (1.3, .08), (1.7, .04), (2.02, .06)]
bot_e = [(2.02, .36), (1.7, .39), (1.4, .35), (1.1, .40), (.95, .45), (.82, .52), (.66, .62), (.52, .73), (.32, .80), (.14, .76), (-.02, .82)]
outline = [(x * W, y * Hh) for x, y in top_e + bot_e + [top_e[0]]]
pts = []
for j in range(len(outline) - 1):
    pts += rough(outline[j], outline[j + 1], 90, 14, 40 + j)
mask = Image.new('L', (2 * W, Hh), 0); ImageDraw.Draw(mask).polygon(pts, fill=255)
spread = Image.new('L', (2 * W, Hh), 0)
spread.paste(228, (0, 0), mask.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.2)))   # 찢긴 섬유
spread.paste(Image.effect_noise((2 * W, Hh), 10).point(lambda v: 176 + (v - 128) // 6), (0, 0), mask)    # 종이 결
spread.crop((0, 0, W, Hh)).convert('RGB').save(f'{IMG}/b4_left.png')
spread.crop((W, 0, 2 * W, Hh)).convert('RGB').save(f'{IMG}/b4_right.png')
PX = W / 210                                           # px per mm
def grey_right(y0, y1):
    """왼쪽 쪽 y0~y1(mm) 띠에서 종이가 이어지는 오른쪽 끝(mm) — 띠 안 모든 줄의 최솟값."""
    xr = 1e9
    for yy in range(int(y0 * PX), int(y1 * PX) + 1, 3):
        row = mask.crop((0, yy, W, yy + 1)); bb = row.getbbox()
        if not bb or bb[0] > 25 * PX: return 0
        # 왼쪽부터 끊기지 않고 이어지는 끝
        data = list(row.get_flattened_data()) if hasattr(row, 'get_flattened_data') else list(row.getdata()); x = int(25 * PX)
        while x < W and data[x] > 0: x += 1
        xr = min(xr, x / PX)
    return xr
LB_Y, LB_H = 30, 242
stairs, y = '', 0.0
while y + LINE < LB_H:
    xr = grey_right(LB_Y + y, LB_Y + y + LINE)
    w = 160 if xr - 5 < 25 + 35 else max(0, 185 - (xr - 5))
    stairs += f'<div class="xf" style="float:right;clear:right;width:{w:.1f}mm;height:{LINE:.2f}mm"></div>'
    y += LINE
title4 = (f'<div style="margin-bottom:5mm"><div style="font-size:34pt;font-weight:900;letter-spacing:.06em;line-height:1">{H1_NUM}</div>'
          f'<div style="font-family:{HAND};font-weight:400;font-size:24pt;line-height:1.2;margin-top:3mm">{nw(H1_REST)}</div></div>')
# 드롭캡은 float 를 쓰지 않는다 — 찢김선 계단(float)들이 먼저 쌓여 있어서 float 드롭캡은 계단 맨 아래로 밀려난다
p2 = B[2].replace('<p>요', '<p><span style="font-size:46pt;line-height:.7;font-weight:900;font-family:' + SERIF + ';vertical-align:-0.12em;margin-right:1mm">“</span>'
                  '<span style="font-size:34pt;line-height:.7;font-weight:900;vertical-align:-0.08em;margin-right:1mm">요</span>', 1)   # “ 는 장식, 요 는 본문 첫 글자
bx, rest = flow([box(25, LB_Y, 160, LB_H, 'onGrey', stairs),       # 왼쪽 쪽 — 종이 위 검정 글씨, 찢긴 선을 따라 줄이 짧아짐
                 box(25, 30, 160, 70, 'onGrey'),                    # 오른쪽 위 띠 — 종이 위 검정 글씨
                 box(25, 132, 160, 140, 'inv')],                    # 오른쪽 아래 — 검정 면 흰 글씨
                [title4, EPI, p2] + B[3:])
bgimg = lambda f: img(f, 'left:0;top:0;width:210mm;height:297mm')
write('B4', [page(bgimg('b4_left.png') + bx[0] + folio(96, '#888')), page(bgimg('b4_right.png') + bx[1] + bx[2] + folio(97, '#fff'))],
      '.box.onGrey p { text-align: left; }')

# ── B5 · ref_05 본문이 실루엣 모양대로 감싼다 + 큰 드롭캡 ──
ang = Image.open(f'{IMG}/b5_angel.png').convert('RGBA'); alpha = ang.split()[3].point(lambda v: 255 if v > 40 else 0)
AX, AY, AW = 112.0, 14.0, 84.0
AH = AW * ang.height / ang.width
floats, y = '', 25.0
while y < AY + AH and y + LINE < 25 + 247:
    r0, r1 = int((y - AY) / AH * ang.height), int((y + LINE - AY) / AH * ang.height)
    bb = alpha.crop((0, max(r0, 0), ang.width, max(min(r1, ang.height), 1))).getbbox() if r1 > 0 else None
    w = max(0.0, 185 - (AX + bb[0] / ang.width * AW) + 4) if bb else 0
    floats += f'<div class="xf" style="float:right;clear:right;width:{w:.1f}mm;height:{LINE:.2f}mm"></div>'
    y += LINE
title5 = f'<div style="font-size:30pt;font-weight:900;line-height:1.25;margin-bottom:6mm">{nw(H1)}</div>'
dc = B[2].replace('<p>요', '<p><span style="float:left;font-size:44pt;line-height:1;font-weight:900;margin:1.5mm 2.5mm 0 0">요</span>', 1)
bx, rest = flow([STD(), STD(cls='b5wrap', pre=floats)], [title5, EPI, dc] + B[3:], '.b5wrap p { text-align: left; }')
write('B5', [page(bx[0] + folio(96)),
             page(img('b5_angel.png', f'left:{AX}mm;top:{AY}mm;width:{AW}mm') + bx[1] + folio(97))], '.b5wrap p { text-align: left; }')

# ── B6 · ref_06 세로 흑/백 분할: 왼쪽 흰 면, 오른쪽 검정 면, 가운데 걸친 손 — 글은 그림 자리만 비켜 이어짐 ──
HW, HT = 150, 118
hands = lambda left: img('b6_hands.jpg', f'left:{left}mm;top:{HT}mm;width:{HW}mm')
b6l = around(25, 25, 160, 247, 'right', HT - 25 - 4, 185 - (210 - HW / 2) + 5)
b6r_ = around(25, 25, 160, 247, 'left', HT - 25 - 4, HW / 2 - 25 + 5, 'inv')
bx, rest = flow(b6l + b6r_, [B[0], EPI] + BODY)
bx = [bx[0] + bx[1], bx[2] + bx[3]]
b6 = page(hands(210 - HW / 2) + bx[0]
          + f'<div class="cap" style="position:absolute;left:{210 - HW / 2}mm;top:{HT + 139}mm">그림 캡션 견본</div>' + folio(96))
b6r = page('<div style="position:absolute;left:0;top:0;width:210mm;height:297mm;background:#000"></div>' + hands(-HW / 2) + bx[1] + folio(97, '#fff'))
write('B6', [b6, b6r])
print('ok')
