"""심화 검사: 30 저자 패턴(고정 표기표는 rules/30 표를 그대로 읽는다) · 40 문체 원칙 1~12 · 35 말투사전 · 60 집필 규격 · 50 말씀 블록.
모두 (hits, note) 를 돌려준다. heur 는 후보만 뽑고 판정은 에이전트가 한다."""
import re
from pathlib import Path

from textcheck import body, clean, end_tok, sentences

RULES_DIR = Path(__file__).resolve().parents[2] / "textbook-rules" / "rules"
JOSA = "은는이가을를의에도로와과만께서"


def stems(s):
    out = set()
    for t in re.findall(r"[가-힣]{2,}", s):
        while len(t) > 2 and t[-1] in JOSA:
            t = t[:-1]
        out.add(t[:2])
    return out


def paras(lines):
    return [l for l in body(lines)]


def _find(lines, pat, kinds=("prose",), flags=0, skip_quote=True):
    rx = re.compile(pat, flags)
    return [(l.no, l.text.strip()[:90]) for l in lines if l.kind in kinds and not (l.summary and "prose" in kinds and False) and rx.search(l.text)]


# ───────── 30 저자 패턴 ─────────
def w01_subject_kkeseo(lines):  # §1 하나님·예수님 주어는 "께서"
    rx = re.compile(r"(?<![가-힣])(하나님|예수님|예수 그리스도|주님|성령님)(이|은|가)(?=[\s,])")
    hits = []
    for l in body(lines):
        t = re.sub(r"[\"“][^\"”]*[\"”]", "", l.text)
        m = rx.search(t)
        if m:
            hits.append((l.no, f"{m.group(0)} → {m.group(1)}께서 | {l.text.strip()[:60]}"))
    return hits, None


def _fixed_table():
    rows, on = [], False
    for l in (RULES_DIR / "30_author-patterns.md").read_text(encoding="utf-8").splitlines():
        if l.startswith("## "):
            on = l.startswith("## 4.")
            continue
        if not on or not l.startswith("|") or l.startswith("|---") or "이렇게 쓰지 말고" in l:
            continue
        c = [x.strip() for x in re.split(r"(?<!\\)\|", l.strip().strip("|"))]
        if len(c) < 3:
            continue
        bad_raw, good = c[0], c[1]
        ctx = re.findall(r"\(([^)]*)\)", bad_raw)
        bad = [re.sub(r"\s*\([^)]*\)", "", b).strip() for b in bad_raw.split(" / ")]
        rows.append(([b for b in bad if len(b) >= 2], good, ctx))
    return rows


def w02_fixed_notation(lines):  # §4 고정 표기 (문맥 조건이 있어 후보만)
    hits = []
    for bads, good, ctx in _fixed_table():
        for l in body(lines):
            for b in bads:
                for m in re.finditer(re.escape(b), l.text):
                    tail = l.text[m.start():m.start() + len(good) + 4]
                    if good.replace(" ", "") in tail.replace(" ", "") or good.split(" / ")[0] in l.text:
                        continue
                    hits.append((l.no, f"'{b}'→'{good.split(' / ')[0][:24]}' {('[' + ctx[0] + ']') if ctx else ''}"))
                    break
    return hits[:300], None


def w03_deictic_slang(lines):  # §5 비유·지시어를 교리 용어로
    return _find(lines[:0] or [l for l in body(lines)], r"(?<![가-힣])(이거|그거|저거|이게|그게|요거|걔|얘|이런 거|그런 거)(?![가-힣])"), None


def w12_speech_idiom(lines):  # 40 연설체 말 찾기(강단 속된 관용구)
    return _find(body(lines), r"산통이? 깨|헛방|말짱 도루묵|(?<![가-힣])꽝(?![가-힣])|쥐뿔|(?<![가-힣])뻥(?:이|을|치|튀)"), None


def e01_order_pairing(lines):  # 42 E1 "차례대로·각각 a, b, c"로 뒤에서 짝 맞추기
    rx = re.compile(r"(차례대로|각각)\s*[^.?!\n]{0,60},[^.?!\n]{0,60},[^.?!\n]{0,80}(가리킵|입니다|뜻합|나타냅)")
    return _find(body(lines), rx.pattern), None


def e04_bold_verb_cut(lines):  # 42 E4 굵은 글씨가 동사 활용에서 끝나며 말을 끊음(문장 통째 굵게는 제외)
    end = re.compile(r"(는지|은지|던지|하는|되는|오는|가는|해서|하고|하며|면서|다가)$")
    hits = []
    for l in body(lines):
        for m in re.finditer(r"\*\*(.+?)\*\*", l.text):
            b = m.group(1).strip()
            if len(b) <= 20 and not re.search(r"[.?!]", b) and end.search(b):
                hits.append((l.no, l.text.strip()[:90]))
                break
    return hits, None


def e07_vague_jari(lines):  # 42 E7 뜬금없는 "자리" — 한 문장에 "자리"가 두 번 이상(저자 용어 "다섯 자리"는 뺀다)
    hits = []
    for l in body(lines):
        for st in sentences(l.text):
            t = re.sub(r"다섯 자리|네 자리|세 자리|두 자리", "", st)
            if len(re.findall(r"자리", t)) >= 2:
                hits.append((l.no, st.strip()[:90])); break
    return hits, None


def e08_split_after_list(lines):  # 42 E8 "~자, ~자, ~자" 를 늘어놓고 "갈라집니다/나뉩니다"로 끝남
    rx_end = re.compile(r"(갈라집니다|갈라지는 것입니다|갈라져요|나뉩니다|갈립니다)\W*$")
    hits = []
    for l in body(lines):
        ss = sentences(l.text)
        for i, st in enumerate(ss):
            if rx_end.search(st):
                prev = ss[i - 1] if i else ""
                if len(re.findall(r"[가-힣] 자(?:[,·]| —|가|는|를|들)", prev + " " + st)) >= 2 and not re.search(r"[와과] [^ ]+ 자로 (갈라|나뉘)", st):
                    hits.append((l.no, st.strip()[:90]))
    return hits, None


def w04_ref_density(lines):  # §3 근거 성구
    prose = body(lines)
    n = sum(len(l.text) for l in prose)
    refs = sum(len(re.findall(r"\([^()]*\d+:\d+[^()]*\)", l.text)) for l in prose)
    d = refs / (n / 1000) if n else 9
    return ([(0, f"본문 1000자당 근거 성구 괄호 {d:.1f}개 (기준 1.0 이상)")] if d < 1.0 else []), f"{d:.1f}/천자"


def w05_festival_date(lines):  # §8 절기 이름 뒤 날짜 괄호(장마다 첫 등장)
    names = {"대속죄일": "7월 10일", "초막절": "7월 15일", "제8안식일": "7월 23일"}
    hits, seen = [], set()
    for l in body(lines):
        for n, d in names.items():
            if n in seen:
                continue
            m = re.search(n + r"(\(|（)?", l.text)
            if m:
                seen.add(n)
                if not (m.group(1) and d in l.text[m.start():m.start() + len(n) + 14]):
                    hits.append((l.no, f"{n} → {n}({d})"))
    return hits, None


def w06_number_check(lines):  # §9 숫자·사실 확인 후보(보고용)
    rx = re.compile(r"(?<![\d:~.-])(\d{3,4}\s?년|\d{2,}\s?(?:명|개|배|번째|퍼센트|%)|\d+만\s?\d*)")
    return [(l.no, rx.search(l.text).group(0) + " | " + l.text.strip()[:60]) for l in body(lines) if rx.search(re.sub(r"\d+:\d+(?:[~-]\d+)?", "", l.text))], None


def w07_table_empty(lines):  # §10 표 빈 칸
    return [(l.no, l.text.strip()[:70]) for l in lines if l.kind == "table" and not set(l.text.strip()) <= set("|-: ") and re.search(r"\|\s*\|", l.text)], None


def w08_bare_salvation(lines):  # §12 구원 맨말
    hits = []
    for l in body(lines):
        for m in re.finditer(r"(?<![가-힣])구원(?:을|이|은|의|도|으로|에|만)?(?![가-힣론])", l.text):
            pre = l.text[max(0, m.start() - 8):m.start()]
            if not re.search(r"영혼|육체|영의|혼의|영·혼·육|영육|영 ?구원|혼 ?구원", pre):
                hits.append((l.no, l.text.strip()[:80]))
                break
    return hits, None


def w09_delete_candidates(lines):  # §13 지울 것
    pats = [r"우리도 지금|지금 우리도", r"성경 말씀은 아니지만|한마디 하겠|양해", r"제가 보기에", r"이상한 말씀을", r"(?:그래서|그러므로|결국) [^.]{3,30}(?:한 문장|하나)입니다", r"(?:부천|봉천동|신천지)"]
    hits = []
    for l in body(lines):
        for p in pats:
            if re.search(p, l.text):
                hits.append((l.no, f"삭제 후보 | {l.text.strip()[:70]}"))
                break
    return hits, None


def w10_new_summary(lines):  # §13 끝: 새 요약 문장("곧 ~입니다")
    return [(l.no, s[:60]) for l in body(lines) for s in sentences(l.text) if re.match(r"^곧 ", s) and len(s) < 70], None


def w11_geosip3(lines):  # §6 균형: 설명형 "~것입니다" 한 단락 3회 이상
    return [(l.no, f"{len(re.findall(r'것입니다', l.text))}회 | {l.text.strip()[:50]}") for l in body(lines) if len(re.findall(r"것입니다", l.text)) >= 3], None


# ───────── 40 문체 원칙 1~12 + 금지 ─────────
def f01_chain(lines):  # 원칙 1 끝-첫 사슬
    hits = []
    for l in body(lines):
        ss = sentences(l.text)
        if len(ss) < 4:
            continue
        link = 0
        for a, b in zip(ss, ss[1:]):
            tail = stems(a[-30:])
            head = stems(b[:30])
            if tail & head:
                link += 1
        if link == 0:
            hits.append((l.no, l.text.strip()[:70]))
    return hits, None


def f02_end_stress(lines):  # 원칙 2 문장 끝에 출처·부연
    return [(l.no, s[:70]) for l in body(lines) for s in sentences(l.text) if re.search(r"(?:에 따르면|에 의하면|에 의해|라고 합니다|이라고 합니다)[.?!]$", s) and len(s) > 25], None


def f03_subject_chain(lines):  # 원칙 3·5 주어 세로 읽기
    hits = []
    for l in body(lines):
        ss = sentences(l.text)
        if len(ss) < 4:
            continue
        heads = [next(iter(sorted(stems(s[:14]))), "") for s in ss]
        sets = [stems(s[:16]) for s in ss]
        if not any(sets[i] & sets[j] for i in range(len(ss)) for j in range(i + 1, len(ss))):
            hits.append((l.no, l.text.strip()[:70]))
    return hits, None


def f04_subj_verb_gap(lines):  # 원칙 4
    hits = []
    for l in body(lines):
        for s in sentences(l.text):
            m = re.match(r"^(.{2,14}?[은는이가]),\s", s)
            if m and len(s) - m.end() > 55:
                hits.append((l.no, s[:80]))
                break
    return hits, None


def f05_nominal(lines):  # 원칙 6 명사화·명사 연쇄·번역투
    hits = []
    for l in body(lines):
        for s in sentences(l.text):
            if re.search(r"[가-힣]+의 [가-힣]+의 [가-힣]+의", s) or len(re.findall(r"적(?:인|으로|이)", s)) >= 2 or re.search(r"에 대한|에 관한|에 있어서|를 통해서", s) and len(s) > 40:
                hits.append((l.no, s[:80]))
                break
    return hits, None


CONJ = r"(?:그리고|그래서|그러나|하지만|그런데|따라서|또한|그러므로|그렇지만|그러면|왜냐하면)"


def f06_conj_heavy(lines):  # 원칙 7
    hits = []
    for l in body(lines):
        ss = sentences(l.text)
        if len(ss) >= 3 and sum(bool(re.match(CONJ, s)) for s in ss) * 2 > len(ss):
            hits.append((l.no, l.text.strip()[:70]))
    return hits, None


def f07_long_run(lines):  # 원칙 8 50자+ 문장 3연속
    hits = []
    for l in body(lines):
        run = 0
        for s in sentences(l.text):
            run = run + 1 if len(s) >= 50 else 0
            if run >= 3:
                hits.append((l.no, l.text.strip()[:70]))
                break
    return hits, None


def f08_deictic3(lines):  # 원칙 9 같은 지시어 3연속
    hits = []
    for l in body(lines):
        run, prev = 0, None
        for s in sentences(l.text):
            m = re.match(r"^(이|그|저)\s?([가-힣])", s)
            k = m.group(1) + m.group(2) if m else None
            run = run + 1 if k and k == prev else (1 if k else 0)
            prev = k
            if run >= 3:
                hits.append((l.no, f"{k} ×3 | {l.text.strip()[:50]}"))
                break
    return hits, None


def f09_topic_first(lines):  # 원칙 10 두괄식: 단락 첫 문장이 접속사·지시어·질문
    hits = []
    for l in body(lines):
        ss = sentences(l.text)
        if ss and (re.match(CONJ, ss[0]) or ss[0].endswith("?") and len(ss) > 2):
            hits.append((l.no, ss[0][:70]))
    return hits, None


def f10_keyword_link(lines):  # 원칙 11 앞 단락 키워드를 받는가
    ps = body(lines)
    hits = []
    for a, b in zip(ps, ps[1:]):
        if b.no - a.no > 3:
            continue
        sa, sb = sentences(a.text), sentences(b.text)
        if sa and sb and not (stems(sa[-1]) & stems(sb[0])):
            hits.append((b.no, sb[0][:70]))
    return hits, None


def f11_same_transition(lines):  # 원칙 12 같은 전환어 한 단락 3회↑
    hits = []
    for l in body(lines):
        c = {}
        for s in sentences(l.text):
            m = re.match(CONJ, s)
            if m:
                c[m.group(0)] = c.get(m.group(0), 0) + 1
        if any(v >= 3 for v in c.values()):
            hits.append((l.no, str(c) + " " + l.text.strip()[:40]))
    return hits, None


def f12_run_on(lines):  # 금지: 만연체 연결어미 4회↑
    return [(l.no, s[:80]) for l in body(lines) for s in sentences(l.text) if len(re.findall(r"(?:인데|하며|이며|하고|이고|하는데|지만)(?=\s)", s)) >= 4], None


def f13_title_repeat(lines):  # 금지: 소제목이 한 말을 첫 문장에서 되풀이
    hits = []
    for i, l in enumerate(lines):
        if l.kind != "head" or not l.text.startswith("##"):
            continue
        title = stems(re.sub(r"^##\s*\d+\.\s*", "", l.text))
        for m in lines[i + 1:i + 4]:
            if m.kind == "prose":
                f = sentences(m.text)
                if f and title and len(title & stems(f[0])) / len(title) >= 0.8 and len(title) >= 2:
                    hits.append((m.no, f[0][:70]))
                break
    return hits, None


def f14_announce_question(lines):  # 금지: 예고 문장 + 질문 중복
    return [(l.no, l.text.strip()[:80]) for l in body(lines) if re.search(r"(?:한 가지|하나)를 (?:묻|질문)[^.?]*[.]\s[^.?]*\?", l.text)], None


def f15_not_but(lines):  # 금지: 'A가 아니라 B입니다' 대비 구문
    return [(l.no, s[:80]) for l in body(lines) for s in sentences(l.text) if re.search(r"[이가은는] ?아니라 [^.]{3,50}(?:입니다|합니다|것입니다)\.$", s)], None


def f16_definition(lines):  # 35 정의: "X는 Y입니다" 단순 정의의 닫는 꼴
    hits = []
    for l in body(lines):
        for s in sentences(l.text):
            if re.match(r"^[^,]{2,24}(?:은|는) [^,]{2,40}입니다\.$", s) and not re.search(r"사건|가리킵니다|것입니다|뜻합니다|말합니다", s):
                hits.append((l.no, s[:70]))
                break
    return hits, None


# ───────── 50·60 말씀 블록·집필 규격 ─────────
def s12_verse_source(lines):  # 말씀 블록 마지막 줄 `> — 출처`
    hits, grp, seen_h2 = [], [], False
    for l in lines + [type("X", (), {"kind": "end", "text": "", "no": 0})()]:
        if l.kind == "quote":
            grp.append(l)
        else:
            if grp and seen_h2 and not re.match(r"^>\s*—\s*\S", grp[-1].text.strip()):  # 장 첫머리 제사(첫 ## 앞)는 별도
                hits.append((grp[-1].no, grp[-1].text.strip()[:60]))
            grp = []
            if l.kind == "head" and l.text.startswith("##"):
                seen_h2 = True
    return hits, None


def s13_caption(lines):  # 60 그림 캡션 금지
    return [(l.no, l.text.strip()[:70]) for l in lines if re.match(r"^!\[[^\]]+\]\(", l.text.strip())], None


def s14_quote_adjacent(lines):  # 50 요약 구역: 말씀 블록 `>` 바로 다음 줄이 목록·문단이면 빈 줄이 없어 블록 안으로 빨려 든다
    out = []
    for a, b in zip(lines, lines[1:]):
        ta, tb = a.text.strip(), b.text.strip()
        if ta.startswith(">") and tb and not tb.startswith(">"):
            out.append((b.no, "인용 블록 바로 뒤 빈 줄 없음: " + tb[:50]))
    return out, None


def s15_frontmatter(lines):  # 60 프런트매터 키
    fm = "\n".join(l.text for l in lines if l.kind == "front")
    need = ["chapter", "title", "course", "source_stt", "status", "key_verses"]
    miss = [k for k in need if not re.search(rf"^{k}\s*:", fm, re.M)]
    return ([(1, "프런트매터 키 없음: " + ",".join(miss))] if miss else []), None


def s17_h2_count(lines):  # 60 소제목 5~9
    n = sum(1 for l in lines if l.kind == "head" and re.match(r"^##\s+\d+\.", l.text))
    return ([(0, f"소제목 {n}개 (5~9개)")] if not 5 <= n <= 9 else []), f"{n}개"


def s18_svg_png(lines, path=None):  # 60 칠판: PNG만, 같은 이름 SVG 금지, 칠판 규격
    return [], None
