# row5 장 번호 표기 — 본문 쪽에서 지금 몇 장인지 보여 주는 표시(T1 회색 탭 확정, 2026-10-22). 같은 원고(12장 108–109쪽)를 짝수/홀수 펼침면으로 붓는다.
# 탭은 바깥 가장자리 — 짝수 쪽 왼쪽, 홀수 쪽 오른쪽. 값은 지금 인쇄본 tabs.css 그대로(폭 8mm, 높이 37.2mm, 제N부 = 위에서 N번째 칸, #ccc).
# 레퍼런스 칸 = 지금 인쇄본(흑백고딕 통합 PDF)의 같은 쪽 캡처.
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from templates import chrome, runhead_of
from bookpages import folio_of, PDF

SUB = 'row5_chapter-number'
PART = {n: k for k, rng in enumerate([(1, 5), (6, 13), (14, 21), (22, 29), (30, 39), (40, 48)], 1) for n in range(rng[0], rng[1] + 1)}
N, J = 12, 18                                              # 12장 블록 18 = 108쪽 첫 블록
c = Ch(N); f = folio_of(c.body[J])[1]; f -= f % 2          # 왼쪽(짝수) 쪽부터
k = PART[N]; TAB_W, TAB_H = 8, 37.2; TAB_Y = 25 + 2 + (k - 1) * 41.2
RH = runhead_of(c); NUM = re.search(r'\d+', c.num).group(0)
bx, _ = flow([STD(), STD()], c.body[J:])

def tab(fo, bg, fg):
    side = 'right' if fo % 2 else 'left'
    return (f'<div style="position:absolute;{side}:0;top:{TAB_Y:.1f}mm;width:{TAB_W}mm;height:{TAB_H}mm;background:{bg};'
            f'display:flex;align-items:center;justify-content:center;font-size:12pt;font-weight:900;line-height:1;color:{fg}">{NUM}</div>')

def rh_big(fo):
    """러닝헤드 안 장 번호 — 바깥쪽 끝에 큰 숫자, 나머지는 지금 러닝헤드 글 그대로."""
    big = f'<span style="font-size:16pt;font-weight:900;letter-spacing:0;color:#000;line-height:1">{NUM}</span>'
    odd = fo % 2 == 1
    txt = RH if odd else BOOK_TITLE
    inner = (f'{txt}<span style="margin-left:3mm">{big}</span>' if odd else f'<span style="margin-right:3mm">{big}</span>{txt}')
    return f'<div class="rh{" odd" if odd else ""}" style="top:8.5mm">{inner}</div>' + f'<div class="folio">{fo}</div>'

def folio_ch(fo):
    """쪽 번호는 가운데 그대로, 바깥쪽 옆에 작은 장 번호(러닝헤드와 같은 글자)."""
    odd = fo % 2 == 1
    lab = (f'<span style="position:absolute;{"left" if odd else "right"}:100%;{"margin-left" if odd else "margin-right"}:3mm;'
           f'bottom:.15em;white-space:nowrap;font-size:8pt;font-weight:700;letter-spacing:.12em;color:#444">{c.num}</span>')
    rh = chrome(fo, RH).split('<div class="folio"')[0]
    return rh + f'<div class="folio"><span style="position:relative">{fo}{lab}</span></div>'

KINDS = [  # (파일명, 쪽 꾸밈, 설명)
    ('T1_ch12_gray', lambda fo: tab(fo, '#ccc', '#000') + chrome(fo, RH), '확정 — 회색 세로 탭 + 장 번호(지금 인쇄본 기준), 짝수 쪽 왼쪽·홀수 쪽 오른쪽 바깥 가장자리'),
]
# 2026-10-22 T1(회색 탭) 확정 — T2 검정 탭 · T3 러닝헤드 큰 숫자 · T4 쪽 번호 옆 장 번호는 보드에서 뺐다(파일은 row5_chapter-number/ 에 남김, rh_big·folio_ch 함수도 남김).
#   ('T2_ch12_black', lambda fo: tab(fo, '#000', '#fff') + chrome(fo, RH), '검정 탭 + 흰 숫자, 바깥 가장자리'),
#   ('T3_ch12_runhead', rh_big, '러닝헤드 안 장 번호 — 바깥쪽 끝 큰 숫자, 탭 없음'),
#   ('T4_ch12_folio', folio_ch, '쪽 번호 옆 작은 장 번호(바깥쪽), 탭 없음'),
os.makedirs(f'{OUT}/{SUB}', exist_ok=True)
man = []
for name, deco, desc in KINDS:
    write(SUB, name, [page(bx[0] + deco(f)), page(bx[1] + deco(f + 1))])
    man.append(dict(row=5, ref='ref_00', file=f'{SUB}/{name}.png', pdf=f'{SUB}/{name}.pdf', ch=N, part=k, title=c.title,
                    desc=desc, pos=where(c, J), folio=[f, f + 1]))

# 레퍼런스 = 지금 인쇄본 같은 펼침면(본문 1쪽 = PDF 7쪽)
ref = f'{OUT}/{SUB}/ref_00_현재인쇄본'
subprocess.run(['pdftoppm', '-r', '60', '-png', '-f', str(f + 6), '-l', str(f + 7), PDF, ref + '_pg'], check=True)
pgs = sorted(x for x in os.listdir(f'{OUT}/{SUB}') if x.startswith('ref_00_현재인쇄본_pg'))
subprocess.run(['magick', *[f'{OUT}/{SUB}/{x}' for x in pgs], '-bordercolor', '#999', '-border', '1', '+append', ref + '.png'], check=True)
for x in pgs: os.remove(f'{OUT}/{SUB}/{x}')
json.dump(man, open(f'{OUT}/scripts/_man_row5.json', 'w'), ensure_ascii=False, indent=1)
print('row5 ok', f, f + 1)
