"""디자인 계약 검사: 렌더 엔진 CSS·스크립트가 룰(50 읽힘 마감·디자인, engine_layout.md)대로인지, PDF에 누수가 없는지."""
import re
import subprocess
import tempfile
from pathlib import Path

HOME = Path.home()
ENGINE = Path(".claude/skills/textbook-render")
REPO_CSS = Path(__file__).resolve().parents[4] / ".claude/skills/textbook-render/scripts/bw/style_bw-gothic.css"
SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def css_files():
    return [p for p in (ENGINE / "assets/bw/style_bw-gothic.css",) if p.exists()]


def last(css, sel_pat):
    """선택자가 마지막으로 선언된 블록 본문(뒤 규칙이 앞을 덮으므로 마지막 값이 유효)."""
    bl = re.findall(sel_pat + r"\s*\{([^}]*)\}", css)
    return bl[-1] if bl else ""


# (id, 룰 출처, 설명, 검사 함수(css)->bool)
CSS_CONTRACT = [
    ("본문 12pt", "50 읽힘 마감", lambda c: re.search(r"font-size:\s*12pt", last(c, r"(?m)^body"))),
    ("표 11pt", "50 읽힘 마감", lambda c: re.search(r"font-size:\s*11pt", last(c, r"(?m)^table"))),
    ("성구 절별 줄바꿈", "50", lambda c: "pre-line" in last(c, r"blockquote p")),
    ("형광펜 검정 바탕+흰 글자", "50", lambda c: "#111" in last(c, r"(?m)^mark") and "#fff" in last(c, r"(?m)^mark")),
    ("형광펜 가로 padding 금지", "50 engine_layout", lambda c: not re.search(r"padding:\s*[\d.]+em\s+[1-9.]", last(c, r"(?m)^mark")) and "clone" not in last(c, r"(?m)^mark")),
    ("형광펜 안 굵은 글씨 흰색", "50", lambda c: re.search(r"mark strong", c)),
    ("굵은 말 기울기 skewX", "50", lambda c: "skewX" in last(c, r"(?m)^strong, b")),
    ("소제목 번호 칸 .hn", "50 디자인", lambda c: re.search(r"h2 \.hn", c) and "#111" in last(c, r"h2 \.hn")),
    ("소제목 아래 줄", "50 디자인", lambda c: "border-bottom" in last(c, r"(?m)^h2")),
    ("본문 구분선 숨김", "50 디자인", lambda c: re.search(r"(?m)^hr\s*\{[^}]*display:\s*none", c)),
    ("부 예고 속표지", "50", lambda c: ".partnext" in c),
    ("장절 줄 안 끊김", "55 R8", lambda c: "nowrap" in last(c, r"\.rw") and "nowrap" in last(c, r"em\.ref")),
    ("제목 뒤 끊김 금지", "55 R8", lambda c: re.search(r"h1,\s*h2,\s*h3,\s*h4\s*\{[^}]*page-break-after:\s*avoid", c)),
    ("인용·표 쪽 안 끊김", "55 R8", lambda c: re.search(r"blockquote,\s*table[^{]*\{[^}]*page-break-inside:\s*avoid", c)),
    ("고아·과부 3줄", "55 R8", lambda c: re.search(r"orphans:\s*3", c) and re.search(r"widows:\s*3", c)),
]


def check_css():
    out = []
    files = css_files()
    if not files:
        return [("엔진 CSS 없음", "-", False, "")]
    for f in files:
        css = f.read_text(encoding="utf-8")
        tag = "엔진" if str(f).startswith(str(ENGINE)) else "repo"
        for name, src, fn in CSS_CONTRACT:
            out.append((f"[{tag}] {name}", src, bool(fn(css)), str(f)))
    return out


def check_scripts():
    out = []
    vd = ENGINE / "scripts/verse_designs.py"
    if vd.exists():
        t = vd.read_text(encoding="utf-8")
        m = re.search(r"RETIRED\s*=\s*[\{\[\(]([^}\]\)]*)", t)
        r = m.group(1) if m else ""
        out.append(("폐기 말씀 디자인 M2·M5j", "50 디자인", "M2" in r and "M5j" in r, str(vd)))
    rb = ENGINE / "scripts/render_bw.py"
    if rb.exists():
        t = rb.read_text(encoding="utf-8")
        out.append(("pandoc --wrap=preserve", "50 engine_layout", "--wrap=preserve" in t, str(rb)))
        out.append(("소제목 번호 칸 변환(hn)", "50 디자인", 'class="hn"' in t, str(rb)))
        out.append(("장절 묶음 rw", "55 R8", 'class="rw"' in t, str(rb)))
    return out


def check_bookconf(book):
    p = Path(book) / "book.conf"
    if not p.exists():
        return [("book.conf 있음", "집필 단계 0", False, str(p))]
    t = p.read_text(encoding="utf-8")
    g = re.search(r'^BW_GAP_FIX="(\w*)"', t, re.M)
    return [("book.conf 있음", "집필 단계 0", True, str(p)), ("BW_GAP_FIX=1", "55 R8-2", bool(g and g.group(1) == "1"), str(p))]


def pdf_text(pdf):
    with tempfile.TemporaryDirectory() as d:
        o = Path(d) / "t.txt"
        subprocess.run(["pdftotext", "-layout", str(pdf), str(o)], check=True)
        return o.read_text(encoding="utf-8", errors="ignore")


def check_pdf(pdf, waive=None):
    """누수·띄어쓰기. 반환: [(이름, 출처, 건수, 상세)]"""
    t = pdf_text(pdf)
    out = []
    for name, pat in [("HTML 태그 누수", r"</?(?:mark|div|span|strong|em)\b"), ("작업 표시 잔여", r"\(삭제\)|\[판독|\(판독"),
                      ("굵게 기호 누수", r"\*\*"), ("성구 범위 '-'", r"\d+:\d+-\d+")]:
        hits = [l.strip()[:70] for l in t.splitlines() if re.search(pat, l)]
        if name.startswith("성구 범위") and waive and "P11" in waive:
            out.append((name + " (면제)", "50", 0, [f"{len(hits)}곳, " + waive["P11"][:30]]))
            continue
        out.append((name, "50", len(hits), hits[:5]))
    r = subprocess.run(["python3", str(SCRIPTS / "space_gap_check.py"), str(pdf)], capture_output=True, text=True)
    m = re.search(r"벌어진 줄\s+(\d+)", r.stdout) if r.stdout.strip() else None
    gap = [l for l in r.stdout.splitlines() if re.match(r"^\d+쪽\t", l)]
    out.append(("띄어쓰기 벌어짐(>6.5pt)", "55 R8-2", int(m.group(1)) if m else (0 if r.returncode == 0 else -1), gap[:3]))
    out.append(("__gaps__", "", 0, gap_culprits(pdf, gap)))
    pages = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    mp = re.search(r"Pages:\s+(\d+)", pages)
    out.append(("쪽수", "-", 0, [f"{mp.group(1)}쪽" if mp else "?"]))
    return out


def check_assets(book):
    """60 칠판 규격: 흑백 칠판은 PNG만, 같은 이름 SVG 금지, SVG 높이 600~700, 맨 아래 요약 줄 금지는 사람이 본다."""
    a = Path(book) / "assets"
    out = []
    if not a.is_dir():
        return [("assets/ 폴더", "60", False, str(a))]
    pngs = {p.stem for p in a.glob("*.png")}
    dup = [s.name for s in a.glob("*.svg") if s.stem in pngs]
    out.append(("PNG와 같은 이름 SVG 없음(색 칠판 오인)", "60 칠판 작도", not dup, ", ".join(dup[:5])))
    tall = []
    for s in a.glob("*.svg"):
        m = re.search(r'height="(\d+)', s.read_text(encoding="utf-8", errors="ignore")[:400])
        if m and int(m.group(1)) > 700:
            tall.append(s.name)
    out.append(("SVG 높이 700 이하", "60 칠판 규격", not tall, ", ".join(tall[:5])))
    return out


def gap_culprits(pdf, gap_lines):
    """벌어진 줄마다 바로 다음 줄 첫 덩어리(다음 줄로 밀려 내려간 통째 덩어리)를 붙여 낸다. 원고에서 그 덩어리를 고치면 벌어짐이 풀린다."""
    res = []
    cache = {}
    for g in gap_lines:
        m = re.match(r"^(\d+)쪽\t([\d.]+)pt\t(.*)$", g)
        if not m:
            continue
        pg, pt, txt = int(m.group(1)), m.group(2), m.group(3).strip()
        if pg not in cache:
            cache[pg] = subprocess.run(["pdftotext", "-f", str(pg), "-l", str(pg), "-layout", str(pdf), "-"], capture_output=True, text=True).stdout.splitlines()
        L = [x.strip() for x in cache[pg]]
        key = txt[:12]
        nxt = ""
        for i, x in enumerate(L):
            if key and key in x:
                for y in L[i + 1:i + 3]:
                    if y:
                        nxt = y.split(" ")[0]
                        break
                break
        res.append((pg, pt, txt[:40], nxt))
    return res
