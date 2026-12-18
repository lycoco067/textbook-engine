# combined-drafts 템플릿 — 인용 블록(m1~m7)·쪽 틀(러닝헤드·쪽 번호) 마크업. CSS 는 design.css.
# render_bw.py 에 꽂을 때: verses(blockquote_html) 로 절을 나눈 뒤 원하는 m*() 로 바꿔 끼우면 된다(글자 그대로).
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import IMG, verses, LATIN, SERIF
DESIGN_CSS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'design.css')).read()

def vlines(v, cls='v', num=True):
    return ''.join(f'<p class="{cls}">' + (f'<span class="vn">{n}</span>' if n and num else '') + f'{t}</p>' for n, t in v['vs'])


def m1(v, fig=None):
    if fig:
        return (f'<div class="m1"><div class="m1-q">“</div><div class="m1-t">{vlines(v)}</div>'
                f'<div class="m1-fig"><img src="{IMG}/{fig[0]}"><div class="m1-cap"><b class="m-ref">{v["ref"]}</b></div></div></div>')
    return f'<div class="m1 lite"><div class="m1-q">“</div><div class="m1-t">{vlines(v)}</div><div class="m-ref">{v["ref"]}</div></div>'
def m2(v): return f'<div class="m2">{vlines(v)}<div class="m-ref">{v["ref"]}</div></div>'
def m3(v):  # ref_03 — 상자는 본문 그리드 가로 가운데, 말씀 줄·장절도 가운데 정렬(design.css .m3)
    return f'<div class="m3"><div class="m3-box">{vlines(v)}<div class="m-ref">{v["ref"]}</div></div><div class="m3-q">”</div></div>'
def m4(v): return f'<div class="m4"><div class="m4-h"><span class="m-ref">{v["ref"]}</span><i></i></div>{vlines(v)}</div>'
def m5(big, size):
    return lambda v: (f'<div class="m5"><div class="m5-big" style="font-size:{size}">{big}</div><div class="m5-line"></div>'
                      f'<div class="m5-t"><p class="m-ref">{v["ref"]}</p>{vlines(v)}</div></div>')
def m6(v):
    """ref_06 — 장절 주소(12:15 꼴, 범위는 ~, ~ 만 본문 고딕) + 짧은 사선은 오른쪽 아래 구석(남은 38mm 안)에 작게.
    말씀 글줄은 본문 그리드 160mm 중 122mm. 주소가 길면 글자를 줄여 구석 안에 넣는다(글줄과 안 겹침)."""
    plain = re.sub(r'(?<=\d)\s*[-–—]\s*(?=\d)', '~', v['plain'].strip())
    addr = plain.replace('~', '<span class="m6-til">~</span>')
    line = '<svg viewBox="0 0 100 100" preserveAspectRatio="none"><line x1="100" y1="0" x2="0" y2="100" stroke="#000" stroke-width=".35" vector-effect="non-scaling-stroke"/></svg>'
    aw = sum(5.6 if '가' <= ch <= '힣' else 3.3 if ch.isdigit() or ch == '~' else 1.7 for ch in plain)   # 16pt 기준 주소 폭(mm) 어림
    fs = min(16, 16 * 28 / aw) if aw else 16                                                             # 주소 28mm + 사선 5mm + 틈 = 38mm 안
    foot = f'<div class="m6-foot">{line}<div class="m6-num" style="font-size:{fs:.1f}pt">{addr}</div></div>' if addr else ''
    return f'<div class="m6"><div class="m6-q">“</div>{vlines(v)}<div class="m6-q2">”</div>{foot}</div>'
def m7(v): return f'<div class="m7"><div class="m7-q">“</div>{vlines(v)}<div class="m-ref">{v["ref"]}</div></div>'


def chrome(folio, head=None, inv=False):
    """쪽 번호(러닝헤드는 끔). head=None 이면 러닝헤드 없음(장 첫 쪽·속표지). 짝수=왼쪽 쪽(책 이름), 홀수=오른쪽 쪽(장 이름)."""
    c = '#fff' if inv else '#000'
    rh = ''                                                 # 2026-10-22 러닝헤드는 모든 쪽에서 뺐다(쪽 번호만). head 인자는 호환용으로 남김.
    return rh + (f'<div class="folio" style="color:{c}">{folio}</div>' if folio else '')

def runhead_of(ch):
    """오른쪽 쪽 러닝헤드 글 — '제N장 · 제목' (괄호 장절 뺌)."""
    return f'{ch.num} · ' + re.sub(r'<[^>]+>', '', ch.title)
