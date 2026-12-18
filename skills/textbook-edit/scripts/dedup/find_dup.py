#!/usr/bin/env python3
"""구원론 책 안 중복 후보 찾기 — 조회 전용. 원고를 고치지 않는다.

입력  chapters/NN_*.md (읽기만)
출력  _dedup/candidates.json, _dedup/candidates.md (사람이 읽고 확정할 후보)

방법 (마귀론·절기론 dedup_report.py 아이디어를 단락 단위로 내림)
  - 장을 소꼭지(## ) → 블록(빈 줄 구분)으로 나눈다. 블록 종류: 산문/인용/표/기타.
  - 단락 = 산문 블록(인용 >, 표 |, 제목, 그림, 구분선 제외). 소꼭지 안 순번은 산문 단락만 센다.
  - 문자 5-gram(공백·문장부호·마크다운 제거) 집합으로
      단락쌍 포함률 = 공유 / min(|A|,|B|)
      문장쌍 포함률 (25자 이상 문장)
  - 표는 셀 글자 전체를 5-gram으로 비교.
  - 소꼭지쌍: 산문 전체 포함률.
가벼운 역색인 + 순차 처리. 병렬·모델 없음.
"""
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(os.environ.get("BOOK_ROOT", ".")).resolve()   # 책 폴더
CH = ROOT / "chapters"
OUT = ROOT / "_dedup"
OUT.mkdir(exist_ok=True)
K = 5
COMMON_CUT = 40  # 이 수보다 많은 단락에 나오는 5-gram은 상투어로 보고 버린다


def norm(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"[^0-9A-Za-z가-힣]", "", s)
    return s


def shingles(s: str):
    t = norm(s)
    return {t[i:i + K] for i in range(len(t) - K + 1)}


def split_sents(text: str):
    text = re.sub(r"\*+", "", text)
    parts = re.split(r"(?<=[.!?])\s+", text.replace("\n", " "))
    return [p.strip() for p in parts if len(norm(p)) >= 25]


def btype(lines):
    first = lines[0].lstrip()
    if all(l.lstrip().startswith(">") for l in lines):
        return "quote"
    if all(l.lstrip().startswith("|") for l in lines):
        return "table"
    if first.startswith("#"):
        return "head"
    if first.startswith("![") or first.startswith("<") or first.strip() in ("---", "***"):
        return "other"
    return "prose"


def parse(path: Path):
    ch = int(path.name[:2])
    lines = path.read_text(encoding="utf-8").splitlines()
    sec = "도입"
    blocks, cur, start = [], [], 0
    sec_of_line = []
    for i, l in enumerate(lines):
        if l.startswith("## "):
            sec = l[3:].strip()
        sec_of_line.append(sec)
    def flush(end):
        if cur:
            blocks.append((start, end, list(cur)))
    for i, l in enumerate(lines):
        if not l.strip():
            flush(i)
            cur = []
            continue
        if l.startswith("#"):
            flush(i)
            blocks.append((i, i + 1, [l]))
            cur = []
            continue
        if not cur:
            start = i
        cur.append(l)
    flush(len(lines))
    out = []
    counter = defaultdict(int)
    for s, e, ls in blocks:
        t = btype(ls)
        sec = sec_of_line[s]
        idx = None
        if t == "prose":
            counter[sec] += 1
            idx = counter[sec]
        text = "\n".join(ls)
        out.append(dict(ch=ch, sec=sec, type=t, idx=idx, line=s + 1,
                        text=text, head10=norm(re.sub(r"\*+", "", text))[:10]))
    return out


def main():
    files = sorted(p for p in CH.glob("[0-9][0-9]_*.md")
                   if ".proof" not in p.name and ".lint" not in p.name)
    paras, tables = [], []
    for f in files:
        for b in parse(f):
            if b["type"] == "prose":
                b["sh"] = shingles(b["text"])
                if len(b["sh"]) >= 12:
                    paras.append(b)
            elif b["type"] == "table":
                b["sh"] = shingles(b["text"])
                tables.append(b)

    # 역색인
    inv = defaultdict(list)
    for i, p in enumerate(paras):
        for g in p["sh"]:
            inv[g].append(i)
    shared = defaultdict(int)
    for g, ids in inv.items():
        if len(ids) > COMMON_CUT or len(ids) < 2:
            continue
        for a in range(len(ids)):
            for b in range(a + 1, len(ids)):
                shared[(ids[a], ids[b])] += 1
    ppairs = []
    for (a, b), n in shared.items():
        mn = min(len(paras[a]["sh"]), len(paras[b]["sh"]))
        c = n / mn
        if (c >= 0.35 and n >= 15) or n >= 60:
            ppairs.append(dict(a=a, b=b, shared=n, cont=round(c, 2)))

    # 문장 단위
    sents = []
    for i, p in enumerate(paras):
        for s in split_sents(p["text"]):
            sents.append(dict(p=i, s=s, sh=shingles(s)))
    sinv = defaultdict(list)
    for j, s in enumerate(sents):
        for g in s["sh"]:
            sinv[g].append(j)
    sshared = defaultdict(int)
    for g, ids in sinv.items():
        if len(ids) > COMMON_CUT or len(ids) < 2:
            continue
        for a in range(len(ids)):
            for b in range(a + 1, len(ids)):
                if sents[ids[a]]["p"] != sents[ids[b]]["p"]:
                    sshared[(ids[a], ids[b])] += 1
    spairs = []
    for (a, b), n in sshared.items():
        mn = min(len(sents[a]["sh"]), len(sents[b]["sh"]))
        c = n / mn
        if c >= 0.6 and n >= 12:
            spairs.append(dict(a=sents[a]["p"], b=sents[b]["p"], cont=round(c, 2),
                               sa=sents[a]["s"][:80], sb=sents[b]["s"][:80]))

    # 소꼭지 단위
    secsh = defaultdict(set)
    for p in paras:
        secsh[(p["ch"], p["sec"])] |= p["sh"]
    keys = list(secsh)
    secpairs = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            A, B = secsh[keys[i]], secsh[keys[j]]
            if not A or not B:
                continue
            n = len(A & B)
            c = n / min(len(A), len(B))
            if c >= 0.3 and n >= 40:
                secpairs.append(dict(a=list(keys[i]), b=list(keys[j]), shared=n,
                                     cont=round(c, 2), na=len(A), nb=len(B)))

    # 표
    tpairs = []
    for i in range(len(tables)):
        for j in range(i + 1, len(tables)):
            A, B = tables[i]["sh"], tables[j]["sh"]
            if not A or not B:
                continue
            n = len(A & B)
            c = n / min(len(A), len(B))
            if c >= 0.4 and n >= 10:
                tpairs.append(dict(a=i, b=j, shared=n, cont=round(c, 2)))

    # 후보 묶음 = 단락쌍 + 문장쌍 연결요소
    parent = list(range(len(paras)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for e in ppairs + spairs:
        ra, rb = find(e["a"]), find(e["b"])
        if ra != rb:
            parent[ra] = rb
    comp = defaultdict(list)
    for e in ppairs + spairs:
        comp[find(e["a"])].append(e)
    groups = []
    for root, es in comp.items():
        mem = sorted({e["a"] for e in es} | {e["b"] for e in es},
                     key=lambda i: (paras[i]["ch"], paras[i]["line"]))
        groups.append(mem)
    groups.sort(key=lambda m: -len(m))

    def pinfo(i):
        p = paras[i]
        return dict(id=i, ch=p["ch"], sec=p["sec"], idx=p["idx"], line=p["line"],
                    head10=p["head10"], nsh=len(p["sh"]), text=p["text"])

    tparent = list(range(len(tables)))
    def tfind(x):
        while tparent[x] != x:
            tparent[x] = tparent[tparent[x]]
            x = tparent[x]
        return x
    for e in tpairs:
        ra, rb = tfind(e["a"]), tfind(e["b"])
        if ra != rb:
            tparent[ra] = rb
    tcomp = defaultdict(set)
    for e in tpairs:
        tcomp[tfind(e["a"])] |= {e["a"], e["b"]}
    tgroups = sorted((sorted(m) for m in tcomp.values()), key=lambda m: -len(m))

    data = dict(
        npara=len(paras), ntable=len(tables),
        groups=[[pinfo(i) for i in g] for g in groups],
        ppairs=[dict(e, A=pinfo(e["a"])["ch"], B=pinfo(e["b"])["ch"]) for e in ppairs],
        spairs=spairs,
        secpairs=sorted(secpairs, key=lambda e: -e["cont"]),
        tgroups=[[dict(id=i, ch=tables[i]["ch"], sec=tables[i]["sec"], line=tables[i]["line"],
                       text=tables[i]["text"]) for i in g] for g in tgroups],
        tpairs=tpairs,
    )
    (OUT / "candidates.json").write_text(json.dumps(data, ensure_ascii=False, indent=1),
                                         encoding="utf-8")

    md = [f"# 후보 (자동) — 단락 {len(paras)} · 표 {len(tables)}", ""]
    md.append(f"단락쌍 {len(ppairs)} · 문장쌍 {len(spairs)} · 소꼭지쌍 {len(secpairs)} · "
              f"표쌍 {len(tpairs)} · 후보 묶음 {len(groups)}")
    md.append("")
    md.append("## 소꼭지쌍 (포함률 높은 순)")
    for e in data["secpairs"]:
        md.append(f"- {e['cont']}  {e['a'][0]}장 「{e['a'][1]}」({e['na']}) ↔ "
                  f"{e['b'][0]}장 「{e['b'][1]}」({e['nb']})  공유 {e['shared']}")
    md.append("")
    md.append("## 후보 묶음")
    for gi, g in enumerate(data["groups"], 1):
        md.append(f"### G{gi} ({len(g)}단락)")
        for p in g:
            md.append(f"- [{p['id']}] {p['ch']}장 「{p['sec']}」 #{p['idx']} L{p['line']} "
                      f"({p['nsh']}) {p['head10']}")
        md.append("")
    md.append("## 표 묶음")
    for gi, g in enumerate(data["tgroups"], 1):
        md.append(f"### T{gi} ({len(g)}개)")
        for t in g:
            md.append(f"- {t['ch']}장 「{t['sec']}」 L{t['line']}: "
                      f"{norm(t['text'])[:40]}")
        md.append("")
    (OUT / "candidates.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:3]))


if __name__ == "__main__":
    main()
