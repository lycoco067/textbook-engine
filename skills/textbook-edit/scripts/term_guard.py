#!/usr/bin/env python3
"""용어가드: rules/12_glossary.md 「금지 표기」 표를 읽어 원고에서 금지 표기를 찾는다.

사용법: term_guard.py <폴더 또는 .md>...
- 범위가 "전 책"인 줄: ❌ (하나라도 있으면 종료 코드 1)
- 범위가 "문맥"으로 시작하는 줄: ⚠️ 자리마다 사람이 본다 (종료 코드에 넣지 않음)
- 건너뜀: 프런트매터, `>` 성구 인용 줄
"""
import sys
from pathlib import Path

TABLE = Path(__file__).resolve().parents[2] / "textbook-rules" / "rules" / "12_glossary.md"


def load():
    rows, on = [], False
    for l in TABLE.read_text(encoding="utf-8").splitlines():
        if l.startswith("## "):
            on = l.strip() == "## 금지 표기"
            continue
        if not on or not l.startswith("|") or l.startswith("|---"):
            continue
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(c) < 4 or c[0] == "맞는 표기":
            continue
        bad = [b.strip() for b in c[1].split(" / ") if b.strip()]
        rows.append((c[0], bad, c[3].startswith("문맥")))
    return rows


def files(args):
    for a in args:
        p = Path(a)
        yield from (sorted(p.glob("*.md")) if p.is_dir() else [p])


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    rows = load()
    err = warn = 0
    for f in files(sys.argv[1:]):
        lines = f.read_text(encoding="utf-8").splitlines()
        start = 0
        if lines and lines[0].strip() == "---":
            for i in range(1, len(lines)):
                if lines[i].strip() == "---":
                    start = i + 1
                    break
        for n in range(start, len(lines)):
            l = lines[n]
            if l.startswith(">"):
                continue
            for good, bad, ctx in rows:
                for b in bad:
                    if b in l:
                        if ctx:
                            warn += 1
                        else:
                            err += 1
                        print(f"{'⚠️' if ctx else '❌'} {f}:{n + 1} '{b}' → '{good}' | {l.strip()[:80]}")
    print(f"용어가드: ❌ {err} · ⚠️ {warn} (표 {len(rows)}줄)")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()
