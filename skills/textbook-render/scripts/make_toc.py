#!/usr/bin/env python3
"""목차.md(SSOT) → 목차.html(디자인 판) 생성.

책 안에 들어가는 목차 페이지는 마크다운 표를 그대로 쓰면 팔레트가 어긋난다.
SSOT는 목차.md 하나로 두고, 인쇄용 지면은 여기서 만든다.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bookconf import ROOT, conf  # noqa: E402

SRC = ROOT / "목차.md"
OUT = ROOT / "목차.html"
PAGES = ROOT / "pages.json"   # book_pages.py 가 1패스에서 남긴 면수. 없으면 면수 없이 찍는다.

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;600;700;900&display=swap');
@page { size:A4; margin:2.2cm 2cm 1.8cm; }
html,body { margin:0; padding:0; }
body { font-family:"Noto Serif KR","Apple SD Gothic Neo",serif; color:#221a14; font-size:9.4pt; line-height:1.5; }
.head-en { font-size:8.5pt; letter-spacing:.28em; color:#9d4b3b; font-weight:700; }
h1 { font-size:19pt; font-weight:900; letter-spacing:.08em; margin:.1em 0 .1em; }
.headrule { border-top:2px solid #c9a962; margin:.45em 0 1.1em; }
.part { margin-top:13px; page-break-inside:avoid; }
.parthead { display:flex; align-items:baseline; border-bottom:1px solid #c9a962; padding-bottom:2px; margin-bottom:5px; }
.pno { font-size:10.5pt; font-weight:700; color:#9d4b3b; flex:0 0 46px; letter-spacing:.05em; }
.ptitle { font-size:11pt; font-weight:700; flex:1; letter-spacing:.02em; }
.pq { font-size:8pt; color:#8a7a68; font-weight:400; margin-left:7px; }
.pcnt { font-size:7.8pt; color:#a99; }
table { width:100%; border-collapse:collapse; }
td { padding:2.6px 4px; vertical-align:baseline; border-bottom:1px solid #f2ece0; }
td.n { width:26px; text-align:right; color:#9d4b3b; font-weight:700; font-size:8.6pt; }
td.t { font-weight:600; }
td.s { width:52px; text-align:right; color:#b0a396; font-size:7.6pt; white-space:nowrap; }
td.pg { width:30px; text-align:right; font-weight:700; font-size:8.6pt; color:#5a4a3c; white-space:nowrap; }
.ppg { font-size:8.6pt; font-weight:700; color:#5a4a3c; margin-left:9px; }
.foot { margin-top:14px; border-top:1px solid #e5ddcd; padding-top:8px; font-size:7.8pt; color:#6b6055; line-height:1.65; }
tr.pending td.t, tr.pending td.n { color:#b0a396; font-weight:400; }
td.t .wait { font-size:7.4pt; color:#9d4b3b; margin-left:6px; letter-spacing:.02em; }
"""


def written() -> set:
    """원고가 실제로 있는 장 번호. 없는 장은 목차에서 수록 예정으로 표시한다."""
    return {int(p.name[:2]) for p in (ROOT / "chapters").glob("[0-9][0-9]_*.md")}


def parse(md: str):
    parts = []
    cur = None
    for line in md.splitlines():
        m = re.match(r"^## (제\d+부) · (.+?) — (.+?) \((\d+)장\)\s*$", line)
        if m:
            cur = {"no": m.group(1), "title": m.group(2), "sub": m.group(3),
                   "cnt": m.group(4), "rows": []}
            parts.append(cur)
            continue
        if line.startswith("## "):          # 구성 기준 등 관리용 절에서 멈춘다
            cur = None
            continue
        if cur is None:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.strip().startswith("|") else None
        if not cells or len(cells) < 3:
            continue
        if cells[0] in ("장", "---") or set(cells[0]) <= set("-: "):
            continue
        if not cells[0].isdigit():
            continue
        cur["rows"].append((cells[0], cells[1], cells[2]))
    return parts


def page_map() -> dict:
    if not PAGES.exists():
        return {"chapters": {}, "parts": {}}
    return json.loads(PAGES.read_text(encoding="utf-8"))


def render(parts) -> str:
    have = written()
    pm = page_map()
    ch_pg, part_pg = pm.get("chapters", {}), pm.get("parts", {})
    show_src = conf("TOC_SHOW_SOURCE", "") == "1"
    out = [f"<!DOCTYPE html><html lang='ko'><head><meta charset='UTF-8'><style>{CSS}</style></head><body>"]
    out.append("<div class='head-en'>CONTENTS</div><h1>목차</h1><div class='headrule'></div>")
    for p in parts:
        ppg = part_pg.get(p["no"])
        out.append("<div class='part'><div class='parthead'>"
                   f"<div class='pno'>{p['no']}</div>"
                   f"<div class='ptitle'>{p['title']}<span class='pq'>{p['sub']}</span></div>"
                   f"<div class='pcnt'>{p['cnt']}장</div>"
                   f"<div class='ppg'>{ppg if ppg else ''}</div></div><table>")
        for n, t, src in p["rows"]:
            pend = int(n) not in have
            cls = " class='pending'" if pend else ""
            wait = "<span class='wait'>수록 예정</span>" if pend else ""
            # 결번 장은 면수 자리를 비운다. 원고가 들어오면 자동으로 채워진다.
            pg = ch_pg.get(str(int(n)), "")
            # 원 강의 번호 열(`s`)은 기본으로 안 찍는다 — 확정 규격은 「장번호 · 제목 · 면수」
            # 석 줄이다(마귀론 331쪽 판). 옆에 옅은 숫자가 붙으면 목차가 대장처럼 읽힌다.
            # 필요한 책만 book.conf 에 TOC_SHOW_SOURCE="1" 로 켠다.
            scol = f"<td class='s'>{src}</td>" if show_src else ""
            out.append(f"<tr{cls}><td class='n'>{n}</td><td class='t'>{t}{wait}</td>"
                       f"{scol}<td class='pg'>{pg}</td></tr>")
        out.append("</table></div>")
    missing = sorted({int(n) for p in parts for n, _, _ in p["rows"]} - have)
    # 각주는 기본으로 안 붙인다. 확정 규격의 목차는 각주 없이 끝난다 — 설명이 필요한
    # 목차는 목차가 아니다. book.conf 에 TOC_FOOTNOTE 를 적은 책만 붙는다.
    # 단 '수록 예정'이 남아 있으면 그 사실은 반드시 알린다(각주 설정과 무관).
    foot = conf("TOC_FOOTNOTE", "")
    if missing:
        tail = ("‘수록 예정’으로 표시한 "
                + "·".join(f"제{m}장" for m in missing)
                + "은 이 쇄에 실리지 않았습니다.")
        foot = f"{foot}<br>{tail}" if foot else tail
    if foot:
        out.append(f"<div class='foot'>{foot}</div>")
    out.append("</body></html>")
    return "\n".join(out)


def main():
    parts = parse(SRC.read_text(encoding="utf-8"))
    total = sum(len(p["rows"]) for p in parts)
    OUT.write_text(render(parts), encoding="utf-8")
    print(f"목차.html 생성 — {len(parts)}부 {total}장")
    if total == 0:
        sys.exit("목차.md 파싱 실패")


if __name__ == "__main__":
    main()
