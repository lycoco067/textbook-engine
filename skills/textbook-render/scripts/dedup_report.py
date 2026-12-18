#!/usr/bin/env python3
"""중복 후보 진단 — 전체 PDF 이후 '무엇을 합칠지' 결정할 때 쓸 근거를 만든다.

판단 자료만 만든다. 원고를 고치지 않는다.

측정 세 가지
  1) 성구 겹침 — 두 장이 인용한 성경 구절의 교집합 비율
  2) 섹션 제목 겹침 — `## N. 제목` 의 어휘 교집합
  3) 문장 겹침 — 15자 이상 문장의 완전 일치 개수(재서술이 아니라 복붙인 자리)
"""
import glob
import itertools
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bookconf import ROOT, conf  # noqa: E402

CH = ROOT / "chapters"
TOC = ROOT / "목차.md"

VERSE = re.compile(r"[가-힣]{1,4}\s?\d{1,3}:\d{1,3}(?:-\d{1,3})?")


def load_pairs():
    """목차.md 하단 '중복 후보' 표에서 쌍을 읽는다.

    행 형태: `| 1장 ↔ 2장 | 293(…)과 296(…)은 같은 명제의 정면·반증 |`
    왼쪽에 여러 장이 `·`로 묶여 올 수도 있다(`| 1·2장 ↔ 25장 | … |`) — 그때는
    양쪽에서 각각 첫 번째 숫자만 쓴다. `↔` 가 없는 행(다른 책과의 중복 등)은
    장-대-장 쌍이 아니므로 건너뛴다.
    """
    if not TOC.exists():
        return None
    lines = TOC.read_text(encoding="utf-8").splitlines()
    start = next((i for i, l in enumerate(lines)
                  if l.strip().startswith("|") and "중복 후보" in l), None)
    if start is None:
        return None
    pairs = []
    for line in lines[start + 1:]:
        line = line.strip()
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        left, note = cells[0], cells[1]
        if "↔" not in left:
            continue
        sides = left.split("↔")
        if len(sides) != 2:
            continue
        ma, mb = re.search(r"\d+", sides[0]), re.search(r"\d+", sides[1])
        if not ma or not mb:
            continue
        pairs.append((int(ma.group()), int(mb.group()), note))
    return pairs


def load(n: int):
    hits = glob.glob(str(CH / f"{n:02d}_*.md"))
    hits = [h for h in hits if ".lint" not in h and ".proof" not in h]
    if not hits:
        return None
    return Path(hits[0])


def facts(p: Path):
    t = p.read_text(encoding="utf-8")
    verses = set(VERSE.findall(t))
    heads = [l[3:].strip() for l in t.splitlines() if l.startswith("## ")]
    words = set()
    for h in heads:
        words |= {w for w in re.split(r"[\s·,—]+", h) if len(w) > 1}
    sents = set()
    for l in t.splitlines():
        if l.startswith(("#", ">", "|", "!", "-", "*")):
            continue
        for s in re.split(r"(?<=[.!?])\s+", l.strip()):
            s = re.sub(r"\*+", "", s).strip()
            if len(s) >= 15:
                sents.add(s)
    return verses, words, sents, heads


def pct(a, b):
    if not a or not b:
        return 0
    return round(len(a & b) * 100 / min(len(a), len(b)))


def main():
    pairs = load_pairs()
    if pairs is None:
        print(f"[dedup] {TOC} 에서 '중복 후보' 표를 찾지 못했다.")
        print("        '## 이 판의 성격' 절 아래에 다음 형태의 표를 추가하면 진단할 수 있다:")
        print("        | 중복 후보 | 내용 |\n        |---|---|\n        | 1장 ↔ 2장 | 겹치는 이유 |")
        return
    title = conf("BOOK_TITLE", ROOT.name)
    print(f"# {title} 중복 후보 진단\n")
    print("작은 쪽 기준 교집합 비율이다. 성구 겹침이 높고 문장 겹침이 있으면 통합 후보,")
    print("성구만 겹치고 문장이 안 겹치면 같은 본문을 다른 각도로 본 것이라 병렬 유지가 맞다.\n")
    for a, b, note in pairs:
        pa, pb = load(a), load(b)
        if not pa or not pb:
            miss = a if not pa else b
            print(f"## {a}장 ↔ {b}장 — 아직 {miss}장 원고 없음 ({note})\n")
            continue
        va, wa, sa, ha = facts(pa)
        vb, wb, sb, hb = facts(pb)
        shared_s = sa & sb
        print(f"## {a}장 ↔ {b}장")
        print(f"{note}\n")
        print(f"- 성구 겹침 **{pct(va, vb)}%** ({len(va & vb)}개 / {len(va)}·{len(vb)})")
        if va & vb:
            print(f"  - 공통: {', '.join(sorted(va & vb)[:12])}")
        print(f"- 섹션 어휘 겹침 **{pct(wa, wb)}%**")
        print(f"- 완전 일치 문장 **{len(shared_s)}개**")
        for s in sorted(shared_s)[:3]:
            print(f"  - \"{s[:70]}…\"")
        print(f"- {a}장 절: {' / '.join(ha[:6])}")
        print(f"- {b}장 절: {' / '.join(hb[:6])}")
        print()


if __name__ == "__main__":
    main()
