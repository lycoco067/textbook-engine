"""요청 모음 보드: 사용자가 사진·말로 준 요청을 고치기 전에 기재만 한다(2026-12-07 사용자 「지금부터 보드만 만들거야 아직 수정은 하지말고, 요청사항만 기재해」).
사용: python3 request_board.py <책>
입력: <책>/교정_비교/검수보드/요청_건.json  [{번호, 사용자번호, 장, 원문, 사진글, 찾을글, 표시, 반영안, 참고, 상태}]
산출: <책>/교정_비교/검수보드/요청_모음.html + 요청/rN.png (최신 흑백 PDF에서 그 자리, 빨간 상자 = 요청 대상)
"""
import html, json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageDraw

BOOK = sys.argv[1].rstrip('/')
PDF = os.environ.get('PDF') or sorted(__import__('glob').glob(f'{BOOK}/_흑백고딕/*_흑백고딕_통합.pdf'))[0]   # 최신 흑백 통합본
BD = f'{BOOK}/교정_비교/검수보드'
DPI = 110; K = DPI / 72; RED = (220, 30, 30)
ns = lambda s: re.sub(r'[^0-9A-Za-z가-힣]', '', s or '')

raw = subprocess.run(['pdftotext', '-bbox-layout', PDF, '-'], capture_output=True, text=True).stdout
pages = []
for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', raw, re.S):
    ws = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in
          re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', pm.group(3))]
    flat, idx = '', []
    for i, w in enumerate(ws):
        t = ns(w[4]); flat += t; idx += [i] * len(t)
    pages.append({'H': float(pm.group(2)), 'ws': ws, 'flat': flat, 'idx': idx})


def locate(full, mark):
    key, mk = ns(full), ns(mark)
    for p, pg in enumerate(pages):
        pos = pg['flat'].find(key)
        if pos < 0: continue
        off = pg['flat'][pos:pos + len(key)].find(mk) if mk else -1
        ctx = sorted(set(pg['idx'][pos:pos + len(key)]))
        wi = sorted(set(pg['idx'][pos + off:pos + off + len(mk)])) if off >= 0 else ctx
        return p, wi, ctx
    return None


items = json.load(open(f'{BD}/요청_건.json', encoding='utf-8'))
body = ''
with tempfile.TemporaryDirectory() as tmp:
    for it in items:
        img, pn = '', '못 찾음'
        hit = locate(it['찾을글'], it.get('표시', ''))
        if hit:
            p, wi, ctx = hit; pg = pages[p]; pn = f'최신 PDF {p + 1}쪽'
            subprocess.run(['pdftoppm', '-f', str(p + 1), '-l', str(p + 1), '-r', str(DPI), '-png', '-singlefile', PDF, f'{tmp}/p'], check=True)
            im = Image.open(f'{tmp}/p.png').convert('RGB'); d = ImageDraw.Draw(im)
            lines = {}
            for i in wi: lines.setdefault(round(pg['ws'][i][3]), []).append(pg['ws'][i])
            for ln in lines.values():
                d.rectangle([min(w[0] for w in ln) * K - 3, min(w[1] for w in ln) * K - 3, max(w[2] for w in ln) * K + 3, max(w[3] for w in ln) * K + 3], outline=RED, width=3)
            cw = [pg['ws'][i] for i in ctx]
            y0 = max(0, min(w[1] for w in cw) - 60); y1 = min(pg['H'], max(w[3] for w in cw) + 60)
            name = f"요청/r{it['번호']}.png"
            im.crop((0, int(y0 * K), im.width, int(y1 * K))).save(f'{BD}/{name}', optimize=True)
            img = f'<img src="{name}" alt="">'
        row = lambda k, v: f'<tr><th>{k}</th><td>{html.escape(v)}</td></tr>' if v else ''
        body += (f'<section><h2>{it["번호"]}/{len(items)} <span class=u>사용자 {html.escape(it.get("사용자번호", ""))}</span> <span class=s>{html.escape(it.get("상태", "대기"))}</span></h2>'
                 f'<p class=q>{html.escape(it["원문"])}</p><div class=c><div>{img}<p class=pn>{it["장"]}장 · {pn} · 빨간 상자 = 요청 대상</p></div>'
                 f'<div><table>{row("사진 속 글", it.get("사진글", ""))}{row("지금 원고", it.get("찾을글", ""))}{row("반영하면", it.get("반영안", ""))}{row("참고", it.get("참고", ""))}</table></div></div></section>')
css = ('body{font-family:Pretendard,sans-serif;margin:16px;background:#fff;color:#111}h1{font-size:20px;margin:0 0 4px}section{border:1px solid #ccc;padding:12px;margin:0 0 16px}'
       'h2{margin:0 0 4px;font-size:16px}.u{color:#555;font-weight:400;font-size:13px}.s{color:#b00;font-size:13px;margin-left:6px}.q{font-size:15px;font-weight:700;margin:0 0 8px}'
       '.c{display:flex;gap:14px;align-items:flex-start}.c>div{flex:1;min-width:0}img{width:100%;display:block;border:1px solid #ddd}.pn{color:#666;font-size:13px;margin:4px 0 0}'
       'table{border-collapse:collapse;width:100%;font-size:14px}th{text-align:left;white-space:nowrap;color:#555;padding:4px 8px 4px 0;vertical-align:top}td{padding:4px 0;border-bottom:1px solid #eee}'
       '@media(max-width:700px){.c{flex-direction:column}}')
open(f'{BD}/요청_모음.html', 'w', encoding='utf-8').write(
    f'<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>종말론 요청 모음</title><style>{css}</style>'
    f'<h1>종말론 요청 모음 {len(items)}건 · 아직 안 고침</h1><p>왼쪽 최신 흑백 PDF 그 자리 · 오른쪽 요청 내용</p>{body}')
print('요청', len(items))
