# combined-drafts 공통 — 원고 블록 뽑기, 부 정보, 쪽 틀, 글상자 채우기, 렌더.
# 원본 chapters md 는 읽기만 한다. 본문·성구는 글자 그대로 옮기고 배치만 바꾼다.
# 시스템 python3(bs4·PIL) 로 돌고, 글상자 채우기(fit.py)만 weasyprint venv 파이썬으로 돈다.
import glob, html as _h, json, os, re, subprocess, sys
from bs4 import BeautifulSoup

ROOT = os.environ.get('BOOK_ROOT', 'claudedocs/예시책')            # 원고 책 폴더(환경변수 BOOK_ROOT)
BOOK_TITLE = os.environ.get('BOOK_TITLE', '책 제목')             # 러닝헤드·띠에 쓰는 책 이름(환경변수 BOOK_TITLE)
OUT = '.claude/skills/textbook-design/assets/catalog/combined-drafts'   # 공통 디자인 카탈로그(2026-10-22 이동). 원고 ROOT는 BOOK_ROOT
IMG = OUT + '/img'
HERE = os.path.dirname(os.path.abspath(__file__))
CSS = os.path.expanduser('.claude/skills/textbook-render/assets/bw/style_bw-gothic.css')
VENV = os.path.dirname(sys.executable)
WEASY = VENV + '/weasyprint'
ASSETS = ROOT + '/_흑백고딕/assets_gray/'
SERIF = "'Nanum Myeongjo', 'AppleMyungjo', serif"
LATIN = "'Bodoni 72', 'Didot', 'Georgia', serif"
HAND = "'Nanum Pen Script', 'Nanum Brush Script', cursive"
LINE = 12 * 1.8 * 0.3528                                  # 본문 한 줄 높이(mm)

# ── 원고 → 블록 (render_bw.py 와 같은 규칙: 장절 표시, 굵은 어절 나눔, 소제목 번호 칸) ──
BIBLE = ('창|출|레|민|신|수|삿|룻|삼상|삼하|왕상|왕하|대상|대하|스|느|에|욥|시|잠|전|아|사|렘|애|겔|단|호|욜|암|옵|욘|미|나|합|습|학|슥|말|'
         '마|막|눅|요|행|롬|고전|고후|갈|엡|빌|골|살전|살후|딤전|딤후|딛|몬|히|약|벧전|벧후|요일|요이|요삼|유|계')
REF = re.compile(r'(?<![가-힣A-Za-z])((?:' + BIBLE + r')\s?\d+(?::\d+(?:\s?[-~–,]\s?\d+(?::\d+)?)*|장(?:\s?\d+(?:\s?[-~–,]\s?\d+)*절)?))')

def mark_refs(text):
    out, in_yaml, in_code = [], False, False
    for i, l in enumerate(text.split('\n')):
        if l.strip() == '---' and (i == 0 or in_yaml):
            in_yaml = not in_yaml; out.append(l); continue
        if l.lstrip().startswith(('```', '~~~')):
            in_code = not in_code; out.append(l); continue
        if in_yaml or in_code or l.lstrip().startswith(('![', '<')):
            out.append(l); continue
        l = REF.sub(r'<em class="ref">\1</em>', l)
        l = re.sub(r'\(([^()]*<em class="ref">[^()]*)\)([,.?]?)', r'<span class="rw">(\1)\2</span>', l)
        out.append(l)
    return '\n'.join(out)

def chapter_path(n):
    p = [f for f in glob.glob(f'{ROOT}/chapters/{n:02d}_*.md') if not f.endswith(('.hanspell.txt', '.proof.txt'))]
    return p[0]

def blocks(n):
    md = mark_refs(open(chapter_path(n)).read())
    h = subprocess.run(['pandoc', '-f', 'markdown', '-t', 'html5', '--wrap=preserve'], input=md, capture_output=True, text=True, check=True).stdout
    h = re.sub(r'<strong>([^<]*?)</strong>', lambda m: ' '.join(f'<strong>{w}</strong>' for w in m.group(1).split(' ')) if ' ' in m.group(1) else m.group(0), h)
    h = re.sub(r'<h2([^>]*)>(\d+)\.\s+', r'<h2\1><span class="hn">\2</span>', h)
    h = h.replace('../assets/', ASSETS)
    soup = BeautifulSoup(h, 'html.parser')
    return [str(e) for e in soup.children if getattr(e, 'name', None)]

class Ch:
    """장 하나 — 제목·첫 성구·본문 블록."""
    def __init__(self, n):
        self.n = n
        B = blocks(n)
        self.all = B
        h1 = B[0][B[0].index('>') + 1:B[0].rindex('</h1>')]
        self.h1 = h1
        self.num, self.rest = h1.split(' · ', 1)                       # '제11장', '제목 … <span class="rw">(…)</span>'
        m = re.search(r'\s*<span class="rw">.*</span>\s*$', self.rest)
        self.title = self.rest[:m.start()] if m else self.rest          # 괄호 장절 뺀 제목
        self.title_ref = m.group(0).strip() if m else ''
        self.epi = B[1]
        q = verses(B[1])
        self.epi_q, self.epi_src = q['text'], q['ref']
        self.body = [b for b in B[2:] if 'partnext' not in b]           # 부 예고 쪽은 본문 흐름에서 뺀다
    def idx(self, pred):
        return next(i for i, b in enumerate(self.body) if pred(b))
    def section(self, k):
        """k번째 소제목(h2) 부터 끝까지."""
        i = self.idx(lambda b: b.startswith('<h2') and f'<span class="hn">{k}</span>' in b)
        return self.body[i:]

def verses(bq):
    """인용 blockquote → 절 목록 + 장절. 글자는 그대로(줄 단위로 나눌 뿐)."""
    inner = bq[bq.index('<p>') + 3:bq.rindex('</p>')]
    lines = inner.split('\n')
    ref = ''
    if lines and lines[-1].startswith('— '):
        ref = lines.pop()[2:]
    vs = []
    for l in lines:
        m = re.match(r'<strong>(\d+)</strong>\s?(.*)$', l)
        vs.append((m.group(1), m.group(2)) if m else (None, l))
    return dict(vs=vs, ref=ref, text='\n'.join(l for l in lines), plain=re.sub(r'<[^>]+>', '', ref))

def is_verse(b): return b.startswith('<blockquote')

# ── 부 정보 (목차.md) + 부 예고 문구(앞 부 끝 장의 partnext, 글자 그대로) ──
def parts():
    lines = open(ROOT + '/목차.md').read().splitlines()
    out = []
    for i, l in enumerate(lines):
        m = re.match(r'^## (제(\d)부) · (.+?) \((\d+~\d+)장\) — (.+?) \((\d+)장\)\s*$', l)
        if not m: continue
        chs = []
        for j in range(i + 1, len(lines)):
            if lines[j].startswith('## '): break
            c = [x.strip() for x in lines[j].strip().strip('|').split('|')]
            if lines[j].startswith('|') and c and c[0].isdigit(): chs.append((int(c[0]), c[1]))
        out.append(dict(no=m.group(1), k=int(m.group(2)), title=m.group(3), jang=m.group(4), range=m.group(5), chapters=chs, sub=''))
    for p in out:
        if p['k'] == 1: continue
        prev = out[p['k'] - 2]['chapters'][-1][0]
        t = open(chapter_path(prev)).read()
        m = re.search(r'<div class="pd-sub">(.*?)</div>', t)
        p['sub'] = m.group(1) if m else ''
    return out

# ── 쪽 틀 ──
BASE = f'''<link rel="stylesheet" href="file://{CSS}"><style>
@page {{ size: A4; margin: 0; @bottom-center {{ content: none; }} }}
html, body {{ margin: 0; padding: 0; }}
.pg {{ width: 210mm; height: 297mm; position: relative; overflow: hidden; page-break-after: always; }}
.pg:last-child {{ page-break-after: auto; }}
.folio {{ position: absolute; bottom: 12mm; left: 0; right: 0; text-align: center; font-size: 12pt; font-weight: 900; }}
.cap {{ font-size: 8pt; font-weight: 700; color: #555; line-height: 1.4; }}
h1 {{ font-size: 24pt; line-height: 1.5; margin-top: 0; }}
h1, h2, .kw {{ word-break: keep-all; }}
.box > :first-child, .box > .xf + :not(.xf) {{ margin-top: 0; }}
.nw {{ white-space: nowrap; }}
.cut {{ text-align-last: justify; }} .cont {{ margin-top: 0 !important; }}
.xf {{ margin: 0; padding: 0; }}
.inv, .inv p, .inv strong, .inv b, .inv h1, .inv h2, .inv td {{ color: #fff; }}
.inv mark {{ background: #fff; color: #000; }} .inv mark strong, .inv mark em {{ color: #000; }}
.inv blockquote {{ background: #222; border-left-color: #fff; color: #eee; }}
.inv h2 {{ border-bottom-color: #fff; }} .inv h2 .hn {{ background: #fff; color: #000; }}
.inv hr {{ border-top-color: #666; }}
.onGrey blockquote {{ background: #c9c9c9; }}
em.ref {{ border: none !important; padding: 0 !important; background: none !important; }}
</style>'''
_DC = os.path.join(HERE, 'design.css')
if os.path.exists(_DC):                                   # 러닝헤드·쪽 번호·말씀 블록 규칙을 모든 쪽에
    BASE += '<style>' + open(_DC).read() + '</style>'
HEAD = '<!doctype html><html lang="ko"><head><meta charset="utf-8">' + BASE

def page(inner, bg=''):
    st = f' style="background:{bg}"' if bg else ''
    return f'<div class="pg"{st}>{inner}</div>'

def write(sub, name, pages, extra_css=''):
    d = f'{OUT}/{sub}'; os.makedirs(d, exist_ok=True)
    html = f'{HEAD}<title>{name}</title><style>{extra_css}</style></head><body>{"".join(pages)}</body></html>'
    p = f'{d}/{name}'
    open(p + '.html', 'w').write(html)
    subprocess.run([WEASY, '-e', 'utf-8', p + '.html', p + '.pdf'], check=True, capture_output=True)
    subprocess.run(['pdftoppm', '-r', '90', '-png', p + '.pdf', p + '_pg'], check=True)
    pgs = sorted(f for f in os.listdir(d) if f.startswith(name + '_pg'))
    subprocess.run(['magick', *[f'{d}/{f}' for f in pgs], '-bordercolor', '#999', '-border', '1', '+append', p + '.png'], check=True)
    for f in pgs: os.remove(f'{d}/{f}')
    print('  ', sub, name, len(pgs), 'pages')

# ── 글상자 ──
def box(x, y, w, h, cls='', pre=''):
    return dict(x=x, y=y, w=w, h=h, cls='box ' + cls, pre=pre)
STD = lambda **k: box(25, 25, 160, 247, **k)

def excl(side, top, w, h, boxh=247):
    h = min(h, boxh - top - 0.5)
    sp = f'<div class="xf" style="float:{side};clear:{side};width:0.01mm;height:{top:.2f}mm"></div>' if top > 0 else ''
    return sp + f'<div class="xf" style="float:{side};clear:{side};width:{w:.2f}mm;height:{h:.2f}mm"></div>'

def stairs(side, widths):
    """한 줄 높이마다 side 쪽을 widths[i](mm)만큼 비운다 — 그림 윤곽을 따라 줄 길이가 바뀐다."""
    return ''.join(f'<div class="xf" style="float:{side};clear:{side};width:{w:.1f}mm;height:{LINE:.2f}mm"></div>' for w in widths)

def flow(boxes, stream, extra_css='', measure=False):
    job = f'{OUT}/_fit_job_{os.getpid()}.json'; res = f'{OUT}/_fit_out_{os.getpid()}.json'
    json.dump(dict(head=HEAD + f'<style>{extra_css}</style>', stream=stream, measure=measure,
                   boxes=[dict(w=b['w'], h=b['h'], cls=b['cls'], pre=b['pre']) for b in boxes]), open(job, 'w'), ensure_ascii=False)
    subprocess.run([VENV + '/python', '-P', HERE + '/fit.py', job, res], check=True, cwd='/tmp')
    r = json.load(open(res)); os.remove(res); os.remove(job)
    return [f'<div class="{b["cls"]}" style="position:absolute;left:{b["x"]}mm;top:{b["y"]}mm;width:{b["w"]}mm;height:{b["h"]}mm;overflow:hidden">{b["pre"]}{c}</div>'
            for b, c in zip(boxes, r['boxes'])], (r['rest'], r.get('used')) if measure else r['rest']

def around(x, y, w, h, side, top, ew, cls=''):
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

def dropcap(p, style):
    """문단 첫 글자를 큰 글자로(글자는 그대로, 감싸기만)."""
    m = re.match(r'(<p[^>]*>)(<[^>]+>)*([^<\s])', p)
    i = m.end(3)
    return p[:m.start(3)] + f'<span style="{style}">{p[m.start(3):i]}</span>' + p[i:]

def bird(x, y, s, r):
    return (f'<g transform="translate({x},{y}) rotate({r}) scale({s})"><path d="M0,0 C6,-9 14,-10 20,-2 C26,-11 36,-11 44,-4 '
            f'C36,-6 28,-3 22,4 C20,6 19,6 18,4 C13,-3 7,-3 0,0Z" fill="#000"/></g>')
def flock(lst): return ''.join(bird(*b) for b in lst)

# 실제 새 사진에서 오려 낸 새(img/bird_01~06.png — 고대비 흑백 + 그레인, 출처 sources.md). (파일, 좌우 뒤집기, 기본 회전) — 모두 머리가 오른쪽(날아가는 쪽)을 보게.
PHOTO_BIRDS = [('bird_01.png', False, 0), ('bird_02.png', True, 0), ('bird_03.png', False, 0),
               ('bird_04.png', False, 0), ('bird_05.png', False, 0), ('bird_06.png', False, -90)]
def photo_flock(lst, seed=0):
    """flock() 과 같은 좌표(595×842 쪽 pt, x·y·크기·각도)에 사진 새를 놓는다. 같은 사진도 크기·각도를 바꿔 다르게."""
    import random as _r
    from PIL import Image as _I
    rnd, out = _r.Random(seed), []
    for i, (x, y, s, r) in enumerate(lst):
        f, flip, rot = PHOTO_BIRDS[(i * 5 + seed) % len(PHOTO_BIRDS)]
        w0, h0 = _I.open(f'{IMG}/{f}').size
        big = 44 * s * 1.15 * rnd.uniform(.85, 1.2) * 210 / 595          # 긴 변(mm)
        w = big if w0 >= h0 else big * w0 / h0
        cx, cy = (x + 22 * s) * 210 / 595, (y - 3 * s) * 210 / 595
        tf = f'rotate({r + rot + rnd.uniform(-8, 8):.1f}deg)' + (' scaleX(-1)' if flip else '')
        out.append(f'<img src="{IMG}/{f}" style="position:absolute;left:{cx - w / 2:.1f}mm;top:{cy - w * h0 / w0 / 2:.1f}mm;width:{w:.1f}mm;'
                   f'margin:0;border-radius:0;max-height:none;transform:{tf}">')
    return ''.join(out)
svg = lambda g: f'<svg viewBox="0 0 595 842" style="position:absolute;left:0;top:0;width:210mm;height:297mm">{g}</svg>'
img = lambda f, st: f'<img src="{IMG}/{f}" style="position:absolute;margin:0;border-radius:0;max-height:none;{st}">'
folio = lambda n, c='#000': f'<div class="folio" style="color:{c}">{n}</div>'
abs_ = lambda x, y, w, inner, st='': f'<div style="position:absolute;left:{x}mm;top:{y}mm;width:{w}mm;{st}">{inner}</div>'

def mask_widths(alpha, ax, ay, aw, y0, ylim, side, edge, pad=3):
    """그림 알파(PIL L) 를 쪽 좌표 (ax,ay,폭 aw mm) 에 놓았을 때, y0 부터 한 줄씩 side 쪽에서 비워야 할 폭(mm).
    edge = 글상자의 그 쪽 가장자리 x(mm)."""
    ah = aw * alpha.height / alpha.width
    out, y = [], y0
    while y + LINE <= ylim:
        r0, r1 = int((y - ay) / ah * alpha.height), int((y + LINE - ay) / ah * alpha.height)
        r0, r1 = max(r0, 0), min(r1, alpha.height)
        bb = alpha.crop((0, r0, alpha.width, r1)).getbbox() if r1 > r0 else None
        if not bb: out.append(0)
        elif side == 'right': out.append(max(0.0, edge - (ax + bb[0] / alpha.width * aw) + pad))
        else: out.append(max(0.0, (ax + bb[2] / alpha.width * aw) - edge + pad))
        y += LINE
    return out

def sec_no(c, j):
    """본문 블록 j 가 몇 번째 소제목 아래인지(0 = 소제목 전 도입부)."""
    hs = [b for b in c.body[:j + 1] if b.startswith('<h2')]
    if not hs: return 0
    return int(re.search(r'<span class="hn">(\d+)</span>', hs[-1]).group(1))
def where(c, j):
    k = sec_no(c, j)
    return '본문 도입부' if k == 0 else f'본문 {k}번째 소제목'
