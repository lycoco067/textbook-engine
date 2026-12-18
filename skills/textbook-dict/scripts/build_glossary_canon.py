#!/usr/bin/env python3
"""정본 4권 용어집 데이터와 표기 갈림 목록을 만든다. 원고는 읽기만 한다.

사용: python3 -I .claude/skills/textbook-dict/scripts/build_glossary_canon.py
기준 책 = .claude/skills/textbook-rules/assets/canon-lock.txt (2026-12-07 사용자 "4권을 락을 걸고 그걸 기준으로 용어집")
읽는 원고 = <책>/chapters/[0-9][0-9]_*.md (렌더와 같다. 연설문·특강 제외). 프런트매터와 `>` 성구 인용 줄은 건너뛴다.

용어 = 원고에 실제로 나온 것만.
  A. 4권 굵은 글씨(**…**) 구: 3번 이상, 또는 2권 이상에서 2번 이상
  B. 계시록 glossary.md 오른칸 굵은 정타 가운데 4권 원고에 나온 것
  C. rules/12_glossary 「금지 표기」 맞는 표기 가운데 4권 원고에 나온 것
출현 수 = 낱말 머리에서 시작하는 자리만 센다(앞 글자가 한글이 아님).

갈림 = 4권 원고 안에서 같은 뜻을 다른 꼴로 쓴 쌍. 판정하지 않고 표시만 한다.
  ① 12_glossary 금지·저자확인·허용 쌍, glossary 오기·오인식 꼴이 원고에 나온 것
  ② 한 글자 차이: 5번 이상 나온 용어와 한 글자만 바뀌었거나(같은 길이) 가운데 한 글자가 빠지거나 더한 2번 이하 꼴
  ③ 띄어쓰기: 용어를 붙이거나 띄운 꼴
  표시: 오타 확실 = 12_glossary 금지(전 책) 꼴 / 허용 = 12_glossary 허용 / 저자확인 = 12_glossary 저자확인 / 나머지 애매

출력: dictionary/glossary_canon4.tsv, dictionary/term-splits_canon4.md
"""
import collections, glob, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
LMS = HERE.parents[3]  # 프로젝트 루트
CD = LMS / "claudedocs"
RULE = LMS / ".claude/skills/textbook-rules/rules/12_glossary.md"
GLOSS = CD / "계시록/glossary.md"
OUT = HERE.parent / "assets" / "사전"

J = sorted("은 는 이 가 을 를 의 에 도 로 으로 과 와 에서 에게 까지 부터 만 이요 이며 이다 입니다 이라 이나 처럼 보다 께서 마다 이란 이고 인데 에는 으로는 로는 에도 이라는 라는 이라고 라고 과의 와의 에서는".split(), key=len, reverse=True)
BAD = set("다고게지기면서아여요죠신하던든냐러려되시셨거며랴더즉므")
CONTRAST = [set("첫둘셋넷다여일두세네한"), set("일이삼사오육칠팔구십"), set("초재"), set("전후"), set("영혼육"), set("신구"), set("상하"), set("남여")]


def books():
    return [l.strip() for l in (HERE / "canon-lock.txt").read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]


def load_lines(bks):
    rows = []  # (book, file, lineno, text)
    for b in bks:
        for f in sorted(glob.glob(str(CD / b / "chapters/[0-9][0-9]_*.md"))):
            if "연설문" in f:
                continue
            ls = Path(f).read_text(encoding="utf-8").splitlines()
            start = 0
            if ls and ls[0].strip() == "---":
                start = next((i + 1 for i in range(1, len(ls)) if ls[i].strip() == "---"), 0)
            for n in range(start, len(ls)):
                if ls[n].strip() and not ls[n].startswith(">"):
                    rows.append((b, Path(f).name, n + 1, ls[n]))
    return rows


def strip_j(s):
    head, _, last = s.rpartition(" ")
    for j in J:
        if last.endswith(j) and len(last) - len(j) >= 2:
            last = last[: -len(j)]
            break
    return (head + " " + last).strip() if head else last


def ok_term(s):
    return 2 <= len(s.replace(" ", "")) <= 14 and re.search(r"[가-힣]", s) and re.fullmatch(r"[가-힣0-9 ,·]+", s) and s[-1] not in BAD


def rule_tables():
    t = RULE.read_text(encoding="utf-8")
    sec = {}
    cur = None
    for l in t.splitlines():
        if l.startswith("## "):
            cur = l[3:].strip()
            sec[cur] = []
        elif cur:
            sec[cur].append(l)
    ban = []  # (good list, bad list, 전책?)
    for l in sec.get("금지 표기", []):
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if l.startswith("|") and not l.startswith("|---") and len(c) >= 4 and c[0] != "맞는 표기":
            good = [re.sub(r"\s*\(.*?\)\s*$", "", g).strip() for g in c[0].split(" / ")]
            ban.append((good, [b.strip() for b in c[1].split(" / ") if b.strip()], not c[3].startswith("문맥")))
    allow = []  # 한 꼴만 적힌 줄(천국왕국 등)은 그 꼴 하나짜리 집합
    for l in sec.get("허용 (둘 다 맞다, 고치지 않는다)", []):
        m = re.match(r"- ([^:(]+)", l)
        if m:
            allow.append({x.strip() for x in m.group(1).split(" / ")})
    ask = []
    for l in sec.get("저자확인 (정해질 때까지 고치지 않는다)", []):
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if l.startswith("|") and not l.startswith("|---") and c[0] != "묶음":
            for grp in re.sub(r"\(.*?\)", "", c[0]).split(","):
                fs = {x.strip() for x in grp.split(" / ") if x.strip()}
                if len(fs) >= 2:
                    ask.append(fs)
    return ban, allow, ask


def glossary_terms():
    good, wrong = set(), []  # wrong: (오기 꼴, 정타)
    for l in GLOSS.read_text(encoding="utf-8").splitlines():
        if not l.startswith("|") or l.startswith("|---"):
            continue
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(c) < 2:
            continue
        bolds = [b.strip() for b in re.findall(r"\*\*([^*]+)\*\*", c[1])]
        for b in bolds:
            b = re.sub(r"\(.*?\)", "", b).strip()
            if ok_term(b):
                good.add(b)
        if bolds:
            right = re.sub(r"\(.*?\)", "", bolds[0]).split(" = ")[0].strip()
            for f in c[0].split(" / "):  # 오기·오인식 표시가 바로 붙은 꼴만
                if not re.search(r"\((오기|오인식)\)\s*$", f):
                    continue
                f = re.sub(r"\(.*?\)", "", f).strip()
                if ok_term(right) and f != right and set(f) & set(right) and re.fullmatch(r"[가-힣 ]{2,14}", f):
                    wrong.append((f, right))
    return good, wrong


def main():
    bks = books()
    rows = load_lines(bks)
    text_by_book = {b: "\n".join(r[3] for r in rows if r[0] == b) for b in bks}

    # 용어 후보
    bc, bb = collections.Counter(), collections.defaultdict(set)
    for b, _, _, l in rows:
        for s in re.findall(r"\*\*([^*\n]+)\*\*", l):
            s = strip_j(s.strip())
            if ok_term(s):
                bc[s] += 1
                bb[s].add(b)
    cand = {s for s, n in bc.items() if n >= 3 or (len(bb[s]) >= 2 and n >= 2)}
    g_good, g_wrong = glossary_terms()
    ban, allow, ask = rule_tables()
    cand |= g_good
    for good, _, _ in ban:
        cand |= {g for g in good if ok_term(g)}

    pat = {}

    def cnt(s):
        if s not in pat:
            pat[s] = re.compile(r"(?<![가-힣])" + re.escape(s))
        return {b: len(pat[s].findall(text_by_book[b])) for b in bks}

    def first(s):
        p = re.compile(r"(?<![가-힣])" + re.escape(s))
        for b, f, n, l in rows:
            if p.search(l):
                return f"{b}:{f}:{n}"
        return ""

    counts = {s: cnt(s) for s in cand}
    terms = sorted((s for s in cand if sum(counts[s].values()) > 0), key=lambda s: (-sum(counts[s].values()), s))

    # 갈림 쌍: key=frozenset, val=(종류, 표시, 근거)
    pairs = {}

    def add(a, b, kind, mark, why):
        if a == b:
            return
        k = frozenset((a, b))
        if k not in pairs:
            pairs[k] = (kind, mark, why)

    def present(s):
        return sum(cnt(s).values()) > 0

    for good, bad, whole in ban:
        for i, x in enumerate(bad):
            if present(x):
                add(good[i] if len(good) == len(bad) else good[0], x, "①", "오타 확실" if whole else "애매", "12_glossary 금지 표기" + ("" if whole else "(문맥)"))
    for fs in ask:
        p = [x for x in fs if present(x)]
        for i in range(len(p)):
            for j in range(i + 1, len(p)):
                add(p[i], p[j], "①", "저자확인", "12_glossary 저자확인")
    for fs in (x for x in allow if len(x) >= 2):
        p = [x for x in fs if present(x)]
        for i in range(len(p)):
            for j in range(i + 1, len(p)):
                add(p[i], p[j], "①", "허용", "12_glossary 허용")
    for f, right in g_wrong:
        if present(f) and present(right) and f not in right and right not in f:
            add(right, f, "①", "애매", "계시록 glossary 오기·오인식 칸")

    # ② 한 글자 차이 (낱말 단위)
    tok = collections.Counter()
    for _, _, _, l in rows:
        for m in re.finditer(r"(?<![가-힣])[가-힣]{3,9}", l):
            s = strip_j(m.group(0))
            if 3 <= len(s) <= 8:
                tok[s] += 1
    core = {s for s in terms if " " not in s and len(s) >= 3 and sum(counts[s].values()) >= 5}
    by_len = collections.defaultdict(list)
    for s in core:
        by_len[len(s)].append(s)
    dels = collections.defaultdict(set)
    for s in core:
        for j in range(1, len(s) - 1):
            dels[s[:j] + s[j + 1:]].add(s)

    def contrast(x, y):
        return any(x in g and y in g for g in CONTRAST)

    for w, n in tok.items():
        if n > 2 or w in core or len(w) < 3 or w[-1] in BAD:
            continue
        hits = []
        for v in by_len[len(w)]:
            d = [(i, x, y) for i, (x, y) in enumerate(zip(w, v)) if x != y]
            if len(d) == 1 and d[0][0] != len(w) - 1 and not (len(w) == 3 and d[0][0] == 0) and not contrast(d[0][1], d[0][2]):  # 끝 글자만 다르면 조사·어미, 세 글자는 첫 글자 차이도 뺀다
                hits.append(v)
        hits += [v for v in dels.get(w, ()) if v[:-1] != w and v[1:] != w]  # 후보가 한 글자 빠진 꼴
        hits += [v for v in (w[:j] + w[j + 1:] for j in range(1, len(w) - 1)) if v in core and w[:-1] != v and w[1:] != v]  # 한 글자 더한 꼴
        hits = [v for v in set(hits) if tok[v] >= 5]
        if hits:  # 드문 꼴 하나에는 가장 많이 나온 용어 하나만 붙인다
            add(max(hits, key=lambda v: tok[v]), w, "②", "애매", "한 글자 차이")

    # ③ 띄어쓰기
    for s in terms:
        vs = [s.replace(" ", "")] if " " in s else ([s[:i] + " " + s[i:] for i in range(1, len(s))] if len(s) >= 3 else [])
        for v in vs:
            if v != s and present(v):
                add(s, v, "③", "애매", "띄어쓰기")

    # 허용·저자확인 표시가 ②③에도 걸리게
    for k, (kind, mark, why) in list(pairs.items()):
        if mark == "애매":
            for fs in allow:
                if (len(fs) >= 2 and k <= fs) or (len(fs) == 1 and fs & k):
                    pairs[k] = (kind, "허용", why + " · 12_glossary 허용")

    partner = collections.defaultdict(set)
    for k in pairs:
        a, b = sorted(k)
        partner[a].add(b)
        partner[b].add(a)

    OUT.mkdir(exist_ok=True)
    with open(OUT / "glossary_canon4.tsv", "w", encoding="utf-8") as fo:
        fo.write("용어\t" + "\t".join(bks) + "\t첫 출처\t상태\t갈린 꼴\n")
        for s in terms:
            st = "갈림" if partner[s] else "일치"
            fo.write(f"{s}\t" + "\t".join(str(counts[s][b]) for b in bks) + f"\t{first(s)}\t{st}\t{' / '.join(sorted(partner[s]))}\n")

    # md
    pos = {(r[0], r[1], r[2]): i for i, r in enumerate(rows)}
    def sentences(b, f, n, form):
        idx = pos[(b, f, n)]
        l = rows[idx][3]
        ss = re.split(r"(?<=[.?!])\s+", l.strip())
        k = next((i for i, x in enumerate(ss) if form in x), 0)
        prev = ss[k - 1] if k > 0 else (re.split(r"(?<=[.?!])\s+", rows[idx - 1][3].strip())[-1] if idx > 0 and rows[idx - 1][:2] == (b, f) else "")
        nxt = ss[k + 1] if k + 1 < len(ss) else (re.split(r"(?<=[.?!])\s+", rows[idx + 1][3].strip())[0] if idx + 1 < len(rows) and rows[idx + 1][:2] == (b, f) else "")
        cur = ss[k].replace(form, f"**{form}**", 1) if "**" not in ss[k] else ss[k].replace(form, f"【{form}】", 1)
        return " / ".join(x for x in (prev, cur, nxt) if x)

    def hits(form, limit):
        p = re.compile(r"(?<![가-힣])" + re.escape(form))
        out = []
        for b, f, n, l in rows:
            if p.search(l):
                out.append((b, f, n))
                if len(out) >= limit:
                    break
        return out

    def cstr(s):
        c = cnt(s)
        return " · ".join(f"{b} {c[b]}" for b in bks)

    order = {"①": 0, "②": 1, "③": 2}
    names = {"①": "① 12_glossary·glossary에 올라 있는 쌍", "②": "② 한 글자 차이", "③": "③ 띄어쓰기"}
    items = sorted(pairs.items(), key=lambda kv: (order[kv[1][0]], kv[1][1] != "오타 확실", -max(sum(cnt(x).values()) for x in kv[0]), sorted(kv[0])))
    marks = collections.Counter(v[1] for v in pairs.values())
    L = ["# 용어 갈림 (정본 4권)", "",
         f"`build_glossary_canon.py`가 만든 목록이다. 기준 책은 {'·'.join(bks)}(canon-lock.txt, 2026-12-07). 원고는 고치지 않았다. 판정하지 않고 표시만 했다.",
         "", f"모두 {len(pairs)}쌍: " + " · ".join(f"{k} {v}" for k, v in marks.most_common()) + ". `>` 성구 인용 줄은 세지 않았다.",
         "", "표시: 오타 확실 = 12_glossary 금지(전 책) 꼴이 원고에 있다 · 허용·저자확인 = 12_glossary에 이미 정한 대로 · 애매 = 근거 없이 꼴만 갈린다.", ""]
    cur = None
    for k, (kind, mark, why) in items:
        if kind != cur:
            cur = kind
            L += [f"## {names[kind]}", ""]
        a, b = sorted(k, key=lambda x: -sum(cnt(x).values()))
        L += [f"### {a} / {b} · {mark}", "", f"- 근거: {why}", f"- {a}: {cstr(a)}", f"- {b}: {cstr(b)}"]
        lim = 3 if kind == "③" else 8
        for form in (b, a):
            hs = hits(form, lim if form == b else 1)
            for bk, f, n in hs:
                L.append(f"- `{bk}:{f}:{n}` {sentences(bk, f, n, form)}")
        tot = sum(cnt(b).values())
        if tot > lim:
            L.append(f"- ({b} 나머지 {tot - lim}곳 생략)")
        L.append("")
    (OUT / "term-splits_canon4.md").write_text("\n".join(L), encoding="utf-8")
    print(f"용어 {len(terms)}개 (갈림 {sum(1 for s in terms if partner[s])}) → {OUT/'glossary_canon4.tsv'}")
    print(f"갈림 {len(pairs)}쌍 {dict(marks)} → {OUT/'term-splits_canon4.md'}")


if __name__ == "__main__":
    main()
