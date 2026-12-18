#!/usr/bin/env python3
"""수정 전 커밋(2026-12-10): 원고를 고치기 전에 지금 상태를 커밋해 전후 비교의 「전」을 남긴다.

  pre_edit_commit.py <책> ["무엇을 하려는지"]

- <책>/chapters 와 목차.md 에 커밋 안 된 것이 있으면 그것만 커밋한다(다른 파일은 건드리지 않는다).
- 기준점 커밋을 <책>/_edit/수정전기준.jsonl 맨 아래에 한 줄로 적는다. 전후 비교·허락 리스트 대조가 이 줄을 읽는다.
교정·손교정·사용자 지시 반영 등 원고를 고치는 일은 시작할 때마다 한 번 돌린다.
커밋 메시지 꼬리말을 바꾸려면 환경변수 PRE_EDIT_TRAILER 에 적는다.
"""
import datetime, json, os, subprocess, sys
from pathlib import Path


def git(root, *a):
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    root = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").stdout.strip())
    book = Path(sys.argv[1])
    book = book if book.is_dir() else root / "claudedocs" / sys.argv[1]
    note = sys.argv[2] if len(sys.argv) > 2 else ""
    paths = [str(p.resolve().relative_to(root.resolve())) for p in (book / "chapters", book / "목차.md") if p.exists()]
    if not paths:
        sys.exit(f"{book}: chapters 없음")
    git(root, "add", "--", *paths)
    if git(root, "diff", "--cached", "--quiet", "--", *paths).returncode:
        tail = os.environ.get("PRE_EDIT_TRAILER", "Co-Authored-By: Claude <noreply@anthropic.com>")
        r = git(root, "commit", "-m", f"chore({book.name}): 수정 전 기준점{' · ' + note if note else ''}\n\n{tail}", "--", *paths)
        if r.returncode:
            sys.exit("커밋 실패:\n" + r.stdout + r.stderr)
        made = "새 커밋"
    else:
        made = "바뀐 것 없음, 지금 커밋이 기준점"
    ref = git(root, "rev-parse", "HEAD").stdout.strip()
    f = book / "_edit" / "수정전기준.jsonl"
    f.parent.mkdir(exist_ok=True)
    with f.open("a", encoding="utf-8") as w:
        w.write(json.dumps({"at": f"{datetime.datetime.now():%Y-%m-%d %H:%M}", "ref": ref, "note": note, "by": "pre_edit_commit"}, ensure_ascii=False) + "\n")
    print(f"✅ 기준점 {ref[:8]} ({made}) → {f.relative_to(root)}")


if __name__ == "__main__":
    main()
