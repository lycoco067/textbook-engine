#!/usr/bin/env python3
"""뒷부속 생성 — 강의 원본 목록 + 맺음 페이지.

목차.md(장 번호·제목·원 강의)와 하드디스크의 00_영상목록.md(길이·공개상태·링크)를
합쳐 책 뒤에 실을 '이 책이 옮겨 온 강의' 지면을 만든다.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bookconf import ROOT, conf  # noqa: E402

TOC = ROOT / "목차.md"
_video_list = conf("VIDEO_LIST")
VIDEO_LIST = Path(_video_list) if _video_list else None
OUT = ROOT / "뒷부속.html"

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;600;700;900&display=swap');
@page { size:A4; margin:2.2cm 2cm 1.8cm; }
html,body { margin:0; padding:0; }
body { font-family:"Noto Serif KR","Apple SD Gothic Neo",serif; color:#221a14; font-size:8.8pt; line-height:1.45; }
.head-en { font-size:8.5pt; letter-spacing:.28em; color:#9d4b3b; font-weight:700; }
h1 { font-size:18pt; font-weight:900; letter-spacing:.08em; margin:.1em 0; }
.headrule { border-top:2px solid #c9a962; margin:.45em 0 .8em; }
.lead { font-size:8.6pt; color:#6b6055; line-height:1.7; margin-bottom:1em; }
table { width:100%; border-collapse:collapse; }
th { font-size:7.6pt; color:#8a6d1f; text-align:left; border-bottom:1px solid #c9a962; padding:3px 4px; font-weight:700; }
td { padding:2.4px 4px; vertical-align:baseline; border-bottom:1px solid #f2ece0; }
td.n { width:24px; text-align:right; color:#9d4b3b; font-weight:700; }
td.d { width:52px; color:#8a7a68; font-size:7.6pt; white-space:nowrap; }
td.o { width:44px; color:#8a7a68; font-size:7.4pt; white-space:nowrap; }
td.u { width:118px; color:#9a8d7e; font-size:7pt; white-space:nowrap; }
.closing { page-break-before:always; height:21cm; display:flex; flex-direction:column;
           align-items:center; justify-content:center; text-align:center; }
.closing .q { font-size:13pt; line-height:2; color:#3a3028; }
.closing .src { font-size:9.5pt; color:#9d4b3b; margin-top:1.2em; letter-spacing:.1em; }
.closing .rule { width:30%; border-top:1px solid #c9a962; margin:2em 0 1.4em; }
.closing .inst { font-size:11pt; font-weight:700; letter-spacing:.14em; }
"""


def toc_rows():
    rows, part = [], None
    for line in TOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^## (제\d+부) · ", line)
        if m:
            part = m.group(1)
        if line.strip().startswith("|"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= 3 and c[0].isdigit():
                rows.append({"n": c[0], "title": c[1], "src": c[2], "part": part})
    return rows


def video_meta():
    meta = {}
    if not VIDEO_LIST or not VIDEO_LIST.exists():
        return meta
    for line in VIDEO_LIST.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) >= 6 and "youtu.be" in c[5]:
            meta[c[1]] = {"dur": c[2], "open": c[4], "url": c[5]}
        elif len(c) >= 4 and c[3] == "mp4/":
            meta[c[1]] = {"dur": c[2], "open": "비공개", "url": ""}
    return meta


# 회원 전용 강의는 원 강의에 번호가 없어 번호 매칭이 안 된다. 장 제목으로 직접 잇는다.
# $BOOK_ROOT/refs/member_only.yml 에서 읽는다. 형식은 keep.yml/asr_fixes.yml 과 같은
# 한 줄 한 쌍 — '제목': '길이 | 공개' (예: '마귀의 형집행과 집행유예 기간': '1:20:39 | 회원').
# 파일이 없으면 빈 dict — 회원 전용 장은 그냥 매칭 실패로 넘어가 표에 '—'로 찍힌다.
def load_member_only() -> dict:
    p = ROOT / "refs" / "member_only.yml"
    out = {}
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^'(.+?)'\s*:\s*'(.*)'\s*$", line)
        if not m:
            continue
        title, val = m.group(1), m.group(2)
        parts = [x.strip() for x in val.split("|")]
        dur = parts[0] if len(parts) > 0 else ""
        openness = parts[1] if len(parts) > 1 else ""
        out[title] = {"dur": dur, "open": openness, "url": ""}
    return out


MEMBER_ONLY = load_member_only()


def match_meta(title_src, meta):
    """원 강의 번호(293, 84, 10/27 …)로 영상 목록의 제목을 찾는다."""
    key = title_src.strip()
    for t, v in meta.items():
        head = re.match(r"^\s*(\d+)", t)
        if head and head.group(1) == key:
            return v
        if key and key in t[:14]:
            return v
    return None


def main():
    rows = toc_rows()
    meta = video_meta()
    h = [f"<!DOCTYPE html><html lang='ko'><head><meta charset='UTF-8'><style>{CSS}</style></head><body>"]
    h.append("<div class='head-en'>SOURCE LECTURES</div><h1>이 책이 옮겨 온 강의</h1><div class='headrule'></div>")
    h.append("<div class='lead'>본서의 각 장은 아래 강의 한 편을 저본으로 삼았습니다. "
             "재생 시간은 원 강의의 길이이며, 공개 상태는 정리 시점의 것입니다. "
             "일부는 채널 회원에게만 공개되었거나 현재 공개 목록에 없습니다.</div>")
    h.append("<table><tr><th>장</th><th>제목</th><th>길이</th><th>공개</th><th>원 강의</th></tr>")
    for r in rows:
        m = MEMBER_ONLY.get(r["title"]) or match_meta(r["src"], meta) or {}
        # 회원 전용은 공개 열에 이미 '회원'이 서므로 원 강의 열에 같은 말을 되풀이하지 않는다.
        src = "—" if r["src"] == "회원" else r["src"]
        h.append(
            f"<tr><td class='n'>{r['n']}</td><td>{r['title']}</td>"
            f"<td class='d'>{m.get('dur','—')}</td>"
            f"<td class='o'>{m.get('open','—')}</td>"
            f"<td class='u'>{src}</td></tr>"
        )
    h.append("</table>")

    closing_q = conf("CLOSING_QUOTE", "")
    closing_src = conf("CLOSING_SRC", "")
    institute = conf("INSTITUTE", "")
    h.append(f"""
<div class='closing'>
  <div class='q'>{closing_q}</div>
  <div class='src'>{closing_src}</div>
  <div class='rule'></div>
  <div class='inst'>{institute}</div>
</div>""")
    h.append("</body></html>")
    OUT.write_text("\n".join(h), encoding="utf-8")
    print(f"뒷부속.html 생성 — {len(rows)}행")


if __name__ == "__main__":
    main()
