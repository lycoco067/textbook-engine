#!/usr/bin/env python3
"""위키미디어 커먼즈에서 퍼블릭 도메인/CC0 그림을 찾고 받는다.

사용:
  wm_get.py search "Martin Luther engraving portrait" "gothic cathedral photograph"
  wm_get.py get <outdir> <width|0> "File title.jpg" ...     # 0 = 원본 크기
라이선스가 Public domain / CC0 / No restrictions 가 아니면 받지 않는다.
"""
import json
import os
import sys
import urllib.parse
import urllib.request

UA = {"User-Agent": "textbook-cover-skill/1.0"}
API = "https://commons.wikimedia.org/w/api.php?"
OK = ("public domain", "cc0", "no restrictions", "pd")


def api(params):
    url = API + urllib.parse.urlencode({"format": "json", **params})
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))


def lic(ii):
    return ii.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "")


def search(q, n=10):
    r = api({"action": "query", "generator": "search", "gsrsearch": q, "gsrnamespace": 6, "gsrlimit": n,
             "prop": "imageinfo", "iiprop": "url|size|extmetadata"})
    for p in (r.get("query", {}).get("pages", {}) or {}).values():
        ii = p["imageinfo"][0]
        yield p["title"][5:], ii["width"], ii["height"], lic(ii)


def get(outdir, width, titles):
    os.makedirs(outdir, exist_ok=True)
    for i, t in enumerate(titles):
        q = {"action": "query", "titles": "File:" + t, "prop": "imageinfo", "iiprop": "url|extmetadata"}
        if width:
            q["iiurlwidth"] = width
        ii = list(api(q)["query"]["pages"].values())[0]["imageinfo"][0]
        L = lic(ii)
        if not any(k in L.lower() for k in OK):
            print(f"SKIP (license {L}): {t}")
            continue
        url = ii.get("thumburl") if width else ii["url"]
        ext = os.path.splitext(url)[1] or ".jpg"
        path = os.path.join(outdir, f"{i:02d}{ext}")
        open(path, "wb").write(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())
        print(f"{path}  [{L}]  {t}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    if sys.argv[1] == "search":
        for q in sys.argv[2:]:
            print("##", q)
            for row in search(q):
                print("  ", row)
    elif sys.argv[1] == "get":
        get(sys.argv[2], int(sys.argv[3]), sys.argv[4:])
