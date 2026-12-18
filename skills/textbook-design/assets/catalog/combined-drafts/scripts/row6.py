# row6 앞부속 — 표지부터 본문 앞까지, 책에 나오는 순서대로 쪽마다(왼쪽·오른쪽·백지 포함). 견본 책 실물 기준 (2026-10-30).
# 순서 근거는 sources.md 「앞부속·뒷부속」. 있는 쪽 = 실물 그대로, 없는 쪽 = 자리 표시(제목만)·백지(글 지어내지 않음).
# 쪽 번호는 통합본 PDF 쪽과 같다(표지 = 1, 홀수 = 오른쪽). 선택 쪽(헌사·추천사)은 오른쪽 한 쪽 + 뒷면 백지가 한 벌이라 빠져도 홀짝이 안 깨진다.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb

fb.prep()
H = fb.real
seq = [
    (H(fb.SRC_COVER_TOC, 1, 'a01'), '표지', '컬러 · 별도'),
    (fb.blank('a02'), '백지', '앞면지(제본 따라)'),
    (H(fb.SRC_COVER_TOC, 3, 'a03'), '반표제지', '있음 · 제목만 (2026-10-30 확정)'),
    (fb.blank('a04'), '백지', '반표제지 뒷면'),
    (fb.front('<div class="half"><div class="eng">PUBLISHER NAME</div><h1>책 제목</h1><div class="sub">부제 견본</div>'
              '<div class="rule"></div><div class="inst">출판사 이름</div></div>', 'a05'), '속표지', '있음'),
    (fb.front('<div class="colwrap"><div class="colophon"><h2>이 책에 대하여</h2><table>'
              '<tr><td class="k">제목</td><td>책 제목: 부제 견본</td></tr>'
              '<tr><td class="k">구성</td><td>6부 35장</td></tr>'
              '<tr><td class="k">지은이</td><td>저자 이름</td></tr>'
              '<tr><td class="k">발행</td><td>출판사 이름</td></tr></table>'
              '<div class="fine">인용 출처는 각 장 끝에 밝힙니다.<br>이 책의 무단 복제와 배포를 삼가 주시기 바랍니다.</div></div></div>', 'a06'), '판권', '있음'),
    (fb.heading_only('DEDICATION', '헌사', 'a07'), '헌사', '내용 필요'),
    (fb.blank('a08'), '백지', '헌사 뒷면'),
    (fb.heading_only('ENDORSEMENTS', '추천사', 'a09'), '추천사', '내용 필요'),
    (H(fb.SRC_PREFACE, 1, 'a10'), '저자·기관 소개', '있음'),
    (H(fb.SRC_PREFACE, 2, 'a11'), '머리말', '있음'),
    (H(fb.SRC_PREFACE, 3, 'a12'), '머리말 이어짐', '있음'),
    (H(fb.SRC_COVER_TOC, 7, 'a13'), '목차', '있음'),
    (H(fb.SRC_COVER_TOC, 8, 'a14'), '목차 이어짐', '있음'),
    (fb.blank('a15'), '백지', '본문 1쪽 · 부 속표지를 왼쪽에'),
]
fb.build(6, 'row6_앞부속', 'A', seq)
print('row6 ok')
