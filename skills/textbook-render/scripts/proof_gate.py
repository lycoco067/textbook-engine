#!/usr/bin/env python3
"""렌더 전 교정 관문. render_book.sh 가 PDF를 뽑기 전에 반드시 돌리고, 하나라도 걸리면 렌더를 멈춘다.

검사 (규칙 정본: textbook-edit 스킬 rules/30_author-patterns.md):
  1. 교정 실행 도장  — $BOOK_ROOT/_edit/report.md 가 있어야 한다(textbook-edit 를 돌린 책).
  2. 잔여물         — (삭제) [판독 확인 (판독 같은 작업 표시가 원고에 남으면 안 된다.
  3. 굵게 짝         — 줄마다 ** 개수가 짝수여야 한다.
  4. 성구 범위 기호   — 범위는 ~ (2026-10-21 저자 결정). 1:1-3 / 3장 1-5절 꼴이 있으면 걸린다.

사용:  proof_gate.py            검사만 (문제 있으면 종료 코드 1)
       proof_gate.py --fix    4번(범위 기호)만 자동으로 ~ 로 바꾼 뒤 다시 검사
우회:  render_book.sh 를 SKIP_GATE=1 로 실행 (사용자가 명시했을 때만)
새 기계 검사 규칙이 생기면 아래 CHECKS 에 한 줄 추가한다.
"""
import os, re, sys
from pathlib import Path

ROOT = Path(os.environ.get("BOOK_ROOT", os.getcwd()))
CH = sorted((ROOT / "chapters").glob("*.md"))
RANGE = re.compile(r"(\d+:\d+)-(\d+)|(\d+장 \d+)-(\d+절)")
LEFT = re.compile(r"\(삭제\)|\[판독|\(판독")


def fix_ranges():
    n = 0
    for f in CH:
        t = f.read_text(encoding="utf-8")
        t2, k = RANGE.subn(lambda m: f"{m.group(1)}~{m.group(2)}" if m.group(1) else f"{m.group(3)}~{m.group(4)}", t)
        if k:
            f.write_text(t2, encoding="utf-8"); n += k
    print(f"[gate] 범위 기호 - → ~ {n}곳")


def main():
    if "--fix" in sys.argv:
        fix_ranges()
    bad = []
    if not (ROOT / "_edit" / "report.md").exists():
        bad.append("교정 미실행: _edit/report.md 없음 → textbook-edit 스킬을 먼저 돌린다")
    for f in CH:
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if LEFT.search(line):
                bad.append(f"{f.name}:{i} 작업 표시 잔여 — {line.strip()[:50]}")
            if line.count("**") % 2:
                bad.append(f"{f.name}:{i} 굵게(**) 짝 안 맞음 — {line.strip()[:50]}")
            if RANGE.search(line):
                bad.append(f"{f.name}:{i} 성구 범위는 ~ — {RANGE.search(line).group(0)}  (proof_gate.py --fix)")
    if bad:
        print(f"[gate] ❌ {len(bad)}건 — 렌더 중단")
        for b in bad[:40]:
            print("  -", b)
        if len(bad) > 40:
            print(f"  … 외 {len(bad) - 40}건")
        sys.exit(1)
    print(f"[gate] ✅ 통과 (장 {len(CH)}개)")


if __name__ == "__main__":
    main()
