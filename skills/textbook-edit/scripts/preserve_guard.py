#!/usr/bin/env python3
"""보존가드: 교정 전/후 챕터를 비교해 원문(인용·구조·장절·굵은어)이 그대로인지 검사한다.

사용법: preserve_guard.py <before_dir> <after_dir>
- 글자 그대로 같아야 함: 프런트매터, `>` 인용 줄, `#`/`##` 제목, 표 줄, 이미지 줄 (순서 포함)
- 하나도 빠지면 안 됨: 장절 참조, **굵은 핵심어** (개수 포함 multiset)
종료 코드: 문제가 있으면 1
"""
import re
import sys
from collections import Counter
from pathlib import Path

REF = re.compile(r"[가-힣]{1,4} ?\d+:\d+(?:-\d+)?")
BOLD = re.compile(r"\*\*[^*]+\*\*")


# 원어 병기(50번 R7: 음역 뒤 괄호 원어)는 덧붙이는 것이라 비교에서 뺀다
TOK = r"[\u4e00-\u9fff\u0300-\u036f\u0370-\u03ff\u1f00-\u1fff\u0590-\u05ff\ufb1d-\ufb4f]+(?:\s+[\u4e00-\u9fff\u0300-\u036f\u0370-\u03ff\u1f00-\u1fff\u0590-\u05ff\ufb1d-\ufb4f]+)*"
ORIG = re.compile(r"\(\s*" + TOK + r"\s*\)|(?<=\()\s*" + TOK + r"\s*,\s*|,\s*" + TOK + r"\s*(?=[,)])")
# 문장 끝 어미: 반말(가른다·않는다·이다)과 존댓말(가릅니다·않습니다·입니다)을 같은 말로 묶는다(41번 존댓말)
_AFTER = r"(?=[.?!]?(?:\*\*)?(?:\s|$|[\"'”’()]))"
COPULA = re.compile(r"(입니다|이에요|예요|이다)" + _AFTER)  # 그대로. ↔ 그대로입니다.
WORD_END = re.compile(r"[가-힣]+" + _AFTER)
PUNCT = re.compile(r"[.?!](?=(?:\*\*)?(?:\s|$|[\"'”’()]))")


def _drop(ch):
    c = ord(ch) - 0xAC00
    return chr(0xAC00 + c - c % 28)  # 받침 떼기(릅/른→르, 됩/된→되, 입/이→이)


def _jong(ch):
    return (ord(ch) - 0xAC00) % 28


def _stem(m):
    # 낱말 끝 어미를 떼고 남은 마지막 음절 받침을 뗀다: 가른다·가릅니다→가르, 않는다·않습니다→아, 말라·마십시오→마
    w = m.group(0)
    cut = 0
    if w[-3:] in ("십시오", "습니까", "습니다", "십니다"):
        cut = 3
    elif w[-2:] in ("니다", "니까") and len(w) > 2 and _jong(w[-3]) == 17:  # ㅂ니다: 앞 음절 받침이 ㅂ
        cut = 2
    elif w[-2:] in ("는가", "는다", "신다", "시다"):
        cut = 2
    elif w[-1] in "다라":
        cut = 1
    stem = w[:-cut] if cut else w
    if not cut or not stem:
        return w
    return stem[:-1] + _drop(stem[-1])


def norm_end(s, copula=False):
    # 물음·명령도 존댓말로 바뀐다(바뀌는가→바뀝니까?, 말라→마십시오) — 마침표·물음표 차이도 같이 묶는다
    # copula=True 는 명사 뒤 서술격(그대로. ↔ 그대로입니다.)까지 뗀다. "보입니다"를 "보"로 깎으니 따로 본다
    if copula:
        s = COPULA.sub("", s)
        s = WORD_END.sub(lambda m: m.group(0)[:-1] if len(m.group(0)) > 1 and m.group(0)[-1] == "다" and _jong(m.group(0)[-2]) == 0 else m.group(0), s)  # 열쇠다(열쇠+이다 준말)
    return PUNCT.sub("", WORD_END.sub(_stem, s))


def bold_key(b):
    # 굵은 문장의 끝 어미(반말→존댓말)만 다른 것은 같은 핵심어로 본다
    return norm_end(b)


def split(text):
    # 책 용어 치환(R: 강→장)은 허용: 제N강 ↔ 제N장
    text = re.sub(r"제(\d+)강", r"제\1장", text)
    # 성구 범위 기호 -/~ 는 표기 통일(저자 결정 ~)일 뿐이라 같은 것으로 본다
    text = re.sub(r"(\d)~(\d)", r"\1-\2", text)
    text = ORIG.sub("", text)
    fm = ""
    body = text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            fm = text[: end + 4]
            body = text[end + 4 :]
    lines = body.splitlines()
    fixed = {
        # 성구가 아닌 > 해설 상자는 존댓말로 바뀌므로 끝 어미만 묶어 본다
        "인용(>)": [(norm_end(l.rstrip()), norm_end(l.rstrip(), copula=True)) for l in lines if l.startswith(">")],
        "제목(#)": [l.rstrip() for l in lines if l.startswith("#")],
        "표(|)": [l.rstrip() for l in lines if l.startswith("|")],
        "이미지": [l.rstrip() for l in lines if l.startswith("![")],
    }
    prose = "\n".join(l for l in lines if not l.startswith((">", "#", "|", "![")))
    bag = {
        "장절참조": Counter(m.replace(" ", "") for m in REF.findall(prose)),
        "굵은어": Counter(bold_key(b) for b in BOLD.findall(body)),
        "_굵은어2": Counter(norm_end(b, copula=True) for b in BOLD.findall(body)),
        "_짝": {bold_key(b): norm_end(b, copula=True) for b in BOLD.findall(body)},
    }
    return fm, fixed, bag


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    bdir, adir = Path(sys.argv[1]), Path(sys.argv[2])
    bad = 0
    for bf in sorted(bdir.glob("*.md")):
        af = adir / bf.name
        if not af.exists():
            print(f"❌ {bf.name}: 교정본 없음")
            bad += 1
            continue
        bfm, bfix, bbag = split(bf.read_text(encoding="utf-8"))
        afm, afix, abag = split(af.read_text(encoding="utf-8"))
        issues = []
        if bfm != afm:
            issues.append("프런트매터 변경")
        def _subseq(a, b):  # 말씀 블록 신설(R: 성구 인용 블록화)은 허용: 기존 > 줄은 순서대로 그대로 있어야 한다
            it = iter(b)  # 줄마다 (끝 어미 묶음, 서술격까지 묶음) 둘 중 하나만 같으면 같은 줄
            return all(any(x[0] == y[0] or x[1] == y[1] for y in it) for x in a)
        for k in bfix:
            if k == "인용(>)":
                if not _subseq(bfix[k], afix[k]):
                    issues.append(f"{k} 변경 ({len(bfix[k])}→{len(afix[k])}줄)")
                continue
            if bfix[k] != afix[k]:
                issues.append(f"{k} 변경 ({len(bfix[k])}→{len(afix[k])}줄)")
        for k in bbag:
            if k.startswith("_"):
                continue
            lost = bbag[k] - abag[k]
            if k == "굵은어" and lost:  # 서술격만 붙은 것(그대로→그대로입니다)은 통과
                lost2 = bbag["_굵은어2"] - abag["_굵은어2"]
                lost = Counter({b: n for b, n in lost.items() if bbag["_짝"][b] in lost2})
                # R7-3 원어 꼴 전환(**카이로스** → **절기(카이로스-καιρός)**)·E4 명사구로 줄이기(**A를 B합니다** → **A**)는
                # 굵은 낱말이 새 굵은 말 안에 그대로 있거나, 옛 굵은 말이 새 굵은 말을 품으면 보존으로 본다(2026-12-08, 룰 이중 검증에서 50 R7-3·42 E4와 충돌)
                anew = list(abag["굵은어"].elements())
                lost = Counter({b: n for b, n in lost.items() if not any(b in x or (len(x) >= 2 and x in b) for x in anew)})
            if lost:
                issues.append(f"{k} 빠짐: {', '.join(list(lost.elements())[:6])}")
        if issues:
            bad += 1
            print(f"❌ {bf.name}")
            for i in issues:
                print(f"   - {i}")
        else:
            print(f"✅ {bf.name}")
    print("\n보존가드 결과:", "통과" if not bad else f"{bad}개 장 확인 필요")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
