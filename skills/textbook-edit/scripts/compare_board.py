#!/usr/bin/env python3
"""교정 비교샷: 바뀐 폭이 큰 구간 N개를 형광펜으로 칠해 한 장씩 PNG로 찍는다.
교정 후 본문 한 단에 노랑·분홍·하늘을 같이 칠한다(전/후 두 단 나란히 안 씀).

사용법: compare_board.py <before_dir> <after_dir> <out_dir> [--top 10] [--per-chapter 2] [--bw]
형광펜: 노랑 = 새로 들어오거나 바뀐 말 / 분홍 취소선 = 빠진 말 / 하늘색 = 자리만 옮긴 문장
산출: out_dir/NN_<장>.png 들 + out_dir/index.html (보드)
"""
import argparse
import html
import re
from difflib import SequenceMatcher
from pathlib import Path

SENT = re.compile(r"(?<=[.?!])[\"”’)]*\s+")


def sections(text):
    text = "\n".join(l for l in text.split("\n") if not l.startswith('<div class="partdiv'))  # 부 예고 속표지(HTML)는 교정이 아니라 추가물
    text = text.replace("<mark>", "").replace("</mark>", "")  # 형광펜 표시는 비교 글자에서 뺀다
    """{섹션제목: [단락,...]} 순서 유지. 제목 없는 앞부분은 '도입'."""
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            text = text[end + 4 :]
    out, name, cur, para = [], "도입", [], []

    def flush_para():
        if para:
            cur.append(" ".join(para))
            para.clear()

    for line in text.splitlines():
        if line.startswith("## "):
            flush_para()
            out.append((name, cur))
            name, cur = line[3:].strip(), []
            continue
        if not line.strip() or line.startswith(("#", ">", "|", "![", "---")):
            flush_para()
            continue
        # 굵게 표시(**)는 형광펜 태그와 엇갈려 깨지므로 비교샷에선 뺀다
        para.append(line.strip().replace("**", ""))
    flush_para()
    out.append((name, cur))
    return [(n, c) for n, c in out if c]


def sents(paras):
    out = []
    for i, p in enumerate(paras):
        for s in SENT.split(p):
            if s.strip():
                out.append((s.strip(), i))
    return out


def tokens(s):
    return re.findall(r"\S+\s*", s)


def mark_inline(a, b):
    """한 문장 안에서 빠진 말(분홍)과 들어온 말(노랑)을 나란히 칠한다."""
    ta, tb = tokens(a), tokens(b)
    sm = SequenceMatcher(None, ta, tb, autojunk=False)
    out, n = [], 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        A = html.escape("".join(ta[i1:i2]))
        B = html.escape("".join(tb[j1:j2]))
        if op == "equal":
            out.append(B)
            continue
        n += 1
        ra, rb = "".join(ta[i1:i2]), "".join(tb[j1:j2])
        # 조금만 바뀐 어절(때문입니다. → 때문입니다(사 65:23).)은 글자 단위로 바뀐 글자만 칠한다.
        # 많이 바뀐 구절을 글자로 쪼개면 형광펜이 잘게 끊겨 못 읽으므로 통째로 분홍→노랑.
        sm2 = SequenceMatcher(None, ra, rb, autojunk=False)
        kept = sum(m.size for m in sm2.get_matching_blocks())
        # 짧은 쪽이 통째로 남아 있으면 순수 끼워넣기/빼기라 글자 단위가 읽기 좋다
        if op == "replace" and (sm2.ratio() >= 0.6 or kept == min(len(ra), len(rb))):
            for o2, a1, a2, b1, b2 in SequenceMatcher(None, ra, rb, autojunk=False).get_opcodes():
                if o2 == "equal":
                    out.append(html.escape(rb[b1:b2]))
                    continue
                if a2 > a1:
                    out.append(f"<del>{html.escape(ra[a1:a2])}</del>")
                if b2 > b1:
                    out.append(f"<ins>{html.escape(rb[b1:b2])}</ins>")
            continue
        if A:
            out.append(f"<del>{A}</del>")
        if B:
            out.append(f"<ins>{B}</ins>")
    return "".join(out), n


def paras_html(items):
    out, buf, last = [], [], None
    for h, p in items:
        if last is not None and p != last and buf:
            out.append("<p>" + " ".join(buf) + "</p>")
            buf = []
        buf.append(h)
        last = p
    if buf:
        out.append("<p>" + " ".join(buf) + "</p>")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", "\n".join(out))


def compare_section(bp, ap, b_all=frozenset(), a_all=frozenset()):
    """섹션 전/후 → (점수, 합친 html). 문장을 짝지어 같음/고침/새말/빠짐/옮김을 한 단에 칠한다."""
    B, A = sents(bp), sents(ap)
    bt = [s for s, _ in B]
    used = set()
    pair = {}  # a_idx -> (kind, b_idx)
    # 1) 글자 그대로 같은 문장
    for j, (s, _) in enumerate(A):
        for i, t in enumerate(bt):
            if i not in used and t == s:
                pair[j] = ("same", i)
                used.add(i)
                break
    # 2) 비슷한 문장(고친 문장)
    for j, (s, _) in enumerate(A):
        if j in pair:
            continue
        best, bi = 0.0, None
        for i, t in enumerate(bt):
            if i in used:
                continue
            r = SequenceMatcher(None, t, s, autojunk=False).ratio()
            if r > best:
                best, bi = r, i
        if bi is not None and best >= 0.5:
            pair[j] = ("edit", bi)
            used.add(bi)
    # 3) 옮김 판정: 짝지은 b 순서의 최장증가수열 밖이면 옮긴 것
    js = sorted(pair)
    seq = [pair[j][1] for j in js]
    n = len(seq)
    lis_len, prev = [1] * n, [-1] * n
    for x in range(n):
        for y in range(x):
            if seq[y] < seq[x] and lis_len[y] + 1 > lis_len[x]:
                lis_len[x], prev[x] = lis_len[y] + 1, y
    keep = set()
    if n:
        x = max(range(n), key=lambda k: lis_len[k])
        while x != -1:
            keep.add(js[x])
            x = prev[x]
    moved_b = {pair[j][1] for j in js if j not in keep}

    score = 0
    right, b2j = [], {}
    for j, (s, p) in enumerate(A):
        if j not in pair:
            if s in b_all:  # 다른 섹션에서 옮겨 온 문장
                right.append((f'<span class="mv">{html.escape(s)}</span>', p))
                score += len(s) // 2
            else:
                right.append((f"<ins>{html.escape(s)}</ins>", p))
                score += len(s)
            continue
        kind, i = pair[j]
        b2j[i] = j
        if kind == "same":
            h = html.escape(s)
        else:
            h, n = mark_inline(bt[i], s)
            score += n * 8
        if j not in keep:
            h = f'<span class="mv">{h}</span>'
            score += len(s) // 2
        right.append((h, p))
    # 빠진 문장은 원래 앞 문장이 놓인 자리 뒤에 분홍으로 끼운다.
    # 다른 섹션으로 옮겨 간 문장은 그 섹션에서 하늘색으로 보이므로 여기선 생략.
    after = {}
    for i, (t, _) in enumerate(B):
        if i in b2j or t in a_all:
            continue
        prev_i = max((k for k in b2j if k < i), default=None)
        anchor = b2j[prev_i] if prev_i is not None else -1
        after.setdefault(anchor, []).append(f"<del>{html.escape(t)}</del>")
        score += len(t)
    merged = []
    first_p = right[0][1] if right else 0
    merged += [(h, first_p) for h in after.get(-1, [])]
    for j, (h, p) in enumerate(right):
        merged.append((h, p))
        merged += [(d, p) for d in after.get(j, [])]
    # 단락 재구성도 변화로 친다
    score += abs(len(bp) - len(ap)) * 20
    return score, paras_html(merged)


CSS = """
body{margin:0;background:#f4f1ea;font-family:'Apple SD Gothic Neo','Noto Sans KR',sans-serif;color:#222}
.card{width:1000px;padding:36px 40px;box-sizing:border-box}
.hd{font-size:20px;font-weight:700;margin-bottom:6px}
.sub{font-size:14px;color:#666;margin-bottom:18px}
.legend>span{display:inline-block;margin-right:14px;font-size:13px}
.col{background:#fff;border:1px solid #ddd;padding:24px 28px;font-size:17px;line-height:1.85}
.col h2{font-size:15px;margin:0 0 12px;color:#888;letter-spacing:.1em}
.col h3{font-size:16px;margin:14px 0 6px;color:#555}
.col p{margin:0 0 14px}
ins{background:#fff176;text-decoration:none;padding:1px 0}
del{background:#f8bbd0;color:#8a2c4c}
.mv{background:#b3e5fc}
"""


BW = False
BW_CSS = """
body{background:#fff}
ins{background:#4a4a4a;color:#fff;padding:1px 2px}
del{background:#d9d9d9;color:#000;text-decoration:line-through}
.mv{background:none;border-bottom:3px dotted #000}
"""
LEGEND = '<span><ins>노랑</ins> 바뀌거나 들어온 말</span><span><del>분홍</del> 빠진 말</span><span><span class="mv">하늘</span> 자리 옮긴 문장</span>'
LEGEND_BW = '<span><ins>진회색·흰 글자</ins> 바뀌거나 들어온 말</span><span><del>연회색·취소선</del> 빠진 말</span><span><span class="mv">점선 밑줄</span> 자리 옮긴 문장</span>'


def card_html(title, sub, body):
    css = CSS + (BW_CSS if BW else "")
    legend = LEGEND_BW if BW else LEGEND
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{css}</style></head>
<body><div class="card"><div class="hd">{html.escape(title)}</div>
<div class="sub">{html.escape(sub)}</div>
<div class="legend sub">{legend}</div>
<div class="col">{body}</div>
</div></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("out")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--per-chapter", type=int, default=2)
    ap.add_argument("--bw", action="store_true", help="흑백 인쇄용: 진회색+흰 글자 / 연회색+취소선 / 점선 밑줄")
    a = ap.parse_args()
    global BW
    BW = a.bw
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    cands = []
    for bf in sorted(Path(a.before).glob("*.md")):
        af = Path(a.after) / bf.name
        if not af.exists():
            continue
        bl = sections(bf.read_text(encoding="utf-8"))
        al = sections(af.read_text(encoding="utf-8"))
        bsec = dict(bl)
        b_all = frozenset(s for _, ps in bl for s, _ in sents(ps))
        a_all = frozenset(s for _, ps in al for s, _ in sents(ps))
        rs = []
        for name, ap in al:
            if name in bsec:
                sc, body = compare_section(bsec[name], ap, b_all, a_all)
                rs.append((sc, f"{bf.stem} · {name}", body))
        rs.sort(key=lambda r: -r[0])
        cands.extend(rs[: a.per_chapter])
    cands.sort(key=lambda c: -c[0])
    picked = cands[: a.top]
    # 장 순서대로 보여준다
    picked.sort(key=lambda c: c[1])

    from playwright.sync_api import sync_playwright

    imgs = []
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 1000, "height": 900}, device_scale_factor=2)
        for i, (sc, stem, body) in enumerate(picked, 1):
            hp = out / f"{i:02d}.html"
            hp.write_text(card_html(f"{i}. {stem.replace('_', ' ')}", f"변화 점수 {sc}", body), encoding="utf-8")
            pg.goto(hp.resolve().as_uri())
            png = out / f"{i:02d}.png"
            pg.locator(".card").screenshot(path=str(png))
            hp.unlink()
            imgs.append(png.name)
        br.close()

    board = "".join(f'<section><img src="{n}" style="width:100%;max-width:1000px;display:block;margin:0 auto 40px;border:1px solid #ccc"></section>' for n in imgs)
    (out / "index.html").write_text(
        f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>교정 비교</title></head>'
        f'<body style="background:#e9e5dc;margin:0;padding:24px">{board}</body></html>',
        encoding="utf-8",
    )
    print(f"비교샷 {len(imgs)}장 → {out/'index.html'}")


if __name__ == "__main__":
    main()
