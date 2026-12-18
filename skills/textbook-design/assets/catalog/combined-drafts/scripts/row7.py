# row7 뒷부속 — 본문이 끝난 다음 오른쪽 쪽부터 책 끝까지, 책에 나오는 순서대로 쪽마다(왼쪽·오른쪽·백지 포함). 견본 책 최종 렌더 실물 (2026-10-30).
# 순서: 맺음말 → 용어 해설 → 성구 색인 → 뒷장(맺음 인용) → 뒷면지. 「이 책이 옮겨 온 강의」(참고 문헌)는 흑백본에 넣지 않는다(사용자 확정 2026-10-30).
# 용어 해설·성구 색인은 엔진(make_bw_backmatter.py)이 본문에서 뽑아 만든 실물 쪽이다. 이 줄은 최종 통합본 PDF 의 맺음말 쪽부터 끝 쪽까지를 그대로 가져온다.
import os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb

BACK_START = os.environ.get('BACK_PAGE_START', '“')  # 뒷장(인용 + 출판사) 첫 글자. 띄어쓰기 뺀 앞부분으로 알아본다

fb.prep()
SRC = fb.SRC_COVER_TOC
N = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', SRC], capture_output=True, text=True).stdout).group(1))


def text(i):
    return re.sub(r'\s+', '', subprocess.run(['pdftotext', '-f', str(i), '-l', str(i), SRC, '-'], capture_output=True, text=True).stdout)


start = next(i for i in range(N, 0, -1) if text(i).startswith('EPILOGUE'))
assert start % 2 == 1, '맺음말은 오른쪽(홀수 쪽)에서 시작해야 한다'
seq, sec = [], None
for i in range(start, N + 1):
    t = text(i)
    if t.startswith('EPILOGUE'): sec, name, state = 'ep', '맺음말', '있음'
    elif t.startswith('GLOSSARY'): sec, name, state = 'gl', '용어 해설', '있음 · 본문 정의 문장'
    elif t.startswith('APPENDIX'): sec, name, state = 'ix', '성구 색인', '있음 · 본문 쪽번호'
    elif t.startswith(BACK_START): sec, name, state = 'cl', '뒷장', '있음'
    elif not t: name, state = '백지', '맺음말 뒷면' if sec == 'ep' else ('뒷면지(제본 따라)' if i == N else '이어짐 사이')
    else: name, state = {'gl': '용어 해설 이어짐', 'ix': '성구 색인 이어짐'}.get(sec, '이어짐'), '있음'
    seq.append((fb.real(SRC, i, f'b{i}'), name, state))
print('뒷부속', len(seq), '쪽', [n for _, n, _ in seq])
fb.build(7, 'row7_뒷부속', 'B', seq)
print('row7 ok')
