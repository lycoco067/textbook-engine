"""장 원고 파서 + 문구·구조 검사. 각 검사는 (건수, [(줄, 내용)]) 를 돌려준다.

줄 분류: front(프런트매터) head(#) quote(>) table(|) code(```안) img(![) html(<) bullet blank hr prose
요약 구역: `## 한눈에 보기` 부터 끝까지(불릿 허용, R10 예외).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

SUMMARY = re.compile(r"^##\s*한눈에 보기")
BULLET = re.compile(r"^\s*(?:[-*+]\s+|[①-⑳]\s+|\d+[.)]\s+(?=.{0,70}$))")
HON = re.compile(r"(니다|니까|세요|에요|예요|어요|아요|해요|죠|네요|거든요|군요|십시오|시오|ㅂ시다|합시다|까요|는데요|인데요|요)$")
BAN = re.compile(r"(?<![가-힣])(?:[가-힣]*[ㄱ-ㅎ가-힣])다$")


class Line:
    __slots__ = ("no", "text", "kind", "summary")

    def __init__(self, no, text, kind, summary):
        self.no, self.text, self.kind, self.summary = no, text, kind, summary


def parse(path):
    return parse_lines(Path(path).read_text(encoding="utf-8").splitlines())


def parse_lines(raw):
    out, i, n = [], 0, len(raw)
    if raw and raw[0].strip() == "---":
        j = next((k for k in range(1, n) if raw[k].strip() == "---"), 0)
        for k in range(0, j + 1):
            out.append(Line(k + 1, raw[k], "front", False))
        i = j + 1
    code, summ = False, False
    for k in range(i, n):
        t = raw[k]
        s = t.strip()
        if s.startswith(("```", "~~~")):
            code = not code
            out.append(Line(k + 1, t, "code", summ))
            continue
        if code:
            kind = "code"
        elif not s:
            kind = "blank"
        elif s.startswith("#"):
            kind = "head"
            if SUMMARY.match(s):
                summ = True
        elif s.startswith(">"):
            kind = "quote"
        elif s.startswith("|"):
            kind = "table"
        elif s.startswith("!["):
            kind = "img"
        elif s.startswith("<") and not s.startswith("<mark"):
            kind = "html"
        elif s == "---" or s == "***":
            kind = "hr"
        elif BULLET.match(t):
            kind = "bullet"
        else:
            kind = "prose"
        out.append(Line(k + 1, t, kind, summ))
    return out


def clean(t):
    t = re.sub(r"</?mark>", "", t)
    t = re.sub(r"\*\*", "", t)
    return t.strip()


def sentences(t):
    t = clean(t)
    return [s for s in re.split(r"(?<=[.?!])\s+", t) if s]


def body(lines):
    """본문 산문 줄(요약 구역 제외)."""
    return [l for l in lines if l.kind == "prose" and not l.summary]


def end_tok(s):
    return re.sub(r"[\s.?!…\"'”’)\]]+$", "", s)


def is_hon(s):
    return bool(HON.search(end_tok(s)))


def is_banmal(s):
    e = end_tok(s)
    return e.endswith("다") and not e.endswith("니다") or bool(re.search(r"(자|냐|라|네)$", e) and not HON.search(e))


def _rx(lines, pat, kinds=("prose",), skip_summary=False, flags=0):
    rx = re.compile(pat, flags)
    hits = []
    for l in lines:
        if l.kind in kinds and not (skip_summary and l.summary):
            m = rx.search(l.text)
            if m:
                hits.append((l.no, l.text.strip()[:90]))
    return hits


# ── 문구 ─────────────────────────────────────────
def honorific_ratio(lines):
    h = b = 0
    bad = []
    for l in body(lines):
        for s in sentences(l.text):
            if re.match(r'^["“]', s):
                continue
            if is_hon(s):
                h += 1
            elif is_banmal(s):
                b += 1
                bad.append((l.no, s[:90]))
    pct = round(100 * h / (h + b)) if h + b else 100
    return pct, h, b, bad


def c_honorific(lines):  # P01 존댓말 100%
    pct, h, b, _ = honorific_ratio(lines)
    return ([(0, f"존댓말 {pct}% ({h}/{h + b})")] if pct < 100 else []), f"{pct}%"


def c_banmal_end(lines):  # P02 본문 `~다.` 종결
    return honorific_ratio(lines)[3], None


def c_banmal_word(lines):  # P03 반말·추임새
    return _rx(lines, r"말이야|(?<![가-힣])그니까|자 여기|자 그럼|(?<![가-힣])[가-힣]+야[.?!]\s|\s어때요?\?"), None


def c_bullets(lines):  # R10
    return [(l.no, l.text.strip()[:90]) for l in lines if l.kind == "bullet" and not l.summary], None


def c_question_mark(lines):  # R2
    rx = re.compile(r"([가-힣])(니까요|니까|까요|까)\.(?=\s|$|[\"”')])")
    hits = []
    for l in body(lines):
        for m in rx.finditer(l.text):
            if m.group(2) in ("니까", "니까요") and (ord(m.group(1)) - 0xAC00) % 28 != 17:
                continue
            hits.append((l.no, l.text.strip()[:90]))
            break
    return hits, None


def c_rhetorical3(lines):  # R2-b 수사의문 3연속
    hits = []
    for l in body(lines):
        ss = sentences(l.text)
        run = 0
        for s in ss:
            run = run + 1 if s.endswith("?") else 0
            if run >= 3:
                hits.append((l.no, l.text.strip()[:90]))
                break
    return hits, None


def c_same_ending3(lines):  # 40 원칙 13-2
    hits = []
    for l in body(lines):
        tails = [end_tok(s)[-4:] for s in sentences(l.text)]
        for k in range(len(tails) - 2):
            if tails[k] == tails[k + 1] == tails[k + 2] and len(tails[k]) >= 3:
                hits.append((l.no, f"…{tails[k]} ×3 | {l.text.strip()[:60]}"))
                break
    return hits, None


def c_yo3(lines):  # 41 해요체 3문장 초과 연속
    hits = []
    for l in body(lines):
        run = 0
        for s in sentences(l.text):
            e = end_tok(s)
            run = run + 1 if (e.endswith("요") and not e.endswith("니까요")) else 0
            if run > 3:
                hits.append((l.no, l.text.strip()[:90]))
                break
    return hits, None


COLLOQ = [
    ("쉽게 말해", r"쉽게 말해"), ("~죠", r"[가-힣]죠[.?!]"), ("속된 비유", r"뻥튀기|공염불"),
    ("추측 어미", r"인 것 같습니다|것 같아요|것 같습니다"), ("중요한 것은", r"중요한 것은"),
    ("너무", r"(?<![가-힣])너무 "), ("번역투 피동", r"되어지|하여지|에 의하여|에 의해서"),
    ("늘림말", r"라고 할 수 있|라고 생각됩니다|인 것입니다"), ("잉여 부사", r"(?<![가-힣])(?:매우|정말|어떤 의미에서는) "),
    ("막연한 걸림", r"걸리는 것이 하나"), ("어려움 선언", r"거기까지는 복잡"),
]


def c_colloq(lines):  # 40 구어·번역투·늘림말
    hits = []
    for name, p in COLLOQ:
        for no, t in _rx_all(lines, p):
            hits.append((no, f"[{name}] {t}"))
    return hits, None


def _rx_all(lines, pat):
    rx = re.compile(pat)
    return [(l.no, l.text.strip()[:80]) for l in body(lines) if rx.search(l.text)]


BOOKTERM = [
    r"제\s?\d+\s?강", r"(?<![가-힣])\d+강(?![가-힣])", r"이(?:번)? 강의(?:는|에서|를|가)?", r"이 강에서", r"오늘 강의",
    r"이 시간에", r"말씀드리겠", r"지난 강의", r"앞 강의", r"다음 강의", r"다음 시간",
]


def c_bookterm(lines):  # 50 책 용어
    hits = []
    for l in lines:
        if l.kind in ("prose", "head", "table") and not l.text.lstrip().startswith(">"):
            for p in BOOKTERM:
                if re.search(p, l.text):
                    hits.append((l.no, l.text.strip()[:90]))
                    break
    return hits, None


def c_term_guard(lines, path=None):  # 12 용어집 금지 표기(전 책 범위만 ❌)
    import term_guard
    rows = term_guard.load()
    hits = []
    for l in lines:
        if l.kind in ("front", "quote"):
            continue
        for good, bad, ctx in rows:
            if ctx:
                continue
            for b in bad:
                if b in l.text:
                    hits.append((l.no, f"'{b}'→'{good}' | {l.text.strip()[:60]}"))
    return hits, None


def c_range(lines):  # R8/50 성구 범위 ~
    return _rx(lines, r"\d+:\d+-\d+|\d+장 \d+-\d+절", kinds=("prose", "quote", "head", "table")), None


def c_leftover(lines):  # 작업 표시 잔여
    return _rx(lines, r"\(삭제\)|\[판독|\(판독", kinds=("prose", "quote", "head", "table", "bullet")), None


def c_bold_pair(lines):
    return [(l.no, l.text.strip()[:90]) for l in lines if l.kind not in ("front", "code") and l.text.count("**") % 2], None


def c_hanja_paren(lines):  # R7 한자 괄호(이명동음 제외)
    hits = []
    for l in lines:
        if l.kind in ("front", "code"):
            continue
        for m in re.finditer(r"\(([一-鿿]+)\)", l.text):
            if "異名同音" in m.group(0) or "異名同音" in l.text[max(0, m.start() - 6):m.end() + 1]:
                continue
            hits.append((l.no, l.text.strip()[:90]))
            break
    return hits, None


GR = "[\u0370-\u03ff\u1f00-\u1fff]"
HB = "[\u0590-\u05ff\ufb1d-\ufb4f]"


def c_origword(lines):  # R7 원어 병기: 굵지 않은 본문·제목·요약·성구·박스 안의 헬라어/히브리어 괄호
    rx = re.compile(r"\((?:" + GR + "|" + HB + r")[^)]*\)")
    bold = re.compile(r"\*\*.*?\*\*(?:\s*\([^)]*\))?")
    hits = []
    for l in lines:
        if l.kind in ("front", "table", "img", "html"):
            continue
        t = bold.sub("", l.text) if l.kind == "prose" or l.kind == "bullet" else l.text
        if rx.search(t):
            hits.append((l.no, f"[{l.kind}] {l.text.strip()[:80]}"))
    return hits, None


_ORIG = None


def _orig_words():  # 원어집 정본에서 원어 글자가 있는 음역만
    global _ORIG
    if _ORIG is None:
        tsv = Path(__file__).resolve().parents[2] / "textbook-dict/assets/dictionary/source-words_canon4.tsv"
        _ORIG = {}
        if tsv.exists():
            for row in tsv.read_text(encoding="utf-8").splitlines()[1:]:
                c = row.split("\t")
                if len(c) > 1 and c[0].strip() and c[1].strip():
                    _ORIG.setdefault(c[1].strip(), c[0].strip())
    return _ORIG


def c_orig_missing(lines):  # 13 원어집: "원어로/헬라어로 X" 문장에 원어집 철자가 있는데 원어 글자가 없음 (2026-12-08)
    W = _orig_words()
    rx = re.compile(GR + "|" + HB)
    hits = []
    for l in body(lines):
        for s in re.split(r"(?<=[.?!])\s", l.text):
            if not re.search(r"원어|헬라어|히브리어", s) or rx.search(s):
                continue
            w = [k for k in W if len(k) >= 2 and k in s]
            if w:
                hits.append((l.no, f"{w[0]}({W[w[0]]}) 빠짐 | {s.strip()[:70]}"))
    return hits, None


def c_diagram_box(lines):  # 60 도식 박스 금지
    return [(l.no, l.text.strip()[:70]) for l in lines if l.kind == "code" and re.search(r"[┌┐└┘│├┤╔╗╚╝║]", l.text)][:20], None


def c_spacing(lines):  # 40 13-2 띄어쓰기
    hits = []
    for l in body(lines):
        if re.search(r"\s[,.?!](?!\.)", l.text) or re.search(r"[가-힣]  +[가-힣]", l.text):
            hits.append((l.no, l.text.strip()[:90]))
    return hits, None


def c_josa_repeat(lines):  # R6 같은 조사 반복 "로…로"
    hits = []
    for l in body(lines):
        for s in sentences(l.text):
            if re.search(r"[가-힣]으?로[^.?!,]{1,14}[가-힣]으?로(?![가-힣])", s):
                hits.append((l.no, s[:90]))
                break
    return hits, None


# ── 구조·지면 ─────────────────────────────────────
def c_head1(lines):  # 장 제목 `# 제N장 ·`
    h1 = [l for l in lines if l.kind == "head" and re.match(r"^#\s", l.text)]
    ok = len(h1) == 1 and re.match(r"^#\s*제\s?\d+장\s*·", h1[0].text)
    return ([] if ok else [(h1[0].no if h1 else 0, f"`# 제N장 · 제목` 한 줄이어야 함 (현재 {len(h1)}개)")]), None


def c_h2_seq(lines):  # `## N.` 연속
    nums = []
    for l in lines:
        m = re.match(r"^##\s+(\d+)\.\s", l.text) if l.kind == "head" else None
        if m:
            nums.append((l.no, int(m.group(1))))
    bad = [(no, f"소제목 번호 {n} (기대 {i + 1})") for i, (no, n) in enumerate(nums) if n != i + 1]
    return bad, None


def c_summary_sec(lines):  # 장 끝 한눈에 보기
    has = any(l.kind == "head" and SUMMARY.match(l.text.strip()) for l in lines)
    return ([] if has else [(0, "`## 한눈에 보기 (요약)` 없음")]), None


def c_hr(lines):  # 본문 `---`
    return [(l.no, "본문 구분선") for l in lines if l.kind == "hr"], None


def c_mark(lines):  # 형광펜 4~6, 안 칠할 곳, 한 문장
    hits = []
    marks = [(l, m) for l in lines for m in re.finditer(r"<mark>(.*?)</mark>", l.text)]
    for l, m in marks:
        if l.kind in ("quote", "head", "table"):
            hits.append((l.no, "인용·제목·표 안 형광펜"))
        elif len(re.findall(r"[.?!](?:\s|$)", m.group(1))) > 1:
            hits.append((l.no, "형광펜이 한 문장을 넘음"))
    if not 4 <= len(marks) <= 6:
        hits.append((0, f"형광펜 {len(marks)}곳 (4~6곳)"))
    return hits, f"{len(marks)}곳"


def c_para_len(lines):  # 단락 5문장 초과
    hits = []
    for l in body(lines):
        if len(sentences(l.text)) > 5:
            hits.append((l.no, f"{len(sentences(l.text))}문장 | {l.text.strip()[:50]}"))
    return hits, None


def c_verse_quote(lines):  # 성구 본문 인용 → `>` 블록 후보
    rx = re.compile(r"[\"“][^\"”]{20,}[\"”]")
    ref = re.compile(r"[가-힣]{1,4} ?\d+:\d+|\d+장 \d+절")
    return [(l.no, l.text.strip()[:90]) for l in body(lines) if rx.search(l.text) and ref.search(l.text)], None


def c_image_path(lines):  # 그림 경로·타임스탬프
    hits = [(l.no, "그림 경로는 ../assets/") for l in lines if re.search(r"!\[[^\]]*\]\(assets/", l.text)]
    hits += [(l.no, "타임스탬프 잔여") for l in lines if re.search(r"출처: \d", l.text)]
    return hits, None


def c_image_exists(lines, path):
    hits = []
    root = Path(path).resolve().parent
    for l in lines:
        for m in re.finditer(r"!\[[^\]]*\]\((\.\./assets/[^)]+)\)", l.text):
            if not (root / m.group(1)).exists():
                hits.append((l.no, f"칠판 파일 없음 {m.group(1)}"))
    return hits, None


def c_short_run(lines):  # R1 짧은 문장 연속(15자 이하 2개 이상)
    hits = []
    for l in body(lines):
        ss = sentences(l.text)
        for k in range(len(ss) - 1):
            if len(ss[k]) <= 15 and len(ss[k + 1]) <= 15:
                hits.append((l.no, l.text.strip()[:80]))
                break
    return hits, None


def c_connector_only(lines):  # R1-2 연결만 하는 문장
    return [(l.no, s[:60]) for l in body(lines) for s in sentences(l.text)
            if re.match(r"^(?:그렇다면|그렇습니다|이것이 바로|그래서 말입니다|자,? )", s) and len(s) < 28], None


def c_dirless_contrast(lines):  # R1-3 방향 없는 대조
    return [(l.no, s[:60]) for l in body(lines) for s in sentences(l.text)
            if re.search(r"(?:다릅니다|비슷합니다|그렇지 않습니다)[.?!]?$", s) and len(s) < 32], None


def c_long_sentence(lines):  # 40 원칙 8 만연체
    return [(l.no, f"{len(s)}자 | {s[:50]}") for l in body(lines) for s in sentences(l.text) if len(s) > 120], None


def c_qa_adjacent(lines):  # R4 질문 직후 답
    hits = []
    for l in body(lines):
        ss = sentences(l.text)
        for k in range(len(ss) - 1):
            if ss[k].endswith("?") and not ss[k + 1].endswith("?") and len(ss[k + 1]) < 60 and not re.search(r"아닙니다|아니라|먼저|우선|살펴|전제", ss[k + 1]):
                hits.append((l.no, f"{ss[k][:30]} → {ss[k + 1][:30]}"))
                break
    return hits, None
