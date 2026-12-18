"""손교정 사진 → 3칸(사진 | 교정 전 | 교정 후) 가로 A4 비교 PDF.

사용: python3 -I handcorr_board.py <parts_glob> <photos_dir> <out.pdf>
  parts_glob : 판독 결과 JSON들 (예: '교정_비교/parts/chunk_*.json')
               [{"no","photo","page","chapter","items":[{"before","after","q"?}]}]
  photos_dir : 원본 사진 폴더. 가로로 찍힌 사진은 왼쪽으로 90도 세운 사본을 <out 폴더>/img/에 만든다.
빠진 말 = 분홍 취소선, 들어온 말 = 노랑 형광펜, q = 빨간 [판독 확인]. 글이 길면 글자 크기를 줄여 사진 1장 = 1쪽을 지킨다.
"""
import json, sys, difflib, html, re, glob, os, subprocess
from PIL import Image

src, photos, out = sys.argv[1], sys.argv[2], sys.argv[3]
outdir = os.path.dirname(os.path.abspath(out))
pages = [x for f in sorted(glob.glob(src)) for x in json.load(open(f))]
total = len(pages)
os.makedirs(f'{outdir}/img', exist_ok=True)
for x in pages:
    p = os.path.join(photos, x['photo'])
    im = Image.open(p)
    if im.width > im.height:  # 옆으로 찍힌 사진: 페이지 아래쪽이 왼쪽에 온다
        r = f'{outdir}/img/{x["photo"]}'
        if not os.path.exists(r):
            im.rotate(90, expand=True).save(r, quality=90)
        p = r
    x['img'] = 'file://' + os.path.abspath(p)

def toks(s): return re.findall(r'\s+|[^\s]+', s)
def md(s): return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
def mark(a, b):
    A, B = toks(a), toks(b); L = []; R = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        x = ''.join(A[i1:i2]); y = ''.join(B[j1:j2])
        if op == 'equal': L.append(x); R.append(y)
        else:
            if x.strip(): L.append('\x01' + x + '\x02')
            if y.strip(): R.append('\x03' + y + '\x04')
    f = lambda t: md(html.escape(''.join(t))).replace('\x01', '<del>').replace('\x02', '</del>').replace('\x03', '<mark>').replace('\x04', '</mark>')
    return f(L), f(R)

css = """@page{size:A4 landscape;margin:14mm 14mm 12mm}
body{font-family:'Pretendard','Apple SD Gothic Neo';line-height:1.75;color:#111}
.pg{page-break-after:always}
h2{font-size:11pt;margin:0 0 6mm;border-bottom:1px solid #999;padding-bottom:2mm}
.cols{display:flex}.col{width:33.3%;padding:0 5mm}.col+.col{border-left:1.5px solid #333}
.ph img{width:100%;max-height:170mm;object-fit:contain}
.lab{font-weight:700;font-size:10pt;margin-bottom:3mm}
p{margin:0 0 4mm}del{background:#ffc4d6;text-decoration:line-through}mark{background:#fff27a}
.q{color:#b00;font-size:9pt}"""
h = ['<html><head><meta charset=utf-8><style>' + css + '</style></head><body>']
for pg in pages:
    n = max(sum(len(i['before']) for i in pg['items']), sum(len(i['after']) + len(i.get('q', '')) + 20 for i in pg['items']))
    fs = 9.5 if n <= 640 else round(9.5 * (640 / n) ** 0.5, 2)
    h.append(f'<div class=pg style="font-size:{fs}pt;line-height:{1.75 if fs == 9.5 else 1.6}"><h2>책 {pg["page"]}쪽 · {pg["chapter"]} · 사진 {pg.get("no", pg["photo"])}/{total}</h2><div class=cols>')
    L = []; R = []
    for it in pg['items']:
        l, r = mark(it['before'], it['after']); L.append(f'<p>{l}</p>')
        R.append(f'<p>{r}' + (f' <span class=q>[판독 확인: {html.escape(it["q"])}]</span>' if it.get('q') else '') + '</p>')
    if not L: L = ['<p class=q>손교정 없음</p>']; R = L
    h.append(f'<div class="col ph"><div class=lab>교정 사진</div><img src="{pg["img"]}"></div><div class=col><div class=lab>교정 전</div>' + ''.join(L) + '</div><div class=col><div class=lab>교정 후</div>' + ''.join(R) + '</div></div></div>')
hp = out[:-4] + '.html'
open(hp, 'w').write(''.join(h) + '</body></html>')
subprocess.run(['weasyprint', hp, out], check=True, stderr=subprocess.DEVNULL)
print(out, total)
