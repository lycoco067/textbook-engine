# row2 속표지 — ref_속표지 01~04 유형으로 부 속표지 6개(제1부~제6부)를 만든다.
# 글: 목차.md 의 부 제목·범위·장 제목, 앞 부 끝 장의 부 예고 문구(pd-sub), 그 부 첫 장의 첫 성구 — 모두 글자 그대로.
import json, math, os, random, re, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

SUB = 'row2_part-title'
P = {p['k']: p for p in parts()}
W, Hh = 1240, 1754                                      # 쪽당 150dpi
PX = W / 210

def grain_bg(name, base=226, amp=14, seed=1):
    random.seed(seed)
    n = Image.effect_noise((W, Hh), 40).point(lambda v: max(0, min(255, base + (v - 128) * amp // 64)))
    n.convert('RGB').save(f'{IMG}/{name}')
    return name

def rough(p0, p1, n, amp, seed):
    rnd = random.Random(seed); pts = []; walk = 0
    for i in range(n + 1):
        t = i / n; x = p0[0] + (p1[0] - p0[0]) * t; y = p0[1] + (p1[1] - p0[1]) * t
        walk = max(-amp, min(amp, walk + rnd.gauss(0, amp * 0.35)))
        nx, ny = -(p1[1] - p0[1]), (p1[0] - p0[0]); L = math.hypot(nx, ny) or 1
        d = walk + rnd.uniform(-5, 5) + (rnd.random() < .08) * rnd.uniform(-12, 12)
        pts.append((x + nx / L * d, y + ny / L * d))
    return pts

def torn_spread(name, polys, seed):
    """검정 펼침면 위 찢긴 연회색 종이 한 장(polys 는 펼침면 비율 좌표, x 0~2) — 접지선에서 두 쪽으로 가른다."""
    SW = W * 2
    mask = Image.new('L', (SW, Hh), 0); dr = ImageDraw.Draw(mask)
    for i, poly in enumerate(polys):
        outline = [(x * W, y * Hh) for x, y in poly + [poly[0]]]
        pts = []
        for j in range(len(outline) - 1):
            pts += rough(outline[j], outline[j + 1], 80, 13, seed + 100 * i + j)
        dr.polygon(pts, fill=255)
    pg = Image.new('L', (SW, Hh), 0)
    pg.paste(226, (0, 0), mask.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.2)))
    pg.paste(Image.effect_noise((SW, Hh), 10).point(lambda v: 178 + (v - 128) // 6), (0, 0), mask)
    pg = pg.convert('RGB')
    pg.crop((0, 0, W, Hh)).save(f'{IMG}/{name}L.png'); pg.crop((W, 0, SW, Hh)).save(f'{IMG}/{name}R.png')
    return f'{name}L.png', f'{name}R.png'

def chlist(p, sep='<br>'):
    return sep.join(f'제{n}장 {t}' for n, t in p['chapters'])

def first_epi(p):
    c = Ch(p['chapters'][0][0]); return c.epi_q, c.epi_src

man = []
def add(name, ref, k, desc):
    man.append(dict(row=2, ref=ref, file=f'{SUB}/{name}.png', pdf=f'{SUB}/{name}.pdf', ch=None, part=k, title=P[k]['title'], desc=desc,
                    pos=f'부 속표지 — 제{P[k]["chapters"][0][0]}장 앞', folio=[]))

# ── ref_01 포스터형: 그레인 바탕, 하프톤 얼굴 | 세로선 | 큰 제목 + 아래 성구 ──
def opening(p):
    """속표지 여는 글 — 부 부제·예고문, 없으면 그 부 첫 장 첫 단락의 첫 세 문장(글자 그대로)."""
    if p['sub']: return p['sub']
    c = Ch(p['chapters'][0][0]); fp = next(b for b in c.body if b.startswith('<p'))
    return ' '.join(re.split(r'(?<=[.?!])\s+', fp[fp.index('>') + 1:fp.rindex('</p>')])[:3])

def poster(k, pic, cap, name):
    """ref_01 포스터형 — 왼쪽 그림 + 그 아래 그림 이름 한 줄 | 세로선 | 제N부 · 제목 · 구분선 · 그 바로 아래 성구 · 그 아래 여는 글.
    여는 글 = 부 부제·예고문(p['sub']), 없으면 그 부 첫 장 첫 단락의 첫 세 문장 그대로. 장·편 수, 인용 범위 표기는 넣지 않는다."""
    p = P[k]; q, src = first_epi(p)
    bg = grain_bg(f'p{k}_bg.png', seed=k)
    PL, PT, PR, PB = 16, 58, 101, 212
    LX = 106
    col = (f'<div style="position:absolute;left:{LX + 6}mm;top:{PT - 2}mm;width:{196 - LX - 6}mm">'
           f'<div style="font-size:10pt;font-weight:900;letter-spacing:.4em">{p["no"]}</div>'
           f'<div style="font-family:{SERIF};font-weight:800;font-size:31pt;line-height:1.12;margin-top:2mm;word-break:keep-all">{nw(p["title"])}</div>'
           f'<div style="border-top:1px solid #000;margin-top:2.5mm"></div>'
           f'<div style="margin-top:5mm;font-size:9.5pt;line-height:1.7;font-weight:700;word-break:keep-all">{q}'
           f'<div style="font-family:{SERIF};font-size:9pt;margin-top:1.5mm">— {src}</div></div>'
           f'<div style="margin:14mm 0 0 32mm;font-size:9pt;line-height:1.75;font-weight:500;word-break:keep-all">{opening(p)}</div></div>')
    capl = f'<div class="cap" style="position:absolute;left:{PL}mm;top:{PB + 3}mm;width:{PR - PL}mm;text-align:center">{cap}</div>'
    pg = page(img(bg, 'left:0;top:0;width:210mm;height:297mm') + img(pic, f'left:{PL}mm;top:{PT}mm;width:{PR - PL}mm;height:{PB - PT}mm;object-fit:cover')
              + f'<div style="position:absolute;left:{LX}mm;top:30mm;height:240mm;border-left:1px solid #000"></div>'
              + col + capl)
    write(SUB, name, [pg])

poster(1, 'p1_christ.png', '그림 캡션 견본', 'P1_part1_poster'); add('P1_part1_poster', 'ref_01', 1, '포스터형 — 하프톤 얼굴 + 세로선, 그림 아래 그림 이름 · 구분선 아래 성구와 여는 글')
poster(4, 'p4_blind.png', '그림 캡션 견본', 'P4_part4_poster'); add('P4_part4_poster', 'ref_01', 4, '포스터형 — 인물과 손 그림, 그림 아래 그림 이름 · 구분선 아래 성구와 여는 글')

# ── ref_02 실루엣 장 시작: 펼침면, 새떼가 접지선을 넘어 날아간다 ──
def silhouette(k, flL, flR, name, title_y=150):
    p = P[k]
    left = (photo_flock(flL, k) + f'''<div style="position:absolute;left:34mm;top:{title_y}mm;width:120mm;transform:skewX(-10deg);font-family:{SERIF};font-weight:400;color:#222">
  <div style="font-size:30pt;line-height:1.2">{p["no"]}</div>
  <div style="font-size:15pt;line-height:1.55;margin-top:2mm;width:92mm;word-break:keep-all">{nw(p["title"])}</div></div>''')
    txt = p['sub'] or chlist(p, ' · ')
    right = (photo_flock(flR, k + 3) + f'''<div style="position:absolute;left:52mm;top:{title_y + 6}mm;width:106mm;text-align:center;font-family:{SERIF};
  font-size:9.5pt;line-height:1.85;color:#222;transform:skewX(-8deg);word-break:keep-all">{txt}
  <div style="margin-top:3mm;font-size:8.5pt">— {p["range"]}</div></div>''')
    write(SUB, name, [page(left), page(right)])

silhouette(2, [(150, 360, 1.4, -8), (215, 330, 1.0, 6), (280, 352, 1.6, -12), (340, 312, 1.1, 4), (400, 345, 1.3, -6), (255, 290, .8, 10)],
           [(120, 300, 1.1, -10), (190, 270, 1.4, 6), (250, 240, 1.0, -4), (320, 220, 1.5, 10), (380, 170, 1.0, -8), (440, 150, 1.3, 4), (470, 110, .9, -6)],
           'P2_part2_silhouette')
add('P2_part2_silhouette', 'ref_02', 2, '실루엣 장 시작 — 사진에서 오려 낸 새떼(고대비 흑백 + 그레인)가 접지선을 넘어 오른쪽 위로')
silhouette(5, [(90, 640, .8, -6), (140, 600, 1.1, 8), (200, 560, .9, -10), (260, 515, 1.3, 4), (330, 470, 1.0, -8), (400, 430, 1.4, 6), (470, 380, 1.1, -4), (540, 340, 1.5, 10)],
           [(20, 300, 1.2, -6), (90, 260, 1.0, 8), (150, 215, 1.4, -10), (220, 170, .9, 4), (300, 140, 1.2, -8), (360, 95, .8, 6)],
           'P5_part5_silhouette', title_y=120)
add('P5_part5_silhouette', 'ref_02', 5, '실루엣 장 시작 — 사진에서 오려 낸 새떼(고대비 흑백 + 그레인)가 아래에서 위로')

# ── ref_03 찢어진 종이: 왼쪽 세로로 찢긴 큰 종이가 접지선을 건너 오른쪽 위 띠로 이어진다 + 검정 면 흰 글씨 ──
def torn(k, name):
    """ref_03 찢어진 종이 — 레퍼런스 그대로. 왼쪽 쪽 = 찢긴 회색 종이 + 검정 면(글 없음).
    오른쪽 쪽 = 위 찢긴 회색 띠 안 "제N부" 큰 제목만, 검정 면 = 큰 따옴표 + 흰 글씨 여는 글 한 단락. 두 쪽 종이는 접지선에서 이어진다."""
    p = P[k]
    # 레퍼런스 그대로: 종이 한 장 — 왼쪽 쪽은 바깥 세로 찢김(위 넓게 → 아래 좁게) + 접지선 아래쪽에서 아래로 내려가는 찢김,
    # 오른쪽 쪽은 맨 위 가장자리부터 회색, 찢긴 가장자리는 아래쪽 가로 한 줄(접지선 쪽 깊게 → 바깥 쪽 얕게). 점 = 펼침면 비율(x 0~2).
    lf, rf = torn_spread(f'p{k}_torn', [[
        (.34, -.03), (2.03, -.03), (2.03, .27), (1.82, .30), (1.62, .29), (1.42, .36), (1.22, .40), (1.05, .45), (.97, .52),
        (.86, .64), (.74, .76), (.62, .86), (.52, .95), (.47, 1.03), (.09, 1.03), (.12, .86), (.10, .74), (.18, .60), (.26, .47),
        (.24, .36), (.31, .22), (.30, .10)]], 11 * k)
    left = img(lf, 'left:0;top:0;width:210mm;height:297mm')
    right = page(img(rf, 'left:0;top:0;width:210mm;height:297mm')
                 + abs_(52, 44, 130, f'<div style="font-size:38pt;font-weight:900;letter-spacing:.06em;line-height:1;transform:rotate(-4deg)">{p["no"]}</div>')
                 + abs_(30, 150, 150, f'<p style="color:#fff;font-size:12pt;line-height:2;text-align:justify;word-break:keep-all">'
                        f'<span style="float:left;font-family:{SERIF};font-size:46pt;line-height:.9;font-weight:900;margin:0 3mm 0 0">“</span>{opening(p)}</p>'),
                 bg='#000')
    write(SUB, name, [page(left, bg='#000'), right])

torn(3, 'P3_part3_torn'); add('P3_part3_torn', 'ref_03', 3, '찢어진 종이 — 왼쪽 찢긴 종이(글 없음)에서 접지선 건너 오른쪽 위 띠(제N부)로 이어짐 + 검정 면 따옴표·여는 글')

# ── ref_04 흑백 분할 (레퍼런스 그대로): 왼쪽 흰 면 위 = 부 번호·부 제목·점선·여는 글, 오른쪽 검정 면 아래 = 장 목록(흰 글씨, 화살표·구분 줄 없이 장 하나 한 줄),
#    흑백 경계 가운데에 기도하는 손, 위·아래 가운데 책 이름(경계에서 흑/백으로 갈림, 뒤집지 않음) ──
def fit_pt(lines, width_mm, start=9.0, font='/System/Library/Fonts/AppleSDGothicNeo.ttc', idx=6):
    """가장 긴 줄이 width_mm 안에 들어가는 글자 크기(pt)."""
    from PIL import ImageFont
    pt = start
    while pt > 5:
        f = ImageFont.truetype(font, int(pt * 10), index=idx)
        if max(f.getlength(l) for l in lines) / 10 * 0.3528 <= width_mm: return pt
        pt -= 0.1
    return pt
def split_label(text, y, side):
    st = f'position:absolute;{side}:{y}mm;width:105mm;height:6mm;overflow:hidden'
    inner = lambda c, ml: f'<div style="width:210mm;margin-left:{ml}mm;text-align:center;font-size:8pt;font-weight:900;letter-spacing:.3em;color:{c}">{text}</div>'
    return f'<div style="{st};left:0">{inner("#000", 0)}</div><div style="{st};left:105mm">{inner("#fff", -105)}</div>'
def split(k, name):
    p = P[k]
    chs = [f'제{n}장 {t}' for n, t in p['chapters']]
    LW = 88; pt = fit_pt(chs, LW)
    white = abs_(22, 26, 70, f'''<div style="font-size:9pt;letter-spacing:.3em;font-weight:700">{p["no"]}</div>
  <div style="font-family:{SERIF};font-weight:800;font-size:22pt;line-height:1.3;margin-top:3mm;word-break:keep-all;text-align:right">{nw(p["title"])}</div>
  <div style="border-top:1px dashed #000;margin:3mm 0 3mm"></div>
  <div style="font-size:8.5pt;line-height:1.75;font-weight:500;word-break:keep-all;width:52mm">{opening(p)}</div>''')
    lst = ''.join(f'<div style="white-space:nowrap">{l}</div>' for l in chs)
    black = abs_(112, 222, LW, f'<div style="color:#fff;font-size:{pt:.1f}pt;line-height:1.95;font-weight:700">{lst}</div>')
    hw = 92
    pg = page('<div style="position:absolute;left:105mm;top:0;width:105mm;height:297mm;background:#000"></div>'
              + img('p6_hands.png', f'left:{105 - hw * .43:.1f}mm;top:84mm;width:{hw}mm')   # 손 그림 무게중심(가로 43%)을 흑백 경계에
              + white + black + split_label(BOOK_TITLE, 9, 'top') + split_label(BOOK_TITLE, 9, 'bottom'))
    write(SUB, name, [pg])

# ── ref_05 물결 덩어리 (옛 속표지 다음 장 C3): 오른쪽 위 "제N부 · 부 제목" 한 줄 + 여는 글 두 문장, 왼쪽 아래 물결 덩어리 속 판화(쪽 아래 끝까지) ──
def wave(k, pic, name):
    p = P[k]
    blobs = [(30, 128, 46), (80, 176, 36), (30, 222, 46), (98, 250, 32), (40, 296, 42)]   # (cx, cy, r) mm — 마지막은 쪽 아래로 넘어감
    alpha = Image.new('L', (W, Hh), 0); dr = ImageDraw.Draw(alpha)
    for cx, cy, r in blobs: dr.ellipse([(cx - r) * PX, (cy - r) * PX, (cx + r) * PX, (cy + r) * PX], fill=255)
    for cx, cy, r in blobs[1:]:                                 # 덩어리 사이 흰 물결 띠
        dr.arc([(cx - r) * PX, (cy - r) * PX, (cx + r) * PX, (cy + r) * PX], 150, 330, fill=0, width=int(2.4 * PX))
    src = Image.open(f'{IMG}/{pic}').convert('L')
    bw, bh = int(140 * PX), int((297 - 78) * PX)                # 덩어리 전체(x 0~140, y 78~297)를 그림이 덮게 — 가운데서 안 끊김
    s = max(bw / src.width, bh / src.height); src = src.resize((int(src.width * s), int(src.height * s)))
    src = src.crop(((src.width - bw) // 2, 0, (src.width - bw) // 2 + bw, bh))
    canvas = Image.new('L', (W, Hh), 255); canvas.paste(src, (0, int(78 * PX)))
    Image.merge('LA', (canvas, alpha)).save(f'{IMG}/p{k}_wave.png')
    op = ' '.join(re.split(r'(?<=[.?!])\s+', opening(p))[:2])
    head = (f'<div style="position:absolute;right:25mm;top:32mm;white-space:nowrap;font-family:{SERIF};font-weight:800;font-size:22pt;'
            f'transform:skewX(-10deg);letter-spacing:-.02em">{p["no"]} · {p["title"]}</div>'
            f'<div style="position:absolute;left:100mm;top:58mm;width:85mm;font-size:9.5pt;line-height:1.85;font-weight:500;word-break:keep-all">{op}</div>')
    write(SUB, name, [page(img(f'p{k}_wave.png', 'left:0;top:0;width:210mm;height:297mm') + head)])

split(6, 'P6_part6_split'); add('P6_part6_split', 'ref_04', 6, '흑백 분할 — 흰 면 위 부 제목·여는 글, 경계 가운데 기도하는 손, 검정 면 아래 장 목록')
wave(4, 'c3_lazarus.jpg', 'P7_part4_wave'); add('P7_part4_wave', 'ref_05', 4, '물결 덩어리 — 제N부 · 부 제목 한 줄 + 여는 글 두 문장, 물결 덩어리 속 렘브란트 동판화(쪽 아래 끝까지)')

mf = f'{OUT}/scripts/_man_row2.json'
man.sort(key=lambda m: m['part'])
json.dump(man, open(mf, 'w'), ensure_ascii=False, indent=1)
