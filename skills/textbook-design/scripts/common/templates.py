# combined-drafts 템플릿 — 성경 인용 블록(m1~m7)·쪽 틀(러닝헤드·쪽 번호) 마크업. CSS 는 design.css.
# render_bw.py 에 꽂을 때: verses(blockquote_html) 로 절을 나눈 뒤 원하는 m*() 로 바꿔 끼우면 된다(글자 그대로).
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import IMG, verses, LATIN, SERIF, BOOK_TITLE
DESIGN_CSS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'design.css')).read()

def vlines(v, cls='v', num=True):
    return ''.join(f'<p class="{cls}">' + (f'<span class="vn">{n}</span>' if n and num else '') + f'{t}</p>' for n, t in v['vs'])


def m1(v, fig=None):
    if fig:
        return (f'<div class="m1"><div class="m1-q">“</div><div class="m1-t">{vlines(v)}</div>'
                f'<div class="m1-fig"><img src="{IMG}/{fig[0]}"><div class="m1-cap"><b class="m-ref">{v["ref"]}</b>{fig[1]}</div></div></div>')
    return f'<div class="m1 lite"><div class="m1-q">“</div><div class="m1-t">{vlines(v)}</div><div class="m-ref">{v["ref"]}</div></div>'
def m2(v): return f'<div class="m2">{vlines(v)}<div class="m-ref">{v["ref"]}</div></div>'
def m3(v): return f'<div class="m3"><div class="m3-box">{vlines(v)}<div class="m-ref">{v["ref"]}</div></div><div class="m3-q">”</div></div>'
def m4(v): return f'<div class="m4"><div class="m4-h"><span class="m-ref">{v["ref"]}</span><i></i></div>{vlines(v)}</div>'
def m5(big, size):
    return lambda v: (f'<div class="m5"><div class="m5-big" style="font-size:{size}">{big}</div><div class="m5-line"></div>'
                      f'<div class="m5-t"><p class="m-ref">{v["ref"]}</p>{vlines(v)}</div></div>')
def m6(v):
    last = [n for n, _ in v['vs'] if n]
    num = (last[-1] if last else re.sub(r'.*:(\d+).*', r'\1', v['plain'])) + '.'
    line = '<svg viewBox="0 0 100 100" preserveAspectRatio="none"><line x1="92" y1="2" x2="58" y2="100" stroke="#000" stroke-width=".35" vector-effect="non-scaling-stroke"/></svg>'
    return (f'<div class="m6">{line}<div class="m6-ref">{v["ref"]}</div><div class="m6-q">“</div>{vlines(v)}<div class="m6-q2">”</div>'
            f'<div class="m6-num">{num}</div></div>')
def m7(v): return f'<div class="m7"><div class="m7-q">“</div>{vlines(v)}<div class="m-ref">{v["ref"]}</div></div>'


def chrome(folio, head=None, inv=False):
    """쪽 번호 + 러닝헤드. head=None 이면 러닝헤드 없음(장 첫 쪽·속표지). 짝수=왼쪽 쪽(책 이름), 홀수=오른쪽 쪽(장 이름)."""
    c = '#fff' if inv else '#000'
    rh = ''
    if head is not None and folio:
        odd = folio % 2 == 1
        rh = f'<div class="rh{" odd" if odd else ""}{" inv" if inv else ""}">{head if odd else BOOK_TITLE}</div>'
    return rh + (f'<div class="folio" style="color:{c}">{folio}</div>' if folio else '')

def runhead_of(ch):
    """오른쪽 쪽 러닝헤드 글 — '제N장 · 제목' (괄호 장절 뺌)."""
    return f'{ch.num} · ' + re.sub(r'<[^>]+>', '', ch.title)
