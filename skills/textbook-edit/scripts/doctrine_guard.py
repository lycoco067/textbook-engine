#!/usr/bin/env python3
"""교리가드: 원고 하나(또는 chapters 폴더)를 뼈대교리 「feast-order.md」에 대 본다.

교정 전후 비교가 아니라 원고 한 벌만 본다(전후 보존 검사는 preserve_guard.py).
기준은 .claude/skills/textbook-dict/assets/core-claims/feast-order.md 맨 아래 「🔒 교리가드 기준」 표 두 개다.

  날짜 짝  한 문장 안에서 「대속죄일」 같은 말 바로 곁에 다른 날짜가 붙음 (예: 대속죄일 7월 15일)
  순서     「A 다음/후/뒤 B」「A 전에 B」로 이은 두 말의 날짜 순서가 뒤집힘
  금지 짝  「아침 = 천년왕국」처럼 금지 짝의 두 말을 같다고 이음

다른 학설을 소개하거나 틀린 예를 드는 문장(오류·잘못·아니다·주장 …)은 건너뛴다.
걸린 곳은 feast-order.md 기준으로 원고를 고친다. 원고가 맞아 보이면 고치지 말고 사용자에게 묻는다.

사용: python3 .claude/skills/textbook-edit/scripts/doctrine_guard.py <원고.md|chapters 폴더> [...] [--src feast-order.md]
종료 코드: 걸린 곳이 있으면 1, 없으면 0
"""
import re
import subprocess
import sys
from pathlib import Path

DATE_KO = re.compile(r"(\d{1,2})\s?월\s?(\d{1,2})\s?일")
DATE_SL = re.compile(r"(?<![\d/.])(\d{1,2})/(\d{1,2})(?![\d/])")
NEG = re.compile(r"오류|틀린|틀림|틀렸|잘못|아니다|아닙니다|아니라|아니고|아닌|≠|주장|라고\s?(한다|합니다|하는|했)|이라\s?하면|라\s?하면|설은|설에서|학설|세대주의|무천년|후천년|✗")
AFTER = re.compile(r"^\s*(?:이|가|은|는|을|를|의|에|과|와|이나|부터)?\s*(?:바로\s)?(?:다음|후|뒤|이후|지나|끝나고|끝난\s?뒤|끝난\s?후|이어)|^\s*(?:→|->|⇒)")
BEFORE = re.compile(r"^\s*(?:이|가|은|는|의)?\s*(?:바로\s)?(?:전에|이전에|앞서|보다\s?먼저|에\s?앞서)")
REL = re.compile(r"부터|로부터|에서|까지|째|전|후|뒤|다음|이튿|~|∼|-|엿새|이틀|사흘|나흘|닷새")   # 말과 날짜 사이에 있으면 그 날짜는 그 말의 날짜가 아님
BREAK = re.compile(r"[,，]|(?:고|며|서|면|니|데|지만|다|요)\s")                                  # 절이 끊김
COUNT = re.compile(r"\s?(?:\*\*)?\s?(?:부터|로부터)\s?(?:세|헤아|계산|따지|치)")               # 「1월 16일부터 세며」
KWLIST = re.compile(r"[\s*]*(?:과|와|및|이나|부터|에서|까지|그리고|[,·~∼\-])?[\s*]*")                    # 「나팔절과 대속죄일」「오순절에서 나팔절까지」
SERIES = re.compile(r"\s?(?:\*\*)?\s?[·,~∼\-]\s?(?:\*\*)?\s?(\d{1,2})\s?일")                  # 「7월 1일 · 10일」「7월 1일~10일」
NEAR, FAR = 8, 20       # 날짜 짝: 8자 안이면 무조건, 20자 안이면 축 날짜일 때만


def die(msg):
    sys.exit(f"[doctrine_guard] {msg}")


def repo_root():
    try:
        out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
        return Path(out.stdout.strip())
    except Exception:
        return Path(__file__).resolve().parents[4]


def kw_pattern(word):
    # 띄어쓰기 유무 둘 다: 「공중 재림」 = 「공중재림」, 「제8안식일」 = 「제8 안식일」
    parts = [re.escape(c) for c in word.replace(" ", "")]
    return re.compile(r"\s?".join(parts))


def md_date(s):
    m, d = s.strip().split("/")
    return int(m), int(d)


def load_rules(src):
    text = src.read_text(encoding="utf-8")
    if "## 🔒 교리가드 기준" not in text:
        die(f"{src}에 「## 🔒 교리가드 기준」 섹션이 없음")
    body = text.split("## 🔒 교리가드 기준", 1)[1].split("\n## ", 1)[0]
    pairs, banned, sec, header = {}, [], None, None
    for line in body.splitlines():
        if line.startswith("### "):
            sec, header = line[4:].strip(), None
            continue
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        row = dict(zip(header, cells))
        if sec == "날짜 짝":
            pairs[row["말"]] = {"dates": [md_date(x) for x in row["날짜"].split(",")], "why": row.get("근거", "")}
        elif sec == "금지 짝":
            banned.append(row)
    if not pairs:
        die("「날짜 짝」 표가 비었음")
    kws = sorted(pairs, key=lambda w: -len(w.replace(" ", "")))
    return pairs, [(w, kw_pattern(w)) for w in kws], banned


def axis_dates(pairs):
    return {d for p in pairs.values() for d in p["dates"]}


def find_keywords(sent, kwpats):
    """긴 말부터 겹치지 않게 잡는다(「대속죄일」 안의 「속죄일」 따위를 두 번 세지 않음)."""
    taken, hits = [False] * len(sent), []
    for w, pat in kwpats:
        for m in pat.finditer(sent):
            if any(taken[m.start():m.end()]):
                continue
            for i in range(m.start(), m.end()):
                taken[i] = True
            hits.append((m.start(), m.end(), w))
    return sorted(hits)


def find_dates(sent, axis):
    out = []
    for m in DATE_KO.finditer(sent):
        if "년" in sent[max(0, m.start() - 3):m.start()]:
            continue                      # 1948년 5월 14일 같은 달력 날짜
        mon = int(m[1])
        out.append((m.start(), m.end(), (mon, int(m[2]))))
        pos = m.end()
        while (n := SERIES.match(sent, pos)):
            out.append((n.start(1), n.end(), (mon, int(n[1]))))
            pos = n.end()
    for m in DATE_SL.finditer(sent):
        d = (int(m[1]), int(m[2]))
        if d in axis:                     # 1/3 같은 분수를 날짜로 잘못 잡지 않게 축 날짜만
            out.append((m.start(), m.end(), d))
    return sorted(out)


def date_pairs(s, kws, dates, pairs, axis):
    """틀린 (말, 날짜) 짝을 돌려준다.
    - 문장 어디든 그 말의 제 날짜가 있으면 그 말은 통과(「1월 14일부터 7월 23일까지, 유월절부터」).
    - 말 무리와 날짜 무리가 따로 모여 있으면(「나팔절과 대속죄일(각각 7월 1일, 7월 10일)」) 차례대로 짝짓고,
      개수가 다르면 어느 날짜가 어느 말인지 모르니 건너뛴다.
    - 섞여 있으면 가까운 것부터 짝짓되, 사이에 「부터·째·다음·전·후」나 절 끊김이 있으면 짝이 아니다."""
    if not dates:
        return []
    present = {d[2] for d in dates}
    todo = {i for i, k in enumerate(kws) if not set(pairs[k[2]]["dates"]) & present}
    if not todo:
        return []
    split = max(k[1] for k in kws) <= min(d[0] for d in dates) or min(k[0] for k in kws) >= max(d[1] for d in dates)
    listed = all(KWLIST.fullmatch(s[a[1]:b[0]]) for a, b in zip(kws, kws[1:]))
    if split and listed and max(len(kws), len(dates)) >= 2:
        if len(kws) != len(dates):
            return []
        return [(k[2], d[2]) for i, (k, d) in enumerate(zip(kws, dates))
                if i in todo and d[2] not in pairs[k[2]]["dates"]]
    out, used_k, used_d = [], set(), set()
    for g, i, j in sorted((gap(k, d), i, j) for i, k in enumerate(kws) for j, d in enumerate(dates)):
        if i in used_k or j in used_d or g > FAR:
            continue
        k, d = kws[i], dates[j]
        between = s[min(k[1], d[1]):max(k[0], d[0])]
        if REL.search(between) or BREAK.search(between) or COUNT.match(s, d[1]):
            continue
        used_k.add(i); used_d.add(j)
        if i in todo and (g <= NEAR or d[2] in axis) and d[2] not in pairs[k[2]]["dates"]:
            out.append((k[2], d[2]))
    return out


def gap(a, b):
    return max(0, max(a[0], b[0]) - min(a[1], b[1]))


def fmt(d):
    return f"{d[0]}/{d[1]}"


def sentences(path):
    in_code = in_front = False
    for ln, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if ln == 1 and line.strip() == "---":
            in_front = True
            continue
        if in_front:
            in_front = line.strip() != "---"
            continue
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code or not line.strip():
            continue
        for s in re.split(r"(?<=[.!?。])\s+|\s*;\s*|\s*\|\s*", line):
            if s.strip():
                yield ln, s


def check(path, pairs, kwpats, banned, axis):
    found, skipped = [], 0
    for ln, s in sentences(path):
        kws = find_keywords(s, kwpats)
        if not kws:
            continue
        if NEG.search(s):
            skipped += 1
            continue
        ctx = s.strip()[:90]

        # 날짜 짝
        for w, d in date_pairs(s, kws, find_dates(s, axis), pairs, axis):
            want = ", ".join(fmt(x) for x in pairs[w]["dates"])
            found.append((ln, "날짜 짝", f"{w} ↔ {fmt(d)} (기준 {want})", ctx))

        # 순서: 바로 이어진 두 말 사이에 「다음/후/뒤」 또는 「전에」
        for a, b in zip(kws, kws[1:]):
            between = s[a[1]:b[0]]
            if len(between) > 25:
                continue
            da, db = min(pairs[a[2]]["dates"]), min(pairs[b[2]]["dates"])
            if AFTER.search(between) and da > db:
                found.append((ln, "순서", f"{a[2]}({fmt(da)}) 다음에 {b[2]}({fmt(db)})", ctx))
            elif BEFORE.search(between) and da < db:
                found.append((ln, "순서", f"{a[2]}({fmt(da)}) 전에 {b[2]}({fmt(db)})", ctx))

    # 금지 짝: 「A = B」, 「A는 B」, 「A가 곧 B」처럼 붙여 같다고 이음
    for ln, s in sentences(path):
        if NEG.search(s):
            continue
        for row in banned:
            pa, pb = kw_pattern(row["앞말"]), kw_pattern(row["뒷말"])
            for m in pa.finditer(s):
                rest = s[m.end():m.end() + 14]
                n = pb.search(rest)
                if n and re.fullmatch(r"\s*(=|은|는|이|가|이란|란|이\s?곧|가\s?곧|은\s?곧|는\s?곧|,)?\s*(곧\s*)?", rest[:n.start()]):
                    found.append((ln, "금지 짝", f"{row['앞말']} = {row['뒷말']} → {row['바른 것']}", s.strip()[:90]))
    return found, skipped


def targets(args):
    for a in args:
        p = Path(a)
        if p.is_dir():
            yield from sorted(p.glob("*.md"))
        elif p.suffix == ".md":
            yield p
        else:
            die(f"md 파일이나 폴더가 아님: {a}")


def main(argv):
    src = repo_root() / ".claude/skills/textbook-dict/assets/core-claims/feast-order.md"
    if "--src" in argv:
        i = argv.index("--src")
        src = Path(argv[i + 1]); argv = argv[:i] + argv[i + 2:]
    if not argv:
        die("사용: doctrine_guard.py <원고.md|chapters 폴더> [...] [--src feast-order.md]")
    if not src.exists():
        die(f"기준 문서가 없음: {src}")
    pairs, kwpats, banned = load_rules(src)
    axis = axis_dates(pairs)
    total, files, skipped = 0, 0, 0
    for p in targets(argv):
        files += 1
        found, sk = check(p, pairs, kwpats, banned, axis)
        skipped += sk
        for ln, kind, what, ctx in found:
            print(f"{p}:{ln}  [{kind}] {what}\n    {ctx}")
        total += len(found)
    print(f"\n교리가드 결과: 파일 {files}개 · 걸린 곳 {total}건 · 다른 학설·틀린 예로 보고 건너뛴 문장 {skipped}개 · 기준 {src}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
