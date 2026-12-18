"""소스 표기 → 본문 파일 경로. estimate_pages.py·pool_scan.py가 같이 쓴다.

받는 표기:
  y:<영상ID> 또는 영상ID 11자  → 영상 완료표(상태=PDF)의 본문 PDF 경로를 장 원고 md로 바꾼 것
                                  (`/_본문만/` → `/chapters/`, `.pdf` → `.md`)
  r:<코드>, r054, v175, v034+v035 → 폰녹음/정리본/<코드>.txt (합본 포함)
  파일 경로                      → 그대로
  책(권) 폴더                    → chapters/*.md (.hanspell.txt·.proof.txt 제외)
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4] / "claudedocs"
DONE = ROOT / "영상교재/refs/완료표.tsv"
REC = ROOT / "폰녹음/정리본"
POOL = ROOT / "_편성/소스풀.tsv"

_done = None


def done_table():
    """영상ID → (상태, 본문PDF·사유)"""
    global _done
    if _done is None:
        _done = {}
        with open(DONE, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                _done[r["영상ID"]] = (r["상태"], r["본문PDF·사유"])
    return _done


def video_md(vid):
    st, p = done_table().get(vid, ("없음", "완료표에 없음"))
    if st != "PDF":
        return None, f"{st}: {p}"
    md = ROOT / p.replace("/_본문만/", "/chapters/").removesuffix(".pdf")
    md = md.with_name(md.name + ".md")
    return (md, "") if md.exists() else (None, f"md 없음: {md}")


def resolve(item):
    """표기 하나 → ([경로…], 메모)"""
    s = item.strip()
    if s.startswith("y:"):
        s = s[2:]
    if s.startswith("r:"):
        s = s[2:]
    if re.fullmatch(r"[rv]\d{3}(\+[rv]\d{3})*", s):
        p = REC / f"{s}.txt"
        return ([p], "") if p.exists() else ([], f"녹음 없음: {p}")
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", s) and not Path(s).exists():
        p, why = video_md(s)
        return ([p], "") if p else ([], why)
    p = Path(s)
    if not p.is_absolute() and not p.exists():
        p = ROOT / s
    if p.is_dir():
        ch = p / "chapters" if (p / "chapters").is_dir() else p
        files = sorted(f for f in ch.glob("*.md"))
        return files, ""
    return ([p], "") if p.exists() else ([], f"파일 없음: {s}")


def body(path):
    t = Path(path).read_text(encoding="utf-8", errors="ignore")
    if str(path).endswith(".md"):
        t = re.sub(r"^---\n.*?\n---\n", "", t, flags=re.S)
    return t


def chars(path):
    """공백 제외 글자 수"""
    return len(re.sub(r"\s", "", body(path)))
