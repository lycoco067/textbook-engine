# row4 본문 ref_04 텍스트랩 예시 추가 — D4(28장 뱀)와 같은 틀: 왼쪽 큰 명조 소제목 + 드롭캡,
# 오른쪽 쪽에 실루엣을 놓고 본문 줄이 그 윤곽을 따라 길이가 바뀐다. 원고 글자는 그대로.
#   python3 row4_ref04.py   → row4_body/D4b_ch2 · D4c_ch14 · D4d_ch17 (.pdf/.png) + 묶음 ref04_예시.pdf
import os, re, subprocess, sys
from PIL import Image, ImageOps
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from templates import chrome, runhead_of
from bookpages import folio_of

SUB = 'row4_body'


def big_head(h):
    hn = re.search(r'<span class="hn">(\d+)</span>', h).group(1)
    ht = re.sub(r'<[^>]+>', '', h.split('</span>', 1)[1])
    return (f'<div style="font-family:{SERIF};font-weight:800;font-size:30pt;line-height:1.18;margin:4mm 0 7mm;word-break:keep-all">'
            f'<span style="font-family:{LATIN};font-size:15pt;vertical-align:.5em;margin-right:2mm">{hn}</span>{nw(ht)}</div>')


def spread(name, n, j, pic, x, y, w, side, mirror=False):
    """n장 j번째 블록(소제목)부터 펼침면 두 쪽. 오른쪽 쪽에 pic 을 (x,y,폭 w mm)에 놓고 side 쪽 줄을 윤곽만큼 비운다."""
    c = Ch(n)
    f = folio_of(c.body[j])[1]; f -= f % 2; hd = runhead_of(c)
    fp = next(k for k in range(j + 1, len(c.body)) if c.body[k].startswith('<p'))
    stream = [big_head(c.body[j])] + c.body[j + 1:fp] + [
        dropcap(c.body[fp], f'float:left;font-family:{SERIF};font-size:50pt;line-height:.9;font-weight:800;margin:1mm 2.5mm 0 0')] + c.body[fp + 1:]
    im = Image.open(f'{IMG}/{pic}')
    if mirror:
        im = ImageOps.mirror(im); pic = pic.replace('.png', '_m.png'); im.save(f'{IMG}/{pic}')
    edge = 185 if side == 'right' else 25
    ws = mask_widths(im.split()[-1], x, y, w, 25, 272, side, edge, pad=4)
    css = '.d4 p { text-align: left; }'
    bx, _ = flow([STD(), STD(cls='d4', pre=stairs(side, ws))], stream, css)
    write(SUB, name, [page(bx[0] + chrome(f, hd)),
                      page(img(pic, f'left:{x}mm;top:{y}mm;width:{w}mm') + bx[1] + chrome(f + 1, hd))], css)
    return f'{OUT}/{SUB}/{name}.pdf'


def hj(n, k):
    """n장 k번째 소제목의 블록 번호."""
    return next(j for j, b in enumerate(Ch(n).body) if b.startswith('<h2') and f'<span class="hn">{k}</span>' in b)


pdfs = [
    spread('D4b_ch2', 2, hj(2, 3), 'd4b_sheep.png', 14, 190, 96, 'left', mirror=True),   # 어린 양 — 왼쪽 아래에서 올라옴
    spread('D4c_ch14', 14, hj(14, 2), 'd4c_hand.png', 112, 70, 110, 'right'),            # 떡을 내미는 손 — 오른쪽 가장자리에서 들어옴
    spread('D4d_ch17', 17, hj(17, 6), 'd4d_dove.png', 120, 18, 72, 'right'),             # 성령의 비둘기 — 오른쪽 위
]
subprocess.run(['python3', '-c', 'import sys;from pypdf import PdfReader,PdfWriter;w=PdfWriter();[w.add_page(p) for f in sys.argv[2:] for p in PdfReader(f).pages];w.write(sys.argv[1])',
                f'{OUT}/{SUB}/ref04_예시.pdf', f'{OUT}/{SUB}/D4_ch28.pdf', *pdfs], check=True)
print('→', f'{OUT}/{SUB}/ref04_예시.pdf')
