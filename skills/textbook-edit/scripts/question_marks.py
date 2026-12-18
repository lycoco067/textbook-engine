#!/usr/bin/env python3
"""질문 문장 끝의 마침표를 물음표로 바꾼다 (녹취 교재는 질문도 전부 "." 로 끝나 있다).

사용법: question_marks.py <chapters_dir> [NN ...] [--apply]
- 기본은 미리보기(바꿀 문장만 출력). --apply 를 주면 파일에 쓴다.
- 대상: 문장 끝이 "…ㅂ니까." (입니까·습니까·합니까), "…ㄹ까." / "…ㄹ까요." (일까요·할까요·을까요) 인 것.
  사용자 확정: "…나요 / …느냐 / …인가"는 평서문과 섞여("끝나요.", "만나요.") 오탐이 많아 뺐다.
- 제외: `>` 인용, `#` 제목, `|` 표, `![` 이미지, `<div` 줄. 이유를 말하는 "…이니까요."(ㅂ 받침 없는 니까)도 제외.
"""
import glob
import re
import sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
apply = "--apply" in sys.argv
if not args:
    print(__doc__)
    sys.exit(2)
root, nums = args[0], args[1:]

CAND = re.compile(r"([가-힣])(니까요|니까|까요|까)\.(?=\s|$|[\"”')])")


def jong(ch):
    return (ord(ch) - 0xAC00) % 28


def is_question(prev, tail):
    if tail in ("니까", "니까요"):
        return jong(prev) == 17  # ㅂ 받침: 입/습/합/됩니까. 받침 없는 "이니까요"는 이유절
    return jong(prev) == 8  # ㄹ 받침: 일/할/을/겠을 까(요)


total = 0
for f in sorted(glob.glob(f"{root}/*.md")):
    name = f.split("/")[-1]
    if nums and name[:2] not in nums:
        continue
    out, hit = [], 0
    for l in open(f, encoding="utf-8").read().split("\n"):
        if l.startswith((">", "#", "|", "![", "<div")):
            out.append(l)
            continue

        def sub(m):
            global hit
            if is_question(m.group(1), m.group(2)):
                hit += 1
                if not apply:
                    print(f"{name[:2]}: …{l[max(0, m.start() - 12):m.end() + 2]}")
                return f"{m.group(1)}{m.group(2)}?"
            return m.group(0)

        out.append(CAND.sub(sub, l))
    if apply and hit:
        open(f, "w", encoding="utf-8").write("\n".join(out))
    total += hit
    print(f"{name[:2]} 장 {hit}곳")
print("합계", total, "(적용함)" if apply else "(미리보기 — --apply 로 적용)")
