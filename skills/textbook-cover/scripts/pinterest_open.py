#!/usr/bin/env python3
"""핀터레스트 한국어 검색어들을 새 크롬 창 하나에 탭으로 연다.

사용:
  pinterest_open.py "인문학 책 표지 디자인" "악마 책 표지 디자인" ...
  pinterest_open.py --dry-run "..."     # URL만 출력
  pinterest_open.py --default-browser "..."  # 새 창 대신 기본 브라우저 탭으로
"""
import subprocess
import sys
import urllib.parse


def main(argv):
    dry = "--dry-run" in argv
    default = "--default-browser" in argv
    queries = [a for a in argv if not a.startswith("--")]
    if not queries:
        sys.exit(__doc__)
    urls = ["https://www.pinterest.com/search/pins/?q=" + urllib.parse.quote(q) for q in queries]
    if dry:
        print("\n".join(urls))
        return
    if default:
        for u in urls:
            subprocess.run(["open", u], check=True)
    else:
        subprocess.run(["open", "-na", "Google Chrome", "--args", "--new-window", *urls], check=True)
    print(f"opened {len(urls)} tabs")


if __name__ == "__main__":
    main(sys.argv[1:])
