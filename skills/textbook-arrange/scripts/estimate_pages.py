#!/usr/bin/env python3
"""편성안 쪽수 추정: 공백 제외 글자 수 합 ÷ 기준 책 글자 수 × 기준 책 쪽수.

사용:
  estimate_pages.py --ref claudedocs/육체구원과에덴의회복/1권_새언약 y:awmxoEuPWEc r055 v175 <md경로> ...
  estimate_pages.py --ref 178000:226 -f 권1_소스.txt        # 한 줄에 하나(탭이면 첫 열)
  ... | estimate_pages.py --ref <권폴더> -                    # 표준입력

--ref 가 폴더면 chapters/*.md 글자 수와 그 폴더 `_흑백고딕/*통합*.pdf` 쪽수를 쓴다(--ref-pdf로 지정 가능).
PDF 쪽수는 `/Type /Page` 개수로 세고, 0이면 pdfinfo로 다시 센다.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from srcpath import ROOT, chars, resolve  # noqa: E402


def pdf_pages(pdf):
    n = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", Path(pdf).read_bytes()))
    if n:
        return n
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    m = re.search(r"Pages:\s+(\d+)", out)
    return int(m.group(1)) if m else 0


def ref_ratio(ref, ref_pdf):
    if re.fullmatch(r"\d+:\d+", ref):
        c, p = map(int, ref.split(":"))
        return c, p, "직접 지정"
    d = Path(ref) if Path(ref).exists() else ROOT / ref
    files, _ = resolve(str(d))
    c = sum(chars(f) for f in files)
    pdf = Path(ref_pdf) if ref_pdf else next(iter(sorted((d / "_흑백고딕").glob("*통합*.pdf"))), None)
    if not pdf or not pdf.exists():
        sys.exit(f"기준 PDF를 못 찾음: {d}/_흑백고딕/*통합*.pdf (--ref-pdf로 지정)")
    return c, pdf_pages(pdf), pdf.name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True, help="기준 책(권) 폴더 또는 '글자수:쪽수'")
    ap.add_argument("--ref-pdf")
    ap.add_argument("-f", "--file", help="소스 목록 파일(한 줄에 하나, 탭이면 첫 열)")
    ap.add_argument("items", nargs="*")
    a = ap.parse_args()

    items = list(a.items)
    if "-" in items:
        items.remove("-")
        items += [l.split("\t")[0] for l in sys.stdin if l.strip()]
    if a.file:
        items += [l.split("\t")[0] for l in open(a.file, encoding="utf-8") if l.strip() and not l.startswith("#")]

    rc, rp, rname = ref_ratio(a.ref, a.ref_pdf)
    print(f"# 기준: {rc:,}자 = {rp}쪽 ({rname}) → 1쪽 ≈ {rc / rp:,.0f}자")
    total = 0
    for it in items:
        files, why = resolve(it)
        if not files:
            print(f"{it}\t-\t{why}")
            continue
        c = sum(chars(f) for f in files)
        total += c
        print(f"{it}\t{c:,}\t{rp * c / rc:.1f}쪽\t{files[0].name if len(files) == 1 else f'{len(files)}개 파일'}")
    print(f"# 합계 {total:,}자 ≈ {rp * total / rc:.0f}쪽")


if __name__ == "__main__":
    main()
