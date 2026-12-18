#!/usr/bin/env python3
"""목차만 담은 PDF: toc.txt → HTML → Chrome headless PDF.

toc.txt 형식(빈 줄 무시, 한 부 = 한 줄):
  #1권 새 언약 | 5부 23장 · 약 290쪽        ← 권 머리. `|` 뒤는 회색 메모(없으면 "N부 M장" 자동)
  같은 장면이 네 번: 장 제목(출처) / 장 제목(출처) / ...
  ^ 부 제목(첫 `: ` 앞)   ^ 장은 ` / `로 구분, 맨 끝 괄호 = 출처 코드(V172, R-r055, 합친 장 V172+V386) → 오른쪽 출처 칸
  장 뒤에 ` :: 한 문장`을 붙이면 제목 옆 칸에 그 장에서 얻는 한 문장(요지)이 나온다.
    예) 생선과 벌집(V586) :: 천년왕국에서 혈과 육으로 변화받은 사람들과 함께 사시는 모습
  요지가 하나라도 있으면 쪽을 가로(A4 landscape)로 찍는다.

사용:
  toc2pdf.py toc.txt --out claudedocs/<책>/05_새목차.pdf --title "OO · 새 목차 (초안)" --sub "2026-12-01 · 설명" [--open]

- 부 제목은 쪽 끝에 홀로 남지 않게 부 단위로 break-inside:avoid, 권마다 새 쪽.
- 끝나면 쪽수를 찍는다. --open 은 미리보기로 연다(샌드박스 밖에서 실행해야 열린다).
"""
import argparse
import html
import re
import subprocess
import sys
from pathlib import Path

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = """@page{size:A4;margin:16mm 16mm}body{font-family:"Apple SD Gothic Neo","Noto Sans KR",sans-serif;color:#111;font-size:9.6pt;line-height:1.45}
h1{font-size:17pt;margin:0 0 2mm}.sub{color:#555;margin:0 0 6mm;font-size:9pt}
h2{font-size:13.5pt;margin:0 0 3mm;padding-bottom:1.5mm;border-bottom:1.2pt solid #111}h2 small{font-weight:400;font-size:10pt;color:#555}
.book{page-break-before:always}.book:first-of-type{page-break-before:auto}.part{break-inside:avoid;page-break-inside:avoid}
h3{break-after:avoid;page-break-after:avoid;font-size:10.6pt;margin:3.2mm 0 1mm}ol{margin:0;padding-left:0;list-style:none}li{display:flex;gap:2mm}
li .n{width:9mm;text-align:right;color:#555;flex:none}li .s{color:#666;margin-left:auto;padding-left:3mm;white-space:nowrap;font-size:8.6pt}"""

WIDE = """@page{size:A4 landscape;margin:12mm 14mm}li{border-bottom:.4pt solid #ddd;padding:.6mm 0}
li .t{width:38%;flex:none;font-weight:700}li .g{flex:1;color:#444}li .s{margin-left:0}"""


def parse(text):
    books = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            name, _, memo = line[1:].partition("|")
            books.append({"name": name.strip(), "memo": memo.strip(), "parts": []})
            continue
        if not books:
            sys.exit("첫 줄은 #권 머리여야 합니다")
        title, sep, rest = line.partition(": ")
        if not sep:
            sys.exit(f"부 줄에 ': '가 없습니다: {line[:40]}")
        chs = []
        for it in rest.split(" / "):
            it, _, gist = it.partition(" :: ")
            m = re.match(r"^(.*)\(([^()]*)\)\s*$", it.strip())
            c, s = (m.group(1).strip(), m.group(2).strip()) if m else (it.strip(), "")
            chs.append((c, s, gist.strip()))
        books[-1]["parts"].append((title.strip(), chs))
    return books


def render(books, title, sub):
    e = html.escape
    wide = any(g for b in books for _, chs in b["parts"] for _, _, g in chs)
    css = CSS + (WIDE if wide else "")
    o = [f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{css}</style></head><body>',
         f"<h1>{e(title)}</h1>" + (f'<p class="sub">{e(sub)}</p>' if sub else "")]
    for b in books:
        nch = sum(len(c) for _, c in b["parts"])
        memo = b["memo"] or f'{len(b["parts"])}부 {nch}장'
        o.append(f'<section class="book"><h2>{e(b["name"])} <small>{e(memo)}</small></h2>')
        n = 0
        for i, (pt, chs) in enumerate(b["parts"], 1):
            o.append(f'<div class="part"><h3>제{i}부 · {e(pt)}</h3><ol>')
            for c, s, g in chs:
                n += 1
                gist = f'<span class="g">{e(g)}</span>' if wide else ""
                o.append(f'<li><span class="n">{n}</span><span class="t">{e(c)}</span>{gist}<span class="s">{e(s)}</span></li>')
            o.append("</ol></div>")
        o.append("</section>")
    o.append("</body></html>")
    return "\n".join(o)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("toc")
    ap.add_argument("--out", required=True, help="PDF 경로(같은 이름 .html도 남는다)")
    ap.add_argument("--title", default="새 목차 (초안)")
    ap.add_argument("--sub", default="")
    ap.add_argument("--open", action="store_true")
    a = ap.parse_args()

    books = parse(Path(a.toc).read_text(encoding="utf-8"))
    pdf = Path(a.out).resolve()
    htm = pdf.with_suffix(".html")
    htm.write_text(render(books, a.title, a.sub), encoding="utf-8")
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", htm.as_uri()], check=True, capture_output=True)
    pages = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", pdf.read_bytes()))
    for b in books:
        print(f'{b["name"]}: {len(b["parts"])}부 {sum(len(c) for _, c in b["parts"])}장')
    print(f"{pdf} ({pages}쪽)")
    if a.open:
        subprocess.run(["open", "-a", "Preview", str(pdf)])


if __name__ == "__main__":
    main()
