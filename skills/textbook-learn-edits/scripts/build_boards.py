#!/usr/bin/env python3
"""고친 원고 쌍(pairs.json)으로 손교정 계열 보드 셋을 한 번에 만들고 http로 띄운다.

사용: python3 -I build_boards.py claudedocs/<책> [--pdf P] [--port N] [--no-open]
  검토 보드 : <책>/_edit/learn/<책>_검토보드.html   판단이 필요한 쌍만(q가 헷갈림이거나 갈래·룰파일이 빈 쌍). 카드 머리 N/M, 라벨은 [심각] 하나
  통합 보드 : <책>/_edit/learn/<책>_고친원고_통합.html   전 쌍, 교정 전 | 교정 후 2칸(빠진 말 분홍 취소선, 들어온 말 노랑), 장별 이동 링크
  초록 보드 : <책>/_edit/learn/<책>/교정_비교/검수보드/초록_모음.html   이번 건만, 왼쪽 교정 전 문장 | 오른쪽 교정 후 PDF 조각(들어온 말 초록 밑줄)
             PDF가 없으면 <책>/_edit/learn/초록_모음.html (교정 후 문장에 초록 밑줄, 글로만)
재사용(복사하지 않고 경로로 읽는다):
  textbook-handcorr/engine/handcorr_board_html.py  의 mark()·css   (전/후 칠하기, 통합 보드 모양)
  textbook-handcorr/scripts/build_review_board.py  의 UNSURE·SEVERE (헷갈림·심각 기준)
  textbook-handcorr/scripts/green_board.py          그대로 실행     (PDF 조각 + 초록 밑줄, 목록 json만 따로 둔 칸에 쓴다)
초록 보드는 handcorr-2의 목록(교정_비교/검수보드/초록_건.json)을 건드리지 않게 <책>/_edit/learn/ 아래에 따로 만든다.
"""
import argparse
import ast
import glob
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
HC = HERE.parents[1] / "textbook-handcorr"


def borrow(path, names):
    """파일을 실행하지 않고 필요한 함수·값만 꺼낸다(모듈 맨 위에서 argv를 읽는 스크립트도 안전하게)."""
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    keep = [n for n in tree.body
            if isinstance(n, (ast.Import, ast.ImportFrom))
            or (isinstance(n, ast.FunctionDef) and n.name in names)
            or (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in names for t in n.targets))]
    ns = {}
    exec(compile(ast.Module(keep, []), str(path), "exec"), ns)
    return ns


B = borrow(HC / "engine" / "handcorr_board_html.py", {"toks", "md", "mark", "css"})
R = borrow(HC / "scripts" / "build_review_board.py", {"UNSURE", "SEVERE"})
mark, CSS, UNSURE, SEVERE = B["mark"], B["css"], R["UNSURE"], R["SEVERE"]
CSS += ".col{width:50%}.rule{color:#555;font-size:9pt;margin:-2mm 0 4mm}.top small{color:#555}"
ns = lambda s: re.sub(r"[^0-9A-Za-z가-힣]", "", re.sub(r"<[^>]+>|\*\*", "", s or ""))


def needs_look(x):
    return not x.get("상태") and (bool(UNSURE.search(x.get("q", ""))) or not x.get("갈래") or not x.get("룰파일"))


def severe(x):
    why = [n for n, rx in SEVERE if rx.search(x.get("q", ""))]
    if x.get("갈래") == "내용":
        why.insert(0, "뜻(내용)이 바뀐 수정")
    return " · ".join(why[:2])


def card(seq, total, x, with_rule=True):
    l, r = mark(x["before"], x["after"])
    tag = f'<span class=tag>{html.escape(x["갈래"])}</span>' if x.get("갈래") else ""
    sv = ""
    if severe(x):
        tag += '<span class="tag sevt">심각</span>'
        sv = f'<div class=sv>왜 심각: {html.escape(severe(x))}</div>'
    q = f' <span class=q>[확인: {html.escape(x["q"])}]</span>' if x.get("q") else ""
    if x.get("상태"):
        q += f' <span class=nt>[{html.escape(x["상태"])}]</span>'
    rule = ""
    if with_rule and (x.get("룰파일") or x.get("룰")):
        rule = f'<div class=rule>룰 후보 · {html.escape(x.get("룰파일", "?"))} · {html.escape(x.get("룰", ""))}</div>'
    return (f'<div class=pg id="c{x["id"]}"><h2>{seq}/{total}</h2><div class=cols>'
            f'<div class=col><div class=lab>교정 전</div><p>{l or "<span class=nt>(새로 넣은 문장)</span>"}</p></div>'
            f'<div class="col after"><div class=lab>교정 후</div><p>{tag}{r or "<span class=nt>(지운 문장)</span>"}{q}</p>{sv}{rule}</div>'
            f'</div></div>')


def page(title, head, cards):
    return (f'<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(title)}</title><style>{CSS}</style></head><body><div class=top>{head}</div>{"".join(cards)}</body></html>')


def new_words(x):
    """교정 후에 새로 들어온 말(초록 밑줄 칠 말). 너무 짧으면 교정 후 문장 전체."""
    _, r = mark(x["before"], x["after"])
    got = [html.unescape(re.sub(r"<[^>]+>", "", m)) for m in re.findall(r"<mark>(.*?)</mark>", r)]
    got = [g.strip() for g in got if len(ns(g)) >= 4]
    return got or [re.sub(r"\*\*", "", x["after"]).strip()]


def before_png(text, dst):
    """초록 보드 왼쪽 칸: 교정 전 문장을 그림으로(green_board.py가 '사진' 칸에 그림을 받는다)."""
    from PIL import Image, ImageDraw, ImageFont
    font = None
    for f in ["/System/Library/Fonts/AppleSDGothicNeo.ttc", os.path.expanduser("~/Library/Fonts/Pretendard-Regular.otf"),
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"]:
        if os.path.exists(f):
            font = ImageFont.truetype(f, 26)
            break
    font = font or ImageFont.load_default()
    W, lines, cur = 900, [], ""
    d0 = ImageDraw.Draw(Image.new("RGB", (W, 10)))
    for ch in "교정 전\n" + (re.sub(r"\*\*", "", text) or "(새로 넣은 문장)"):
        if ch == "\n" or d0.textlength(cur + ch, font=font) > W - 60:
            lines.append(cur)
            cur = "" if ch == "\n" else ch
        else:
            cur += ch
    lines.append(cur)
    im = Image.new("RGB", (W, 40 + 40 * len(lines)), "white")
    d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        d.text((30, 20 + 40 * i), ln, fill=(17, 17, 17) if i else (90, 90, 90), font=font)
    im.save(dst)


def serve(book, port_opt):
    """책 폴더가 루트인 서버를 찾아 쓰고, 없으면 띄운다(file:// 금지)."""
    for p in range(8010, 8060):
        pid = subprocess.run(["lsof", "-tiTCP:%d" % p, "-sTCP:LISTEN"], capture_output=True, text=True).stdout.split()
        if pid:
            cwd = subprocess.run(["lsof", "-p", pid[0], "-a", "-d", "cwd", "-Fn"], capture_output=True, text=True).stdout.split("\n")
            if "n" + str(book) in cwd:
                return p
    port = port_opt or next(p for p in range(8010, 8060)
                            if not subprocess.run(["lsof", "-tiTCP:%d" % p, "-sTCP:LISTEN"], capture_output=True, text=True).stdout.strip())
    subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=book,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    time.sleep(1)
    return port


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("--pdf")
    ap.add_argument("--port", type=int)
    ap.add_argument("--no-open", action="store_true")
    o = ap.parse_args()
    book = Path(o.book).resolve()
    name = book.name
    L = book / "_edit" / "learn"
    pairs = json.loads((L / "pairs.json").read_text(encoding="utf-8"))
    if not pairs:
        sys.exit("pairs.json에 쌍이 없습니다. extract_pairs.py를 먼저 돌리세요.")

    # 통합 보드: 전 쌍, 장별 이동 링크
    chs = sorted({x["장"] for x in pairs})
    nav = " · ".join(f'<a href="#c{next(x["id"] for x in pairs if x["장"] == c)}">{c}장</a>' for c in chs)
    n_ok = sum(1 for x in pairs if x.get("상태"))
    head = f'<b>{name} 고친 원고 {len(pairs)}쌍 · 룰 반영 {n_ok}</b> <small>교정 전 | 교정 후 · 빠진 말 분홍 · 들어온 말 노랑</small><br>{nav}'
    (L / f"{name}_고친원고_통합.html").write_text(
        page(f"{name} 고친 원고 통합", head, [card(i, len(pairs), x) for i, x in enumerate(pairs, 1)]), encoding="utf-8")

    # 검토 보드: 판단이 필요한 쌍만, 머리 N/M
    look = [x for x in pairs if needs_look(x)]
    n_sev = sum(1 for x in look if severe(x))
    head = f'<b>{name} 검토 {len(look)}곳 · 심각 {n_sev}</b> <small>순번으로 답해 주세요(예: "1 맞음, 2 빼기")</small>'
    cards = [card(i, len(look), x) for i, x in enumerate(look, 1)] or ['<div class=pg><h2>검토할 쌍 없음</h2></div>']
    (L / f"{name}_검토보드.html").write_text(page(f"{name} 검토 보드", head, cards), encoding="utf-8")

    # 초록 보드: 이번 건만(지운 문장만 있는 쌍은 넣을 새 글자가 없어 통합 보드에서 본다)
    green = [x for x in pairs if x["after"].strip()]
    pdfs = [o.pdf] if o.pdf else sorted(glob.glob(str(book / "_흑백고딕" / "*통합*.pdf")), key=os.path.getmtime)
    pdf = pdfs[-1] if pdfs else None
    if pdf:
        newest = max((p.stat().st_mtime for p in (book / "chapters").glob("*.md")), default=0)
        if os.path.getmtime(pdf) < newest:
            print(f"주의: PDF가 원고보다 옛것입니다({os.path.basename(pdf)}). 렌더를 먼저 돌리면 초록 조각이 맞게 나옵니다.")
        gd = L / name / "교정_비교" / "검수보드"   # 책 이름 폴더 = green_board 보드 제목
        (gd / "before").mkdir(parents=True, exist_ok=True)
        items = []
        for x in green:
            png = gd / "before" / f"b{x['id']}.png"
            before_png(x["before"], png)
            items.append({"장": x["장"], "사진": [str(png)], "말": new_words(x),
                          "지시": f"{x['장']}장 · {x.get('갈래') or x.get('추정') or '갈래 미정'} · 원고 직접 수정"})
        (gd / "초록_건.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
        r = subprocess.run([sys.executable, "-I", str(HC / "scripts" / "green_board.py"), str(L / name), "--pdf", str(Path(pdf).resolve()), "--no-open"],
                           capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip()[-800:])
        green_rel = f"_edit/learn/{name}/교정_비교/검수보드/초록_모음.html"
    else:
        cards = []
        for i, x in enumerate(green, 1):
            r = html.escape(re.sub(r"\*\*", "", x["after"]))
            for w in sorted(new_words(x), key=len, reverse=True):
                r = r.replace(html.escape(w), f'<u style="text-decoration-color:#14963c;text-decoration-thickness:3px">{html.escape(w)}</u>', 1)
            cards.append(f'<div class=pg><h2>{i}/{len(green)}</h2><div class=cols><div class=col><div class=lab>교정 전</div><p>{html.escape(x["before"])}</p></div>'
                         f'<div class="col after"><div class=lab>교정 후</div><p>{r}</p></div></div></div>')
        (L / "초록_모음.html").write_text(page(f"{name} 초록 모음", f'<b>{name} 이번 수정 (초록) {len(green)}곳</b> <small>PDF가 없어 글로 보입니다</small>', cards), encoding="utf-8")
        green_rel = "_edit/learn/초록_모음.html"

    port = serve(book, o.port)
    urls = [f"http://127.0.0.1:{port}/_edit/learn/{name}_검토보드.html",
            f"http://127.0.0.1:{port}/_edit/learn/{name}_고친원고_통합.html",
            f"http://127.0.0.1:{port}/{green_rel}"]
    print(f"쌍 {len(pairs)} · 검토 {len(look)} · 심각 {n_sev} · 초록 {len(green)}")
    for u in urls:
        code = urllib.request.urlopen(urllib.parse.quote(u, safe=":/")).status
        print(code, u)
        if not o.no_open:
            subprocess.run(["open", u])


if __name__ == "__main__":
    main()
