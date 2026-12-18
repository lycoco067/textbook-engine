"""자동 교정(correct): 확정적으로 고칠 수 있는 룰만 고친다. 고치기 전 백업 → 고침 → 보존가드 → 실패하면 되돌림 → 전/후 건수.
문구(text) 고침기와 디자인(design) 고침기로 나뉜다. 판단이 필요한 룰은 고치지 않고 check 후보로 남긴다.

level  safe        뜻·말투가 안 바뀌는 기계적 치환(기본)
       aggressive  어미·주어 조사처럼 문장 안을 건드리는 것(--aggressive, 미리보기 확인 후)
"""
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import textcheck as T

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"


# ── 한글 어미 변환(반말 → 합니다체) ────────────────
def _jong(ch):
    return (ord(ch) - 0xAC00) % 28


def _is_h(ch):
    return "가" <= ch <= "힣"


def honorific_sentence(s):
    """`…다.` 로 끝나는 반말 문장을 합니다체로. 확신 못 하면 None."""
    m = re.match(r"^(.*?)([가-힣])다([.?!]*)$", s)
    if not m or not m.group(3):
        return None
    head, c, tail = m.groups()
    if s.rstrip(".?!").endswith("아니다"):
        return s.rstrip(".?!")[:-3] + "아닙니다" + tail
    if c in "하되" and not head.endswith(tuple("가-힣")[:0]) and _jong(c) == 0:
        return head + chr(ord(c) + 17) + "니다" + tail
    if c in "있없" or _jong(c) == 20:  # 있다·없다·했다·갔다·됐다
        return head + c + "습니다" + tail
    if c in "겠":
        return head + c + "습니다" + tail
    if c == "이" and head:
        return head + "입니다" + tail
    if c == "는" and head and _jong(head[-1]) != 0:
        return head + "습니다" + tail
    if _jong(c) in (1, 7, 16, 17, 19, 21, 22, 23, 24, 27):  # 맞다·많다·좋다·깊다(받침 있는 형용사)
        return head + c + "습니다" + tail
    if _jong(c) == 4:  # 한다·간다·된다 → 합니다·갑니다·됩니다
        base = chr(ord(c) - 4)
        if _jong(base) == 0:
            return head + chr(ord(base) + 17) + "니다" + tail
    return None


# 원문 문장에서 인용부호 안은 건드리지 않는다
def _split_keep(t):
    return re.split(r"([\"“][^\"”]*[\"”])", t)


# ── 문구 고침기: (id, 이름, level, 함수(lines,text)->(새 본문 줄 목록 {no:text}, 건수)) ──
def _apply_lines(lines, fn, kinds=("prose",), skip_summary=False):
    out, n = {}, 0
    for l in lines:
        if l.kind in kinds and not (skip_summary and l.summary):
            new = fn(l.text)
            if new != l.text:
                out[l.no] = new
                n += 1
    return out, n


def f_question(lines):
    rx = re.compile(r"([가-힣])(니까요|니까|까요|까)\.(?=\s|$|[\"”')])")

    def fn(t):
        def sub(m):
            if m.group(2) in ("니까", "니까요") and _jong(m.group(1)) != 17:
                return m.group(0)
            return m.group(1) + m.group(2) + "?"
        return rx.sub(sub, t)
    return _apply_lines(lines, fn)


def f_range(lines):
    rx = re.compile(r"(\d+:\d+)-(\d+)|(\d+장 \d+)-(\d+절)")
    return _apply_lines(lines, lambda t: rx.sub(lambda m: f"{m.group(1)}~{m.group(2)}" if m.group(1) else f"{m.group(3)}~{m.group(4)}", t), kinds=("prose", "quote", "head", "table"))


def f_hanja(lines):
    def fn(t):
        return re.sub(r"(?<!異名同音)\(([一-鿿]+)\)", lambda m: m.group(0) if "異名同音" in m.group(0) else "", t) if "異名同音" not in t else t
    return _apply_lines(lines, fn)


def f_origword(lines):
    gr = r"[Ͱ-Ͽἀ-῿֐-׿יִ-ﭏ]"
    rx = re.compile(r"\((?:" + gr + r")[^)]*\)")
    bold = re.compile(r"\*\*.*?\*\*(?:\s*\([^)]*\))?")

    def fn(t):
        parts, last, out = [], 0, []
        for m in bold.finditer(t):
            out.append(rx.sub("", t[last:m.start()]))
            out.append(m.group(0))
            last = m.end()
        out.append(rx.sub("", t[last:]))
        return "".join(out)
    return _apply_lines(lines, fn, kinds=("prose", "head", "quote"))


def f_spacing(lines):
    def fn(t):
        t = re.sub(r"(?<=[가-힣\w])\s+([,.?!])(?!\.)", r"\1", t)
        return re.sub(r"(?<=[가-힣])  +(?=[가-힣])", " ", t)
    return _apply_lines(lines, fn)


BOOKTERM_SAFE = [
    (r"제\s?(\d+)\s?강", r"제\1장"), (r"이번 강의는", "이 장은"), (r"이 강의는", "이 장은"), (r"이 강의에서는", "이 장에서는"),
    (r"이 강에서는", "이 장에서는"), (r"오늘 강의는", "이 장은"), (r"지난 강의", "앞 장"), (r"앞 강의", "앞 장"), (r"다음 강의", "다음 장"),
]


def f_bookterm(lines):
    def fn(t):
        for p, r in BOOKTERM_SAFE:
            t = re.sub(p, r, t)
        return t
    return _apply_lines(lines, fn, kinds=("prose", "head", "table"))


def f_term(lines):
    import term_guard
    rows = [(g, b) for g, bs, ctx in term_guard.load() if not ctx for b in bs]

    def fn(t):
        for g, b in rows:
            if b in t and g not in t:
                t = t.replace(b, g)
        return t
    return _apply_lines(lines, fn, kinds=("prose", "head", "table"))


def f_colloq(lines):
    def fn(t):
        t = t.replace("쉽게 말해 ", "").replace("쉽게 말해, ", "")
        t = re.sub(r"되어지", "되", t)
        t = re.sub(r"(?<![가-힣])너무 (?=큰|많|크|작)", "지나치게 ", t)
        return re.sub(r"여기서 중요한 것은|중요한 것은", "핵심은", t)
    return _apply_lines(lines, fn)


def f_caption(lines):
    return _apply_lines(lines, lambda t: re.sub(r"^(\s*)!\[[^\]]+\]\(", r"\1![](", t), kinds=("img", "prose"))


def f_imgpath(lines):
    return _apply_lines(lines, lambda t: re.sub(r"(!\[[^\]]*\]\()assets/", r"\1../assets/", t), kinds=("img", "prose"))


def f_hr(lines):  # 본문 `---` 삭제(+ 연달아 빈 줄 정리는 호출자)
    out = {l.no: None for l in lines if l.kind == "hr"}
    return out, len(out)


def f_honorific(lines):
    def fn(t):
        parts = _split_keep(t)
        res = []
        for p in parts:
            if re.match(r"^[\"“]", p):
                res.append(p)
                continue
            ss = re.split(r"(?<=[.?!])(\s+)", p)
            out = []
            for s in ss:
                if s.strip() and T.is_banmal(s) and not T.is_hon(s):
                    c = honorific_sentence(s)
                    out.append(c if c else s)
                else:
                    out.append(s)
            res.append("".join(out))
        return "".join(res)
    return _apply_lines(lines, fn, skip_summary=False)


def f_kkeseo(lines):
    rx = re.compile(r"(?<![가-힣])(하나님|예수님|예수 그리스도|주님|성령님)(이|은|가)(?=[\s,])")

    def fn(t):
        parts = _split_keep(t)
        return "".join(p if re.match(r"^[\"“]", p) else rx.sub(lambda m: m.group(1) + ("께서는" if m.group(2) == "은" else "께서"), p) for p in parts)
    return _apply_lines(lines, fn)


TEXT_FIXERS = [
    ("P06", "질문 `?`", "safe", f_question),
    ("P11", "성구 범위 ~", "safe", f_range),
    ("P14", "한자 괄호 제거", "safe", f_hanja),
    ("P15", "굵지 않은 원어 괄호 제거", "safe", f_origword),
    ("P16", "띄어쓰기", "safe", f_spacing),
    ("P09", "책 용어 장 기준", "safe", f_bookterm),
    ("P10", "용어집 금지 표기", "safe", f_term),
    ("P08", "구어·번역투 확정 치환", "safe", f_colloq),
    ("S13", "그림 캡션 비우기", "safe", f_caption),
    ("S10", "그림 경로 ../assets", "safe", f_imgpath),
    ("S05", "본문 구분선 삭제", "safe", f_hr),
    ("P01", "반말 → 합니다체", "aggressive", f_honorific),
    ("W01", "하나님·예수님 주어 `께서`", "aggressive", f_kkeseo),
]


def run_text(book, ch_files, only, aggressive):
    """장마다 고침기를 차례로 메모리에서 적용. 반환: ({id:[이름,건수]}, {파일: 새 본문})."""
    summary, changed = {}, {}
    for f in ch_files:
        raw = f.read_text(encoding="utf-8").split("\n")
        cur = list(raw)
        for rid, name, lvl, fn in TEXT_FIXERS:
            if (only and rid not in only) or (lvl == "aggressive" and not aggressive):
                continue
            out, n = fn(T.parse_lines(cur))
            if not n:
                continue
            summary.setdefault(rid, [name, 0])[1] += n
            nxt = []
            for i, l in enumerate(cur, 1):
                if i in out:
                    if out[i] is not None:
                        nxt.append(out[i])
                else:
                    nxt.append(l)
            cur = nxt
        new = re.sub(r"\n{3,}", "\n\n", "\n".join(cur))
        if new != "\n".join(raw):
            changed[f] = new
    return summary, changed


def apply_changes(book, changed):
    bak = Path(book) / "_edit" / f"before_correct_{time.strftime('%Y%m%d_%H%M')}"
    bak.mkdir(parents=True, exist_ok=True)
    for f, new in changed.items():
        shutil.copy2(f, bak / f.name)
        f.write_text(new, encoding="utf-8")
    return bak


def revert(changed, bak):
    for f in changed:
        shutil.copy2(bak / f.name, f)


# ── 디자인 고침기 ─────────────────────────────────
CSS_PATCH = {
    "본문 구분선 숨김": "hr {\n  display: none;\n}\n",
    "고아·과부 3줄": "p { orphans: 3; widows: 3; }\n",
    "제목 뒤 끊김 금지": "h1, h2, h3, h4 { page-break-after: avoid; break-after: avoid; }\n",
    "인용·표 쪽 안 끊김": "blockquote, table, tr, pre, figure, img { page-break-inside: avoid; break-inside: avoid; }\n",
    "성구 절별 줄바꿈": "blockquote p { white-space: pre-line; }\n",
    "장절 줄 안 끊김": "em.ref { white-space: nowrap; }\n.rw { white-space: nowrap; }\n",
}


def run_design(book, apply):
    import designcheck as D
    msgs = []
    for f in D.css_files():
        css = f.read_text(encoding="utf-8")
        add = []
        for name, src, fn in D.CSS_CONTRACT:
            if not fn(css) and name in CSS_PATCH:
                add.append((name, CSS_PATCH[name]))
        if add:
            msgs.append(f"CSS 계약 보강 {len(add)}건: " + ", ".join(n for n, _ in add) + f" → {f}")
            if apply:
                shutil.copy2(f, str(f) + f".bak_{time.strftime('%Y%m%d_%H%M')}")
                with open(f, "a", encoding="utf-8") as fh:
                    fh.write("\n/* engine correct " + time.strftime("%Y-%m-%d") + " */\n" + "".join(s for _, s in add))
    conf = Path(book) / "book.conf"
    if conf.exists():
        t = conf.read_text(encoding="utf-8")
        if not re.search(r'^BW_GAP_FIX="1"', t, re.M):
            msgs.append("book.conf BW_GAP_FIX=1 켬")
            if apply:
                if re.search(r"^BW_GAP_FIX=", t, re.M):
                    t = re.sub(r'^BW_GAP_FIX=.*$', 'BW_GAP_FIX="1"', t, flags=re.M)
                else:
                    t += '\nBW_GAP_FIX="1"\n'
                conf.write_text(t, encoding="utf-8")
    a = Path(book) / "assets"
    if a.is_dir():
        pngs = {p.stem for p in a.glob("*.png")}
        dup = [s for s in a.glob("*.svg") if s.stem in pngs]
        if dup:
            dest = Path(book) / "_edit" / f"칠판시안_{time.strftime('%Y%m%d')}"
            msgs.append(f"PNG와 같은 이름 SVG {len(dup)}개 → {dest.name}/ 로 이동")
            if apply:
                dest.mkdir(parents=True, exist_ok=True)
                for s in dup:
                    shutil.move(str(s), dest / s.name)
    return msgs
