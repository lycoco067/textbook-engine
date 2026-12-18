# 시안 PNG 전부를 가로 A4 한 쪽에 4개씩 묶은 검토용 PDF를 만든다. board.html 의 캡션을 그대로 쓴다.
# 사용: python3 sheet_4up.py  (DESIGN_OUT 폴더에 combined-drafts_4up.pdf 생성)
import os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, VENV
b = open(f'{OUT}/board.html').read()
items = re.findall(r'<figure class="ex"><a href="[^"]*"><img src="([^"]+)"[^>]*></a><figcaption>(.*?)</figcaption>', b)
rows = {'row1': '말씀', 'row2': '속표지', 'row3': '속표지 다음 장', 'row4': '본문'}
cells = [f'<div class="c"><div class="im"><img src="file://{OUT}/{s}"></div><div class="cap"><span class="tag">{rows[s.split("_")[0]]}</span> {c}</div></div>' for s, c in items]
pages = ''.join(f'<div class="pg">{"".join(cells[i:i+4])}</div>' for i in range(0, len(cells), 4))
css = '''@page{size:A4 landscape;margin:8mm}body{margin:0;font-family:"Pretendard","Apple SD Gothic Neo",sans-serif;font-size:7.5pt}
.pg{display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;gap:5mm;height:193mm;page-break-after:always}.pg:last-child{page-break-after:auto}
.c{display:flex;flex-direction:column;border:.4pt solid #bbb;padding:2mm;overflow:hidden}.im{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;background:#eee}
.im img{max-width:100%;max-height:84mm;object-fit:contain}.cap{padding-top:1.5mm;line-height:1.35}.tag{background:#000;color:#fff;padding:0 1.5mm;font-weight:700}'''
h = f'{OUT}/combined-drafts_4up.html'
open(h, 'w').write(f'<!doctype html><html lang="ko"><meta charset="utf-8"><style>{css}</style><body>{pages}</body></html>')
subprocess.run([f'{VENV}/weasyprint', h, f'{OUT}/combined-drafts_4up.pdf'], check=True, stderr=subprocess.DEVNULL)
print(f'{OUT}/combined-drafts_4up.pdf', len(cells), 'cells')
