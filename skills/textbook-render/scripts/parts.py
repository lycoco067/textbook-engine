#!/usr/bin/env python3
"""목차.md 의 부(部) 제목 절에서 render_book.sh 가 쓸 부 간지 삽입 지점을 뽑는다.

목차.md 는 부를 이렇게 선언한다:
    ## 제1부 · 마귀는 어디서 왔는가 — 태생과 법적 지위 (6장)
바로 아래 표의 첫 데이터 행이 그 부의 시작 장 번호다. render_book.sh 는 예전엔
`case $n in 1) … 7) … esac` 로 이 지점을 하드코딩했다 — 부가 6개·경계가 이 장 번호일
때만 맞는 코드였다. 여기서 목차.md 를 읽어 동적으로 뽑으면 부가 몇 개든, 경계가
어디든 그대로 따라간다.

출력은 한 줄에 하나, `시작장|부번호|제목|부제` (파이프 구분, render_book.sh 가 awk 로 찾는다).
    python3 parts.py [BOOK_ROOT]   # 인자 없으면 BOOK_ROOT 환경변수 또는 cwd
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bookconf import ROOT as _DEFAULT_ROOT  # noqa: E402

PART_RE = re.compile(r"^## (제\d+부) · (.+?)(?: — (.+?))? \(\d+장\)\s*$")  # 부제는 없어도 된다


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else _DEFAULT_ROOT
    toc = root / "목차.md"
    if not toc.exists():
        sys.exit(f"목차.md 를 찾을 수 없다 — {toc}")

    lines = toc.read_text(encoding="utf-8").splitlines()
    out = []
    for i, line in enumerate(lines):
        m = PART_RE.match(line)
        if not m:
            continue
        no, title, sub = m.group(1), m.group(2), m.group(3) or ""
        first = None
        for j in range(i + 1, len(lines)):
            if lines[j].startswith("## "):
                break
            if lines[j].strip().startswith("|"):
                cells = [c.strip() for c in lines[j].strip().strip("|").split("|")]
                if cells and cells[0].isdigit():
                    first = int(cells[0])
                    break
        if first is not None:
            out.append(f"{first}|{no}|{title}|{sub}")

    for line in out:
        print(line)


if __name__ == "__main__":
    main()
