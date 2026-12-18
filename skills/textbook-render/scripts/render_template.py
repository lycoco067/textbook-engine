#!/usr/bin/env python3
"""표지·앞부속·뒷부속 HTML 템플릿의 `{{KEY}}` 자리를 book.conf 값으로 채운다.

`{{` 가 하나도 없는 파일은 이미 다 채워진 실제 원고이므로 그대로 통과시킨다 —
마귀론 frontmatter.html 이 이 경우다(책마다 머리말·일러두기 본문은 사람이 직접 쓴다).

    python3 render_template.py <원본.html> <출력.html>
"""
import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bookconf import ROOT, conf  # noqa: E402

KEYS = [
    "BOOK_TITLE", "BOOK_SUBTITLE", "BOOK_BADGE", "INSTITUTE", "AUTHOR",
    "COVER_EN", "COVER_QUOTE", "COVER_BG", "COVER_PANEL",
    "CLOSING_QUOTE", "CLOSING_SRC",
]


def logo_data_uri() -> str:
    """COVER_LOGO(상대경로)를 base64 로 인코딩한다. 미설정·파일없음이면 빈 문자열 —
    표지 템플릿은 <img src="data:image/png;base64,{{COVER_LOGO_DATA}}"> 가 빈 값이어도
    깨지지 않는 형태로 짜여 있어야 한다."""
    rel = conf("COVER_LOGO")
    if not rel:
        return ""
    p = ROOT / rel
    if not p.exists():
        return ""
    return base64.b64encode(p.read_bytes()).decode()


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    text = src.read_text(encoding="utf-8")
    if "{{" not in text:
        dst.write_text(text, encoding="utf-8")
        return
    for k in KEYS:
        text = text.replace("{{%s}}" % k, conf(k))
    text = text.replace("{{COVER_LOGO_DATA}}", logo_data_uri())
    dst.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
