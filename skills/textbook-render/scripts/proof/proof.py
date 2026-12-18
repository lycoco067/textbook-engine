#!/usr/bin/env python3
"""
교재 원고 자동 교정기.

3단 파이프라인:
  1) ASR 오인식 정정   — asr_fixes.yml (자동적용)
  2) 용어 통일          — styles/Kyojae/Terms.yml 의 swap (자동적용)
  3) 맞춤법/띄어쓰기    — hanspell-cli (기본은 제안만, 자동적용 안 함)
  4) 남은 문체 문제     — vale 린트 리포트 (자동수정 불가, 사람/에이전트가 고침)

인용문 보호: 인용 블록(>), 코드 펜스(```), 표(|), YAML 프런트매터,
             <!-- noproof --> ... <!-- /noproof --> 구간은 손대지 않는다.
             성경 본문은 인용 블록에 넣으면 원문 그대로 유지된다.

사용법:
    python proof.py 원고.md              # 제자리 교정 + 리포트
    python proof.py 원고.md -o 출력.md   # 다른 파일로
    python proof.py 원고.md --report-only  # 고치지 않고 리포트만
    python proof.py 원고.md --no-hanspell  # hanspell 호출 자체를 건너뜀
    python proof.py 원고.md --apply-hanspell # hanspell 결과를 본문에 자동 반영(권장하지 않음)

hanspell 은 기본으로 **반영하지 않고 제안만** `<원고>.hanspell.txt` 로 남긴다.
교재 코퍼스에서 뜻을 바꾼 사례가 실측됐기 때문이다 —
'세례 요한 때까지다'→'때까치다', '일점 일획을'→'일점 일획은'(조사 변경),
계 17:17 '저희 나라를'→'우리나라를'(주어 뒤집힘), '두증인'→'두 증인'(정타 위반).
"""

import re
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).parent
HANSPELL_CHUNK = 900  # hanspell 1회 전송 글자 수


def load_pairs(path: Path) -> list:
    """따옴표로 감싼 'k': 'v' 한 줄 = 한 쌍. (PyYAML 의존 없이 읽는다)"""
    pairs = []
    if not path.exists():
        return pairs
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^'(.+?)'\s*:\s*'(.*)'$", line)
        if m:
            pairs.append((m.group(1), m.group(2)))
    return pairs


def load_swap(path: Path) -> list:
    """Vale substitution 룰 파일에서 swap: 아래 쌍만 뽑는다."""
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    body = text.split("swap:", 1)
    if len(body) < 2:
        return []
    pairs = []
    for line in body[1].splitlines():
        m = re.match(r"^\s+'(.+?)'\s*:\s*'(.*)'\s*$", line)
        if m:
            pairs.append((m.group(1), m.group(2)))
    return pairs


def split_protected(text: str):
    """(index, line, editable) 목록. editable=False 인 줄은 원문 유지."""
    out = []
    in_fence = False
    in_noproof = False
    in_front = False
    for i, line in enumerate(text.splitlines()):
        s = line.strip()
        if i == 0 and s == "---":
            in_front = True
            out.append((i, line, False))
            continue
        if in_front:
            if s == "---":
                in_front = False
            out.append((i, line, False))
            continue
        if s.startswith("```"):
            in_fence = not in_fence
            out.append((i, line, False))
            continue
        if s == "<!-- noproof -->":
            in_noproof = True
            out.append((i, line, False))
            continue
        if s == "<!-- /noproof -->":
            in_noproof = False
            out.append((i, line, False))
            continue
        editable = not (in_fence or in_noproof)
        if s.startswith(">") or s.startswith("|") or not s:
            editable = False
        # 마크다운 이미지·링크가 있는 줄은 손대지 않는다.
        # hanspell 이 "![그림](경로)" 를 "! [그림](경로)" 로 띄워 버려 임베드가 통째로 깨진다.
        if re.search(r"!?\[[^\]]*\]\([^)]*\)", s):
            editable = False
        out.append((i, line, editable))
    return out


def apply_pairs(lines: list, pairs: list, counter: dict) -> list:
    result = []
    for idx, line, editable in lines:
        if editable:
            for pat, rep in pairs:
                new = re.sub(pat, rep, line)
                if new != line:
                    counter[pat] = counter.get(pat, 0) + 1
                    line = new
        result.append((idx, line, editable))
    return result


def load_keep(path: Path) -> list:
    """따옴표로 감싼 한 줄 = 보호 어휘 하나."""
    keeps = []
    if not path.exists():
        return keeps
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^'(.+)'$", line)
        if m:
            keeps.append(m.group(1))
    # 긴 표현부터 마스킹해야 부분 겹침에 안 깨진다
    return sorted(keeps, key=len, reverse=True)


def mask(text: str, keeps: list) -> str:
    """보호 어휘를 한글 없는 토큰으로 바꿔 hanspell 이 손대지 못하게 한다."""
    for i, k in enumerate(keeps):
        text = text.replace(k, f"KEEPTOKEN{i}Z")
    return text


def unmask(text: str, keeps: list) -> str:
    for i, k in enumerate(keeps):
        text = re.sub(rf"KEEPTOKEN\s*{i}\s*Z", k, text)
    return text


def hanspell(lines: list, counter: dict) -> list:
    """편집 가능한 줄만 모아 hanspell-cli 로 보내고 줄 수가 맞을 때만 반영."""
    keeps = load_keep(BASE / "keep.yml")
    targets = [(n, (idx, line, ed)) for n, (idx, line, ed) in enumerate(lines) if ed and line.strip()]
    if not targets:
        return lines
    result = list(lines)
    batch, size = [], 0
    batches = []
    for n, item in targets:
        ln = len(item[1])
        if size + ln > HANSPELL_CHUNK and batch:
            batches.append(batch)
            batch, size = [], 0
        batch.append((n, item))
        size += ln
    if batch:
        batches.append(batch)

    for b in batches:
        src = mask("\n".join(item[1] for _, item in b), keeps)
        try:
            proc = subprocess.run(
                ["hanspell-cli", "-d"],
                input=src, capture_output=True, text=True, timeout=120,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            print(f"  ! hanspell 건너뜀: {e}", file=sys.stderr)
            continue
        fixed = unmask(proc.stdout.rstrip("\n"), keeps).split("\n")
        if len(fixed) != len(b):
            print(f"  ! hanspell 줄 수 불일치({len(fixed)}≠{len(b)}) — 이 묶음 반영 안 함", file=sys.stderr)
            continue
        for (n, item), newline in zip(b, fixed):
            if newline != item[1]:
                counter["hanspell"] = counter.get("hanspell", 0) + 1
            result[n] = (item[0], newline, item[2])
    return result


def ending_ratio(text: str) -> str:
    """종결어미 비율을 잰다 (prose_style.md 원칙 13 — 본문 전체 존댓말, 2026-10-15 기본값).

    본문 문장만 센다. 인용 블록·표·헤딩·목록은 제외한다.
    """
    honorific = re.compile(
        # 'ㅂ니다'를 자모 리터럴로 쓰면 조합형 한글(갑니다·됩니다·다릅니다)에
        # 절대 걸리지 않는다. 2026-09-21 실측: 존댓말이 실제의 절반으로 계상돼
        # 이미 대역 안인 장을 더 고치게 만들었다. 어간 무관하게 '니다'로 잡되
        # 서술체 '아니다'만 제외한다.
        r"(요|죠|쇼)[.!?…]|(?<!아)니[다까][.!?…]|[봅합갑읍십]시다[.!?…]"
    )
    # 2026-10-15: '니다.'·'니까.'·'합시다.'가 존댓말과 ~다 양쪽에 이중 계상돼 존댓말 100% 장이 53%로 나왔다.
    plain = re.compile(r"(?:(?<![니시])[다까]|(?<=아니)다|(?<=[^봅합갑읍십])시다|라|랴)[.!?…]")

    body = []
    in_fence = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not s:
            continue
        if s.startswith((">", "|", "#", "-", "*", "!", "---")):
            continue
        body.append(s)
    joined = " ".join(body)

    h = len(honorific.findall(joined))
    p = len(plain.findall(joined))
    total = h + p
    if total < 10:
        return ""

    pct = round(h * 100 / total)
    line = f"[proof] 종결어미 ~다 {100 - pct}% / 존댓말 {pct}% (문장 {total}개)"
    if pct < 100:
        line += "  ⚠️ 존댓말 100% 미만 — ~다 서술체가 남아 있다"
    return line


def lintable_copy(path: Path) -> Path:
    """검사용 임시본 — 고칠 수 없는 줄을 지운다.

    프런트매터·인용 블록(성경 본문)·표·코드 펜스는 split_protected 가 이미
    편집 불가로 잡아 둔 구간이다. 손댈 수 없는 줄을 린트해 봐야
    "주여 주여 중복"(마 7:21) 같은 오탐만 쌓인다. 줄 번호는 빈 줄로 맞춰 둔다.
    """
    lines = split_protected(path.read_text(encoding="utf-8"))
    out = [line if editable else "" for _, line, editable in lines]
    tmp = path.with_suffix(".lint.tmp.md")
    tmp.write_text("\n".join(out), encoding="utf-8")
    return tmp


def vale_report(path: Path) -> str:
    target = lintable_copy(path)
    try:
        proc = subprocess.run(
            ["vale", "--config", str(BASE / ".vale.ini"), str(target)],
            capture_output=True, text=True, timeout=120, cwd=str(BASE),
        )
        return (proc.stdout or proc.stderr).replace(str(target), str(path))
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"vale 실행 실패: {e}"
    finally:
        target.unlink(missing_ok=True)


def proof_file(md_path: Path, out_path: Path = None, use_hanspell=True, report_only=False,
               apply_hanspell=False):
    md_path = Path(md_path)
    out_path = Path(out_path) if out_path else md_path
    text = md_path.read_text(encoding="utf-8")

    if not report_only:
        counter = {}
        lines = split_protected(text)
        lines = apply_pairs(lines, load_pairs(BASE / "asr_fixes.yml"), counter)
        lines = apply_pairs(lines, load_swap(BASE / "styles" / "Kyojae" / "Terms.yml"), counter)
        suggestions = []
        if use_hanspell:
            fixed = hanspell(list(lines), {})
            if apply_hanspell:
                lines = fixed
                counter["hanspell"] = sum(
                    1 for a, b in zip(lines, fixed) if a[1] != b[1]
                ) or counter.get("hanspell", 0)
            else:
                # 자동적용하지 않고 제안만 모은다.
                # hanspell 이 '세례 요한 때까지다'→'때까치다', '일점 일획을'→'일점 일획은'(조사 변경),
                # 계 17:17 '저희 나라를'→'우리나라를'(주어 뒤집힘) 처럼 뜻을 바꾼 사례가 실측됐다.
                # 교재 원고에서는 사람이 보고 고르는 편이 안전하다.
                for (idx, before, _), (_, after, _) in zip(lines, fixed):
                    if before != after:
                        suggestions.append((idx + 1, before, after))
        new_text = "\n".join(l for _, l, _ in lines)
        if text.endswith("\n"):
            new_text += "\n"
        out_path.write_text(new_text, encoding="utf-8")
        total = sum(counter.values())
        print(f"[proof] 자동적용 {total}건 → {out_path.name}")
        for k, v in sorted(counter.items(), key=lambda x: -x[1]):
            print(f"        {k}: {v}")

        if suggestions:
            sug_path = out_path.with_suffix(".hanspell.txt")
            body = ["# hanspell 제안 — 자동적용하지 않았다. 눈으로 보고 필요한 것만 손으로 고쳐라.",
                    "# 뜻을 바꾸는 오작동 사례가 실측됐다(때까치다 / 일점 일획은 / 우리나라를).",
                    ""]
            for ln, before, after in suggestions:
                body += [f"{ln}행", f"  - {before}", f"  + {after}", ""]
            sug_path.write_text("\n".join(body), encoding="utf-8")
            print(f"[proof] hanspell 제안 {len(suggestions)}줄 (미적용) → {sug_path.name}")

    ratio = ending_ratio(out_path.read_text(encoding="utf-8"))
    if ratio:
        print(ratio)

    report = vale_report(out_path)
    report_path = out_path.with_suffix(".proof.txt")
    report_path.write_text(report, encoding="utf-8")
    tail = report.strip().splitlines()[-1] if report.strip() else "문제 없음"
    print(f"[proof] 남은 문체 지적 → {report_path.name} ({tail})")
    return out_path


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    out = None
    if "-o" in args:
        i = args.index("-o")
        out = args[i + 1]
        args = args[:i] + args[i + 2:]
    proof_file(
        Path(args[0]),
        out,
        use_hanspell="--no-hanspell" not in args,
        report_only="--report-only" in args,
        apply_hanspell="--apply-hanspell" in args,
    )


if __name__ == "__main__":
    main()
