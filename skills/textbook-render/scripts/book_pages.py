#!/usr/bin/env python3
"""본문 PDF를 읽어 장·부 간지가 실제로 시작하는 면을 찾는다 (목차 면수 2패스 빌드의 1패스).

본문은 별도 PDF로 뽑아 표지·앞부속·목차 뒤에 붙인다. 그래서 본문 PDF 안의 면수에
앞선 면수(offset)를 더해야 통합본에서의 실제 면수가 된다.

    python3 book_pages.py <본문PDF> <offset> [출력JSON]

offset = 본문 첫 면이 통합본에서 갖는 면수. 결과 JSON:
    {"chapters": {"7": 51, ...}, "parts": {"제2부": 50, ...}}
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bookconf import ROOT  # noqa: E402

CH_HEAD = re.compile(r"^\s*제(\d+)장\s*·\s*(.+?)\s*$")
# 간지는 자간이 벌어져 '제 1 부'처럼 뽑힌다. 공백을 지우고 맞춘다.
# 부 개수는 책마다 다르므로(6부가 아닐 수도 있다) \d+ 로 넓게 잡는다.
# 사이드 인덱스 탭 숫자가 간지 제목과 같은 줄에 뽑힐 수 있다(마귀론 제3부). 꼬리 숫자는 허용한다.
PART_HEAD = re.compile(r"^\s*제\s*(\d+)\s*부(?:\s+\d+)?\s*$")


def chapter_titles() -> dict:
    """chapters/*.md 의 h1 에서 장 번호 → 제목. 본문 속 상호참조와 헤딩을 가르는 기준이다."""
    out = {}
    for f in sorted((ROOT / "chapters").glob("[0-9][0-9]_*.md")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                m = CH_HEAD.match(line[2:])
                if m:
                    out[int(m.group(1))] = m.group(2)
                break
    return out


def pages_of(pdf: Path) -> list:
    txt = subprocess.run(["pdftotext", "-layout", str(pdf), "-"],
                         capture_output=True, text=True, check=True).stdout
    return txt.split("\f")


def scan(pdf: Path, offset: int) -> dict:
    titles = chapter_titles()
    chapters, parts = {}, {}
    for idx, page in enumerate(pages_of(pdf), start=1):
        real = offset + idx - 1
        for line in page.splitlines():
            m = CH_HEAD.match(line)
            if m:
                n = int(m.group(1))
                # 제목까지 같아야 헤딩이다. 본문 속 "제5장 · …" 인용은 걸리지 않는다.
                if n in titles and n not in chapters and titles[n].startswith(m.group(2)[:8]):
                    chapters[n] = real
                continue
            p = PART_HEAD.match(line)
            if p:
                key = f"제{p.group(1)}부"
                parts.setdefault(key, real)
    return {"chapters": {str(k): v for k, v in sorted(chapters.items())},
            "parts": parts}


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    pdf = Path(sys.argv[1])
    offset = int(sys.argv[2])
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / "pages.json"
    data = scan(pdf, offset)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"면수 추출 — 장 {len(data['chapters'])}개 · 간지 {len(data['parts'])}개 "
          f"(본문 첫 면 = {offset}면)")
    if not data["chapters"]:
        sys.exit("장 면수를 하나도 못 찾았다. 헤딩 형식이 바뀌었는지 확인해라.")


if __name__ == "__main__":
    main()
