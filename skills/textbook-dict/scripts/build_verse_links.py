#!/usr/bin/env python3
"""정본 4권 연결 장절집: 용어·원어 음역이 원고에서 어느 장절과 함께 나오는지 모은다. 원고는 읽기만 한다.

사용: python3 -I .claude/skills/textbook-dict/scripts/build_verse_links.py
기준 책 = .claude/skills/textbook-rules/assets/canon-lock.txt (2026-12-07 사용자 "기타 연결 장절집도 만들까? 생령의 사람 / 산 채로 존테스 계 19:20 등등. 4권을 기준으로 전부 만들고")
읽는 원고 = <책>/chapters/[0-9][0-9]_*.md (연설문 제외, 프런트매터 제외). `>` 성구 인용 줄도 읽는다(그 절 본문에 말이 그대로 있다는 근거).

어구 = dictionary/glossary_canon4.tsv 용어 + dictionary/source-words_canon4.tsv 음역. 새 말을 만들지 않는다.
연결 = 한 문장(표는 한 줄, 제목은 한 줄) 안에 어구와 장절이 같이 나온 자리.
  인용 = `>` 성구 인용 줄 안에서 같이 나옴
  바로 = 어구와 장절 사이가 12글자 이내 (예: 산 채로(존테스)(계 19:20-21))
  문장 = 같은 문장 안
장절 = 흑백 빌드와 같은 약어 정규식(make_book.REF) + 성경 이름을 다 쓴 꼴(창세기 2장 7절).

출력: dictionary/verse-links_canon4.tsv (어구 하나당 한 줄), dictionary/verse-links_slots.tsv (자리 하나당 한 줄)
"""
import collections, csv, glob, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CD = HERE.parents[3] / "claudedocs"
OUT = HERE.parent / "assets" / "사전"
sys.path.insert(0, str(HERE.parents[1] / "textbook-render/scripts/bw"))
from make_book import BIBLE, REF  # noqa: E402

FULL = {
    "창세기": "창", "출애굽기": "출", "레위기": "레", "민수기": "민", "신명기": "신", "여호수아": "수", "사사기": "삿", "룻기": "룻",
    "사무엘상": "삼상", "사무엘하": "삼하", "열왕기상": "왕상", "열왕기하": "왕하", "역대상": "대상", "역대하": "대하",
    "에스라": "스", "느헤미야": "느", "에스더": "에", "욥기": "욥", "시편": "시", "잠언": "잠", "전도서": "전", "아가": "아",
    "이사야": "사", "예레미야애가": "애", "예레미야": "렘", "에스겔": "겔", "다니엘": "단", "호세아": "호", "요엘": "욜",
    "아모스": "암", "오바댜": "옵", "요나": "욘", "미가": "미", "나훔": "나", "하박국": "합", "스바냐": "습", "학개": "학",
    "스가랴": "슥", "말라기": "말", "마태복음": "마", "마가복음": "막", "누가복음": "눅", "요한복음": "요", "사도행전": "행",
    "로마서": "롬", "고린도전서": "고전", "고린도후서": "고후", "갈라디아서": "갈", "에베소서": "엡", "빌립보서": "빌",
    "골로새서": "골", "데살로니가전서": "살전", "데살로니가후서": "살후", "디모데전서": "딤전", "디모데후서": "딤후",
    "디도서": "딛", "빌레몬서": "몬", "히브리서": "히", "야고보서": "약", "베드로전서": "벧전", "베드로후서": "벧후",
    "요한일서": "요일", "요한이서": "요이", "요한삼서": "요삼", "유다서": "유", "요한계시록": "계", "계시록": "계",
}
FULL_RE = re.compile(r"(?<![가-힣])(" + "|".join(sorted(FULL, key=len, reverse=True)) + r")\s?(\d+)장(?:\s?(\d+(?:\s?[-~–,]\s?\d+)*)절)?")
SHORT_NUM = re.compile(r"^(" + BIBLE + r")\s?(\d+)(.*)$")
SENT = re.compile(r"(?<=[.!?])\s+(?=\S)")
NEAR = 12


def canon_books():
    return [l.strip() for l in (HERE / "canon-lock.txt").read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]


def norm(abbr, ch, rest):
    rest = re.sub(r"\s", "", rest).replace("~", "-").replace("–", "-")
    m = re.fullmatch(r"장(?:(\d[\d,\-]*)절)?", rest)
    if m:
        rest = ":" + m.group(1) if m.group(1) else "장"
    return f"{abbr} {ch}{rest}"


def refs_in(s):
    out = []
    for m in REF.finditer(s):
        mm = SHORT_NUM.match(m.group(1))
        out.append((m.start(), m.end(), norm(mm.group(1), mm.group(2), mm.group(3))))
    for m in FULL_RE.finditer(s):
        rest = "장" + (m.group(3) + "절" if m.group(3) else "")
        out.append((m.start(), m.end(), norm(FULL[m.group(1)], m.group(2), rest)))
    return out


def load_units(bks):
    units = []  # (book, file, lineno, kind, text)
    for b in bks:
        for f in sorted(glob.glob(str(CD / b / "chapters/[0-9][0-9]_*.md"))):
            if "연설문" in f:
                continue
            ls = Path(f).read_text(encoding="utf-8").splitlines()
            start = 0
            if ls and ls[0].strip() == "---":
                start = next((i + 1 for i in range(1, len(ls)) if ls[i].strip() == "---"), 0)
            for n in range(start, len(ls)):
                t = ls[n].strip()
                if not t:
                    continue
                if t.startswith(">"):
                    units.append((b, Path(f).name, n + 1, "인용", t))
                elif t.startswith(("#", "|")):
                    units.append((b, Path(f).name, n + 1, "", t))
                else:
                    for s in SENT.split(t):
                        units.append((b, Path(f).name, n + 1, "", s))
    return units


def load_terms():
    terms, orig = set(), collections.defaultdict(set)
    with open(OUT / "glossary_canon4.tsv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            if len(r["용어"]) >= 2:
                terms.add(r["용어"])
    with open(OUT / "source-words_canon4.tsv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            tr, w = r["음역"].strip(), r["원어"].strip()
            if len(tr) >= 2:
                terms.add(tr)
                orig[tr].add(f"{w}({tr})")
            for mean in r["뜻(원고)"].split(" / "):
                mean = mean.strip()
                if mean and tr:
                    orig[mean].add(f"{w}({tr})")
    return sorted(terms, key=len, reverse=True), orig


def main():
    bks = canon_books()
    terms, orig = load_terms()
    pats = [(t, re.compile(r"(?<![가-힣])" + re.escape(t).replace(r"\ ", r"\s?"))) for t in terms]
    sites = []
    for b, f, n, kind, s in load_units(bks):
        refs = refs_in(s)
        if not refs:
            continue
        for t, p in pats:
            for m in p.finditer(s):
                for rs, re_, ref in refs:
                    gap = rs - m.end() if rs >= m.end() else m.start() - re_
                    k = kind or ("바로" if 0 <= gap <= NEAR else "문장" if gap >= 0 else "")
                    if k:
                        sites.append((t, ref, k, b, f"{b}:{f}:{n}"))
    sites = sorted(set(sites))

    with open(OUT / "verse-links_slots.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["어구", "장절", "연결", "출처"])
        for t, ref, k, _, src in sites:
            w.writerow([t, ref, k, src])

    by = collections.defaultdict(lambda: collections.defaultdict(lambda: {"n": 0, "k": set(), "b": set(), "src": []}))
    for t, ref, k, b, src in sites:
        d = by[t][ref]
        d["n"] += 1
        d["k"].add(k)
        d["b"].add(b)
        d["src"].append(src)
    rank = {"인용": 0, "바로": 1, "문장": 2}
    rows = []
    for t, refs in by.items():
        items = sorted(refs.items(), key=lambda x: (min(rank[k] for k in x[1]["k"]), -x[1]["n"], x[0]))
        strong = [r for r, d in items if d["k"] & {"인용", "바로"} or d["n"] >= 2]
        rows.append([
            t,
            "; ".join(strong),
            "; ".join(f"{r}×{d['n']}({'·'.join(sorted(d['k'], key=rank.get))})" for r, d in items),
            "; ".join(sorted(orig.get(t, ()))),
            " ".join(f"{bk}{sum(1 for _, d in items for s in d['src'] if s.startswith(bk + ':'))}" for bk in bks if any(bk in d["b"] for _, d in items)),
            items[0][1]["src"][0],
        ])
    rows.sort(key=lambda r: (-len(r[1].split("; ")) if r[1] else 0, r[0]))
    with open(OUT / "verse-links_canon4.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["어구", "대표 장절(인용·바로·2번 이상)", "모든 장절(횟수·연결)", "원어", "책별 자리", "첫 출처"])
        w.writerows(rows)
    pairs = sum(len(v) for v in by.values())
    strong = sum(1 for r in rows for x in r[1].split("; ") if x)
    print(f"어구 {len(rows)}개 / 어구-장절 쌍 {pairs}개 (대표 {strong}개) / 자리 {len(sites)}곳 / 장절 {len({s[1] for s in sites})}개")


if __name__ == "__main__":
    main()
