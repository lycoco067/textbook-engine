#!/usr/bin/env python3
"""허락 리스트(2026-12-10): 사용자가 시킨 수정만 들어가게 하고, 허락 밖 변경이 없는지 글자 단위로 본다.

  allowlist_diff.py <책 폴더> <허락.tsv> [허락2.tsv ...] [--ref REF] [--apply]

허락.tsv (탭 구분, # 줄은 메모): 장<TAB>전<TAB>후<TAB>출처
  - 장: 두 자리 장 번호(19). 전: 고치기 전 원고에 딱 한 곳 있는 글(겹치면 앞뒤 문맥을 늘려 적는다).
    후: 고친 글(지움이면 빈칸). 출처: 손교정 사진·쪽 번호 또는 사용자 지시 원문. 줄바꿈은 \\n 으로 적는다.
  - 끼워 넣기는 앞 문맥을 전에, 앞 문맥+넣은 말을 후에 적는다.
  - 두는 곳: <책>/_edit/허락/YYYYMMDD-HHMM_이름.tsv
고치기 전 원고 = --ref (없으면 <책>/_edit/수정전기준.jsonl 의 마지막 기준점 커밋).
그 원고에 허락 항목만 적용한 「기대본」을 만든다.
  --apply  기대본을 원고에 쓴다(허락한 것만 들어간다).
  (없으면) 기대본과 지금 원고를 비교한다. 다른 자리가 허락 밖 변경이다(원어·장절·굵은 말·띄어쓰기 전부).
종료 코드 1 = 허락 밖 변경이 있거나 허락 항목의 「전」이 원고에 한 곳이 아님.
"""
import difflib, json, subprocess, sys
from pathlib import Path


def git(root, *a):
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)


def repo_root(p):
    return Path(git(p, "rev-parse", "--show-toplevel").stdout.strip())


def baseline_ref(book):
    f = book / "_edit" / "수정전기준.jsonl"
    if not f.exists():
        sys.exit(f"기준점 없음: pre_edit_commit.py {book.name} 를 먼저 돌리거나 --ref 를 준다")
    return json.loads(f.read_text(encoding="utf-8").strip().splitlines()[-1])["ref"]


def before_texts(book, ref):
    """{파일명: 기준점 커밋의 본문}. 기준점 뒤에 새로 생긴 장은 빠진다."""
    root = repo_root(book)
    rel = (book / "chapters").resolve().relative_to(root.resolve())
    names = git(root, "-c", "core.quotepath=off", "ls-tree", "--name-only", ref, f"{rel}/").stdout.splitlines()
    return {Path(n).name: git(root, "show", f"{ref}:{n}").stdout for n in names if n.endswith(".md")}


def load_allow(paths):
    out = []
    for p in paths:
        for n, l in enumerate(Path(p).read_text(encoding="utf-8").splitlines(), 1):
            if not l.strip() or l.lstrip().startswith("#"):
                continue
            c = l.split("\t")
            if len(c) < 2 or not c[1]:
                sys.exit(f"{Path(p).name} {n}줄: 장<TAB>전<TAB>후<TAB>출처 형식이 아니다")
            un = lambda s: s.replace("\\n", "\n")
            out.append({"ch": c[0].strip().zfill(2), "old": un(c[1]), "new": un(c[2]) if len(c) > 2 else "",
                        "src": c[3] if len(c) > 3 else "", "at": f"{Path(p).name}:{n}"})
    return out


def expected(before, allow):
    """기준점 원고에 허락 항목만 적용한 기대본과, 적용하지 못한 항목."""
    exp, bad = {}, []
    for name, txt in before.items():
        for a in (x for x in allow if x["ch"] == name[:2]):
            c = txt.count(a["old"])
            if c != 1:
                bad.append(f"{a['at']} ({a['ch']}장): 「{a['old'][:30]}」이 고치기 전 원고에 {c}곳 → 한 곳이 되게 적는다")
                continue
            txt = txt.replace(a["old"], a["new"])
        exp[name] = txt
    chs = {n[:2] for n in before}
    bad += [f"{a['at']}: {a['ch']}장이 기준점 원고에 없다" for a in allow if a["ch"] not in chs]
    return exp, bad


def outside(exp, cur):
    """기대본과 지금 원고가 다른 자리 [(줄, 앞 문맥, 기대, 실제)]."""
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, exp, cur, autojunk=False).get_opcodes():
        if tag != "equal":
            out.append((cur.count("\n", 0, j1) + 1, cur[max(0, j1 - 15):j1].replace("\n", "⏎"), exp[i1:i2], cur[j1:j2]))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ref = sys.argv[sys.argv.index("--ref") + 1] if "--ref" in sys.argv else None
    if ref:
        args.remove(ref)
    if len(args) < 2:
        sys.exit(__doc__)
    book = Path(args[0])
    book = book if book.is_dir() else repo_root(Path.cwd()) / "claudedocs" / args[0]
    allow = load_allow(args[1:])
    before = before_texts(book, ref or baseline_ref(book))
    if not before:
        sys.exit(f"❌ 기준점 커밋에 {book.name}/chapters 원고가 없다 → 비교할 수 없음(--ref 확인)")
    exp, bad = expected(before, allow)
    if "--apply" in sys.argv:
        if bad:
            sys.exit("❌ 적용 안 함\n  - " + "\n  - ".join(bad))
        n = 0
        for name, txt in exp.items():
            f = book / "chapters" / name
            if not f.exists() or f.read_text(encoding="utf-8") != txt:
                f.write_text(txt, encoding="utf-8"); n += 1
        print(f"✅ 허락 항목 {len(allow)}건 적용 · 바뀐 장 {n}개")
        return
    for name, txt in sorted(exp.items()):
        f = book / "chapters" / name
        if not f.exists():
            bad.append(f"{name}: 지금 원고에 없음(이름 바뀜·삭제)"); continue
        for line, ctx, e, c in outside(txt, f.read_text(encoding="utf-8")):
            bad.append(f"{name}:{line} 허락 밖 · 앞 「{ctx}」 기대 「{e[:60]}」 → 실제 「{c[:60]}」")
    if bad:
        print(f"❌ 허락 밖 변경·문제 {len(bad)}건\n  - " + "\n  - ".join(bad))
        sys.exit(1)
    print(f"✅ 허락 항목 {len(allow)}건만 들어감 · 허락 밖 변경 0")


if __name__ == "__main__":
    main()
