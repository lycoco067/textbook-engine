# board.html — 7줄(말씀 / 속표지 / 속표지 다음 장 / 본문 / 장 번호 표기 / 앞부속 / 뒷부속). 1~5줄은 가로로 [ref 썸네일 → 그 ref로 만든 실제 쪽들],
# 6·7줄(앞부속·뒷부속, 2026-10-30)은 레퍼런스 없이 책 순서대로 쪽마다 펼침면(왼|오른쪽, 백지 포함)을 잇는다 — row6.py·row7.py 가 낸 _man_row6/7.json.
import html, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT
REFS = {1: ('말씀', '../ref_quote-design', ['ref_01', 'ref_03', 'ref_04', 'ref_05', 'ref_06', 'ref_07']),
        2: ('속표지', '../ref_속표지', ['ref_01_poster', 'ref_02_silhouette-chapter-start', 'ref_03_torn-paper', 'ref_04_bw-split', 'ref_05_물결덩어리']),
        3: ('속표지 다음 장', '../ref_속표지다음장', ['ref_02', 'ref_04']),          # ref_03(물결 덩어리)은 2026-10-22 속표지 줄 ref_05 로 옮김
        4: ('본문', '../ref_본문', ['ref_01', 'ref_03_spreads-5-types', 'ref_04_text-wrap']),
        5: ('장 번호 표기', 'row5_chapter-number', ['ref_00_현재인쇄본']),
        6: ('앞부속', None, []), 7: ('뒷부속', None, [])}
SPREAD_NOTE = {6: '견본 책 · 표지(1쪽)부터 본문 앞까지 · 홀수 쪽 = 오른쪽', 7: '견본 책 · 본문 끝 다음 오른쪽 쪽부터 책 끝까지 · 홀수 쪽 = 오른쪽'}
REFNAME = {(5, 'ref_00'): '현재 인쇄본'}           # 레퍼런스 자리를 다른 글로 부를 때
rows = []
def spread_row(r, name):
    man = json.load(open(f'{OUT}/scripts/_man_row{r}.json'))
    cells = []
    for m in man:
        pg = m['pages']
        cls = 'sp' + (' r1' if len(pg) == 1 and pg[0]['side'] == '오른쪽' else '')
        caps = ''.join(f'<span><b>{html.escape(p["name"])}</b> {p["no"]}쪽 · {html.escape(p["state"])}</span>' for p in pg)
        cells.append(f'<figure class="{cls}"><a href="{m["pdf"]}"><img src="{m["file"]}" loading="lazy"></a><figcaption>{caps}</figcaption></figure>')
    total = sum(len(m['pages']) for m in man)
    return f'<section><h2><span>{r}</span>{name}<small>{total}쪽 · {SPREAD_NOTE[r]}</small></h2><div class="strip">{"".join(cells)}</div></section>'
for r, (name, d, refs) in REFS.items():
    if not refs:
        rows.append(spread_row(r, name)); continue
    man = json.load(open(f'{OUT}/scripts/_man_row{r}.json'))
    cells = []
    shown = 0
    for ref in refs:
        key = ref[:6]
        ex = [m for m in man if m['ref'] == key]
        shown += len(ex)
        cells.append(f'<figure class="ref"><img src="{d}/{ref}.png" loading="lazy"><figcaption><b>{REFNAME.get((r, key), key)}</b> 레퍼런스</figcaption></figure>')
        for m in sorted(ex, key=lambda m: m['part']):
            loc = f'제{m["part"]}부' + (f' · 제{m["ch"]}장' if m['ch'] else '') + f' · {m["pos"]}'
            pg = ('p.' + '–'.join(str(x) for x in m['folio'] if x)) if m.get('folio') and any(m['folio']) else ''
            cells.append(f'<figure class="ex"><a href="{m["pdf"]}"><img src="{m["file"]}" loading="lazy"></a>'
                         f'<figcaption><b>{html.escape(loc)}</b>{" · " + pg if pg else ""}<br>{html.escape(m["desc"])}</figcaption></figure>')
        cells.append('<div class="sep"></div>')
    rows.append(f'<section><h2><span>{r}</span>{name}<small>{shown}개</small></h2><div class="strip">{"".join(cells[:-1])}</div></section>')
page = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>디자인 배치 보드</title><style>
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
:root {{ --h:420px; }} @media (max-width:600px) {{ :root {{ --h:300px; }} }}
.sp figcaption {{ max-width:none; display:flex; }} .sp figcaption span {{ flex:1 1 0; min-width:0; padding:0 2px; }}
.sp.r1 {{ margin-left:calc(var(--h) * .7078); }}
</style></head><body><header><h1>견본 책 — 디자인 배치 보드</h1>
<p>줄마다 왼쪽 굵은 테 = 레퍼런스, 오른쪽 = 그 유형으로 만든 실제 쪽(부·장·위치·현재 교재 쪽 번호). 그림을 누르면 PDF. 배치 전체는 layout-table.md. 6·7줄은 레퍼런스 없이 책 순서대로 쪽마다 펼침면(왼쪽|오른쪽, 백지 포함).</p></header>
{"".join(rows)}</body></html>'''
open(f'{OUT}/board.html', 'w').write(page)
print('board ok')
