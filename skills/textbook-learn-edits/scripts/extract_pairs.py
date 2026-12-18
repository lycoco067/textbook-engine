#!/usr/bin/env python3
"""사용자가 손으로 고친 원고에서 전/후 문장 쌍을 뽑는다 (마지막 커밋과 지금 원고 비교).

사용: python3 -I extract_pairs.py claudedocs/<책> [--base HEAD] [--ch 1,3]
  --base  비교 기준 커밋(기본 HEAD = 마지막 커밋). 이미 커밋해 버렸으면 HEAD~1.
  --ch    장 번호만 골라서.
산출: <책>/_edit/learn/pairs.json
  [{"id": 1, "장": 1, "file": "chapters/01_x.md", "before": "...", "after": "...", "문단": "고친 뒤 문단",
    "추정": "말투|용어|흐름|중복|", "갈래": "", "룰파일": "", "룰": "", "q": "", "상태": ""}]
  추정은 기계가 붙인 힌트일 뿐이다. 갈래·룰파일·룰·q는 Claude가 판단해 채운다(SKILL.md 3번).
같은 책에 pairs.json이 있으면 이미 채운 판단(갈래·룰파일·룰·q·상태)은 before/after가 같은 쌍에 그대로 옮긴다.
"""
import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

SENT = re.compile(r'(?<=[.?!。])\s+|(?<=[.?!]["\'”’)])\s+')
KEEP = ("갈래", "룰파일", "룰", "q", "상태", "합침")


def git(*a, cwd):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)


def sents(lines):
    out = []
    for ln in lines:
        ln = ln.strip()
        if ln:
            out += [s for s in SENT.split(ln) if s.strip()]
    return out


def guess(b, a, new_text, old_text):
    """기계 힌트. 확실한 꼴만 붙이고 나머지는 빈칸(Claude가 판단)."""
    if not b or not a:
        if b and not a:   # 지운 문장: 남은 원고에 비슷한 문장이 있으면 중복
            best = max((difflib.SequenceMatcher(None, b, s).ratio() for s in sents(new_text.splitlines())), default=0)
            return "중복" if best >= 0.75 else ""
        return ""
    if re.sub(r"\s", "", b) == re.sub(r"\s", "", a):
        return "용어"      # 띄어쓰기만
    if re.sub(r"[^\w]", "", b) == re.sub(r"[^\w]", "", a):
        return "용어"      # 문장부호만
    if b in new_text.replace(a, "") and a in old_text.replace(b, ""):
        return "흐름"      # 자리만 옮김
    sm = difflib.SequenceMatcher(None, b, a)
    pre = sm.find_longest_match(0, len(b), 0, len(a))
    if pre.a == 0 and pre.b == 0 and pre.size >= max(len(b), len(a)) - 6:
        return "말투"      # 끝(어미)만 바뀜
    return ""


def pairs_of(old, new):
    ol, nl = old.splitlines(), new.splitlines()
    res = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ol, nl, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        os_, ns_ = sents(ol[i1:i2]), sents(nl[j1:j2])
        para = " ".join(x.strip() for x in nl[j1:j2] if x.strip())[:400]
        for op2, a1, a2, b1, b2 in difflib.SequenceMatcher(None, os_, ns_, autojunk=False).get_opcodes():
            if op2 == "equal":
                continue
            if op2 == "replace" and a2 - a1 == b2 - b1:   # 문장 수가 같으면 한 문장씩 짝
                chunks = [(os_[a1 + k], ns_[b1 + k]) for k in range(a2 - a1)]
            else:
                chunks = [(" ".join(os_[a1:a2]), " ".join(ns_[b1:b2]))]
            for b, a in chunks:
                if b.strip() != a.strip():
                    res.append({"before": b, "after": a, "문단": para, "추정": guess(b, a, new, old)})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("--base", default="HEAD")
    ap.add_argument("--ch")
    o = ap.parse_args()
    book = Path(o.book).resolve()
    top = git("rev-parse", "--show-toplevel", cwd=book)
    if top.returncode:
        sys.exit("git 저장소가 아닙니다. 원고를 고치기 전에 한 번 커밋해 두어야 비교할 수 있습니다.")
    top = Path(top.stdout.strip())
    want = {int(x) for x in o.ch.split(",")} if o.ch else None
    changed = git("diff", "--name-only", o.base, "--", str(book / "chapters"), cwd=top).stdout.split()
    changed += git("ls-files", "--others", "--exclude-standard", "--", str(book / "chapters"), cwd=top).stdout.split()
    out, n = [], 0
    for rel in sorted(set(changed)):
        if not rel.endswith(".md"):
            continue
        p = top / rel
        m = re.match(r"(\d+)", p.name)
        ch = int(m.group(1)) if m else 0
        if want and ch not in want:
            continue
        old = git("show", f"{o.base}:{rel}", cwd=top)
        old = old.stdout if old.returncode == 0 else ""
        new = p.read_text(encoding="utf-8") if p.exists() else ""
        for pr in pairs_of(old, new):
            n += 1
            out.append({"id": n, "장": ch, "file": str(p.relative_to(book)), **pr,
                        "갈래": "", "룰파일": "", "룰": "", "q": "", "상태": ""})
    dst = book / "_edit" / "learn" / "pairs.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():   # 이미 판단해 둔 쌍은 그대로 옮긴다
        prev = {(x["before"], x["after"]): x for x in json.loads(dst.read_text(encoding="utf-8"))}
        for x in out:
            for k in KEEP:
                if k in prev.get((x["before"], x["after"]), {}):
                    x[k] = prev[(x["before"], x["after"])][k]
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    files = len({x["file"] for x in out})
    print(f"쌍 {len(out)}개 · 원고 {files}개 · 기준 {o.base} → {dst}")
    for x in out[:40]:
        print(f"  {x['id']:>3} {x['장']}장 [{x['추정'] or '?'}] {x['before'][:40]!r} → {x['after'][:40]!r}")


if __name__ == "__main__":
    main()
