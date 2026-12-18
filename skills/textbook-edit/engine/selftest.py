#!/usr/bin/env python3
"""엔진 자가 시험: registry 의 모든 기계 룰에 대해 fixtures.py 의 (어긴 글, 깨끗한 글) 을 먹여
어긴 글은 걸리고 깨끗한 글은 안 걸리는지 본다. 룰·검사를 고친 뒤 항상 돌린다. 시험이 없는 룰이 있으면 실패."""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "scripts"))
import fixtures  # noqa: E402
import registry as RG  # noqa: E402
import textcheck as T  # noqa: E402


def hits(rule, text):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "01_t.md"
        p.write_text(text, encoding="utf-8")
        L = T.parse(p)
        if rule.fn == "image_exists":
            return len(T.c_image_exists(L, p)[0])
        return len(rule.fn(L)[0])


def main():
    fail = []
    for r in RG.RULES:
        if r.id not in fixtures.F:
            fail.append(f"{r.id}: 시험 없음 (fixtures.py 에 한 쌍 추가)")
            continue
        bad, good = fixtures.F[r.id]
        if r.id == "P10":
            import term_guard
            rows = term_guard.load()
            x = next((b for g, bs, ctx in rows if not ctx for b in bs), None)
            bad, good = fixtures.H + f"{x} 입니다.\n", fixtures.H + "맞는 표기입니다.\n"
        nb, ng = hits(r, bad), hits(r, good)
        if nb == 0:
            fail.append(f"{r.id} {r.name}: 어긴 글에서 안 걸림")
        if ng:
            fail.append(f"{r.id} {r.name}: 깨끗한 글에서 걸림({ng})")
    print(f"자가 시험 {len(RG.RULES)}룰:", "통과" if not fail else f"실패 {len(fail)}건")
    for f in fail:
        print(" -", f)
    sys.exit(1 if fail else 0)


main()
