#!/usr/bin/env python3
"""띄어쓰기 벌어짐 검사: 렌더된 PDF에서 양쪽 정렬 때문에 낱말 사이가 비정상으로 벌어진 줄을 찾는다.

사용: space_gap_check.py <PDF> [--gap 6.5] [--pages 10-270]
- pdftotext -bbox-layout 으로 줄마다 낱말 상자를 읽어, 띄어쓰기 폭이 --gap pt(기본 6.5, 보통 띄어쓰기 3.4pt의 약 2배)보다 넓은 줄을 낸다.
- 양쪽 여백까지 꽉 찬 줄(양쪽 정렬된 본문 줄)만 보고, 낱말이 둘 이하인 줄은 뺀다. 표·제목·문단 끝 줄은 여백까지 안 차서 빠진다.
- 출력: 쪽, 가장 넓은 빈칸(pt), 줄 글자. 마지막 줄에 건수. 0이면 종료 코드 0, 아니면 1.
"""
import argparse, html, re, subprocess, sys, tempfile
from pathlib import Path

W = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--gap", type=float, default=6.5)
    ap.add_argument("--pages", default="")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "b.html"
        cmd = ["pdftotext", "-bbox-layout"]
        if a.pages:
            f, _, l = a.pages.partition("-")
            cmd += ["-f", f, "-l", l or f]
        subprocess.run(cmd + [a.pdf, str(out)], check=True)
        doc = out.read_text(encoding="utf-8")
    first = int(a.pages.partition("-")[0]) if a.pages else 1
    hits = []
    for pno, page in enumerate(re.split(r"<page ", doc)[1:], first):
        # 벌어진 줄은 pdftotext 가 낱말마다 다른 덩어리로 쪼개므로, 덩어리 말고 높이(y)로 줄을 다시 묶는다
        ws = sorted(((float(y2), float(x1), float(x2), html.unescape(tx)) for x1, _, x2, y2, tx in W.findall(page)))
        if not ws:
            continue
        rights = [round(w[2]) for w in ws]
        right = max(set(rights), key=rights.count)  # 본문 오른쪽 여백(가장 많이 끝나는 자리) — 장 탭·쪽번호는 빠진다
        lefts = sorted(round(w[1]) for w in ws)
        left = max(set(lefts), key=lefts.count)  # 본문 왼쪽 여백
        rows, cur = [], [ws[0]]
        for w in ws[1:]:
            if abs(w[0] - cur[-1][0]) <= 2.5:
                cur.append(w)
            else:
                rows.append(cur); cur = [w]
        rows.append(cur)
        for r in rows:
            r.sort(key=lambda w: w[1])
            if len(r) < 3 or r[0][1] > left + 2 or abs(r[-1][2] - right) > 1.5:
                continue  # 양쪽 여백까지 꽉 찬(양쪽 정렬된) 줄만 본다 — 표·제목·짧은 줄은 빠진다
            # 양쪽 정렬된 줄의 띄어쓰기는 모두 같은 폭이다. 2.5pt 아래 틈은 굵은 글씨·장절 상자 경계라 띄어쓰기가 아니다
            sp = sorted(b[1] - x[2] for x, b in zip(r, r[1:]) if b[1] - x[2] > 2.5)
            if len(sp) < 2 or sp[-1] - sp[0] > 2.5:
                continue  # 띄어쓰기 폭이 들쭉날쭉하면 표 줄이다
            if sp[len(sp) // 2] > a.gap:
                hits.append((pno, sp[len(sp) // 2], " ".join(w[3] for w in r)))
    for p, g, t in hits:
        print(f"{p}쪽\t{g:.1f}pt\t{t}")
    print(f"벌어진 줄 {len(hits)}")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
