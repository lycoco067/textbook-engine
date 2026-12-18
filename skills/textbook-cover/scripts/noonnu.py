#!/usr/bin/env python3
"""눈누(noonnu.cc) 글꼴 검색 · 웹폰트 URL 추출 · 내려받기.

눈누 페이지는 서버 렌더라 브라우저 없이 HTML에서 바로 뽑힌다. 글꼴 상세 페이지의
@font-face 예시 코드에 실제 파일 URL(대개 cdn.jsdelivr.net/gh/projectnoonnu/...)이 들어 있다.

사용:
  noonnu.py search 명조 판타지 세리프      # 검색어별 상위 글꼴 id·이름
  noonnu.py urls 757 487                   # 글꼴 id별 파일 URL
  noonnu.py get 757 487 --dest fonts/ [--match Light,Regular]   # 내려받기
"""
import concurrent.futures as cf
import os
import re
import sys
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (textbook-cover skill)"}
FONT_RE = re.compile(r"https?://[^\s\"'()]+?\.(?:woff2?|ttf|otf)")


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def page(font_id):
    html = fetch(f"https://noonnu.cc/font_page/{font_id}")
    m = re.search(r"<title>(.*?)</title>", html, re.S)
    title = m.group(1).split("|")[0].strip() if m else "?"
    urls = list(dict.fromkeys(FONT_RE.findall(html)))
    google = re.findall(r"fonts\.googleapis\.com/css2?\?family=[^\"'\s)]+", html)
    return title, urls, google[:1]


def search(q, limit=12):
    html = fetch("https://noonnu.cc/search/" + urllib.parse.quote(q))
    ids = list(dict.fromkeys(re.findall(r"font_page/(\d+)", html)))[:limit]
    with cf.ThreadPoolExecutor(8) as ex:
        info = list(ex.map(page, ids))
    return [(i, t, len(u), g) for i, (t, u, g) in zip(ids, info)]


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    cmd, args = argv[0], argv[1:]
    if cmd == "search":
        for q in args:
            print(f"## {q}")
            for i, title, n, g in search(q):
                print(f"  {i:>5}  {title}  [{n} files]{'  (google)' if g else ''}")
    elif cmd == "urls":
        for i in args:
            title, urls, g = page(i)
            print(f"## {i} {title}")
            for u in urls:
                print("  " + u)
            for x in g:
                print("  https://" + x + "   (구글 폰트: github.com/google/fonts 에서 ttf를 받는다)")
    elif cmd == "get":
        dest = "fonts"
        match = None
        ids = []
        it = iter(args)
        for a in it:
            if a == "--dest":
                dest = next(it)
            elif a == "--match":
                match = [m.lower() for m in next(it).split(",")]
            else:
                ids.append(a)
        os.makedirs(dest, exist_ok=True)
        for i in ids:
            title, urls, g = page(i)
            picked = [u for u in urls if not match or any(m in u.lower() for m in match)]
            if not picked:
                print(f"{i} {title}: 파일 URL 없음{' (구글 폰트)' if g else ''}")
            for u in picked:
                path = os.path.join(dest, urllib.parse.unquote(u.rsplit("/", 1)[1]))
                try:
                    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
                        data = r.read()
                    open(path, "wb").write(data)
                    print(f"{i} {title}: {path} ({len(data)//1024}KB)")
                except Exception as e:  # CDN 404가 종종 있다 → 다른 굵기·다른 글꼴로
                    print(f"{i} {title}: FAIL {u} {e}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
