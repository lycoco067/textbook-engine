#!/usr/bin/env python3
"""정본 4권(구원론·종말론·계시록·마귀론) 원고에서 헬라어·히브리어 원어 자리를 뽑아 원어집 TSV를 만든다.

원고는 읽기만 한다. 철자·음역·뜻은 원고 문장에 실제로 쓰인 것만 담고, 비는 칸은 비워 둔다.
표준 판단 근거는 계시록 glossary, rules/12_glossary 금지 표기 표, 메모리 음역 표준(아래 MEMORY_STD)뿐이다.

실행: python3 .claude/skills/textbook-dict/scripts/build_original_words.py
출력: .claude/skills/textbook-dict/assets/dictionary/source-words_canon4.tsv (+ 같은 폴더 source-words_slots.tsv: 자리 하나당 한 줄)
"""
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]  # 프로젝트 루트
BOOKS = ["구원론", "종말론", "계시록", "마귀론"]
GLOSSARY = ROOT / "claudedocs/계시록/glossary.md"
TERMS = ROOT / ".claude/skills/textbook-rules/rules/12_glossary.md"
OUT_DIR = ROOT / ".claude/skills/textbook-dict/assets/dictionary"
OUT = OUT_DIR / "source-words_canon4.tsv"
OUT_SITES = OUT_DIR / "source-words_slots.tsv"

# 메모리 textbook-transliteration-standard.md (계시록 glossary 기준 표준 음역)
MEMORY_STD = {
    "네페쉬": "메모리 음역 표준(네페시·레페시 오기)",
    "프슈케": "메모리 음역 표준(푸시케·푸쉬케 오기)",
    "루아흐": "메모리 음역 표준(루하흐 오기)",
    "프뉴마": "메모리 음역 표준",
    "프뉴마티콘": "메모리 음역 표준(푸뉴마티콘 오기, 2026-07-21)",
}

SCRIPT = r"Ͱ-Ͽἀ-῿֐-׿̀-ͯ"
RUN = re.compile(rf"[{SCRIPT}]+(?: [{SCRIPT}]+)*")
HANGUL_WORD = re.compile(r"[가-힣]+")
NOT_TRANSLIT = {"헬라어", "히브리어", "원어", "스트롱", "스트롱코드", "코드"}
# 괄호 앞 우리말이 뜻이 아니라 이름 나열의 라벨인 자리(원고: 두증인 → 남자(하르파조, ἁρπάζω) → ...)
NOT_MEANING = {("하르파조", "남자")}
GRAMMAR = {"명사", "형용사", "동사", "수동태", "능동태"}


def lang_of(s):
    if re.search(r"[֐-׿]", s):
        return "히브리어"
    return "헬라어"


def nfc(s):
    return unicodedata.normalize("NFC", s)


def bare(s):
    """악센트·숨표·모음점을 뺀 소문자 꼴(철자 갈림 묶기용)."""
    d = unicodedata.normalize("NFD", s)
    d = "".join(c for c in d if not unicodedata.combining(c) and not ("֑" <= c <= "ׇ"))
    return d.lower().replace("ς", "σ")


def strip_md(s):
    return s.replace("**", "").replace("*", "")


def cells(line):
    if not line.lstrip().startswith("|"):
        return None
    return [c.strip() for c in line.strip().strip("|").split("|")]


def last_hangul(seg):
    ws = HANGUL_WORD.findall(seg)
    return ws[-1] if ws else ""


def word_before_paren(raw, in_table):
    """괄호 바로 앞 우리말 한 덩어리: 굵은 덩어리 / 표 칸 / 괄호에 붙은 낱말 하나."""
    t = raw.rstrip()
    if t != raw:  # 괄호 앞에 띄어쓰기: 표 칸이나 굵은 덩어리만
        if not in_table and t.count("**") % 2 == 0:
            return ""
    if t.count("**") % 2 == 1:
        unit = t[t.rfind("**") + 2:]
    elif in_table:
        unit = t[t.rfind("|") + 1:]
    else:
        unit = re.split(r"[\s\(\)\[\]'\"“”‘’,.:;·—]", t)[-1]
    unit = re.split(r"[→\"“”'‘’]", strip_md(unit))[-1].strip()
    if (len(unit) > 14 or "(" in unit) and t == raw:
        unit = re.split(r"[\s\(\)\[\]'\"“”‘’,.:;·—]", strip_md(t))[-1]
    if not unit or len(unit) > 14 or re.search(r"\d|[①-⑳]", unit) or not HANGUL_WORD.search(unit):
        return ""
    return unit


def analyse(line, m, known):
    """원어 글자 한 자리(m)에서 음역·스트롱·뜻을 원고 글자 그대로 뽑는다."""
    s, e = m.start(), m.end()
    raw_before = line[:s]
    before = strip_md(raw_before)
    after = strip_md(line[e:])
    translit, strongs, means = "", [], []

    # 같은 괄호 안 뒤쪽: (원어, 4150, 빨다·씻다) / (원어, 혼)
    tail = re.match(r"\s*((?:,\s*[^,()|]+)*)\)", after)
    if tail:
        for part in [p.strip() for p in tail.group(1).split(",") if p.strip()]:
            if re.fullmatch(r"\d{3,4}", part):
                strongs.append(part)
            elif HANGUL_WORD.search(part) and part not in GRAMMAR:
                means.append(part)

    # 괄호 안 앞쪽: (음역, 원어 / (음역-원어 / (음역 원어 / (뜻, 음역, 원어
    pm = re.search(r"\(([^()]*?)[,\-]?\s*$", before)
    multi = re.search(r"([가-힣]+)\s*(?:와|과|·)\s*([가-힣]+)\s*\(\s*((?:[^\s(),]+\s*,\s*)*)$", before)
    if multi and RUN.fullmatch(multi.group(3).replace(",", " ").split()[-1] if multi.group(3).strip() else "x") is not None:
        k = len([x for x in multi.group(3).split(",") if x.strip()])
        translit = multi.group(1 + min(k, 1))
    elif pm and re.fullmatch(r"[\d,\s]+", pm.group(1) or "x"):
        # 음역 (1100, 원어 꼴
        out = before[: pm.start()].rstrip()
        if re.search(r"[가-힣]$", out):
            translit = last_hangul(out)
            strongs += re.findall(r"\d{3,4}", pm.group(1))
    elif pm and pm.group(1).strip() and HANGUL_WORD.search(pm.group(1)):
        inner = pm.group(1)
        parts = [p.strip() for p in re.split(r"[,\-]", inner) if p.strip()]
        hp = [p for p in parts if HANGUL_WORD.fullmatch(p.replace(" ", "")) or HANGUL_WORD.search(p)]
        if hp:
            translit = last_hangul(hp[-1])
            for p in hp[:-1]:
                if not re.search(r"\d", p):
                    means.append(p)
            # 괄호 앞 우리말 = 뜻 (영(루아흐-רוּחַ), 몸(소마, σῶμα))
            means.append(word_before_paren(raw_before[: raw_before.rfind("(")], bool(cells(line))))
    elif re.search(r"\(\s*$", before) and re.search(r"(?:[가-힣]+)\s*(?:와|과|·)\s*(?:[가-힣]+)\s*\(\s*$", before) and re.match(r"\s*,\s*[{0}]".format(SCRIPT), after):
        mm = re.search(r"([가-힣]+)\s*(?:와|과|·)\s*([가-힣]+)\s*\(\s*$", before)
        translit = mm.group(1)
    elif re.search(r"\(\s*$", before):
        # 음역(원어 / **음역**(원어 / 카이로스(절기)(원어
        out = before[: before.rfind("(")].rstrip().rstrip("\"'“”‘’").rstrip()
        im = re.search(r"([가-힣]+)\s*\(([^()]+)\)\s*$", out)
        if im:
            a, b = im.group(1), im.group(2).strip()
            if b in known and a not in known:
                translit, means = b, means + [a]
            else:
                translit, means = a, means + [b]
        elif re.search(r"[가-힣]\s*$", out):
            seg = re.split(r"[.,:;!?|()'\"“”‘’]", out)[-1]
            cand = HANGUL_WORD.findall(seg)[-3:]
            translit = max(reversed(cand), key=lambda w: known.get(w, 0)) if cand else ""
    else:
        # 원어(음역) 꼴
        am = re.match(r"\s*\(([가-힣]+)", after)
        if am:
            translit = am.group(1)

    c = cells(line)
    if not translit and c:
        # 표 칸에 원어만 있으면 옆 칸 음역
        idx = None
        for i, cell in enumerate(c):
            if m.group(0) in cell and not HANGUL_WORD.search(strip_md(cell)):
                idx = i
        if idx is not None:
            for j in (idx + 1, idx - 1):
                if 0 <= j < len(c):
                    w = re.match(r"\**([가-힣]+)", c[j])
                    if w:
                        translit = w.group(1)
                        sm = re.search(r"\((\d{3,4})", c[j])
                        if sm:
                            strongs.append(sm.group(1))
                        break
    if c:
        # 같은 줄 표에서 스트롱 번호 칸
        for cell in c:
            if re.fullmatch(r"\d{3,4}", cell):
                strongs.append(cell)

    # 뒤쪽 "는 원어 스트롱 2121"
    am2 = re.match(r"[^.()]{0,20}?스트롱\s*(?:코드)?\s*(\d{3,4})", after)
    if am2:
        strongs.append(am2.group(1))
    # 앞쪽 "NNNN번 **음역**" / "스트롱코드 NNNN번"
    if translit:
        tpos = before.rfind(translit)
        if tpos >= 0:
            sm = re.search(r"(\d{3,4})\s*번?\s*['\"]?$", before[max(0, tpos - 25): tpos].rstrip())
            if sm:
                strongs.append(sm.group(1))
    # 뒤쪽 ", 곧 뜻"
    raw_after = line[e:]
    gb = re.match(r"\s*\)?\**\s*,?\s*곧\s+\*\*([^*]{1,20})\*\*", raw_after)
    gm = re.match(r"\s*\)?\s*,?\s*곧\s+['\"]?([가-힣 ·]{1,14}?)(?:[.,('\"]|입니다|이며|이니|을|를|이|가|의|로|으로)", after)
    if gb:
        means.append(re.sub(r"(을|를|이|가|은|는|의)$", "", gb.group(1).strip()))
    elif gm and gm.group(1).strip():
        means.append(gm.group(1).strip())

    if translit in NOT_TRANSLIT:
        translit = ""
    means = [x.strip("\"'“”‘’() ") for x in means]
    means = [x for x in dict.fromkeys(means) if len(x) >= 1 and x != translit and (translit, x) not in NOT_MEANING and x not in GRAMMAR
             and not re.search(r"\d|스트롱|헬라어|히브리어|원어", x)]
    return translit, list(dict.fromkeys(strongs)), means


def scan_text(path, book, known):
    sites = []
    header = None
    for ln, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        c = cells(line)
        if c is None:
            header = None
        elif header is None:
            header = c
        for m in RUN.finditer(line):
            word = nfc(m.group(0))
            if len(bare(word)) == 0:
                continue
            t, st, me = analyse(line, m, known)
            # 표 머리에 「뜻」 칸이 있으면 그 칸 글자
            if c and header and c is not header and len(c) == len(header):
                for hi, h in enumerate(header):
                    if "뜻" in h and "같은" not in h and m.group(0) not in c[hi]:
                        v = strip_md(c[hi]).strip()
                        if v and len(v) <= 30 and v not in me:
                            me = me + [v]
            sites.append(dict(word=word, translit=t, strongs=st, means=me, book=book,
                              src=f"{book}:{path.name}:{ln}", kind="글자"))
    return sites


EXPLICIT = re.compile(
    r"(?:헬라어|히브리어|원어)(?:로는|로|는|에서는)?(?:\s*(?:헬라어|히브리어|원어)(?:로는|로|는)?)?\s*(?:스트롱\s*코드\s*|스트롱코드\s*)?(?:(\d{3,4})\s*번?\s*)?['\"‘“(]?\**([가-힣]{2,})\**")
STRONG = re.compile(r"(?:스트롱\s*코드|스트롱코드|헬라어|히브리어|원어)[^.。|]{0,12}?(\d{3,4})\s*번?\s*['\"‘“]?\**([가-힣]{2,})\**")
PAREN_STRONG = re.compile(r"([가-힣]{2,})\**\s*[,(]\s*(\d{3,4})\s*[,)]")


def scan_explicit(path, book, known):
    """원어 글자 없이 「헬라어로 X」「NNNN번 X」로만 나오는 자리."""
    sites = []
    for ln, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if RUN.search(line):
            line_wo = RUN.sub(" ", line)
        else:
            line_wo = line
        found = {}
        for rx in (STRONG, EXPLICIT):
            for m in rx.finditer(line_wo):
                num, w = m.group(1), m.group(2)
                w = re.sub(r"(입니다|이며|이고|인데|로서|으로|이니|라는|라|를|을|는|은|가|이|로|와|의|에서)$", "", w) if w not in known else w
                if len(w) >= 2 and w not in NOT_TRANSLIT and (w in known or num):
                    found.setdefault(w, set()).update({num} if num else set())
        for m in PAREN_STRONG.finditer(line_wo):
            if re.search(r"헬라어|히브리어|원어|스트롱", line_wo) and m.group(1) not in NOT_TRANSLIT:
                found.setdefault(m.group(1), set()).add(m.group(2))
        for w, nums in found.items():
            sites.append(dict(word="", translit=w, strongs=sorted(nums), means=[], book=book,
                              src=f"{book}:{path.name}:{ln}", kind="음역만"))
    return sites


def glossary_pairs(known_seed):
    pairs = defaultdict(set)  # bare script -> {(script, translit)}
    if not GLOSSARY.exists():
        return pairs
    for s in scan_text(GLOSSARY, "glossary", known_seed):
        if s["translit"]:
            pairs[nfc(s["word"])].add(s["translit"])
    # | 원어 | 음역 | 꼴
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        c = cells(line)
        if c and len(c) >= 2 and RUN.fullmatch(c[0]) and HANGUL_WORD.fullmatch(c[1]):
            pairs[nfc(c[0])].add(c[1])
    return pairs


def term_pending():
    """12_glossary 저자확인 표: 정해질 때까지 고치지 않는 묶음(읽기만). 낱말 -> 묶음 이름."""
    out = {}
    if not TERMS.exists():
        return out
    sec = False
    for line in TERMS.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            sec = line.startswith("## 저자확인")
            continue
        c = cells(line)
        if sec and c and c[0] not in ("묶음",) and not c[0].startswith("---"):
            name = re.sub(r"\s*\(.*?\)", "", c[0])
            for w in re.split(r"\s*[/,]\s*", name):
                if w.strip():
                    out[w.strip()] = c[0]
    return out


def term_rules():
    """12_glossary 금지 표기 표: 맞는 표기 -> 금지 표기들(읽기만)."""
    good = {}
    if not TERMS.exists():
        return good
    sec = False
    for line in TERMS.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            sec = line.startswith("## 금지 표기")
            continue
        c = cells(line)
        if sec and c and len(c) >= 2 and not c[0].startswith("---") and c[0] != "맞는 표기":
            for g in re.split(r"\s*/\s*", c[0]):
                good[g] = [b.strip("( ") for b in re.split(r"\s*/\s*", c[1])]
    return good


_BODY = None


def body_count(word):
    """4권 원고 전체에서 그 음역이 나온 횟수(원어 글자 유무와 상관없이)."""
    global _BODY
    if _BODY is None:
        _BODY = "\n".join(p.read_text(encoding="utf-8") for b in BOOKS
                           for p in sorted((ROOT / "claudedocs" / b / "chapters").glob("*.md")))
    n = len(re.findall(rf"(?<![가-힣]){word}", _BODY))
    longer = {w for w in re.findall(rf"(?<![가-힣]){word}[가-힣]+", _BODY) if w in _KNOWN}
    return n - sum(len(re.findall(rf"(?<![가-힣]){w}", _BODY)) for w in longer)


_KNOWN = set()


def main():
    # 1차: 알려진 음역 모으기(모호한 "a(b)(원어)" 꼴 판정용)
    files = [(b, p) for b in BOOKS for p in sorted((ROOT / "claudedocs" / b / "chapters").glob("*.md"))]
    known = defaultdict(int)
    for b, p in files:
        for s in scan_text(p, b, {}):
            if s["translit"]:
                known[s["translit"]] += 1
    gl = glossary_pairs(known)
    for v in gl.values():
        for t in v:
            known[t] += 1
    _KNOWN.update(known)
    sites = []
    for b, p in files:
        sites += scan_text(p, b, known)
    for b, p in files:
        sites += scan_explicit(p, b, known)
    # 같은 줄에 글자 자리로 이미 잡힌 음역은 음역만 자리에서 뺀다
    have = {(s["src"], s["translit"]) for s in sites if s["kind"] == "글자"}
    sites = [s for s in sites if s["kind"] == "글자" or (s["src"], s["translit"]) not in have]

    # 쌍 묶기: (원어, 음역)
    rows = {}
    for s in sites:
        key = (s["word"], s["translit"])
        r = rows.setdefault(key, dict(word=s["word"], translit=s["translit"], strongs=set(), means=[],
                                      count=defaultdict(int), srcs=[]))
        r["strongs"].update(s["strongs"])
        for x in s["means"]:
            if x not in r["means"]:
                r["means"].append(x)
        r["count"][s["book"]] += 1
        r["srcs"].append(s["src"])
    # 음역만 쌍을 같은 음역의 글자 쌍에 붙인다(글자 쌍이 하나일 때)
    by_t = defaultdict(list)
    for k in rows:
        if k[0]:
            by_t[k[1]].append(k)
    for k in [k for k in rows if not k[0]]:
        if len(by_t.get(k[1], [])) == 1:
            tgt = rows[by_t[k[1]][0]]
            src = rows.pop(k)
            tgt["strongs"] |= src["strongs"]
            for bk, n in src["count"].items():
                tgt["count"][bk] += n
            tgt["srcs"] += src["srcs"]

    def absorb(dst, src_key):
        src = rows.pop(src_key)
        dst["strongs"] |= src["strongs"]
        for x in src["means"]:
            if x not in dst["means"]:
                dst["means"].append(x)
        for bk, n in src["count"].items():
            dst["count"][bk] += n
        dst["srcs"] += src["srcs"]
        dst["blank"] = dst.get("blank", 0) + sum(src["count"].values())

    # 원어 글자는 있는데 음역을 못 뽑은 자리(A~Ω, ὤψ 등): 같은 철자에 음역이 하나뿐이면 그 줄에 붙인다
    for k in [k for k in rows if k[0] and not k[1]]:
        same = [j for j in rows if j[0] and j[1] and bare(j[0]) == bare(k[0])]
        if len({j[1] for j in same}) == 1:
            absorb(rows[max(same, key=lambda j: sum(rows[j]["count"].values()))], k)

    # 갈림 묶음: 같은 맨 철자(bare) 또는 같은 음역으로 이어진 쌍
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        parent[find(a)] = find(b)

    keys = list(rows)
    strong_of = defaultdict(set)  # 스트롱 -> 원어 글자 있는 쌍
    for k in keys:
        for n in rows[k]["strongs"]:
            if k[0]:
                strong_of[n].add(k)
    for k in keys:
        find(k)
        if k[0]:
            union(k, ("B", bare(k[0])))
        if k[1]:
            union(k, ("T", k[1]))
        if not k[0]:
            # 음역만 자리: 같은 스트롱 번호를 가진 원어 글자 쌍이 하나뿐이면 같은 낱말로 묶는다
            for n in rows[k]["strongs"]:
                if len(strong_of[n]) == 1:
                    union(k, next(iter(strong_of[n])))
    groups = defaultdict(list)
    for k in keys:
        groups[find(k)].append(k)

    good = term_rules()
    pending = term_pending()
    bad2good = {b: g for g, bs in good.items() for b in bs}
    out, ginfo = [], []
    for gi, (g, ks) in enumerate(sorted(groups.items(), key=lambda x: -sum(sum(rows[k]["count"].values()) for k in x[1]))):
        words = {k[0] for k in ks if k[0]}
        trans = {k[1] for k in ks if k[1]}
        bwords = {bare(w) for w in words}
        strongs_g = set().union(*(rows[k]["strongs"] for k in ks))
        strong_split = len(bwords) == 1 and len(strongs_g) > 1
        split = len(words) > 1 or len(trans) > 1 or strong_split
        note, std_t, std_w = "", None, None
        pend = {pending[t] for t in trans if t in pending}
        if split and pend:
            note = "12_glossary 저자확인 「" + " · ".join(sorted(pend)) + "」, 정해질 때까지 고치지 않음"
            note += "; 4권 본문 표기 수 " + ", ".join(f"{t} {body_count(t)}" for t in sorted(trans))
        elif split:
            why = []
            for t in trans:
                if t in MEMORY_STD:
                    std_t, why = t, [MEMORY_STD[t]]
            if not std_t:
                for t in trans:
                    if t in good:
                        std_t, why = t, ["12_glossary 금지 표기 표"]
            if not std_t:
                for t in trans:
                    if t in bad2good:
                        std_t, why = bad2good[t], ["12_glossary 금지 표기 표"]
            gts = set()
            for w in words:
                gts |= gl.get(w, set())
            if not std_t and len(gts) == 1 and next(iter(gts)) in trans:
                std_t, why = next(iter(gts)), ["계시록 glossary"]
            gw = [w for w in words if w in gl]
            if len(words) > 1 and len(gw) == 1:
                std_w = gw[0]
                why.append("철자: 계시록 glossary")
            parts = []
            if len(trans) > 1:
                parts.append(f"음역 표준 {std_t}" if std_t else "음역 확인 필요")
            if len(words) > 1:
                parts.append(f"철자 표준 {std_w}" if std_w else "철자 확인 필요")
            if strong_split:
                parts.append(f"스트롱 번호 확인 필요({', '.join(sorted(strongs_g, key=int))})")
            if not (len(trans) > 1 and std_t) and not (len(words) > 1 and std_w):
                why = []
            note = "; ".join(parts) + (f" (근거: {', '.join(why)})" if why else "")
            if len(trans) > 1:
                note += "; 4권 본문 표기 수 " + ", ".join(f"{t} {body_count(t)}" for t in sorted(trans))
        if not split and pend:
            note = "12_glossary 저자확인 「" + " · ".join(sorted(pend)) + "」 묶음, 이 4권은 한 표기"
        ks_sorted = sorted(ks, key=lambda k: -sum(rows[k]["count"].values()))
        ok = (not split) or ((len(trans) <= 1 or std_t) and (len(words) <= 1 or std_w) and not strong_split and not pend)
        ginfo.append(dict(gid=f"G{gi + 1:03d}", ks=ks_sorted, split=split, ok=ok and bool(trans),
                          std_t=std_t or (next(iter(trans)) if len(trans) == 1 else ""),
                          std_w=std_w or (next(iter(words)) if len(words) == 1 else ""), note=note))
        for k in ks_sorted:
            r = rows[k]
            gloss = ",".join(sorted(gl.get(k[0], set()))) if k[0] else ""
            if r.get("blank"):
                note_r = (note + "; " if note else "") + f"음역 없이 원어만 쓴 자리 {r['blank']}"
            else:
                note_r = note
            out.append([
                r["word"], r["translit"], lang_of(r["word"]) if r["word"] else "",
                ",".join(sorted(r["strongs"], key=int)), " / ".join(r["means"][:4]),
                " ".join(f"{b}{r['count'][b]}" for b in BOOKS if r["count"][b]),
                "; ".join(r["srcs"]),
                ("갈림" if split else "일치"), f"G{gi + 1:03d}", note_r, gloss,
            ])

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    head = ["원어", "음역", "언어", "스트롱", "뜻(원고)", "책별 출현", "출처", "상태", "묶음", "판정 메모", "glossary 음역"]
    with OUT.open("w", encoding="utf-8") as f:
        f.write("\t".join(head) + "\n")
        for r in out:
            f.write("\t".join(r) + "\n")
    with OUT_SITES.open("w", encoding="utf-8") as f:
        f.write("출처\t종류\t원어\t음역\t스트롱\t뜻(원고)\n")
        for s in sites:
            f.write("\t".join([s["src"], s["kind"], s["word"], s["translit"], ",".join(s["strongs"]), " / ".join(s["means"])]) + "\n")
    write_rule_tables(rows, ginfo)
    scripts = {r[0] for r in out if r[0]}
    gcount = len({r[8] for r in out if r[7] == "갈림"})
    print(f"자리 {len(sites)} | 쌍 {len(out)} | 원어 글자 {len(scripts)} | 갈림 묶음 {gcount} -> {OUT}")


RULE = ROOT / ".claude/skills/textbook-rules/rules/13_source-language.md"
MARK_A, MARK_B = "<!-- 자동 생성 시작: build_original_words.py -->", "<!-- 자동 생성 끝 -->"


def write_rule_tables(rows, ginfo):
    """13_source-language.md의 표 세 개(정본·갈림·확인 필요)를 TSV와 같은 데이터로 다시 쓴다. 표시 사이만 바꾼다."""
    if not RULE.exists():
        return
    def books(ks):
        tot = defaultdict(int)
        for k in ks:
            for b, n in rows[k]["count"].items():
                tot[b] += n
        return " ".join(f"{b} {tot[b]}" for b in BOOKS if tot[b])

    def means(ks, n=2):
        ms = []
        for k in ks:
            for x in rows[k]["means"]:
                if x not in ms:
                    ms.append(x)
        return " / ".join(ms[:n])

    def srcs(k, n=3):
        ss = rows[k]["srcs"]
        short = [x.split(":")[0] + " " + re.sub(r"_.*", "", x.split(":")[1]) + "장 " + x.split(":")[2] + "줄" for x in ss]
        return ", ".join(short[:n]) + (f" 외 {len(ss) - n}" if len(ss) > n else "")

    def esc(x):
        return re.sub(r"\s*[—–]\s*", ", ", x.replace("|", "／"))

    canon = ["| 원어 | 음역 | 스트롱 | 뜻(원고) | 근거 책 |", "|---|---|---|---|---|"]
    split = ["| 원어 | 갈린 표기(자리 수) | 표준 | 근거 | 표준 아닌 자리 |", "|---|---|---|---|---|"]
    check = ["| 원어 | 갈린 것 | 어긋나는 근거 | 자리 |", "|---|---|---|---|"]
    for g in ginfo:
        ks = g["ks"]
        st = sorted(set().union(*(rows[k]["strongs"] for k in ks)), key=int)
        if g["ok"]:
            canon.append(f"| {g['std_w']} | {g['std_t']} | {','.join(st)} | {esc(means(ks))} | {books(ks)} |")
        if not g["split"] and g["note"]:
            canon[-1] = canon[-1][:-1] + "(12번 저자확인 묶음) |"
        if g["split"]:
            multi_w = len({k[0] for k in ks if k[0]}) > 1
            variants = ", ".join(f"{(k[0] + ' ') if (k[0] and multi_w) else ''}{k[1] or '(음역 없음)'}({sum(rows[k]['count'].values())})" for k in ks)
            if g["ok"]:
                bad = [k for k in ks if k[1] != g["std_t"] or (k[0] and k[0] != g["std_w"])]
                why = re.search(r"근거: ([^)]*\)?)\)", g["note"])
                bc = re.search(r"4권 본문 표기 수 (.*)$", g["note"])
                if bc:
                    variants += f". 4권 본문 전체 {bc.group(1)}"
                split.append(f"| {g['std_w']} | {variants} | {g['std_t']} | {why.group(1) if why else ''} | "
                             + "; ".join(f"{k[1]}: {srcs(k)}" for k in bad) + " |")
            else:
                check.append(f"| {g['std_w'] or ', '.join(sorted({k[0] for k in ks if k[0]}))} | {variants} | {esc(g['note'])} | "
                             + "; ".join(f"{k[1] or '(음역 없음)'}: {srcs(k)}" for k in ks) + " |")
        elif not g["ok"]:
            k = ks[0]
            check.append(f"| {k[0]} | 원고에 음역 없음 | 원어 글자만 있고 음역·뜻을 대지 않았다 | {srcs(k)} |")
    body = "\n".join([
        MARK_A, "",
        f"## 정본 원어 ({len(canon) - 2})", "",
        "원어 칸이 빈 줄은 원고가 원어 글자 없이 「헬라어로 ~」「NNNN번 ~」으로 음역만 쓴 낱말이다. 글자를 채우지 않는다.", "",
        *canon, "",
        f"## 갈림 ({len(split) - 2})", "",
        "같은 원어에 음역이 둘 이상이거나 같은 음역에 철자가 둘 이상인 묶음 가운데 표준 근거가 있는 것이다. 원고는 고치지 않았다. 고칠지는 사용자가 정한다.", "",
        *(split if len(split) > 2 else ["(없음)"]), "",
        f"## 확인 필요 ({len(check) - 2})", "",
        "갈렸는데 근거가 없거나 근거끼리 어긋나는 것, 원고가 음역을 대지 않은 것이다. 정해질 때까지 정본 표에 올리지 않고 원고도 그대로 둔다.", "",
        *(check if len(check) > 2 else ["(없음)"]), "",
        MARK_B,
    ])
    t = RULE.read_text(encoding="utf-8")
    if MARK_A in t and MARK_B in t:
        t = t[: t.index(MARK_A)] + body + t[t.index(MARK_B) + len(MARK_B):]
        RULE.write_text(t, encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
