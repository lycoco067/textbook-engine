#!/usr/bin/env python3
"""용어 오타 후보 뽑기: 정본 책의 용어와 한 글자만 다른 드문 꼴을 전 책에서 찾는다.

판정은 하지 않는다. 후보만 TSV로 낸다(오타/원래 말/애매는 문맥을 읽고 사람·에이전트가 가른다).

사용: python3 .claude/skills/textbook-dict/scripts/term_scan.py [--ref 구원론,종말론,계시록,마귀론] [--mode sub|indel|orig] [--out 경로.tsv]
- 정본 용어 = 정본 책들의 **굵은 글씨** 안 낱말(4번 이상) + 정본 책 glossary.md 낱말
- sub(기본) = 전 책(claudedocs/*/chapters/*.md, 특강 포함)에서 2번 이하 나오고, 정본 용어와 길이가 같고 한 글자만 다른 꼴
- indel = 같은 조건에서 정본 용어보다 한 글자 빠지거나 더한 꼴
- 출력 열(sub·indel): 정본 꼴, 후보 꼴, 정본 꼴 나온 수, 후보 꼴 나온 수, 후보가 나온 책:줄, 앞뒤 문맥
- orig = 괄호 안 헬라어·히브리어 낱말(악센트·모음 부호 뗌)마다 붙은 한글 음역을 모아, 음역이 둘 이상인 묶음만 낸다
  출력 열: 원어, 음역, 나온 수, 자리(책/파일:줄, 처음 3곳)
"""
import argparse, collections, glob, re, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4] / "claudedocs"
J = sorted("은 는 이 가 을 를 의 에 도 로 으로 과 와 에서 에게 까지 부터 만 이요 이며 이다 입니다 이에요 예요 이라 라 이나 나 처럼 보다 께서 께 마다 이란 란 이고 인데 적 적인 적으로 들 에는 으로는 로는 에도 이라는 라는 이라고 라고 과의 와의 에서는".split(), key=len, reverse=True)
BAD = set("다고게지기면서아여요죠신하던든냐러려라되시셨사거진심실며매랴더오즉자므")  # 끝 글자가 어미·조사면 용어가 아니다


def stem(w):
    for j in J:
        if w.endswith(j) and len(w) - len(j) >= 3:
            return w[: -len(j)]
    return w


ORIG = re.compile(r"(?:\*\*)?([가-힣]{2,10})(?:\*\*)?\s*\(([^()]*?[\u0370-\u03FF\u1F00-\u1FFF\u0590-\u05FF][^()]*)\)")
ORIG_W = re.compile(r"[\u0370-\u03FF\u1F00-\u1FFF\u0590-\u05FF]+")
NOT_TR = {"헬라어", "히브리어", "원어", "스트롱", "아람어"}


def okey(w):
    w = "".join(ch for ch in unicodedata.normalize("NFD", w) if not unicodedata.combining(ch))
    return w.lower().replace("ς", "σ")


def orig_rows(texts):
    """괄호 원어 하나에 붙은 한글 음역들을 모은다. 괄호 안에 '음역, 원어'가 있으면 안쪽 음역을, 없으면 괄호 바로 앞 낱말을 쓴다."""
    seen = collections.defaultdict(collections.Counter)
    loc = collections.defaultdict(list)
    for f, t in texts.items():
        for i, line in enumerate(t.splitlines(), 1):
            if line.startswith(">"):
                continue
            for m in ORIG.finditer(line):
                inner = m.group(2)
                g = ORIG_W.search(inner)
                before = re.findall(r"([가-힣]{2,10})\**\s*,?\s*$", inner[: g.start()].replace("**", ""))
                tr = before[0] if before and before[0] not in NOT_TR else m.group(1)
                if tr in NOT_TR:
                    continue
                k = okey(g.group(0))
                seen[k][tr] += 1
                loc[(k, tr)].append(f"{Path(f).parts[-3]}/{Path(f).name}:{i}")
    rows = []
    for k, c in seen.items():
        if len(c) < 2:
            continue
        for tr, n in c.most_common():
            rows.append((k, tr, n, " ".join(loc[(k, tr)][:3])))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="구원론,종말론,계시록,마귀론")  # 정본 4권(canon-lock.txt, 2026-12-07)
    ap.add_argument("--mode", default="sub", choices=["sub", "indel", "orig"])
    ap.add_argument("--out", default="-")
    a = ap.parse_args()
    refs = a.ref.split(",")
    files = sorted(glob.glob(str(ROOT / "*/chapters/*.md")))
    texts = {f: Path(f).read_text(encoding="utf-8") for f in files}
    if a.mode == "orig":
        rows = orig_rows(texts)
        head = "원어\t음역\t나온수\t자리\n"
        out = "\n".join("\t".join(map(str, r)) for r in rows)
        if a.out == "-":
            print(head + out)
        else:
            Path(a.out).write_text(head + out + "\n", encoding="utf-8")
            print(f"{len(rows)}줄 → {a.out} (원어 {len({r[0] for r in rows})}묶음)")
        return

    bold = collections.Counter()
    for f, t in texts.items():
        if Path(f).parts[-3] not in refs:
            continue
        for b in re.findall(r"\*\*([^*]+)\*\*", t):
            for w in re.findall(r"[가-힣]{3,7}", b):
                s = stem(w)
                if 3 <= len(s) <= 6:
                    bold[s] += 1
    for r in refs:
        g = ROOT / r / "glossary.md"
        if g.exists():
            for w in re.findall(r"[가-힣]{3,7}", g.read_text(encoding="utf-8")):
                bold[stem(w)] += 4
    terms = {w for w, c in bold.items() if c >= 4 and w[-1] not in BAD}

    cnt, loc = collections.Counter(), collections.defaultdict(list)
    for f, t in texts.items():
        for i, line in enumerate(t.splitlines(), 1):
            for m in re.finditer(r"[가-힣]{3,8}", line):
                s = stem(m.group(0))
                if 3 <= len(s) <= 6:
                    cnt[s] += 1
                    loc[s].append((f, i, line[max(0, m.start() - 30): m.end() + 30]))

    by = collections.defaultdict(list)
    for w in terms:
        by[len(w)].append(w)
    dels = collections.defaultdict(set)  # 정본 용어에서 한 글자 뺀 꼴 → 정본 용어
    for w in terms:
        for j in range(len(w)):
            dels[w[:j] + w[j + 1:]].add(w)

    def near(w):
        if a.mode == "sub":
            return [v for v in by[len(w)] if sum(x != y for x, y in zip(w, v)) == 1]
        # 첫 글자·끝 글자에서 빠지거나 더한 꼴은 조사·어미·합성어(돌감람나무, 성경적→비성경적)라 뺀다
        hit = {v for v in dels.get(w, ()) if v[1:] != w and v[:-1] != w}  # 후보가 가운데 한 글자 빠진 꼴
        hit |= {w[:j] + w[j + 1:] for j in range(1, len(w) - 1)} & terms  # 후보가 가운데 한 글자 더한 꼴
        return sorted(hit)

    rows = []
    for w, c in cnt.items():
        if c > 2 or w in terms or len(w) < 4 or w[-1] in BAD:
            continue
        for v in near(w):
            if cnt[v] >= 6:
                for f, i, ctx in loc[w]:
                    book = Path(f).parts[-3]
                    rows.append((v, w, cnt[v], c, f"{book}/{Path(f).name}:{i}", ctx.replace("\t", " ")))
    rows.sort(key=lambda r: (-r[2], r[0], r[1]))
    out = "\n".join("\t".join(map(str, r)) for r in rows)
    head = "정본\t후보\t정본수\t후보수\t자리\t문맥\n"
    if a.out == "-":
        print(head + out)
    else:
        Path(a.out).write_text(head + out + "\n", encoding="utf-8")
        print(f"{len(rows)}줄 → {a.out} (정본 용어 {len(terms)}개)")


if __name__ == "__main__":
    main()
