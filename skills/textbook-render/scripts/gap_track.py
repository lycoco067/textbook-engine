#!/usr/bin/env python3
"""띄어쓰기 벌어짐 막기 2단계 — 벌어진 줄이 있는 문단만 자간을 아주 조금 바꿔 줄바꿈 자리를 옮긴다.

왜(2026-12-07 종말론 연구, 사용자 「띄어쓰기 벌어짐만 더 안 일어나게 연구해서 룰로 올려」):
  weasyprint 68 은 양쪽 정렬 남는 폭을 띄어쓰기에만 나눈다(글자 사이 분배·최대 폭 없음, layout/inline.py justify_line).
  그래서 줄 끝에서 못 끊는 덩어리가 다음 줄로 통째로 넘어가면 그 폭이 윗줄 띄어쓰기에 몰린다.
  BW_GAP_FIX·BW_GAP_TAGGED·BW_NW_TAIL 뒤에도 남은 종말론 20줄의 덩어리:
    장절 괄호 「(계 11:9~11).」 15줄(규격 R8 이 일부러 묶는다), 문단 끝 두 어절 묶음 「의 때예요.」 3줄,
    따옴표에 붙은 숫자 「144,000”이」 1줄, 괄호 숫자 「(7073)」 1줄.
  덩어리는 규격상 못 쪼갠다. 대신 그 문단 자간을 ±0.01~0.05em 바꾸면 앞쪽 줄바꿈 자리가 움직여 덩어리가 줄 중간에 온다.
  문단 줄 수가 그대로인 값만 받으므로 쪽 배치(꼭지 내림·빈칸 메우기 결과)는 안 바뀐다.

사용(엔진 venv python): gap_track.py body.html [기준pt]   → body.html 을 고쳐 쓰고 고친 문단 수를 찍는다.
기준: 띄어쓰기에 더해진 폭이 2.5pt 를 넘는 줄. 3.1pt(보통 3.4 + 3.1 = space_gap_check.py 의 6.5pt)로 두면 굵은 말 옆 띄어쓰기가
원래 넓은 줄(종말론 253쪽 「상태 자체 를」, 더해진 폭 2.5pt 인데 PDF 로는 7.1pt)을 놓쳐 낮췄다.
"""
import re
import sys

from weasyprint import HTML
from weasyprint.formatting_structure import boxes

PX = 4 / 3                    # 1pt = 4/3 px
LIMIT = (float(sys.argv[2]) if len(sys.argv) > 2 else 2.5) * PX
TRIES = ['-0.01em', '0.01em', '-0.02em', '0.02em', '-0.03em', '0.03em', '-0.04em', '0.04em', '-0.05em', '0.05em']
TAG = re.compile(r'<(p|li)(?=[\s>])')


def measure(html_text):
    """문단(data-gt)마다 (줄 수, 가장 넓게 더해진 띄어쓰기 px)."""
    doc = HTML(string=html_text).render()
    out = {}

    def walk(box):
        if isinstance(box, boxes.LineBox):
            el = box.element
            g = el.get('data-gt') if el is not None else None
            if g is not None:
                n, w = out.get(g, (0, 0.0))
                out[g] = (n + 1, max(w, spacing(box)))
            return
        for c in getattr(box, 'children', ()):
            walk(c)

    def spacing(box):
        if isinstance(box, boxes.TextBox):
            return getattr(box, 'justification_spacing', 0) or 0
        return max((spacing(c) for c in getattr(box, 'children', ())), default=0)

    for p in doc.pages:
        walk(p._page_box)
    return out


def main():
    path = sys.argv[1]
    src = open(path, encoding='utf-8').read()
    head, body = src.split('<body', 1)
    n = 0

    def tag(m):
        nonlocal n
        n += 1
        return f'<{m.group(1)} data-gt="{n}"'
    body = TAG.sub(tag, body)

    def build(styles):   # 문단에 이미 style·class 가 있어도 안 겹치게 head 의 속성 선택자로 준다
        css = ''.join(f'[data-gt="{g}"]{{letter-spacing:{v} !important}}' for g, v in styles.items())
        return head.replace('</head>', f'<style>{css}</style>\n</head>', 1) + '<body' + body

    base = measure(head + '<body' + body)
    todo = {g for g, (_, w) in base.items() if w > LIMIT}
    print(f'벌어진 줄 있는 문단 {len(todo)}')
    done = {}
    for t in TRIES:
        if not todo:
            break
        trial = dict(done, **{g: t for g in todo})
        got = measure(build(trial))
        for g in list(todo):
            ln, w = got.get(g, (0, 0.0))
            if ln == base[g][0] and w <= LIMIT:   # 줄 수 그대로(쪽 배치 안 바뀜) + 벌어짐 사라짐
                done[g] = t
                todo.discard(g)
    # 받은 값끼리는 서로 영향이 없다(줄 수가 같아 뒤 문단 위치·폭이 그대로) — 최종본을 한 번 더 재서 확인한다
    final = measure(build(done))
    left = sorted(g for g, (_, w) in final.items() if w > LIMIT)
    if any(final[g][0] != base[g][0] for g in final if g in base):
        print('줄 수가 바뀐 문단이 생겨 자간 조정을 버린다'); return
    open(path, 'w', encoding='utf-8').write(build(done))
    print(f'자간 조정 {len(done)} 문단, 남은 벌어짐 문단 {len(left)}')


if __name__ == '__main__':
    main()
