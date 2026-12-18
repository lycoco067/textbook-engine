# 앞부속(row6)·뒷부속(row7) 공통 — 책 순서대로 쪽(왼쪽·오른쪽·백지)을 펼침면으로 이어 붙인다.
# 있는 쪽은 그 책 실물 PDF/HTML 그대로, 없는 쪽은 자리 표시(제목만)·백지. 새 디자인을 만들지 않는다.
# 쪽 번호는 그 줄 첫 쪽을 1로 센다: 홀수 = 오른쪽, 짝수 = 왼쪽. 헤드리스(weasyprint → pdftoppm)로만 렌더.
import json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, WEASY

BOOK = os.environ.get('FB_BOOK_ROOT', 'claudedocs/예시책')   # 앞뒤부속을 가져올 책 폴더(환경변수 FB_BOOK_ROOT)
LMS = 'claudedocs'
SRC_COVER_TOC = BOOK + '/_흑백고딕/' + os.path.basename(BOOK) + '_교재_흑백고딕_통합.pdf'    # 표지 p1, 목차 p5·p6
SRC_PREFACE = LMS + '/common-preface/preface.pdf'                       # 소개(약력) p1, 머리말 p2·p3 (2026-10-23판)
SRC_EPILOGUE = LMS + '/common-backmatter/epilogue.pdf'                      # 맺음말 p1, 뒷장 p2
SRC_BACK_HTML = BOOK + '/뒷부속.html'                             # 이 책이 옮겨 온 강의(컬러본 뒷부속)
TMP = os.path.dirname(os.path.abspath(__file__)) + '/_fb_tmp'

# 새로 그리는 쪽의 글꼴·제목 꼴은 실물 common-preface.html / frontmatter.html / common-backmatter CSS 에서 그대로 옮겼다(흑백).
FRONT_CSS = '''@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;600;700;900&display=swap');
@page { size:A4; margin:25mm; }
html,body { margin:0; padding:0; }
body { font-family:"Noto Serif KR","Apple SD Gothic Neo",serif; color:#111; font-size:11pt; line-height:1.9; word-break:keep-all; }
.head-en { font-size:8.5pt; letter-spacing:.28em; color:#444; font-weight:700; }
h2.head { font-size:20pt; font-weight:700; letter-spacing:.1em; margin:0 0 .2em; }
.headrule { border-top:1.5px solid #222; margin:.5em 0 1.6em; }
.half { display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; height:240mm; }
.half .eng { font-size:9pt; letter-spacing:.3em; color:#000; font-weight:700; }
.half h1 { font-size:52pt; font-weight:900; letter-spacing:.16em; margin:.35em 0 .1em; }
.half .sub { font-size:12pt; color:#333; letter-spacing:.04em; }
.half .rule { width:38%; border-top:1px solid #999; margin:1.4em 0; }
.half .inst { font-size:13pt; font-weight:700; letter-spacing:.1em; }
.colwrap { height:240mm; display:flex; flex-direction:column; justify-content:flex-end; }
.colophon h2 { font-size:10.5pt; letter-spacing:.1em; color:#444; margin:0 0 .7em; }
.colophon table { width:100%; border-collapse:collapse; font-size:9.5pt; }
.colophon td { padding:3px 0; vertical-align:top; }
.colophon td.k { width:5.6em; color:#000; font-weight:700; }
.colophon .fine { margin-top:1.6em; font-size:8.4pt; color:#444; line-height:1.7; border-top:1px solid #ddd; padding-top:.9em; }
'''
BACK_CSS = '''@page { size:A4; margin:25mm; }
html,body { margin:0; padding:0; }
body { font-family:"Apple SD Gothic Neo", sans-serif; color:#000; font-size:9.5pt; line-height:1.5; font-weight:500; }
.head-en { font-size:8.5pt; letter-spacing:.28em; font-weight:700; }
h1 { font-size:22pt; font-weight:900; letter-spacing:.08em; margin:.1em 0; }
.headrule { border-top:2px solid #000; margin:.45em 0 .6em; }
'''
# 뒷부속.html(컬러본) → 흑백: 쪽 여백·글 그대로(실물 @page), 색만 검정·회색으로 바꾸고 표 제목 행은 연회색 바탕(규격). 맺음 인용 면은 실물 맺음말.pdf 뒷장을 쓰므로 뺀다.
LECTURE_OVERRIDE = '''<style>
body { color:#111; }
.head-en { color:#444; } .headrule { border-top:2px solid #222; } .lead { color:#444; }
th { background:#d9d9d9; color:#000; border-bottom:1px solid #999; font-weight:800; }
td { border-bottom:1px solid #ddd; } td.n { color:#000; } td.d, td.o, td.u { color:#555; }
.closing { display:none; }
</style>'''


def prep():
    shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP)


def _pdf_to_png(pdf, png):
    subprocess.run(['pdftoppm', '-r', '90', '-png', '-singlefile', pdf, png[:-4]], check=True)


def real(src, n, tag):
    """실물 PDF 의 n쪽 한 장을 그대로 가져온다."""
    pdf = f'{TMP}/{tag}.pdf'
    subprocess.run(['pdfseparate', '-f', str(n), '-l', str(n), src, pdf], check=True)
    _pdf_to_png(pdf, f'{TMP}/{tag}.png')
    return tag


def html_pages(html, tag, expect=1):
    """HTML → PDF(weasyprint). expect 쪽이어야 한다(None 이면 몇 쪽이든). 쪽마다 tag_1, tag_2 … 로 낸다."""
    src, pdf = f'{TMP}/{tag}.html', f'{TMP}/{tag}_all.pdf'
    open(src, 'w', encoding='utf-8').write(html)
    subprocess.run([WEASY, '-e', 'utf-8', src, pdf], check=True, capture_output=True)
    n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
    assert expect is None or n == expect, f'{tag}: {n}쪽 (기대 {expect})'
    tags = []
    for i in range(1, n + 1):
        t = f'{tag}_{i}'
        subprocess.run(['pdfseparate', '-f', str(i), '-l', str(i), pdf, f'{TMP}/{t}.pdf'], check=True)
        _pdf_to_png(f'{TMP}/{t}.pdf', f'{TMP}/{t}.png'); tags.append(t)
    return tags


def blank(tag):
    return html_pages('<!doctype html><html><head><meta charset="utf-8"><style>@page{size:A4;margin:0}</style></head><body></body></html>', tag)[0]


def front(inner, tag):
    return html_pages(f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{FRONT_CSS}</style></head><body>{inner}</body></html>', tag)[0]


def back(inner, tag):
    return html_pages(f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{BACK_CSS}</style></head><body>{inner}</body></html>', tag)[0]


def heading_only(en, ko, tag, style='front'):
    if style == 'front':
        return front(f'<div class="head-en">{en}</div><h2 class="head">{ko}</h2><div class="headrule"></div>', tag)
    return back(f'<div class="head-en">{en}</div><h1>{ko}</h1><div class="headrule"></div>', tag)


def spread(sub, name, tags):
    """tags = [왼쪽, 오른쪽] 또는 [한 쪽]. 쪽마다 1px 회색 테두리, 가로로 이어 붙여 png, 쪽을 순서대로 이어 pdf."""
    d = f'{OUT}/{sub}'; os.makedirs(d, exist_ok=True)
    subprocess.run(['pdfunite', *[f'{TMP}/{t}.pdf' for t in tags], f'{d}/{name}.pdf'], check=True)
    subprocess.run(['magick', *[f'{TMP}/{t}.png' for t in tags], '-bordercolor', '#999', '-border', '1', '+append', f'{d}/{name}.png'], check=True)
    print('  ', sub, name, len(tags), 'pages')
    return f'{sub}/{name}.png', f'{sub}/{name}.pdf'


def build(row, sub, name_of, seq):
    """seq = [(tag, 쪽이름, 상태), …] 를 책 순서(1쪽 = 오른쪽)대로 받아 펼침면 [왼|오른]으로 묶어 낸다. 맨 앞 쪽이 오른쪽 혼자면 단독."""
    man, i = [], 0
    pages = [dict(tag=t, name=n, state=s, no=k + 1, side='오른쪽' if (k + 1) % 2 else '왼쪽') for k, (t, n, s) in enumerate(seq)]
    groups = [[pages[0]]]                                 # 1쪽(오른쪽)은 혼자, 이후 (왼, 오른)씩
    rest = pages[1:]
    groups += [rest[j:j + 2] for j in range(0, len(rest), 2)]
    for g in groups:
        i += 1
        label = '_'.join(re.sub(r'\W', '', p['name'])[:8] for p in g if p['name'] != '백지') or '백지'
        png, pdf = spread(sub, f'{name_of}{i:02d}_{label}', [p['tag'] for p in g])
        man.append(dict(row=row, file=png, pdf=pdf, pages=[{k: p[k] for k in ('name', 'state', 'no', 'side')} for p in g]))
    json.dump(man, open(f'{OUT}/scripts/_man_row{row}.json', 'w'), ensure_ascii=False, indent=1)
    shutil.rmtree(TMP, ignore_errors=True)
    return man
