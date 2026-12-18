#!/usr/bin/env python3
"""사용자가 보드에서 맞다고 한 쌍만 룰 파일에 한 줄씩 넣고, 룰 버전을 한 번 올린다.

사용: python3 -I apply_rules.py claudedocs/<책> --ok 1,3 [--said "사용자가 한 말"] [--dry-run]
  --ok    pairs.json의 id(통합 보드 카드 id와 같다). 검토 보드 순번이 아니니, 순번으로 답을 받았으면 id로 바꿔 넘긴다.
  --said  사용자가 확인하며 한 말 그대로(근거 칸). 없으면 '원고 직접 수정, 보드 확인'.
쌍마다 "룰파일"(예: 35_tone-dictionary)과 "룰"(다음부터 어떻게 쓰는지 한 문장)이 채워져 있어야 한다.
"합침": true 인 쌍은 Claude가 룰 파일의 같은 말 하는 줄을 이미 고쳐 합친 것이라 줄을 더하지 않고 버전만 같이 올린다.
줄 꼴: - YYYY-MM-DD · 사용자 "…" · 전 "…" → 후 "…" · 룰: …   (파일 끝 「## 고친 원고에서 배운 줄」 아래, 제목이 없으면 만든다)
끝나면 pairs.json 해당 쌍 "상태"에 "룰 반영(날짜, 파일)"을 쓰고 rule_version.py bump 를 한 번 돌린다.
"""
import argparse
import datetime
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = HERE.parents[1] / "textbook-rules" / "rules"
BUMP = HERE.parents[1] / "textbook-edit" / "scripts" / "rule_version.py"
HEAD = "## 고친 원고에서 배운 줄"
clip = lambda s, n=120: (s if len(s) <= n else s[:n] + "…").replace('"', "'")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("--ok", required=True)
    ap.add_argument("--said", default="원고 직접 수정, 보드 확인")
    ap.add_argument("--dry-run", action="store_true")
    o = ap.parse_args()
    book = Path(o.book).resolve()
    pj = book / "_edit" / "learn" / "pairs.json"
    pairs = json.loads(pj.read_text(encoding="utf-8"))
    ids = [int(x) for x in o.ok.replace(" ", "").split(",") if x]
    byid = {x["id"]: x for x in pairs}
    today = datetime.date.today().isoformat()
    bad = [i for i in ids if i not in byid or not byid[i].get("룰파일") or not (byid[i].get("룰") or byid[i].get("합침"))]
    if bad:
        sys.exit(f"룰파일·룰이 비었거나 없는 id: {bad}. pairs.json을 먼저 채우세요.")
    add, files = {}, []
    for i in ids:
        x = byid[i]
        stem = x["룰파일"].removesuffix(".md")
        f = RULES / f"{stem}.md"
        if not f.exists():
            sys.exit(f"룰 파일이 없습니다: {f.name} (00_INDEX.md의 파일 이름으로)")
        if stem not in files:
            files.append(stem)
        if x.get("합침"):
            continue
        add.setdefault(f, []).append(
            f'- {today} · 사용자 "{clip(o.said, 80)}" · 전 "{clip(x["before"])}" → 후 "{clip(x["after"])}" · 룰: {x["룰"]}')
    for f, lines in add.items():
        text = f.read_text(encoding="utf-8").rstrip("\n")
        if HEAD not in text:
            text += f"\n\n{HEAD}\n\n사용자가 고친 원고에서 확인받은 줄입니다(textbook-learn-edits). 같은 말을 하는 줄이 생기면 새로 붙이지 말고 그 줄을 고쳐 합칩니다.\n"
        text += "\n" + "\n".join(lines) + "\n"
        print(f"{f.name}: +{len(lines)}줄")
        if not o.dry_run:
            f.write_text(text, encoding="utf-8")
    if o.dry_run:
        print("(dry-run: 아무것도 쓰지 않음)")
        return
    for i in ids:
        byid[i]["상태"] = f"룰 반영({today}, {byid[i]['룰파일']})"
    pj.write_text(json.dumps(pairs, ensure_ascii=False, indent=1), encoding="utf-8")
    msg = f"{', '.join(files)} · 고친 원고에서 배운 줄 {len(ids)}개 (textbook-learn-edits, {book.name})"
    v = subprocess.run([sys.executable, str(BUMP), "bump", msg], capture_output=True, text=True)
    print(v.stdout.strip() or v.stderr.strip())


if __name__ == "__main__":
    main()
