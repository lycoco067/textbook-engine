#!/usr/bin/env python3
"""룰 버전: 룰 폴더 전체에 버전 하나. 룰이 바뀔 때마다 0.01씩 올린다(1.99 다음은 2.00).

정본은 rules/CHANGELOG.md 맨 위 「현재 룰 버전: **vX.XX**」 줄이고, 바뀔 때마다
`- vX.XX · YYYY-MM-DD HH:MM · 파일 · 무엇이 바뀌었나` 줄을 이력 맨 위에 쓴다.
책마다 <책>/_edit/교정이력.md 에 그 책에 마지막으로 적용한 버전을 남긴다.

사용:
  rule_version.py current                       지금 룰 버전
  rule_version.py bump "파일 · 무엇이 바뀌었나"  버전 +0.01, CHANGELOG 맨 위에 한 줄 (파일 칸에 70_repetition처럼 룰 파일 이름을 쓴다)
  rule_version.py diff <책 폴더>                 그 책 마지막 적용 버전 뒤로 바뀐 룰 줄만 출력
  rule_version.py list                          룰 파일별로 마지막으로 바뀐 버전
  rule_version.py stamp <책 폴더> "무엇을 돌렸나(장 범위 등)"   교정이력.md 에 지금 버전으로 한 줄.
                                                 앞 기록보다 버전이 오르면 바뀐 룰 파일과 건수를 괄호로 자동으로 붙인다
"""
import re, sys, datetime
from pathlib import Path

CL = Path(__file__).resolve().parents[2] / "textbook-rules" / "rules" / "CHANGELOG.md"
HEAD = re.compile(r"현재 룰 버전: \*\*v(\d+)\.(\d{2})\*\*")
LINE = re.compile(r"^- v(\d+)\.(\d{2}) · ")


RULES = CL.parent
STEMS = sorted(f.stem for f in RULES.glob("[0-9][0-9]_*.md"))


def files_in(line):
    """CHANGELOG 한 줄이 건드린 룰 파일(70_repetition 등). 'SKILL'도 센다."""
    out = [st for st in STEMS if st in line or st.split("_")[0] + "_" + st.split("_")[1][:2] in line]
    if "SKILL" in line:
        out.append("SKILL")
    return out or ["기타"]


def ver_of(line):
    m = LINE.match(line)
    return int(m.group(1)) * 100 + int(m.group(2)) if m else None


def summary(text, after, upto):
    """after 초과 ~ upto 이하 버전 줄을 파일별로 센다 → '70_repetition 2건, 35_tone-dictionary 1건'"""
    cnt = {}
    for l in text.splitlines():
        v = ver_of(l)
        if v and after < v <= upto:
            for f in files_in(l):
                cnt[f] = cnt.get(f, 0) + 1
    return ", ".join(f"{k} {n}건" for k, n in sorted(cnt.items()))


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def cur(text):
    m = HEAD.search(text)
    if not m:
        sys.exit("CHANGELOG.md 에 「현재 룰 버전: **vX.XX**」 줄이 없다")
    return int(m.group(1)) * 100 + int(m.group(2))


fmt = lambda n: f"v{n // 100}.{n % 100:02d}"


def book_version(book):
    log = Path(book) / "_edit" / "교정이력.md"
    if not log.exists():
        return None
    vs = [int(a) * 100 + int(b) for a, b in re.findall(r"^- v(\d+)\.(\d{2}) · ", log.read_text(encoding="utf-8"), re.M)]
    return max(vs) if vs else None


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd, text = sys.argv[1], CL.read_text(encoding="utf-8")
    if cmd == "current":
        print(fmt(cur(text)))
    elif cmd == "bump":
        what = sys.argv[2]
        n = cur(text) + 1
        text = HEAD.sub(f"현재 룰 버전: **{fmt(n)}**", text, count=1)
        i = text.index("\n- ")  # 이력 첫 줄 앞
        text = text[:i] + f"\n- {fmt(n)} · {now()} · {what}" + text[i:]
        CL.write_text(text, encoding="utf-8")
        print(fmt(n))
    elif cmd == "diff":
        b = book_version(sys.argv[2])
        c = cur(text)
        if b is None:
            print(f"교정이력 없음 — 이 책은 버전 기록 전에 교정됐다. 지금 룰 {fmt(c)}로 전체 교정 후 stamp 한다.")
            return
        print(f"이 책 {fmt(b)} → 지금 룰 {fmt(c)}")
        rows = [l for l in text.splitlines() if (m := LINE.match(l)) and int(m.group(1)) * 100 + int(m.group(2)) > b]
        print("\n".join(rows) if rows else "바뀐 룰 없음")
    elif cmd == "list":
        c = cur(text)
        print(f"지금 룰 버전 {fmt(c)} (룰 폴더 전체에 하나)")
        last = {}
        for l in text.splitlines():
            v = ver_of(l)
            if v and v > 100:
                for f in files_in(l):
                    last.setdefault(f, v)  # 이력은 최신이 위
        for st in STEMS + ["SKILL"]:
            v = last.get(st)
            print(f"{st:<12} 마지막으로 바뀐 버전 {fmt(v) if v else 'v1.00 (기준선 그대로)'}")
    elif cmd == "stamp":
        book, what = Path(sys.argv[2]), sys.argv[3]
        b, c = book_version(book), cur(text)
        if b is not None and c > b:
            what += f" (바뀐 룰 {fmt(b)}→{fmt(c)}: {summary(text, b, c)})"
        elif b is not None and c == b:
            what += " (룰 변화 없음)"
        log = book / "_edit" / "교정이력.md"
        log.parent.mkdir(parents=True, exist_ok=True)
        if not log.exists():
            log.write_text(f"# {book.name} 교정이력\n\n룰 버전은 `.claude/skills/textbook-rules/rules/CHANGELOG.md` 맨 위. 다음 교정 전에 `rule_version.py diff {book}`로 그 뒤 바뀐 룰만 본다.\n\n", encoding="utf-8")
        with log.open("a", encoding="utf-8") as f:
            f.write(f"- {fmt(cur(text))} · {now()} · {what}\n")
        print(log)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
