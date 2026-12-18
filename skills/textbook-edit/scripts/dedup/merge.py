#!/usr/bin/env python3
"""2단계 — 읽기 담당 색인(idx_*.tsv)을 모아 장을 넘는 같은 논지 후보를 묶는다. 조회 전용.

신호 (단락쌍)
  kc   논지키 어간 TF-IDF 코사인 (읽기 담당이 표준 용어로 정규화한 명제)
  vc   성구풀이 공유(드문 성구일수록 가중)
  ex   예화 이름 공유
  tc   원문 어간 TF-IDF 코사인 (signals.py와 같은 방식)
출력  _dedup/cand_cross.tsv  (점수순 후보쌍)
"""
import csv
import math
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = Path(os.environ.get("BOOK_ROOT", ".")).resolve() / "_dedup"   # 책 폴더 아래 _dedup/ 에 읽고 쓴다
OUT.mkdir(exist_ok=True)
from signals import stems  # noqa: E402

csv.field_size_limit(10 ** 7)


def load_tsv(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def vec_build(docs):
    N = len(docs)
    df = Counter()
    for d in docs:
        df.update(set(d))
    vs = []
    for d in docs:
        tf = Counter(d)
        v = {w: (1 + math.log(c)) * math.log(N / df[w]) for w, c in tf.items() if df[w] <= N * 0.2}
        n = math.sqrt(sum(x * x for x in v.values())) or 1
        vs.append({w: x / n for w, x in v.items()})
    return vs


def all_cos(vs, cap=150):
    inv = defaultdict(list)
    for i, v in enumerate(vs):
        for w, x in v.items():
            inv[w].append((i, x))
    dot = defaultdict(float)
    for lst in inv.values():
        if len(lst) > cap:
            continue
        for a in range(len(lst)):
            for b in range(a + 1, len(lst)):
                dot[(lst[a][0], lst[b][0])] += lst[a][1] * lst[b][1]
    return dot


def refs(s):
    return {r.strip() for r in re.split(r"[,;/·]", s or "") if re.search(r"\d", r)}


def main():
    paras = load_tsv(OUT / "paras.tsv")
    idx = {}
    for p in sorted(OUT.glob("idx_*.tsv")):
        for r in load_tsv(p):
            idx[r["id"].strip()] = r
    miss = [p["id"] for p in paras if p["id"] not in idx]
    print(f"단락 {len(paras)} · 색인 {len(idx)} · 빠진 id {len(miss)} {miss[:20]}")
    P = [p for p in paras if p["id"] in idx]
    kdocs = [stems(idx[p["id"]].get("논지키", "")) for p in P]
    tdocs = [stems(p["text"]) for p in P]
    kv, tv = vec_build(kdocs), vec_build(tdocs)
    kd, td = all_cos(kv), all_cos(tv)
    vref = [refs(idx[p["id"]].get("성구풀이", "")) for p in P]
    vdf = Counter(r for s in vref for r in s)
    exs = [{e.strip() for e in re.split(r"[,;/·]", idx[p["id"]].get("예화", "")) if e.strip() not in ("", "-")}
           for p in P]
    keys = set(kd) | {k for k, v in td.items() if v >= 0.2}
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            if (vref[i] & vref[j]) or (exs[i] & exs[j]):
                keys.add((i, j))
    rows = []
    for (i, j) in keys:
        if P[i]["ch"] == P[j]["ch"]:
            same = 1
        else:
            same = 0
        kc, tc = kd.get((i, j), 0), td.get((i, j), 0)
        sv = vref[i] & vref[j]
        vc = sum(1 / math.log(1 + vdf[r]) for r in sv)
        ex = len(exs[i] & exs[j])
        score = kc + 0.6 * tc + 0.25 * min(vc, 2) + 0.3 * min(ex, 2)
        if score >= 0.33:
            rows.append((round(score, 3), round(kc, 2), round(tc, 2), round(vc, 2), ex, same, i, j))
    rows.sort(reverse=True)
    with open(OUT / "cand_cross.tsv", "w", encoding="utf-8") as fo:
        fo.write("score\tkc\ttc\tvc\tex\tsame\tidA\tchA\tsecA\tidxA\tkeyA\tidB\tchB\tsecB\tidxB\tkeyB\n")
        for s, kc, tc, vc, ex, same, i, j in rows:
            a, b = P[i], P[j]
            fo.write("\t".join(map(str, [s, kc, tc, vc, ex, same,
                                         a["id"], a["ch"], a["sec"][:30], a["idx"], idx[a["id"]]["논지키"],
                                         b["id"], b["ch"], b["sec"][:30], b["idx"], idx[b["id"]]["논지키"]])) + "\n")
    print(f"후보쌍 {len(rows)} (같은 장 {sum(r[5] for r in rows)})")


if __name__ == "__main__":
    main()
