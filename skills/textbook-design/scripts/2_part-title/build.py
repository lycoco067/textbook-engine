# row2 속표지 — ref_속표지 01~04 유형으로 부 속표지 6개(제1부~제6부)를 만든다.
# 글: 목차.md 의 부 제목·범위·장 제목, 앞 부 끝 장의 부 예고 문구(pd-sub), 그 부 첫 장의 첫 성구 — 모두 글자 그대로.
import json, math, os, random, sys
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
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

def torn_page(name, poly, seed):
    """검정 쪽 위 찢긴 연회색 종이(poly 는 쪽 비율 좌표)."""
    outline = [(x * W, y * Hh) for x, y in poly + [poly[0]]]
    pts = []
    for j in range(len(outline) - 1):
        pts += rough(outline[j], outline[j + 1], 80, 13, seed + j)
    mask = Image.new('L', (W, Hh), 0); ImageDraw.Draw(mask).polygon(pts, fill=255)
    pg = Image.new('L', (W, Hh), 0)
    pg.paste(226, (0, 0), mask.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.2)))
    pg.paste(Image.effect_noise((W, Hh), 10).point(lambda v: 178 + (v - 128) // 6), (0, 0), mask)
    pg.convert('RGB').save(f'{IMG}/{name}')
    return name, mask

def chlist(p, sep='<br>'):
    return sep.join(f'제{n}장 {t}' for n, t in p['chapters'])

def first_epi(p):
    c = Ch(p['chapters'][0][0]); return c.epi_q, c.epi_src

man = []
def add(name, ref, k, desc):
    man.append(dict(row=2, ref=ref, file=f'{SUB}/{name}.png', pdf=f'{SUB}/{name}.pdf', ch=None, part=k, title=P[k]['title'], desc=desc,
                    pos=f'부 속표지 — 제{P[k]["chapters"][0][0]}장 앞', folio=[]))

# ── ref_01 포스터형: 그레인 바탕, 하프톤 얼굴 | 세로선 | 큰 제목 + 세로 장 목록 + 아래 성구 ──
def poster(k, pic, cap, name):
    p = P[k]; q, src = first_epi(p)
    bg = grain_bg(f'p{k}_bg.png', seed=k)
    PL, PT, PR, PB = 16, 58, 101, 212
    LX = 106
    vh = 120                                           # 세로 글 길이(mm)
    vert = (f'<div style="position:absolute;left:{LX + 6}mm;top:{PT + 52 + vh}mm;width:{vh}mm;transform-origin:0 0;transform:rotate(-90deg);'
            f'font-size:8.6pt;line-height:1.55;font-weight:700;word-break:keep-all">{chlist(p)}</div>')
    title = (f'<div style="position:absolute;left:{LX + 6}mm;top:{PT - 2}mm;width:{196 - LX - 6}mm">'
             f'<div style="font-size:10pt;font-weight:900;letter-spacing:.4em">{p["no"]}</div>'
             f'<div style="font-family:{SERIF};font-weight:800;font-size:31pt;line-height:1.12;margin-top:2mm;word-break:keep-all">{nw(p["title"])}</div>'
             f'<div style="display:flex;align-items:flex-end;gap:2mm;margin-top:2.5mm"><i style="flex:1;border-top:1px solid #000"></i>'
             f'<span style="font-size:7.5pt;font-weight:700;white-space:nowrap">{p["range"]}</span></div></div>')
    big = (f'<div style="position:absolute;left:{LX + 6 + 32}mm;top:{PT + 60}mm;width:{196 - LX - 38}mm;font-size:9pt;line-height:1.75;font-weight:500;word-break:keep-all">'
           f'{p["sub"]}</div>' if p['sub'] else '')
    jang = (f'<div style="position:absolute;left:{LX + 6}mm;top:{PT + 186}mm;font-family:{SERIF};font-weight:800;font-size:15pt;letter-spacing:.06em">'
            f'{p["jang"]}<span style="font-size:10pt">장</span> · {len(p["chapters"])}<span style="font-size:10pt">편</span></div>')
    capq = (f'<div style="position:absolute;left:{PL}mm;top:{PB + 3}mm;width:{PR - PL}mm;text-align:center;font-size:8pt;line-height:1.55;font-weight:700">'
            f'{q}<div style="font-family:{SERIF};font-size:8.5pt;margin-top:1mm">— {src}</div><div class="cap" style="margin-top:2mm">{cap}</div></div>')
    pg = page(img(bg, 'left:0;top:0;width:210mm;height:297mm') + img(pic, f'left:{PL}mm;top:{PT}mm;width:{PR - PL}mm;height:{PB - PT}mm;object-fit:cover')
              + f'<div style="position:absolute;left:{LX}mm;top:30mm;height:240mm;border-left:1px solid #000"></div>'
              + title + vert + big + jang + capq)
    write(SUB, name, [pg])

poster(1, 'p1_christ.png', '렘브란트, 「그리스도의 얼굴」(1648경, 필라델피아 미술관) 부분', 'P1_part1_poster'); add('P1_part1_poster', 'ref_01', 1, '포스터형 — 하프톤 얼굴 + 세로선 + 세로 장 목록')
poster(4, 'p4_blind.png', '엘 그레코, 「소경을 고치시는 그리스도」(1570경, 메트로폴리탄) 부분', 'P4_part4_poster'); add('P4_part4_poster', 'ref_01', 4, '포스터형 — 고침받는 소경과 주님의 손')

# ── ref_02 실루엣 장 시작: 펼침면, 새떼가 접지선을 넘어 날아간다 ──
def silhouette(k, flL, flR, name, title_y=150):
    p = P[k]
    left = (svg(flock(flL)) + f'''<div style="position:absolute;left:34mm;top:{title_y}mm;width:120mm;transform:skewX(-10deg);font-family:{SERIF};font-weight:400;color:#222">
  <div style="font-size:30pt;line-height:1.2">{p["no"]}</div>
  <div style="font-size:15pt;line-height:1.55;margin-top:2mm;width:92mm;word-break:keep-all">{nw(p["title"])}</div></div>''')
    txt = p['sub'] or chlist(p, ' · ')
    right = (svg(flock(flR)) + f'''<div style="position:absolute;left:52mm;top:{title_y + 6}mm;width:106mm;text-align:center;font-family:{SERIF};
  font-size:9.5pt;line-height:1.85;color:#222;transform:skewX(-8deg);word-break:keep-all">{txt}
  <div style="margin-top:3mm;font-size:8.5pt">— {p["range"]}</div></div>''')
    write(SUB, name, [page(left), page(right)])

silhouette(2, [(150, 360, 1.4, -8), (215, 330, 1.0, 6), (280, 352, 1.6, -12), (340, 312, 1.1, 4), (400, 345, 1.3, -6), (255, 290, .8, 10)],
           [(120, 300, 1.1, -10), (190, 270, 1.4, 6), (250, 240, 1.0, -4), (320, 220, 1.5, 10), (380, 170, 1.0, -8), (440, 150, 1.3, 4), (470, 110, .9, -6)],
           'P2_part2_silhouette')
add('P2_part2_silhouette', 'ref_02', 2, '실루엣 장 시작 — 새떼가 접지선을 넘어 오른쪽 위로')
silhouette(5, [(90, 640, .8, -6), (140, 600, 1.1, 8), (200, 560, .9, -10), (260, 515, 1.3, 4), (330, 470, 1.0, -8), (400, 430, 1.4, 6), (470, 380, 1.1, -4), (540, 340, 1.5, 10)],
           [(20, 300, 1.2, -6), (90, 260, 1.0, 8), (150, 215, 1.4, -10), (220, 170, .9, 4), (300, 140, 1.2, -8), (360, 95, .8, 6)],
           'P5_part5_silhouette', title_y=120)
add('P5_part5_silhouette', 'ref_02', 5, '실루엣 장 시작 — 아래에서 위로 오르는 새떼')

# ── ref_03 찢어진 종이: 왼쪽 쪽은 세로로 찢긴 큰 종이, 오른쪽 쪽은 위 띠 종이 + 검정 면 흰 글씨 ──
def torn(k, name):
    p = P[k]
    lf, lmask = torn_page(f'p{k}_tornL.png', [(-.02, -.02), (.62, -.02), (.66, .18), (.55, .34), (.70, .52), (.58, .70), (.66, .86), (.52, 1.02), (-.02, 1.02)], 11 * k)
    rf, rmask = torn_page(f'p{k}_tornR.png', [(-.02, .04), (.5, .07), (1.02, .03), (1.02, .30), (.75, .33), (.5, .28), (.25, .34), (-.02, .31)], 17 * k)
    lst = f'<div style="font-size:9.5pt;line-height:2.05;font-weight:800;color:#111;word-break:keep-all">{chlist(p)}</div>'
    left = (img(lf, 'left:0;top:0;width:210mm;height:297mm')
                + abs_(22, 70, 92, f'<div style="font-size:10pt;font-weight:900;letter-spacing:.35em;margin-bottom:5mm">{p["range"]}</div>' + lst))
    right = page(img(rf, 'left:0;top:0;width:210mm;height:297mm')
                 + abs_(30, 34, 150, f'<div style="font-size:34pt;font-weight:900;letter-spacing:.06em;line-height:1;transform:rotate(-4deg)">{p["no"]}</div>'
                        f'<div style="font-family:{HAND};font-size:27pt;line-height:1.2;margin:3mm 0 0 18mm;transform:rotate(-4deg);word-break:keep-all">{nw(p["title"])}</div>')
                 + abs_(30, 128, 150, f'<p style="color:#fff;font-size:12pt;line-height:2;text-align:justify;word-break:keep-all">'
                        f'<span style="font-family:{SERIF};font-size:46pt;line-height:.7;font-weight:900;vertical-align:-.15em;margin-right:2mm">“</span>{p["sub"]}</p>'
                        f'<div style="color:#aaa;font-size:9pt;font-weight:700;margin-top:6mm;letter-spacing:.1em">{p["jang"]}장 · {len(p["chapters"])}편</div>'),
                 bg='#000')
    write(SUB, name, [page(left, bg='#000'), right])

torn(3, 'P3_part3_torn'); add('P3_part3_torn', 'ref_03', 3, '찢어진 종이 — 왼쪽 세로 찢김(장 목록), 오른쪽 위 띠 + 검정 면 예고문')

# ── ref_04 흑백 분할: 왼쪽 흰 면 바로, 오른쪽 검정 면 거꾸로, 가운데 걸친 기도하는 손 ──
def split(k, name):
    p = P[k]
    arrow = '<span style="font-family:Georgia,serif;margin-right:2mm">⟶</span>'
    lst = ''.join(f'<div style="margin-bottom:1.6mm">{arrow}제{n}장 {t}</div>' for n, t in p['chapters'])
    left = abs_(20, 34, 58, f'''<div style="font-size:9pt;letter-spacing:.3em;font-weight:700">{p["no"]}</div>
  <div style="font-family:{SERIF};font-weight:800;font-size:21pt;line-height:1.3;margin-top:3mm;word-break:keep-all;text-align:right">{nw(p["title"])}</div>
  <div style="border-top:1px dashed #000;margin:3mm 0 2mm"></div>
  <div style="font-family:{SERIF};font-size:10pt;text-align:right">{p["range"]}<br>{p["jang"]}장</div>
  <div style="font-size:8.3pt;line-height:1.55;font-weight:700;margin-top:10mm;word-break:keep-all">{lst}</div>''')
    right = (f'<div style="position:absolute;left:114mm;top:26mm;width:78mm;transform:rotate(180deg);transform-origin:50% 50%;color:#fff">'
             f'<div style="font-size:9pt;letter-spacing:.3em;font-weight:700">{p["no"]}</div>'
             f'<div style="font-family:{SERIF};font-weight:800;font-size:17pt;line-height:1.3;margin-top:2mm;word-break:keep-all">{nw(p["title"])}</div>'
             f'<div style="border-top:1px dashed #fff;margin:3mm 0"></div>'
             f'<div style="font-size:9pt;line-height:1.8;font-weight:500;word-break:keep-all">{p["sub"]}</div></div>')
    head = lambda c, rot: (f'<div style="position:absolute;{"left:114mm;width:78mm;text-align:left" if rot else "left:20mm;width:78mm"};{"bottom" if rot else "top"}:12mm;font-size:8pt;font-weight:900;letter-spacing:.3em;'
                           f'color:{c};{"transform:rotate(180deg)" if rot else ""}">{BOOK_TITLE}</div>')
    hw = 104
    pg = page('<div style="position:absolute;left:105mm;top:0;width:105mm;height:297mm;background:#000"></div>'
              + img('p6_hands.png', f'left:80mm;top:126mm;width:{hw}mm')
              + left + right + head('#000', False) + head('#fff', True)
              + f'<div class="cap" style="position:absolute;left:20mm;top:268mm">알브레히트 뒤러, 「기도하는 손」(1508, 알베르티나)</div>')
    write(SUB, name, [pg])

split(6, 'P6_part6_split'); add('P6_part6_split', 'ref_04', 6, '흑백 분할 — 가운데 걸친 기도하는 손, 검정 면 글은 거꾸로')

man.sort(key=lambda m: m['part'])
json.dump(man, open(f'{OUT}/scripts/_man_row2.json', 'w'), ensure_ascii=False, indent=1)
