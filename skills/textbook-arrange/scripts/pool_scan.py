#!/usr/bin/env python3
"""미정 풀 후보 거르기: 소스풀.tsv에서 책이 빈(미정) 편을 전부 읽고, 본문 키워드 빈도를 센다.

사용:
  pool_scan.py > cand.tsv                                   # 기본 키워드 5종
  pool_scan.py '언약=(새|첫) ?언약' '요단=요단' > cand.tsv     # 이름=정규식 직접 지정
  pool_scan.py --all ...                                    # 배정된 편까지

출력 TSV 열: 종류 소스ID 제목 글자수 <키워드별 횟수…> 합 제외? 본문경로·사유
- 제외? 열은 찬양·예배 실황·광고·안내 같은 제목에 `제외?`를 찍는다(사람이 최종 판단).
- 키워드 합이 큰 순서로 정렬. 본문이 없는 편(완료표 상태가 PDF가 아님)은 사유를 적고 맨 뒤.
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from srcpath import POOL, ROOT, body, resolve  # noqa: E402

DEFAULT = [
    ("새언약", r"(새|첫) ?언약"),
    ("피", r"어린양의 피|피의 역전|피가 피"),
    ("몸", r"육체 ?구원|몸의 구속|죽을 ?몸"),
    ("에덴", r"에덴|생명나무|아담"),
    ("요단", r"요단"),
]
SKIP = re.compile(r"찬양|예배 ?동영상|이전예배|개원 ?예배|실황|광고|세미나 안내|공지")


def main():
    args = sys.argv[1:]
    all_rows = "--all" in args
    pats = [tuple(a.split("=", 1)) for a in args if "=" in a] or DEFAULT
    pats = [(n, re.compile(p)) for n, p in pats]

    out = []
    with open(POOL, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["책"] and not all_rows:
                continue
            files, why = resolve(r["소스ID"])
            t = body(files[0]) if files else ""
            cnt = [len(p.findall(t)) for _, p in pats]
            nchar = len(re.sub(r"\s", "", t))
            path = str(files[0].relative_to(ROOT)) if files else why
            skip = "제외?" if SKIP.search(r["제목"]) else ""
            out.append((bool(files), sum(cnt), [r["종류"], r["소스ID"], r["제목"], str(nchar), *map(str, cnt), str(sum(cnt)), skip, path]))
    out.sort(key=lambda x: (not x[0], -x[1]))
    w = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    w.writerow(["종류", "소스ID", "제목", "글자수", *[n for n, _ in pats], "합", "제외?", "본문경로·사유"])
    for _, _, row in out:
        w.writerow(row)
    print(f"# {len(out)}편 (본문 있음 {sum(1 for o in out if o[0])})", file=sys.stderr)


if __name__ == "__main__":
    main()
