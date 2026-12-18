#!/usr/bin/env python3
"""feast-order.md → feast-order_board.html

데이터는 MD 한 곳에만 있다. MD를 고치고 이 스크립트를 다시 돌리면 보드가 새로 나온다.
    python3 .claude/skills/textbook-dict/scripts/doctrine_board.py
"""
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "assets/core-claims/feast-order.md"
SAM = HERE.parent / "assets/core-claims/three-eras.md"   # 겹쳐보기 「삼시대」 칩: 같은 절기 축 위에 쌓는다
SAM_BASE = 100                    # 삼시대 항목 번호 = 100 + N
OUT = HERE.parent / "assets/core-claims/feast-order_board.html"

ZOOM = ("7/1", "7/15")      # 칠년환난 확대 구간
ZOOM_LAYERS = (7, 8)        # 확대 때 구간 밖 사건도 앞뒤 칸으로 당겨 보이는 항목
DEFAULT_ON_ALL = (1, 2, 3, 4, 5, 6, 9)

REQUIRED = ["순서", "절기 축 위치(날짜)", "사건", "근거 성구", "출처"]
DATE = r"(\d{1,2})/(\d{1,2})"


def die(msg):
    sys.exit(f"[make_board] {msg}")


def parse_md(text):
    layers, cur, header = [], None, None
    for ln, line in enumerate(text.splitlines(), 1):
        m = re.match(r"^##\s+(\d+)\.\s*(.+?)\s*$", line)
        if m:
            cur = {"n": int(m.group(1)), "title": m.group(2), "events": []}
            layers.append(cur)
            header = None
            continue
        if line.startswith("## "):
            cur, header = None, None
            continue
        if cur is None or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            miss = [k for k in REQUIRED if k not in header]
            if miss:
                die(f"{ln}행: 표 머리에 {miss} 열이 없음")
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        if len(cells) != len(header):
            die(f"{ln}행: 칸 수 {len(cells)} ≠ 머리 {len(header)}")
        row = dict(zip(header, cells))
        row["_line"] = ln
        cur["events"].append(row)
    if not layers:
        die("## N. 섹션을 못 찾음")
    return layers


def parse_anchors(text):
    """「## 기준점」 표: 날짜가 아닌 자리(α, 막 1:15 …)를 이름으로 정의한다."""
    rows, on, header = [], False, None
    for ln, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            on, header = line.strip() == "## 기준점", None
            continue
        if not on or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            miss = [k for k in ("이름", "자리") if k not in header]
            if miss:
                die(f"{ln}행: 기준점 표 머리에 {miss} 열이 없음")
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        if len(cells) != len(header):
            die(f"{ln}행: 칸 수 {len(cells)} ≠ 머리 {len(header)}")
        row = dict(zip(header, cells))
        row["_line"] = ln
        s = row["자리"]
        if s == "왼쪽 끝":
            row["_at"] = ("edge", None)
        elif m := re.fullmatch(DATE + r"\s*이전", s):
            row["_at"] = ("before", f"{int(m[1])}/{int(m[2])}")
        elif m := re.fullmatch(DATE, s):
            row["_at"] = ("date", f"{int(m[1])}/{int(m[2])}")
        else:
            die(f"{ln}행: 기준점 자리를 못 읽음 ({s})")
        rows.append(row)
    return rows


def md_key(s):
    mo, d = s.split("/")
    return int(mo) * 100 + int(d)


def parse_pos(raw, ln):
    s = raw.strip()
    if s.startswith("⏳"):
        return {"kind": "unknown", "flag": True}
    flag = False
    if s.endswith("⏳"):
        flag, s = True, s[:-1].strip()
    if "@" in s:
        parts = [x.strip() for x in s.split("~")]
        toks = []
        for x in parts:
            if re.fullmatch(r"@\S+", x):
                toks.append(("a", x[1:]))
            elif m := re.fullmatch(DATE, x):
                toks.append(("d", f"{int(m[1])}/{int(m[2])}"))
            else:
                die(f"{ln}행: 기준점 날짜 칸을 못 읽음 ({raw})")
        if len(toks) > 2:
            die(f"{ln}행: 기준점 날짜 칸을 못 읽음 ({raw})")
        return {"kind": "span" if len(toks) == 2 else "point", "toks": toks, "flag": flag}
    m = re.fullmatch(DATE + "~" + DATE + r"(\s*사이)?", s)
    if m:
        a, b = f"{int(m[1])}/{int(m[2])}", f"{int(m[3])}/{int(m[4])}"
        if md_key(a) >= md_key(b):
            die(f"{ln}행: 구간 앞뒤가 뒤집힘 ({raw})")
        return {"kind": "between" if m[5] else "span", "a": a, "b": b, "flag": flag}
    m = re.fullmatch(r"~\s*" + DATE, s)
    if m:
        return {"kind": "upto", "a": f"{int(m[1])}/{int(m[2])}", "flag": flag}
    m = re.fullmatch(DATE + r"\s*~", s)
    if m:
        return {"kind": "from", "a": f"{int(m[1])}/{int(m[2])}", "flag": flag}
    m = re.fullmatch(DATE + r"\s*(이전|이후|직전)", s)
    if m:
        kind = {"이전": "before", "이후": "after", "직전": "just"}[m[3]]
        return {"kind": kind, "a": f"{int(m[1])}/{int(m[2])}", "flag": flag}
    m = re.fullmatch(DATE, s)
    if m:
        return {"kind": "point", "a": f"{int(m[1])}/{int(m[2])}", "flag": flag}
    die(f"{ln}행: 날짜 칸을 못 읽음 ({raw})")


def build(layers, anchors):
    dates = set()
    names = [a["이름"] for a in anchors]
    for a in anchors:
        if a["_at"][1]:
            dates.add(a["_at"][1])
    for L in layers:
        for e in L["events"]:
            p = parse_pos(e["절기 축 위치(날짜)"], e["_line"])
            e["_pos"] = p
            for k in ("a", "b"):
                if k in p:
                    dates.add(p[k])
            for typ, x in p.get("toks", []):
                if typ == "d":
                    dates.add(x)
                elif x not in names:
                    die(f"{e['_line']}행: 기준점 @{x}가 기준점 표에 없음")
            sk = re.search(r"생략\s*" + DATE + "~" + DATE, e.get("실체", ""))
            e["_skip"] = (f"{int(sk[1])}/{int(sk[2])}", f"{int(sk[3])}/{int(sk[4])}") if sk else None
            if sk:
                dates.update(e["_skip"])
    dates.update(ZOOM)
    order = sorted(dates, key=md_key)
    idx = {d: i for i, d in enumerate(order)}
    v = lambda d: 2 * idx[d] + 1
    maxv = 2 * len(order)

    # 기준점 자리: 항목별 보드에서는 든 칸(slot), 겹쳐보기에서는 같은 칸 안 오른쪽부터 몇 번째(k)
    aout = []
    for a in anchors:
        kind, d = a["_at"]
        slot = 0 if kind == "edge" else v(d) if kind == "date" else 2 * idx[d]
        aout.append({"id": a["이름"], "slot": slot, "edge": kind == "edge", "date": kind == "date",
                     "label": a.get("축 표시", ""), "sub": a.get("축 설명", ""), "top": a.get("막대 위", ""),
                     "ref": a.get("근거 성구", ""), "src": a.get("출처", ""), "line": a["_line"]})
    for A in aout:
        same = [B for B in aout if B["slot"] == A["slot"] and not B["edge"] and not B["date"]]
        A["k"] = len(same) - 1 - same.index(A) if A in same else 0
    aidx = {A["id"]: i for i, A in enumerate(aout)}

    def endpoint(tok):
        typ, x = tok
        return (v(x), None) if typ == "d" else (aout[aidx[x]]["slot"], aidx[x])

    def aname(A):
        s = " ".join(x for x in (A["label"], A["sub"]) if x)
        return f"{s}({A['top']})" if s and A["top"] else s or A["top"] or A["id"]

    for A, a in zip(aout, anchors):
        A["name"], A["at"] = aname(A), a["자리"]

    def pos_text(raw):
        s = re.sub(r"@(\S+?)(?=~|\s|$)", lambda m: aout[aidx[m[1]]]["name"] if m[1] in aidx else m[0], raw)
        return re.sub(r"~\s*$", "부터", s)

    fest = {}
    for L in layers:
        if L["n"] == 1:
            for e in L["events"]:
                if e["_pos"]["kind"] == "point":
                    fest[e["_pos"]["a"]] = e["사건"].split(":", 1)[0].strip()

    out_layers = []
    for L in layers:
        evs = []
        for e in L["events"]:
            p = e["_pos"]
            la = ha = None
            if "toks" in p:
                (lo, la), (hi, ha) = endpoint(p["toks"][0]), endpoint(p["toks"][-1])
                if lo > hi:
                    die(f"{e['_line']}행: 구간 앞뒤가 뒤집힘 ({e['절기 축 위치(날짜)']})")
            elif p["kind"] == "unknown":
                lo = hi = None
            elif p["kind"] == "point":
                lo = hi = v(p["a"])
            elif p["kind"] == "span":
                lo, hi = v(p["a"]), v(p["b"])
            elif p["kind"] == "between":
                i, j = idx[p["a"]], idx[p["b"]]
                lo, hi = (2 * i + 2, 2 * i + 2) if j == i + 1 else (2 * i + 2, 2 * j)
            elif p["kind"] in ("before", "just"):
                lo = hi = 2 * idx[p["a"]]
            elif p["kind"] == "upto":
                lo, hi = 0, v(p["a"])
            elif p["kind"] == "from":
                lo, hi = v(p["a"]), maxv
            else:
                lo = hi = 2 * idx[p["a"]] + 2
            name, _, desc = e["사건"].partition(": ")
            cells = [e.get(k, "") for k in e if not k.startswith("_")]
            evs.append({
                "ord": e["순서"], "pos": pos_text(e["절기 축 위치(날짜)"]), "lo": lo, "hi": hi, "la": la, "ha": ha,
                "kind": p["kind"], "name": name.strip(), "desc": desc.strip(),
                "sil": e.get("실체", "").strip(), "ref": e["근거 성구"], "src": e["출처"],
                "warn": any("⏳" in c for c in cells), "line": e["_line"],
                "skip": [v(d) for d in e["_skip"]] if e["_skip"] else None,
                "file": L.get("file", SRC.name),
            })
        out_layers.append({"n": L["n"], "title": L["title"], "events": evs,
                           "on": L["n"] in DEFAULT_ON_ALL})
    eras = next((L["events"] for L in out_layers if L["n"] == 0), [])
    return {
        "dates": [{"v": v(d), "label": d, "fest": fest.get(d, "")} for d in order],
        "maxv": maxv,
        "zoom": {"a": v(ZOOM[0]), "b": v(ZOOM[1]), "layers": list(ZOOM_LAYERS)},
        "layers": [L for L in out_layers if 0 < L["n"] < SAM_BASE],
        "sam": [L for L in out_layers if L["n"] > SAM_BASE],
        "eras": eras,
        "anchors": aout,
    }


PAGE = r"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>절기 축 순서</title>
<style>
:root{--ink:#1a1a1a;--mute:#6b6b6b;--line:#e3e3e3;--soft:#f4f4f4;--accent:#b4531a;--bg:#fff}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;font-size:14px;line-height:1.45}
body{padding:16px;overflow-x:hidden}
h1{font-size:18px;margin:0 0 4px}
.meta{color:var(--mute);font-size:12px;margin:0 0 12px}
.bar{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;margin-bottom:12px}
.modes{display:flex;border:1px solid var(--line);border-radius:6px;overflow:hidden}
.modes button{border:0;background:var(--bg);padding:6px 14px;font:inherit;cursor:pointer;color:var(--ink)}
.modes button+button{border-left:1px solid var(--line)}
.modes button[aria-pressed=true]{background:var(--accent);color:#fff}
.layers{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:13px}
.layers label{cursor:pointer;white-space:nowrap}
.lst h3{font-size:14px;margin:16px 0 4px}
.lst ol,.lst ul{margin:0;padding-left:30px}
.lst li{margin:3px 0}
.lst li::marker{color:var(--mute);font-size:12px}
.lst summary{cursor:pointer;list-style:none}
.lst summary::-webkit-details-marker{display:none}
.lst .d{font-weight:600;color:var(--mute);margin-right:6px}
.lst .w{color:var(--accent)}
.lst .rf{color:var(--mute);font-size:12px;margin-left:4px}
.lst .sl{display:block;color:var(--mute);font-size:13px}
.lst .src{color:var(--mute);font-size:12px;margin:2px 0 6px;word-break:break-all}
.lst .none{color:var(--mute);font-size:13px}
.pop{position:absolute;z-index:20;width:min(360px,calc(100vw - 32px));max-height:calc(100vh - 16px);overflow:auto;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:10px 12px;font-size:13px;box-shadow:0 4px 16px rgba(0,0,0,.12)}
.pop dl{display:grid;grid-template-columns:64px 1fr;gap:4px 10px;margin:0}
.pop dt{color:var(--mute)}
.pop dd{margin:0;word-break:break-all}
h2{font-size:15px;margin:20px 0 8px}
h2:first-of-type{margin-top:8px}
.stk{display:flex;border:1px solid var(--line);border-radius:6px;overflow:hidden}
.stk-l{flex:0 0 112px;border-right:1px solid var(--line);background:var(--bg)}
.stk-l div{display:flex;align-items:center;padding:0 8px;font-size:12px;font-weight:600;border-bottom:1px solid var(--line);overflow:hidden}
.stk-l div:last-child{border-bottom:0}
.stk-p{flex:1;min-width:0;overflow-x:auto}
.stk-p svg{display:block;font-family:inherit}
.stk-p .sk{cursor:pointer}
@media (max-width:600px){h1{font-size:16px}.stk-l{flex-basis:76px}.stk-l div{font-size:11px}.lst ol,.lst ul{padding-left:24px}}
</style>
</head>
<body>
<h1>절기 축 교리 순서 (고정)</h1>
<p class="meta">원본 feast-order.md · 생성 __GEN__ · 겹쳐보기는 점·띠·칸을 누르면 설명 · 항목별은 줄을 누르면 출처 · ⏳ = 확인 필요</p>
<h2>겹쳐보기</h2>
<div class="bar"><div class="modes" id="smodes"><button type="button" data-smode="all" aria-pressed="true">전체</button><button type="button" data-smode="zoom" aria-pressed="false">7년 자세히</button><button type="button" data-smode="sam" aria-pressed="false">삼시대</button></div></div>
<div class="stk"><div class="stk-l" id="stk-l"></div><div class="stk-p"><svg id="stk" xmlns="http://www.w3.org/2000/svg"></svg></div></div>
<h2>항목별</h2>
<div class="bar">
  <div class="modes"><button type="button" data-mode="all" aria-pressed="true">전체</button><button type="button" data-mode="zoom" aria-pressed="false">칠년환난</button></div>
  <div class="layers" id="layers"></div>
</div>
<div class="lst" id="board"></div>
<div class="pop" id="pop" role="dialog" hidden></div>
<script>
const D = __DATA__;
let mode = "all";
const on = {}; D.layers.forEach(l => on[l.n] = l.on);
const byV = {}; D.dates.forEach(d => byV[d.v] = d);
const lname = l => l.n > 100 ? l.title : l.n + ". " + l.title;
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));

// 항목별: 칠년환난 모드는 7/1~7/15에 걸치는 사건만
const inWin = e => mode === "all" || (e.lo !== null && e.lo <= D.zoom.b && e.hi >= D.zoom.a);
const SHOW_ONLY = /^(빗금|점선|생략\s*\d+\/\d+~\d+\/\d+)$/;   // 그림 표시용 낱말은 글 목록에서 뺀다
function lineHTML(e) {
  const sil = SHOW_ONLY.test(e.sil) ? "" : e.sil;
  return '<li value="' + esc(e.ord) + '"><details><summary>'
    + (e.warn ? '<span class="w">⏳</span> ' : '')
    + '<span class="d">' + esc(e.pos) + '</span><b>' + esc(e.name) + '</b>' + (e.desc ? ': ' + esc(e.desc) : '')
    + (e.ref && e.ref !== "—" ? '<span class="rf">' + esc(e.ref) + '</span>' : '')
    + (sil ? '<span class="sl">실체: ' + esc(sil) + '</span>' : '')
    + '</summary><div class="src">출처: ' + esc(e.src) + ' · feast-order.md:' + e.line + '</div></details></li>';
}
function render() {
  let h = '<h3>기준점</h3><ul>' + D.anchors.map(A => '<li><details><summary><span class="d">' + esc(A.at) + '</span><b>' + esc(A.name) + '</b>'
    + (A.ref && A.ref !== "—" ? '<span class="rf">' + esc(A.ref) + '</span>' : '') + '</summary><div class="src">출처: ' + esc(A.src) + ' · feast-order.md:' + A.line + '</div></details></li>').join("") + '</ul>';
  const eras = D.eras.filter(inWin);
  if (eras.length) h += '<h3>0. 시대</h3><ol>' + eras.map(lineHTML).join("") + '</ol>';
  D.layers.forEach(l => {
    if (!on[l.n]) return;
    const evs = l.events.filter(inWin);
    if (!evs.length) return;
    h += '<h3>' + l.n + '. ' + esc(l.title) + '</h3><ol>' + evs.map(lineHTML).join("") + '</ol>';
  });
  document.getElementById("board").innerHTML = h;
}

function detailHTML(L, e) {
  const rows = [["항목", L.n === 0 ? "0. 시대" : lname(L)], ["순서", e.ord], ["위치", e.pos], ["사건", e.name + (e.desc ? ": " + e.desc : "")]];
  if (e.sil) rows.push(["실체", e.sil]);
  rows.push(["근거 성구", e.ref], ["출처", e.src], ["MD 줄", (e.file || "feast-order.md") + ":" + e.line]);
  return "<dl>" + rows.map(r => "<dt>" + esc(r[0]) + "</dt><dd>" + esc(r[1]) + "</dd>").join("") + "</dl>";
}

// 겹쳐보기 설명 카드: 누른 점·칸 근처에 띄우고 화면 밖으로 안 나가게
let popT = null, popF = .5;
function placePop() {
  const pop = document.getElementById("pop"); if (!popT || pop.hidden) return;
  const r = popT.getBoundingClientRect(), vw = document.documentElement.clientWidth, vh = innerHeight, m = 8;
  const pw = pop.offsetWidth, ph = pop.offsetHeight, px = r.left + r.width * popF;
  const x = Math.min(Math.max(px - 24, m), vw - pw - m);
  let y = r.bottom + 6;
  if (y + ph > vh - m) y = r.top - ph - 6;
  if (y < m) y = Math.max(m, vh - ph - m);
  pop.style.left = (x + scrollX) + "px"; pop.style.top = (y + scrollY) + "px";
}
function openPop(t, clientX) {
  const n = +t.dataset.l, k = +t.dataset.k;
  const L = n === 0 ? {n: 0, title: "시대"} : D.layers.concat(D.sam).find(x => x.n === n);
  const pop = document.getElementById("pop"), r = t.getBoundingClientRect();
  pop.innerHTML = detailHTML(L, n === 0 ? D.eras[k] : L.events[k]);
  pop.hidden = false;
  popT = t; popF = r.width ? Math.min(1, Math.max(0, (clientX - r.left) / r.width)) : .5;
  placePop();
}
function closePop() { const pop = document.getElementById("pop"); pop.hidden = true; popT = null; }

// ── 겹쳐보기: 절기 축 하나에 항목을 단으로 쌓는다 ──
// smode: all = 전체, zoom = 7년 자세히(7/1~7/15만 펼침, 양 끝에 「이전」「이후」 칸)
let smode = "all";
const SK = {date:44, edge:120, unk:110, wide:170, mid:90, narrow:18, laneH:20, pad:7, eraH:44, eraRow:26, unit:15, barsH:80, axisH:40,
            zEdgeL:190, zEdgeR:250, zGap:360, anch:130, anchPad:150, anchEdge:105, edgeR:160, cell:26};
const TIER_C = {2:"#5b7fa6", 3:"#b4531a", 4:"#3f8f6b", 5:"#8a5bb0", 6:"#a8801f", 7:"#c0392b", 8:"#6b6b6b", 9:"#1f8a9e"};
// 시대 색: 같은 이름 = 같은 색, MD에 처음 나온 이름 순서대로
const ERA_C = ["#8a6d4b", "#9a8f86", "#c9a962", "#7f9bb3", "#c0703a", "#c0392b", "#5b7fa6", "#6f9a6a", "#a77fc4"];
const SAM_C = ["#b8336a", "#5b7fa6", "#3f8f6b"];   // 삼시대 줄 색(돌려 씀)
const ADV_H = {"초림": 2, "재림": 3, "삼림": 4};
// 인 → 나팔 → 대접 계단: 이름이 "N째 인/나팔/대접"인 행을 칸으로 묶는다
const STAIR = ["인", "나팔", "대접"];
const SPLIT = ["인", "나팔"];   // 「첫째~넷째」 한 행을 그릴 때 한 칸씩 나누는 상자
const ORDN = {"첫째": 1, "둘째": 2, "셋째": 3, "넷째": 4, "다섯째": 5, "여섯째": 6, "일곱째": 7, "여덟째": 8};
// 글자 폭은 실제 글꼴로 잰다
const _ctx = document.createElement("canvas").getContext("2d"), _fam = getComputedStyle(document.body).fontFamily, _tw = {};
const tw = (s, fs, bold) => {
  const k = (bold ? "b" : "") + fs + "|" + s;
  if (_tw[k] === undefined) { _ctx.font = (bold ? "700 " : "") + fs + "px " + _fam; _tw[k] = _ctx.measureText(s).width; }
  return _tw[k];
};
// 인 상자가 기준점(1948.5.14)에서 시작하면 그 기준점은 다음 날짜 선에서 (인 칸 - 1 + 나팔 첫 점 칸 앞 칸) × 칸 폭만큼 떨어져야 한다
const STAIR_NEED = {};
D.layers.forEach(l => {
  const bx = STAIR.map(() => []);
  l.events.forEach(e => { const st = stairOf(e); if (st) bx[st.box].push({e, n: st.n}); });
  if (bx.some(b => !b.length)) return;
  bx.forEach(b => b.sort((p, q) => +p.e.ord - +q.e.ord));
  const first = bx[0][0].e, pi = bx[1].findIndex(c => c.e.kind === "point");
  if (first.la == null || first.kind !== "point" || pi < 0) return;
  const cells = bx[0].reduce((s, c) => s + c.n, 0) - 1 + bx[1].slice(0, pi).reduce((s, c) => s + c.n, 0);
  STAIR_NEED[first.la] = Math.max(STAIR_NEED[first.la] || 0, cells * SK.cell);
});
// 기준점이 든 칸 오른쪽 끝에서 기준점까지 거리
const anchorOff = i => STAIR_NEED[i] !== undefined ? STAIR_NEED[i] - SK.date / 2 + 6 : SK.anch;
// 기준점이 든 칸: 칸 안 기준점 거리 합(need), 왼쪽 끝 기준점 유무(edge)
const AN = {};
D.anchors.forEach((A, i) => { if (A.date) return; const s = AN[A.slot] || (AN[A.slot] = {need: 0, edge: false}); if (A.edge) s.edge = true; else s.need += anchorOff(i); });
const dayN = v => { const [m, d] = byV[v].label.split("/").map(Number); return m * 30 + d; };
const cut = (s, n) => [...s].length > n ? [...s].slice(0, n - 1).join("") + "…" : s;
const ZL = () => D.zoom.a - 1, ZR = () => D.zoom.b + 1;

function slots(avail, squeeze) {
  const hasUnk = D.layers.some(l => l.events.some(e => e.lo === null));
  const zoom = smode === "zoom", L = ZL(), R = ZR(), nd = (R - L) / 2;
  const zw = v => Math.max(v === L ? SK.zEdgeL : SK.zEdgeR, AN[v] ? AN[v].need + 90 : 0);
  const zg = zoom ? Math.max(SK.zGap, Math.floor((avail - zw(L) - zw(R) - nd * SK.date - (hasUnk ? SK.unk : 0)) / Math.max(1, nd - 1))) : 0;
  const w = [];
  for (let v = 0; v <= D.maxv; v++) {
    if (zoom && (v < L || v > R)) w.push(0);
    else if (v % 2) w.push(SK.date);
    else if (zoom) w.push(v === L || v === R ? zw(v) : zg);
    else if (v === 0 || v === D.maxv) w.push(v ? SK.edgeR : SK.edge);
    else {
      const diff = dayN(v + 1) - dayN(v - 1);
      w.push((v > D.zoom.a && v < D.zoom.b) || diff >= 60 ? SK.wide : diff >= 7 ? SK.mid : SK.narrow);
    }
    if (!zoom && AN[v]) w[v] = Math.max(w[v], AN[v].need + (AN[v].edge ? SK.anchEdge : SK.anchPad));
  }
  // 전체 모드에서 화면보다 넓으면 넓은 칸부터 줄인다(원래의 50%까지). 기준점 칸·양 끝·나팔이 놓이는 7/1~7/10 칸은 그대로
  if (!zoom && squeeze > 0) {
    const cand = w.map((ww, v) => v % 2 === 0 && v > 0 && v < D.maxv && v !== D.zoom.a + 1 && !AN[v] && ww >= SK.mid ? v : -1).filter(v => v >= 0);
    const sum = cand.reduce((s, v) => s + w[v], 0), f = Math.max(0.5, 1 - squeeze / sum);
    cand.forEach(v => { w[v] = Math.floor(w[v] * f); });
  }
  const x0 = []; let x = 0; w.forEach(ww => { x0.push(x); x += ww; });
  return {w, x0, hasUnk, left: zoom ? x0[L] : 0, right: x, unkX: x + SK.unk / 2, total: x + (hasUnk ? SK.unk : 0)};
}
const cx = (S, v) => S.x0[v] + S.w[v] / 2;

// 7년 자세히: 창 밖 사건은 7·8번만 「이전」「이후」 칸으로 당기고 나머지는 숨김. 창에 걸친 띠는 가장자리에서 자르고 oL/oR 표시.
function view(e, n) {
  if (smode !== "zoom" || e.lo === null) return e;
  const L = ZL(), R = ZR(), pull = D.zoom.layers.includes(n);
  if (e.hi < L) return pull ? Object.assign({}, e, {lo: L, hi: L, pull: true}) : null;
  if (e.lo > R) return pull ? Object.assign({}, e, {lo: R, hi: R, pull: true}) : null;
  if (e.lo >= L && e.hi <= R) return e;
  return Object.assign({}, e, {lo: Math.max(e.lo, L), hi: Math.min(e.hi, R), oL: e.lo < L, oR: e.hi > R});
}
// 기준점 x: 날짜 기준점은 그 날짜, 왼쪽 끝은 축 맨 왼쪽, 나머지는 든 칸 오른쪽 끝에서 k+1번째 자리
function anchorX(S, i) {
  const A = D.anchors[i];
  if (A.date) return cx(S, A.slot);
  if (A.edge) return S.x0[A.slot] + 10;
  let off = 0;
  D.anchors.forEach((B, j) => { if (B.slot === A.slot && !B.edge && !B.date && B.k <= A.k) off += anchorOff(j); });
  return S.x0[A.slot] + S.w[A.slot] - off;
}
function evX(S, e) {
  if (e.lo === null) return [S.unkX, S.unkX];
  if (e.pull) { const x = S.x0[e.lo] + 16; return [x, x]; }
  if (e.kind === "just") { const x = S.x0[e.lo] + S.w[e.lo] - 4; return [x, x]; }
  const a = e.oL || e.kind === "upto" ? S.x0[e.lo] + 3 : e.la != null ? anchorX(S, e.la) : cx(S, e.lo);
  const b = e.oR || e.kind === "from" ? S.x0[e.hi] + S.w[e.hi] - 3 : e.ha != null ? anchorX(S, e.ha) : cx(S, e.hi);
  return [a, b];
}
function eraX(S, e) {
  let [a, b] = e.kind === "after" ? [cx(S, e.lo - 1), S.right] : e.kind === "before" ? [S.left, cx(S, e.hi + 1)] : evX(S, e);
  if (e.oL) a = S.left;
  if (e.oR) b = S.right;
  return [a, b];
}
// 「생략」 점선 끝: 창 밖이면 창 가장자리에서 열린 끝
const skX = (S, v) => smode === "zoom" && v > ZR() ? [S.right - 2, true] : smode === "zoom" && v < ZL() ? [S.left + 2, true] : [cx(S, v), false];

// 시대 괄호: 겹치거나 이름이 칸보다 길면 한 줄 아래로. 다른 시대 안에 든 시대는 바탕색을 안 칠한다.
function eraLayout(S) {
  const occ = [], names = [];
  D.eras.forEach(e => { if (!names.includes(e.name)) names.push(e.name); });
  const list = [];
  D.eras.forEach((e0, k) => {
    const e = view(e0, 0); if (!e) return;
    const [a, b] = eraX(S, e), label = (e.warn ? "⏳" : "") + e.name, w = tw(label, 13, 1), m = (a + b) / 2;
    const s = Math.min(a, m - w / 2 - 4), t = Math.max(b, m + w / 2 + 4);
    let r = 0; while (occ[r] && occ[r].some(([p, q]) => s < q - 1 && t > p + 1)) r++;
    (occ[r] = occ[r] || []).push([s, t]);
    list.push({e, k, a, b, r, label, c: ERA_C[names.indexOf(e.name) % ERA_C.length]});
  });
  list.forEach(x => { x.sub = list.some(o => o !== x && o.a <= x.a && o.b >= x.b && o.b - o.a > x.b - x.a); });
  return {list, rows: Math.max(1, occ.length)};
}

function stairOf(e) {
  const m = e.name.match(/^([가-힣]+째)(?:~([가-힣]+째))?\s*(인|나팔|대접)(?=\s|$)/);
  if (!m || !ORDN[m[1]] || (m[2] && !ORDN[m[2]]) || e.lo === null) return null;
  const a = ORDN[m[1]], b = m[2] ? ORDN[m[2]] : a, split = SPLIT.includes(m[3]) && b > a;
  return {box: STAIR.indexOf(m[3]), num: a + (b > a ? "~" + b : ""), a, b, n: split ? b - a + 1 : 1, split};
}
// 칸 위치: 점인 칸(날짜·기준점)은 그 자리에서 시작. 나머지는 앞뒤 고정 칸 사이에 고르게.
// 다음 상자는 앞 상자 마지막 칸(일곱째) 칸막이에서 한 단 위로 시작한다.
// 앞 칸보다 날짜 칸을 둘 이상 건너뛴 뒤쪽 칸(예: 7/22~7/23 일곱째 대접)은 상자 밖 제자리에 따로 그리고 점선으로 잇는다.
function stairLayout(evs, S) {
  const boxes = STAIR.map(n => ({n, cells: [], det: []}));
  evs.forEach((e, k) => {
    const st = e && stairOf(e); if (!st) return;
    if (st.split) for (let x = st.a; x <= st.b; x++) boxes[st.box].cells.push({e, k, num: String(x), sub: x > st.a});
    else boxes[st.box].cells.push({e, k, num: st.num});
  });
  if (boxes.some(b => !b.cells.length)) return null;
  boxes.forEach(b => {
    b.cells.sort((p, q) => +p.e.ord - +q.e.ord);
    const j = b.cells.findIndex((c, i) => i > 0 && c.e.lo !== null && b.cells[i - 1].e.lo !== null && (c.e.pull || c.e.lo - b.cells[i - 1].e.lo > 1));
    if (j > 0) { b.det = b.cells.slice(j); b.cells = b.cells.slice(0, j); }
    b.cells.concat(b.det).forEach(c => { c.w = Math.max(SK.cell, tw(c.num, 10.5) + 12); });
    b.cells.forEach(c => { c.s = c.e.kind === "point" && !c.e.pull && !c.sub ? evX(S, c.e)[0] : null; });
  });
  // 상자 마지막 칸(나팔 7, 대접 7)이 날짜 점이면 그 날짜 선에 걸치게 한다(칸 가운데 = 날짜 선)
  boxes.forEach(b => { const last = b.cells[b.cells.length - 1]; if (last.s !== null) last.s -= last.w / 2; });
  const known = c => c.s !== null;
  const spread = cs => {
    const ix = cs.map((c, i) => known(c) ? i : -1).filter(i => i >= 0);
    for (let i = ix[0] - 1; i >= 0; i--) cs[i].s = cs[i + 1].s - cs[i].w;
    for (let j = 0; j + 1 < ix.length; j++) for (let i = ix[j] + 1; i < ix[j + 1]; i++)
      cs[i].s = cs[ix[j]].s + (cs[ix[j + 1]].s - cs[ix[j]].s) * (i - ix[j]) / (ix[j + 1] - ix[j]);
    for (let i = ix[ix.length - 1] + 1; i < cs.length; i++) cs[i].s = cs[i - 1].s + cs[i - 1].w;
  };
  for (let pass = 0; pass <= STAIR.length; pass++) boxes.forEach((b, i) => {
    const cs = b.cells, prev = boxes[i - 1], next = boxes[i + 1], last = cs[cs.length - 1];
    if (cs.every(known)) return;
    if (next && !known(last) && known(next.cells[0])) last.s = next.cells[0].s;
    if (prev && prev.cells.every(known) && !known(cs[0]) && cs.some(known)) cs[0].s = prev.cells[prev.cells.length - 1].s;
    if (cs.some(known)) { if (!next || known(last)) spread(cs); return; }
    if (prev && prev.cells.every(known)) {
      const start = prev.cells[prev.cells.length - 1].s, lo = last.e.lo;
      b.end = lo % 2 === 0 && lo < D.maxv ? cx(S, lo + 1) - 14 : start + cs.reduce((a, c) => a + c.w, 0);
      cs.forEach((c, j) => { c.s = start + (b.end - start) * j / cs.length; });
    }
  });
  if (boxes.some(b => !b.cells.every(known))) return null;
  boxes.forEach(b => {
    const cs = b.cells;
    cs.forEach((c, j) => { c.t = j + 1 < cs.length ? cs[j + 1].s : (b.end !== undefined ? b.end : c.s + c.w); });
    b.a = cs[0].s; b.mainEnd = cs[cs.length - 1].t; b.b = b.mainEnd;
    b.det.forEach(c => { const x = evX(S, c.e)[0]; c.s = c.e.pull ? x + 4 : x - c.w / 2; c.t = c.s + c.w; b.b = Math.max(b.b, c.t); });
  });
  return boxes;
}

function pack(evs, S) {
  const occ = [], fits = (i, s, t) => !occ[i] || occ[i].every(([p, q]) => s >= q + 6 || t + 6 <= p);
  const st = stairLayout(evs, S), inStair = new Set(), cutN = smode === "all" ? 15 : 30;
  if (st) st.forEach((b, i) => {
    b.lane = st.length - 1 - i;
    b.title = (b.cells.concat(b.det).some(c => c.e.warn) ? "⏳" : "") + b.n;
    occ[b.lane] = [[b.a - 6 - tw(b.title, 11, 1), b.b]];
    b.cells.concat(b.det).forEach(c => inStair.add(c.k));
  });
  const items = evs.map((e, k) => {
    if (!e || inStair.has(k)) return null;
    const [a, b] = evX(S, e), pt = e.lo === null || a === b, end = e.kind === "just" && !e.pull, dash = /(^|\s|,)점선($|\s|,)/.test(e.sil);
    const label = (e.warn ? "⏳" : "") + e.ord + ". " + cut(e.name, cutN), w = tw(label, 11);
    let s = pt ? (end ? a - 8 - w : a - 6) : a, t = pt ? (end ? a + 6 : a + 8 + w) : Math.max(b, a + 8 + w + (e.oL ? 9 : 0));
    let sk = null;
    if (e.skip) {
      const [p, oP] = skX(S, e.skip[0]), [q, oQ] = skX(S, e.skip[1]);
      sk = {p, q, oP, oQ}; s = Math.min(s, p); t = Math.max(t, q);
    }
    return {e, k, a, b, pt, end, dash, sk, label, w, s, t};
  }).filter(Boolean).sort((p, q) => p.s - q.s || (+p.e.ord) - (+q.e.ord));
  items.forEach(it => {
    let i = 0; while (!fits(i, it.s, it.t)) i++;
    (occ[i] = occ[i] || []).push([it.s, it.t]); it.lane = i;
  });
  return {items, stairs: st, lanes: Math.max(1, occ.length)};
}

const chev = (x, y, dir) => '<path d="M' + (x - 4 * dir) + ' ' + (y - 5) + 'L' + x + ' ' + y + 'L' + (x - 4 * dir) + ' ' + (y + 5) + '" fill="none" stroke="#1a1a1a" stroke-width="1.5"/>';

function renderStack() {
  const avail = document.querySelector(".stk-p").clientWidth - 10;
  const labW = matchMedia("(max-width:600px)").matches ? 76 : 112;
  const lay = S => {
    const ER = eraLayout(S), eraH = SK.eraH + (ER.rows - 1) * SK.eraRow, rows = []; let y = eraH;
    (smode === "sam" ? D.sam : D.layers.filter(l => l.n !== 1)).forEach(l => {
      const evs = l.events.map(e => view(e, l.n));
      if (!evs.some(Boolean)) return;
      const P = pack(evs, S), short = l.n > 100 ? l.title : l.n + ". " + l.title.split(" (")[0];
      const lines = Math.ceil(tw(short, 12, 1) / (labW - 18));
      const h = Math.max(P.lanes * SK.laneH + 2 * SK.pad, lines * 16 + 12);
      rows.push({l, P, y, h, short}); y += h;
    });
    const W = Math.ceil(Math.max(S.total, ...rows.flatMap(r => r.P.items.map(it => it.t + 8).concat((r.P.stairs || []).map(b => b.b + 8)))));
    return {S, ER, eraH, rows, y, W};
  };
  let Lo = lay(slots(avail, 0)), sq = 0;
  for (let i = 0; i < 3 && smode !== "zoom" && Lo.W > avail; i++) { sq += Lo.W - avail; Lo = lay(slots(avail, sq)); }
  const {S, ER, eraH, rows, W} = Lo;
  const base = Lo.y + SK.barsH, H = base + SK.axisH;
  let g = '<defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
    + '<line x1="0" y1="0" x2="0" y2="7" stroke="#1a1a1a" stroke-opacity=".22" stroke-width="2"/></pattern></defs>';

  ER.list.forEach(x => {
    if (!x.sub) g += '<rect x="' + x.a + '" y="' + (eraH - 6) + '" width="' + (x.b - x.a) + '" height="' + (base - eraH + 6) + '" fill="' + x.c + '" fill-opacity=".13"/>';
    if (smode !== "sam" && x.e.sil.includes("빗금")) g += '<rect x="' + x.a + '" y="' + (base - SK.barsH) + '" width="' + (x.b - x.a) + '" height="' + SK.barsH + '" fill="url(#hatch)"/>';
  });
  rows.forEach(r => { g += '<line x1="0" x2="' + W + '" y1="' + (r.y + r.h - .5) + '" y2="' + (r.y + r.h - .5) + '" stroke="#e3e3e3"/>'; });
  D.dates.forEach(d => { if (!S.w[d.v]) return; const x = cx(S, d.v); g += '<line x1="' + x + '" x2="' + x + '" y1="' + eraH + '" y2="' + base + '" stroke="#cfcfcf" stroke-dasharray="2 3"/>'; });
  const anc = D.anchors.map((A, i) => ({A, x: anchorX(S, i)})).filter(o => S.w[o.A.slot] > 0);
  anc.forEach(({A, x}) => { if (!A.date) g += '<line x1="' + x + '" x2="' + x + '" y1="' + eraH + '" y2="' + base + '" stroke="#cfcfcf" stroke-dasharray="2 3"/>'; });

  ER.list.forEach(x => {
    const top = SK.eraH - 16 + x.r * SK.eraRow, foot = top + 8;
    const d = (x.e.oL ? 'M' + x.a + ' ' + top : 'M' + (x.a + 3) + ' ' + foot + 'V' + top) + 'H' + (x.e.oR ? x.b : (x.b - 3) + 'V' + foot);
    g += '<g class="sk" data-l="0" data-k="' + x.k + '"><title>' + esc(x.e.name + " · " + x.e.pos) + '</title>'
      + '<path d="' + d + '" fill="none" stroke="' + x.c + '" stroke-width="2.5"/>'
      + '<text x="' + (x.a + x.b) / 2 + '" y="' + (top - 5) + '" text-anchor="middle" font-size="13" font-weight="700" fill="#1a1a1a">' + esc(x.label) + '</text></g>';
  });

  rows.forEach(r => {
    const c = TIER_C[r.l.n] || SAM_C[(r.l.n - 101) % 3] || "#555", ly = lane => r.y + SK.pad + lane * SK.laneH + SK.laneH / 2;
    (r.P.stairs || []).forEach(b => {
      const yy = ly(b.lane);
      g += '<text x="' + (b.a - 5) + '" y="' + (yy + 4) + '" text-anchor="end" font-size="11" font-weight="700" fill="#1a1a1a">' + esc(b.title) + '</text>';
      if (b.det.length) g += '<line x1="' + b.mainEnd + '" x2="' + b.det[0].s + '" y1="' + yy + '" y2="' + yy + '" stroke="' + c + '" stroke-dasharray="2 3"/>';
      b.cells.concat(b.det).forEach(cl => {
        const txt = cl.sub === undefined && tw(cl.e.name, 10.5) + 12 <= cl.t - cl.s ? cl.e.name : cl.num;
        g += '<g class="sk" data-l="' + r.l.n + '" data-k="' + cl.k + '"><title>' + esc(cl.e.ord + ". " + cl.e.name + " · " + cl.e.pos) + '</title>'
          + '<rect x="' + cl.s + '" y="' + (yy - 8) + '" width="' + (cl.t - cl.s) + '" height="16" fill="' + c + '" fill-opacity=".22" stroke="' + c + '"' + (cl.e.warn ? ' stroke-dasharray="3 2"' : '') + '/>'
          + '<text x="' + (cl.s + cl.t) / 2 + '" y="' + (yy + 4) + '" text-anchor="middle" font-size="10.5" fill="#1a1a1a">' + esc(txt) + '</text></g>';
      });
    });
    r.P.items.forEach(it => {
      const yy = ly(it.lane);
      g += '<g class="sk" data-l="' + r.l.n + '" data-k="' + it.k + '"><title>' + esc(it.e.name + " · " + it.e.pos) + '</title>';
      if (it.sk) {
        // 점·글자 자리는 비우고 선을 긋는다
        const segs = [], gapA = it.pt ? (it.end ? it.a - 8 - it.w : it.a - 6) : it.a, gapB = it.pt ? (it.end ? it.a + 6 : it.a + 8 + it.w + 4) : it.b;
        if (gapA > it.sk.p) segs.push([it.sk.p, Math.min(gapA, it.sk.q)]);
        if (gapB < it.sk.q) segs.push([Math.max(gapB, it.sk.p), it.sk.q]);
        segs.forEach(([p, q]) => { g += '<line x1="' + p + '" x2="' + q + '" y1="' + yy + '" y2="' + yy + '" stroke="' + c + '" stroke-dasharray="2 3"/>'; });
        if (it.sk.oQ) g += chev(it.sk.q, yy, 1);
        if (it.sk.oP) g += chev(it.sk.p, yy, -1);
        const longest = segs.reduce((m, s) => s[1] - s[0] > m[1] - m[0] ? s : m, [0, 0]);
        if (longest[1] - longest[0] > 40) g += '<text x="' + (longest[0] + longest[1]) / 2 + '" y="' + (yy - 3) + '" text-anchor="middle" font-size="9.5" fill="#6b6b6b">생략</text>';
      }
      if (it.pt) g += '<circle cx="' + it.a + '" cy="' + yy + '" r="4.5" fill="' + c + '"/>'
        + '<text x="' + (it.end ? it.a - 8 : it.a + 8) + '" y="' + (yy + 4) + '"' + (it.end ? ' text-anchor="end"' : '') + ' font-size="11" fill="#1a1a1a">' + esc(it.label) + '</text>';
      else if (it.dash) {
        const q = it.a + 7 + it.w + 4;
        g += '<circle cx="' + it.a + '" cy="' + yy + '" r="3" fill="' + c + '"/>'
          + '<text x="' + (it.a + 7) + '" y="' + (yy + 4) + '" font-size="11" fill="#1a1a1a">' + esc(it.label) + '</text>'
          + (q < it.b ? '<line x1="' + q + '" x2="' + it.b + '" y1="' + yy + '" y2="' + yy + '" stroke="' + c + '" stroke-width="1.5" stroke-dasharray="6 4"/>' : '');
      }
      else if (it.e.oL || it.e.oR) {
        const y0 = yy - 8, y1 = yy + 8;
        g += '<rect x="' + it.a + '" y="' + y0 + '" width="' + (it.b - it.a) + '" height="16" fill="' + c + '" fill-opacity=".22"/>'
          + '<path d="M' + it.a + ' ' + y0 + 'H' + it.b + (it.e.oR ? 'M' + it.b + ' ' + y1 : 'V' + y1) + 'H' + it.a + (it.e.oL ? '' : 'V' + y0) + '" fill="none" stroke="' + c + '"' + (it.e.warn ? ' stroke-dasharray="3 2"' : '') + '/>'
          + (it.e.oL ? chev(it.a + 4, yy, -1) : '') + (it.e.oR ? chev(it.b - 4, yy, 1) : '')
          + '<text x="' + (it.a + (it.e.oL ? 14 : 5)) + '" y="' + (yy + 4) + '" font-size="11" fill="#1a1a1a">' + esc(it.label) + '</text>';
      }
      else g += '<rect x="' + it.a + '" y="' + (yy - 8) + '" width="' + (it.b - it.a) + '" height="16" rx="4" fill="' + c + '" fill-opacity=".22" stroke="' + c + '"' + (it.e.warn ? ' stroke-dasharray="3 2"' : '') + '/>'
        + '<text x="' + (it.a + 5) + '" y="' + (yy + 4) + '" font-size="11" fill="#1a1a1a">' + esc(it.label) + '</text>';
      g += '</g>';
    });
  });

  // 막대: 초림·재림·삼림 날은 높게 + 십자, 나머지는 가까운 강림보다 한 칸 낮게
  const adv = {}, L3 = D.layers.find(l => l.n === 3), L1 = D.layers.find(l => l.n === 1);
  (L3 ? L3.events : []).forEach(e => { const m = e.name.match(/^(초림|재림|삼림)\s*=/); if (m && e.kind === "point") adv[e.lo] = m[1]; });
  const advV = Object.keys(adv).map(Number), bars = new Set(advV);
  (L1 ? L1.events : []).forEach(e => { if (e.kind === "point") bars.add(e.lo); });
  D.eras.forEach(e => [e.lo, e.hi].forEach(v => { if (v !== null && v % 2) bars.add(v); }));
  const barTop = {};
  // 삼시대: 1. 절기 줄에는 초림·재림·삼림 십자 셋만 남긴다(사용자 2026-12-07)
  const bare = smode === "sam";
  bars.forEach(v => {
    if (!S.w[v] || (bare && !adv[v])) return;
    let h = 1;
    if (adv[v]) h = ADV_H[adv[v]];
    else if (advV.length) {
      const near = advV.reduce((p, a) => Math.abs(dayN(a) - dayN(v)) < Math.abs(dayN(p) - dayN(v)) ? a : p);
      h = Math.max(1, ADV_H[adv[near]] - 1);
    }
    const x = cx(S, v), top = base - h * SK.unit;
    barTop[v] = top;
    g += '<line x1="' + x + '" x2="' + x + '" y1="' + base + '" y2="' + top + '" stroke="#1a1a1a" stroke-width="3"/>';
    if (adv[v]) for (let i = 0; i < ({"초림": 1, "재림": 2, "삼림": 3}[adv[v]]); i++)
      g += '<line x1="' + (x - 7) + '" x2="' + (x + 7) + '" y1="' + (top + 7 + i * 7) + '" y2="' + (top + 7 + i * 7) + '" stroke="#1a1a1a" stroke-width="2.5"/>';
  });

  // 기준점 막대: 막대 위 글자(α)가 있으면 삼림 높이, 없으면 한 칸. 날짜 기준점(Ω)은 그 날짜 막대 위에 글자만.
  const hiH = Math.max(...Object.values(ADV_H));
  if (!bare) anc.forEach(({A, x}) => {
    let top = barTop[A.slot];
    if (!A.date) {
      top = base - (A.top ? hiH : 1) * SK.unit;
      g += '<line x1="' + x + '" x2="' + x + '" y1="' + base + '" y2="' + top + '" stroke="#1a1a1a" stroke-width="3"/>';
    }
    if (A.top) g += '<text x="' + x + '" y="' + ((top === undefined ? base : top) - 5) + '" text-anchor="middle" font-size="15" font-weight="700" fill="#1a1a1a">' + esc(A.top) + '</text>';
  });
  g += '<line x1="0" x2="' + W + '" y1="' + base + '" y2="' + base + '" stroke="#1a1a1a" stroke-width="1.5"/>';
  if (!bare) D.dates.forEach(d => {
    if (!S.w[d.v]) return;
    const x = cx(S, d.v);
    g += '<text x="' + x + '" y="' + (base + 16) + '" text-anchor="middle" font-size="12" font-weight="700" fill="#1a1a1a">' + esc(d.label) + '</text>';
    if (d.fest) g += '<text x="' + x + '" y="' + (base + 31) + '" text-anchor="middle" font-size="10.5" fill="#6b6b6b">' + esc(d.fest) + '</text>';
  });
  if (!bare) anc.forEach(({A, x}) => {
    if (A.date || !A.label) return;
    const st = A.edge ? ' text-anchor="start"' : ' text-anchor="middle"', xx = A.edge ? S.x0[A.slot] + 3 : x;
    g += '<text x="' + xx + '" y="' + (base + 16) + '"' + st + ' font-size="12" font-weight="700" fill="#1a1a1a">' + esc(A.label) + '</text>';
    if (A.sub) g += '<text x="' + xx + '" y="' + (base + 31) + '"' + st + ' font-size="10.5" fill="#6b6b6b">' + esc(A.sub) + '</text>';
  });
  // 양 끝 「이전」「이후」 칸 글자: 왼쪽 끝 기준점(α)이 있으면 생략, 다른 기준점이 있으면 칸 가장자리로 비킨다
  const eL = smode === "zoom" ? ZL() : 0, eR = smode === "zoom" ? ZR() : D.maxv;
  [[eL, byV[eL + 1].label + " 이전", 1], [eR, byV[eR - 1].label + " 이후", -1]].forEach(([v, txt, side]) => {
    const an = AN[v]; if (bare || (an && an.edge)) return;
    const x = an ? (side > 0 ? S.x0[v] + 4 : S.x0[v] + S.w[v] - 4) : cx(S, v), anchor = an ? (side > 0 ? "start" : "end") : "middle";
    g += '<text x="' + x + '" y="' + (base + 16) + '" text-anchor="' + anchor + '" font-size="11" fill="#6b6b6b">' + esc(txt) + '</text>';
  });
  if (S.hasUnk && !bare) g += '<text x="' + S.unkX + '" y="' + (base + 16) + '" text-anchor="middle" font-size="11" fill="#b4531a">⏳ 미정</text>';

  const svg = document.getElementById("stk");
  svg.setAttribute("width", W); svg.setAttribute("height", H); svg.setAttribute("viewBox", "0 0 " + W + " " + H);
  svg.innerHTML = g;
  let lab = '<div style="height:' + eraH + 'px">시대</div>';
  rows.forEach(r => { lab += '<div style="height:' + r.h + 'px;color:' + (TIER_C[r.l.n] || "#b8336a") + '">' + esc(r.short) + '</div>'; });
  lab += '<div style="height:' + SK.barsH + 'px">1. 절기</div><div style="height:' + SK.axisH + 'px"></div>';
  document.getElementById("stk-l").innerHTML = lab;
}

document.addEventListener("click", ev => {
  const s = ev.target.closest("#stk .sk");
  if (s) { openPop(s, ev.clientX); return; }
  if (!ev.target.closest("#pop")) closePop();
});
document.addEventListener("keydown", ev => { if (ev.key === "Escape") closePop(); });
document.querySelector(".stk-p").addEventListener("scroll", placePop);
addEventListener("resize", placePop);
document.querySelectorAll("#smodes button").forEach(b => b.addEventListener("click", () => {
  smode = b.dataset.smode;
  document.querySelectorAll("#smodes button").forEach(x => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
  closePop();
  renderStack();
}));
renderStack();

document.getElementById("layers").innerHTML = D.layers.map(l =>
  '<label><input type="checkbox" data-n="' + l.n + '"' + (on[l.n] ? " checked" : "") + '> ' + l.n + '. ' + esc(l.title) + ' (' + l.events.length + ')</label>').join("");
document.getElementById("layers").addEventListener("change", ev => { on[+ev.target.dataset.n] = ev.target.checked; render(); });
document.querySelectorAll(".modes button[data-mode]").forEach(b => b.addEventListener("click", () => {
  mode = b.dataset.mode;
  document.querySelectorAll(".modes button[data-mode]").forEach(x => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
  D.zoom.layers.forEach(n => { on[n] = mode === "zoom"; });
  document.querySelectorAll("#layers input").forEach(i => { i.checked = on[+i.dataset.n]; });
  render();
}));
if (location.hash === "#zoom") document.querySelector('[data-mode="zoom"]').click(); else render();
</script>
</body>
</html>
"""


def main():
    text = SRC.read_text(encoding="utf-8")
    layers = parse_md(text)
    if SAM.exists():
        for L in parse_md(SAM.read_text(encoding="utf-8")):
            L["n"] += SAM_BASE
            L["file"] = SAM.name
            layers.append(L)
    data = build(layers, parse_anchors(text))
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = PAGE.replace("__DATA__", js).replace("__GEN__", html.escape(datetime.now().strftime("%Y-%m-%d %H:%M")))
    OUT.write_text(page, encoding="utf-8")
    counts = " · ".join(f"{L['n']}:{len(L['events'])}" for L in data["layers"]) + f" · 삼시대 {len(data['sam'])}줄"
    print(f"{OUT.name} 생성 · 사건 수 {counts}")


if __name__ == "__main__":
    main()
