# board.html — 4줄(말씀 / 속표지 / 속표지 다음 장 / 본문), 줄마다 가로로 [ref 썸네일 → 그 ref로 만든 실제 쪽들].
import html, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT
REFS = {1: ('말씀', 'file://' + os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'ref', '1_quote'), ['ref_01', 'ref_02', 'ref_03', 'ref_04', 'ref_05', 'ref_06', 'ref_07']),
        2: ('속표지', 'file://' + os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'ref', '2_part-title'), ['ref_01_poster', 'ref_02_silhouette-chapter-start', 'ref_03_torn-paper', 'ref_04_bw-split']),
        3: ('속표지 다음 장', 'file://' + os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'ref', '3_after-part-title'), ['ref_01', 'ref_02', 'ref_03', 'ref_04', 'ref_05']),
        4: ('본문', 'file://' + os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'ref', '4_body'), ['ref_01', 'ref_02', 'ref_03_spreads-5-types', 'ref_04_text-wrap'])}
rows = []
for r, (name, d, refs) in REFS.items():
    man = json.load(open(f'{OUT}/scripts/_man_row{r}.json'))
    cells = []
    for ref in refs:
        key = ref[:6]
        ex = [m for m in man if m['ref'] == key]
        cells.append(f'<figure class="ref"><img src="{d}/{ref}.png" loading="lazy"><figcaption><b>{key}</b> 레퍼런스</figcaption></figure>')
        for m in sorted(ex, key=lambda m: m['part']):
            loc = f'제{m["part"]}부' + (f' · 제{m["ch"]}장' if m['ch'] else '') + f' · {m["pos"]}'
            pg = ('p.' + '–'.join(str(x) for x in m['folio'] if x)) if m.get('folio') and any(m['folio']) else ''
            cells.append(f'<figure class="ex"><a href="{m["pdf"]}"><img src="{m["file"]}" loading="lazy"></a>'
                         f'<figcaption><b>{html.escape(loc)}</b>{" · " + pg if pg else ""}<br>{html.escape(m["desc"])}</figcaption></figure>')
        cells.append('<div class="sep"></div>')
    rows.append(f'<section><h2><span>{r}</span>{name}<small>{sum(1 for _ in man)}개</small></h2><div class="strip">{"".join(cells[:-1])}</div></section>')
page = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>디자인 보드</title><style>
:root {{ --bg:#f4f4f4; --fg:#111; --mute:#666; --card:#fff; --line:#ccc; }}
body {{ margin:0; background:var(--bg); color:var(--fg); font-family:"Apple SD Gothic Neo","Noto Sans KR",sans-serif; }}
header {{ padding:20px 16px 4px; }} header h1 {{ margin:0; font-size:20px; }} header p {{ margin:6px 0 0; color:var(--mute); font-size:13px; }}
section {{ padding:12px 0 18px; border-bottom:1px solid var(--line); }}
h2 {{ margin:0 16px 10px; font-size:16px; display:flex; align-items:center; gap:8px; }}
h2 span {{ background:#111; color:#fff; padding:1px 8px; font-size:13px; }} h2 small {{ color:var(--mute); font-weight:400; font-size:12px; }}
.strip {{ display:flex; gap:14px; overflow-x:auto; padding:4px 16px 12px; align-items:flex-start; }}
figure {{ margin:0; flex:none; }}
figure img {{ display:block; height:420px; width:auto; background:var(--card); box-shadow:0 1px 4px rgba(0,0,0,.18); }}
.ref img {{ height:220px; max-width:300px; object-fit:contain; box-shadow:none; outline:3px solid #111; outline-offset:-3px; }}
figcaption {{ font-size:12px; line-height:1.5; color:var(--mute); max-width:520px; margin-top:6px; }} figcaption b {{ color:var(--fg); }}
.sep {{ flex:none; width:2px; align-self:stretch; background:#111; margin:0 6px; }}
@media (max-width:600px) {{ figure img {{ height:300px; }} .ref img {{ height:160px; }} }}
</style></head><body><header><h1>디자인 배치 보드</h1>
<p>줄마다 왼쪽 굵은 테 = 레퍼런스, 오른쪽 = 그 유형으로 만든 실제 쪽(부·장·위치·현재 교재 쪽 번호). 그림을 누르면 PDF. 배치 전체는 layout-table.md.</p></header>
{"".join(rows)}</body></html>'''
open(f'{OUT}/board.html', 'w').write(page)
print('board ok')
