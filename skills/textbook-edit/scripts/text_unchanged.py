#!/usr/bin/env python3
"""공백만 바꾸는 작업(단락 나누기)과 태그만 넣는 작업(형광펜 <mark>)이 글자를 건드리지 않았는지 검사한다.

사용법: text_unchanged.py <base_dir> <after_dir> [NN ...] [--mark]
- 두 폴더의 chapters/*.md 를 공백을 모두 지운 채로 비교한다. 한 글자라도 다르면 ❌.
- --mark: 비교 전에 <mark>, </mark> 를 지우고, `>` 인용·`#` 제목·`|` 표·`![` 이미지 줄 안에
  <mark> 가 들어갔는지(침범)와 여닫는 짝이 맞는지도 검사한다.
- NN 을 주면 그 장만, 없으면 base_dir 의 모든 장.
작업 전에 chapters/ 를 base_dir 로 복사해 두는 것이 전제다(교정 원본 _edit/before 와 별개).
종료 코드: 문제가 있으면 1
"""
import glob
import re
import sys
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
mark = "--mark" in sys.argv
if len(args) < 2:
    print(__doc__)
    sys.exit(2)
base, after, nums = Path(args[0]), Path(args[1]), args[2:]

files = sorted(base.glob("*.md"))
if nums:
    files = [f for f in files if f.name[:2] in nums]

bad = 0
for bf in files:
    af = after / bf.name
    if not af.exists():
        print(f"❌ {bf.name}: 대상 없음")
        bad += 1
        continue
    cur = af.read_text(encoding="utf-8")
    body = cur.replace("<mark>", "").replace("</mark>", "") if mark else cur
    same = re.sub(r"\s+", "", bf.read_text(encoding="utf-8")) == re.sub(r"\s+", "", body)
    notes = []
    ok = same
    if mark:
        invaded = sum(1 for l in cur.split("\n") if l.startswith((">", "#", "|", "![")) and "<mark>" in l)
        paired = cur.count("<mark>") == cur.count("</mark>")
        notes.append(f"형광펜 {cur.count('<mark>')}곳")
        if invaded:
            notes.append(f"인용·제목·표 침범 {invaded}")
        if not paired:
            notes.append("여닫는 짝 안 맞음")
        ok = same and not invaded and paired
    else:
        notes.append(f"빈 줄 {bf.read_text(encoding='utf-8').count(chr(10) * 2)}→{cur.count(chr(10) * 2)}")
    print(("✅" if ok else "❌"), bf.name[:2], "글자동일" if same else "글자 달라짐", *notes)
    bad += not ok

print("\n결과:", "통과" if not bad else f"{bad}개 장 확인 필요")
sys.exit(1 if bad else 0)
