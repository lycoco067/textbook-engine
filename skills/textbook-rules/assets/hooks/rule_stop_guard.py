#!/usr/bin/env python3
"""룰 가드 정지 훅: 원고가 바뀐 턴에 룰이 그대로면 턴을 못 끝내게 막는다 (RULE 2: 고친 것은 모두 룰이 된다).

  rule_stop_guard.py turn-start   UserPromptSubmit 훅. 턴 시작 때 원고·룰·교정이력의 지문을 찍고 막은 횟수를 0으로.
  rule_stop_guard.py stop         Stop 훅. 턴 시작 지문과 비교해
                                  원고가 바뀌었고 ① 룰 파일(rules/*.md, CHANGELOG 제외)도 ② CHANGELOG.md 도 그대로면 막는다.
                                  룰은 고쳤는데 CHANGELOG 가 그대로면(bump 안 함) 그것도 막는다.
                                  바뀐 원고의 책 `_edit/교정이력.md` 가 같은 턴에 늘었으면(rule_version.py stamp) 통과.
                                  한 턴에 두 번까지만 막고, 세 번째는 경고(systemMessage)만 남기고 놓아준다.
turn-start 훅을 안 걸어도 된다. 그러면 직전 Stop 때 찍은 지문이 기준이 된다(첫 Stop 은 지문만 찍고 통과).

환경변수(선택)
  TEXTBOOK_MANUSCRIPT_GLOBS  원고 glob, 콜론으로 여럿. 기본 claudedocs/*/chapters/**/*.md
  TEXTBOOK_RULES_DIR         룰 폴더. 기본 .claude/skills/textbook-rules/rules
경로는 프로젝트 루트(CLAUDE_PROJECT_DIR, 없으면 훅 입력 cwd) 기준. 어떤 오류가 나도 세션은 막지 않는다(항상 exit 0).
훅 입출력 형식: https://code.claude.com/docs/en/hooks (Stop 입력 session_id·cwd·stop_hook_active, 출력 {"decision":"block","reason":…})
"""
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

MAX_BLOCKS = 2


def read_input():
    try:
        raw = sys.stdin.read()
        return json.loads(raw) if raw.strip() else {}
    except Exception:
        return {}


def root_of(d):
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or d.get("cwd") or os.getcwd())


def sha(p):
    try:
        return hashlib.sha1(p.read_bytes()).hexdigest()
    except Exception:
        return None


def book_of(rel):
    """claudedocs/<책>/chapters/01.md → claudedocs/<책> (chapters 앞까지)."""
    parts = Path(rel).parts
    return str(Path(*parts[:parts.index("chapters")])) if "chapters" in parts[1:] else None


def snapshot(root):
    globs = os.environ.get("TEXTBOOK_MANUSCRIPT_GLOBS", "claudedocs/*/chapters/**/*.md").split(":")
    rules = root / os.environ.get("TEXTBOOK_RULES_DIR", ".claude/skills/textbook-rules/rules")
    ms = {}
    for g in globs:
        for p in root.glob(g):
            if p.is_file():
                ms[str(p.relative_to(root))] = sha(p)
    rl = {p.name: sha(p) for p in rules.glob("*.md") if p.name != "CHANGELOG.md"} if rules.is_dir() else {}
    logs = {}
    for b in {book_of(k) for k in ms} - {None}:
        logs[b] = sha(root / b / "_edit" / "교정이력.md")
    return {"ms": ms, "rules": rl, "cl": sha(rules / "CHANGELOG.md"), "logs": logs}


def state_path(root, sid):
    key = hashlib.sha1(f"{root}|{sid}".encode()).hexdigest()[:16]
    d = Path(tempfile.gettempdir()) / "textbook_rule_guard"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{key}.json"


def load(p):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save(p, obj):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def diff(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def cmd_turn_start(d):
    root = root_of(d)
    sp = state_path(root, d.get("session_id") or "nosession")
    save(sp, {"snap": snapshot(root), "blocks": 0})


def cmd_stop(d):
    root = root_of(d)
    sp = state_path(root, d.get("session_id") or "nosession")
    st = load(sp)
    cur = snapshot(root)
    base = st.get("snap")
    if not base:                      # 첫 Stop: 기준만 찍는다
        save(sp, {"snap": cur, "blocks": 0})
        return
    changed = diff(base["ms"], cur["ms"])
    if not changed:
        save(sp, {"snap": cur, "blocks": 0})
        return
    rules_changed = diff(base["rules"], cur["rules"])
    cl_changed = base.get("cl") != cur.get("cl")
    books = sorted({book_of(k) for k in changed} - {None})
    stamped = books and all(base["logs"].get(b) != cur["logs"].get(b) for b in books)
    if (rules_changed and cl_changed) or (stamped and not rules_changed):
        save(sp, {"snap": cur, "blocks": 0})
        return

    blocks = st.get("blocks", 0)
    files = ", ".join(changed[:5]) + (f" 외 {len(changed) - 5}개" if len(changed) > 5 else "")
    if blocks >= MAX_BLOCKS:
        save(sp, {"snap": cur, "blocks": 0})
        print(json.dumps({"systemMessage": f"룰 가드: 원고가 바뀌었는데 룰 줄이 없이 턴이 끝났습니다({files}). 다음 턴에 룰 한 줄과 bump를 챙기세요."}, ensure_ascii=False))
        return
    st["blocks"] = blocks + 1
    save(sp, st)
    if rules_changed and not cl_changed:
        why = (f"룰 파일({', '.join(rules_changed[:3])})은 고쳤는데 룰 버전을 안 올렸습니다. "
               "`python3 .claude/skills/textbook-edit/scripts/rule_version.py bump \"파일 · 무엇이 바뀌었나\"`를 돌리세요.")
    else:
        why = ("RULE 2(고친 것은 모두 룰이 된다): 무엇을 고친 것인지(말투·내용·용어·흐름·중복·지면) 판단해 "
               "`rules/00_INDEX.md`로 맞는 룰 파일을 고르고, 같은 말 하는 줄이 있으면 고쳐 합치고 없으면 "
               "`## 고친 원고에서 배운 줄` 아래에 `- 날짜 · 사용자 \"말\" · 전 \"…\" → 후 \"…\" · 룰: …` 한 줄을 넣은 뒤 "
               "`rule_version.py bump`까지 하세요. 새 룰 없이 기존 룰을 적용한 것뿐이면 "
               "`rule_version.py stamp <책> \"무엇을 고쳤나\"`로 교정이력에 남기면 통과합니다.")
    print(json.dumps({"decision": "block",
                      "reason": f"[룰 가드] 이번 턴에 원고가 바뀌었습니다({files}). {why} (한 턴에 {MAX_BLOCKS}번까지만 막습니다, 지금 {blocks + 1}번째)"},
                     ensure_ascii=False))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        d = read_input()
        {"turn-start": cmd_turn_start, "stop": cmd_stop}.get(cmd, lambda _d: None)(d)
    except Exception:
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
