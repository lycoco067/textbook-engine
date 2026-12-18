#!/usr/bin/env python3
"""전후 비교: 수정 전 기준점 커밋의 원고와 지금 원고를 단락별로 나란히 놓는다.

  before_after.py <책> [--ref REF] [--ch 19,20] [--allow 허락.tsv ...]

- 전 = --ref (없으면 <책>/_edit/수정전기준.jsonl 맨 아래 기준점). 후 = 지금 원고.
- 바뀐 단락만 왼쪽(전)·오른쪽(후)으로 놓고 바뀐 글자를 칠한다. 원어·장절이 빠지거나 바뀐 단락은 꼬리표를 달아 위로 올린다.
- --allow 를 주면 허락 리스트에 없는 변경에 「허락 밖」 꼬리표를 달아 맨 위로 올린다.
- 산출: <책>/_edit/전후비교/<날짜-시각>/index.html (창은 열지 않는다. 주소만 찍는다)
"""
import datetime, difflib, html, json, re, subprocess, sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".claude/skills/textbook-edit/scripts"))
import allowlist_diff as AL  # noqa: E402

VERSE = re.compile(r"[가-힣]{1,4}\s?\d+:\d+(?:[-~,]\s?\d+)*")
ORIG = re.compile(r"[Ͱ-Ͽἀ-῿֐-׿]+")
PORT = 8041


def paras(text):
    """[(시작 줄, 단락 글)] 빈 줄로 나눈다."""
    out, buf, start = [], [], 1
    for n, l in enumerate(text.split("\n"), 1):
        if l.strip():
            if not buf:
                start = n
            buf.append(l)
        elif buf:
            out.append((start, "\n".join(buf))); buf = []
    if buf:
        out.append((start, "\n".join(buf)))
    return out


def mark(a, b):
    """글자 단위로 칠한 (전 HTML, 후 HTML)."""
    L, R = [], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        x, y = html.escape(a[i1:i2]), html.escape(b[j1:j2])
        if tag == "equal":
            L.append(x); R.append(y)
        else:
            if x: L.append(f"<del>{x}</del>")
            if y: R.append(f"<ins>{y}</ins>")
    return "".join(L).replace("\n", "<br>"), "".join(R).replace("\n", "<br>")


def lost(rx, a, b):
    d = Counter(rx.findall(a)) - Counter(rx.findall(b))
    return sorted(d.elements())


def rows_for(btxt, ctxt, out_lines):
    """바뀐 단락 묶음마다 한 줄. out_lines = 허락 밖 변경이 있는 지금 원고 줄 번호(없으면 None)."""
    bp, cp = paras(btxt), paras(ctxt)
    head, rows = "", []
    sm = difflib.SequenceMatcher(None, [p for _, p in bp], [p for _, p in cp], autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for _, p in cp[j1:j2]:
                if p.startswith("#"):
                    head = p.splitlines()[0].lstrip("# ")
            continue
        a = "\n\n".join(p for _, p in bp[i1:i2]); b = "\n\n".join(p for _, p in cp[j1:j2])
        lo = cp[j1][0] if j1 < j2 else (cp[j1][0] if j1 < len(cp) else 10 ** 9)
        hi = cp[j2][0] if j2 < len(cp) else 10 ** 9
        tags = []
        if out_lines is not None:
            tags.append("허락 밖" if any(lo <= n < hi or (j1 == j2 and n == lo) for n in out_lines) else "허락")
        if (v := lost(ORIG, a, b)): tags.append("원어 빠짐: " + ", ".join(v))
        if (v := lost(VERSE, a, b)): tags.append("장절 빠짐: " + ", ".join(v))
        if (v := lost(ORIG, b, a)): tags.append("원어 새로 들어옴: " + ", ".join(v))
        if (v := lost(VERSE, b, a)): tags.append("장절 새로 들어옴: " + ", ".join(v))
        rows.append({"head": head, "line": lo if lo < 10 ** 9 else "", "a": a, "b": b, "tags": tags})
        for _, p in cp[j1:j2]:
            if p.startswith("#"):
                head = p.splitlines()[0].lstrip("# ")
    return rows


def pair_names(before, book):
    """{지금 파일명: 전 파일명}. 장 번호만 바뀐 장은 제목으로 짝짓는다."""
    cur = sorted(f.name for f in (book / "chapters").glob("*.md"))
    strip = lambda n: re.sub(r"^\d+[a-z]?_", "", n)
    by_title = {}
    for n in before:
        by_title.setdefault(strip(n), []).append(n)
    m = {}
    for n in cur:
        if n in before:
            m[n] = n
        elif len(by_title.get(strip(n), [])) == 1 and by_title[strip(n)][0] not in cur:
            m[n] = by_title[strip(n)][0]
        else:
            m[n] = None
    return m, sorted(set(before) - {v for v in m.values() if v})


CSS = """body{font:15px/1.7 -apple-system,'Apple SD Gothic Neo',sans-serif;margin:24px;color:#111;background:#fff}
h1{font-size:20px;margin:0 0 4px}h2{font-size:16px;margin:28px 0 8px;border-bottom:1px solid #111;padding-bottom:4px}
.sum{color:#444;margin-bottom:16px}table{border-collapse:collapse;width:100%;table-layout:fixed}
td{vertical-align:top;border:1px solid #ccc;padding:8px 10px;width:50%;word-break:break-all}
tr.loc td{background:#f3f3f3;font-size:13px;color:#333;padding:4px 10px}tr.out td{background:#111;color:#fff}
del{background:#ffd6d6;text-decoration:line-through}ins{background:#cfeccf;text-decoration:none}
.t{display:inline-block;margin-left:8px;font-weight:700}"""


def main():
    argv = sys.argv[1:]
    def opt(name, many=False):
        if name not in argv: return [] if many else None
        i = argv.index(name); vals = []
        del argv[i]
        while i < len(argv) and not argv[i].startswith("--"):
            vals.append(argv.pop(i))
            if not many: break
        return vals if many else (vals[0] if vals else None)
    ref, chs, allow_files = opt("--ref"), opt("--ch"), opt("--allow", many=True)
    if len(argv) != 1:
        sys.exit(__doc__)
    book = Path(argv[0]); book = book if book.is_dir() else ROOT / "claudedocs" / argv[0]
    marks = book / "_edit" / "수정전기준.jsonl"
    ref = ref or AL.baseline_ref(book)
    before = AL.before_texts(book, ref)
    if not before:
        sys.exit(f"❌ {ref[:8]} 커밋에 {book.name}/chapters 원고가 없다. --ref 를 확인한다.")
    exp = None
    if allow_files:
        exp, bad = AL.expected(before, AL.load_allow(allow_files))
        if bad:
            sys.exit("❌ 허락 리스트를 원고에 맞출 수 없음\n  - " + "\n  - ".join(bad))
    pairs, gone = pair_names(before, book)
    want = {c.strip().zfill(2) for c in chs.split(",")} if chs else None
    body, n_rows, n_out, n_flag, changed, new = [], 0, 0, 0, 0, []
    for name, bname in pairs.items():
        if want and name[:2] not in want:
            continue
        if bname is None:
            new.append(name); continue
        ctxt = (book / "chapters" / name).read_text(encoding="utf-8")
        if ctxt == before[bname]:
            continue
        out_lines = [l for l, *_ in AL.outside(exp[bname], ctxt)] if exp else None
        rows = rows_for(before[bname], ctxt, out_lines)
        if not rows:
            continue
        changed += 1
        rank = lambda r: (0 if "허락 밖" in r["tags"] else 1 if any(":" in t for t in r["tags"]) else 2, r["line"] or 0)
        rows.sort(key=rank)
        title = html.escape(name[:-3]) + (f" <small>(전: {html.escape(bname[:-3])})</small>" if bname != name else "")
        body.append(f"<h2>{title} · 바뀐 단락 {len(rows)}</h2><table>")
        for r in rows:
            n_rows += 1
            out = "허락 밖" in r["tags"]; n_out += out
            n_flag += any(":" in t for t in r["tags"])
            L, R = mark(r["a"], r["b"])
            tags = "".join(f'<span class="t">{html.escape(t)}</span>' for t in r["tags"])
            body.append(f'<tr class="loc{" out" if out else ""}"><td colspan="2">{html.escape(r["head"])} · {r["line"]}줄{tags}</td></tr>'
                        f"<tr><td>{L or '(없음)'}</td><td>{R or '(지움)'}</td></tr>")
        body.append("</table>")
    stamp = f"{datetime.datetime.now():%Y%m%d-%H%M}"
    out_dir = book / "_edit" / "전후비교" / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    summ = f"전 {ref[:8]} → 후 지금 원고 · 바뀐 장 {changed} · 바뀐 단락 {n_rows}"
    if exp is not None: summ += f" · 허락 밖 {n_out}"
    summ += f" · 원어·장절이 달라진 단락 {n_flag}"
    extra = "".join(f"<p>새로 생긴 장: {html.escape(n)}</p>" for n in new) + "".join(f"<p>없어진 장: {html.escape(n)}</p>" for n in gone if not want)
    (out_dir / "index.html").write_text(
        f"<!doctype html><meta charset=utf-8><title>전후 비교 {html.escape(book.name)}</title><style>{CSS}</style>"
        f"<h1>{html.escape(book.name)} 전후 비교</h1><div class=sum>{summ} · 왼쪽 전 / 오른쪽 후</div>{extra}{''.join(body)}", encoding="utf-8")
    print(summ)
    if new: print("새로 생긴 장:", ", ".join(new))
    if gone and not want: print("없어진 장:", ", ".join(gone))
    if marks.exists():
        last = [json.loads(l) for l in marks.read_text(encoding="utf-8").strip().splitlines()][-5:]
        print("기준점(최근):", " | ".join(f"{m['ref'][:8]} {m['at']}" for m in last))
    try:
        print(f"보드: http://localhost:{PORT}/" + quote(str((out_dir / 'index.html').resolve().relative_to(ROOT))))
    except ValueError:
        print(f"보드: {out_dir / 'index.html'}")
    sys.exit(1 if n_out else 0)


if __name__ == "__main__":
    main()
