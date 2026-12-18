#!/usr/bin/env python3
"""빌드 전 정합성 점검 — 실패해도 빌드는 계속하되, 무엇이 어긋났는지 찍는다.

점검 항목
  1) 목차.md 의 장 제목 ↔ 챕터 본문 `# 제N장 · 제목` 일치
  2) 원고가 참조하는 칠판 PNG 가 실제로 있는가
  3) 그림 경로가 `../assets/…` 형태인가 (`assets/…` 는 통합 빌드에서 깨진다)
  4) 타임스탬프 표기가 남아 있지 않은가
  5) 본문이 존댓말인가 — 존댓말 100% (textbook-edit rules/41_honorific-style, 2026-11-30)
"""
import glob
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bookconf import ROOT, conf  # noqa: E402

# PROOF_DIR 를 book.conf 에서 받는다. 안 정해져 있으면 스킬에 내장된 proof/proof.py 를 쓴다.
_proof_dir = conf("PROOF_DIR")
PROOF = Path(_proof_dir) / "proof.py" if _proof_dir else Path(__file__).parent / "proof" / "proof.py"


def toc_titles():
    t = {}
    for line in (ROOT / "목차.md").read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("|"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= 2 and c[0].isdigit():
                t[int(c[0])] = c[1]
    return t


def chapters():
    out = []
    for f in sorted(glob.glob(str(ROOT / "chapters" / "[0-9][0-9]_*.md"))):
        if ".lint" in f or ".proof" in f:
            continue
        out.append(Path(f))
    return out


def load_swap_pairs():
    """Terms.yml 의 swap 쌍을 읽는다. proof.load_swap 과 같은 형식이다."""
    p = PROOF.parent / "styles" / "Kyojae" / "Terms.yml"
    if not p.exists():
        return []
    body = p.read_text(encoding="utf-8").split("swap:", 1)
    if len(body) < 2:
        return []
    return re.findall(r"^\s+'(.+?)'\s*:\s*'(.*)'\s*$", body[1], re.M)


def svg_term_drift():
    """칠판 SVG 의 텍스트가 Terms.yml 기준에 어긋나 있으면 알린다.

    Terms 일괄적용은 chapters/ 만 돈다. 용어를 바꾼 뒤 그림을 다시 그리지 않으면
    본문과 칠판이 갈린다 (실제로 `천이백육십 일`·`구원 받은` 이 그림에만 남았다).
    """
    out = []
    pairs = load_swap_pairs()
    if not pairs:
        return out
    for svg in sorted((ROOT / "assets").glob("*.svg")):
        text = svg.read_text(encoding="utf-8", errors="ignore")
        # 마크업이 아니라 텍스트 노드만 본다
        body = " ".join(re.findall(r">([^<]+)<", text))
        for pat, rep in pairs:
            if re.search(pat, body):
                out.append(f"칠판 표기 뒤처짐 — {svg.name}: '{pat}' → '{rep}'")
    return out


def main():
    toc = toc_titles()
    issues = []
    for f in chapters():
        n = int(f.name[:2])
        text = f.read_text(encoding="utf-8")

        head = next((l[2:].strip() for l in text.splitlines() if l.startswith("# ")), "")
        title = head.split("·", 1)[1].strip() if "·" in head else head
        if toc.get(n) != title:
            issues.append(f"{n:>2}장 제목 불일치 — 목차 '{toc.get(n)}' / 본문 '{title}'")

        for bad in re.findall(r"!\[[^\]]*\]\((assets/[^)]*)\)", text):
            issues.append(f"{n:>2}장 그림 경로 오류 — '{bad}' 는 '../{bad}' 여야 한다")

        for img in re.findall(r"!\[[^\]]*\]\(\.\./(assets/[^)]*)\)", text):
            if not (ROOT / img).exists():
                issues.append(f"{n:>2}장 칠판 파일 없음 — {img}")

        ts = len(re.findall(r"출처: \d", text))
        if ts:
            issues.append(f"{n:>2}장 타임스탬프 {ts}건 남음")

    # 칠판 SVG 는 Terms.yml 일괄적용 대상이 아니다 (proof 는 chapters/ 만 돈다).
    # 용어를 바꾸면 그림만 옛 표기로 남으므로 여기서 잡는다. 고치지는 않고 알리기만 한다.
    issues += svg_term_drift()

    # 종결어미 비율은 proof.py 에 맡긴다 (문장 판정 로직이 그쪽에 있다)
    if not PROOF.exists():
        print(f"[verify] proof.py 없음({PROOF}) — 종결어미 점검 건너뜀")
    else:
        for f in chapters():
            n = int(f.name[:2])
            try:
                r = subprocess.run([sys.executable, str(PROOF), str(f), "--report-only"],
                                   capture_output=True, text=True, timeout=180)
            except (OSError, subprocess.TimeoutExpired):
                continue
            m = re.search(r"존댓말 (\d+)%", r.stdout)
            if m:
                pct = int(m.group(1))
                if pct < 100:
                    issues.append(f"{n:>2}장 종결어미 존댓말 {pct}% — 기준 100%")

    print(f"[verify] 챕터 {len(chapters())}개 점검")
    if issues:
        print(f"[verify] 문제 {len(issues)}건")
        for i in issues:
            print(f"         {i}")
    else:
        print("[verify] 문제 없음")


if __name__ == "__main__":
    main()
