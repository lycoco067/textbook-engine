#!/usr/bin/env python3
"""말만 바꾼 중복까지 잡기 위한 두 번째 신호 — 조회 전용.

입력  _dedup/snapshot_*/NN_*.md (chapters/ 사본, 읽기만)
출력  _dedup/paras.tsv          단락 원장(id·장·소꼭지·순번·첫10자·성구·본문)
      _dedup/cand_semantic.md   후보 단락쌍(어휘 TF-IDF 코사인 + 성구 공유 + 문자 4-gram)

신호
  cos   어절 어간(조사·어미 떼기) TF-IDF 코사인
  c4    문자 4-gram 포함률(작은 쪽 기준)
  verse 같은 성구(앞 인용 블록 포함) 공유
"""
import math
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("BOOK_ROOT", ".")).resolve() / "_dedup"   # 책 폴더 아래 _dedup/ 에 읽고 쓴다
OUT.mkdir(exist_ok=True)
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else sorted(OUT.glob("snapshot_*"))[-1]
sys.path.insert(0, str(HERE))
from find_dup import parse, norm  # noqa: E402

BOOKS = ("창|출|레|민|신|수|삿|룻|삼상|삼하|왕상|왕하|대상|대하|스|느|에|욥|시|잠|전|아|사|렘|애|겔|단|호|욜|암|옵|욘|미|나|합|습|학|슥|말|"
         "마|막|눅|요|행|롬|고전|고후|갈|엡|빌|골|살전|살후|딤전|딤후|딛|몬|히|약|벧전|벧후|요일|요이|요삼|유|계")
VREF = re.compile(rf"(?<![가-힣])({BOOKS})\s?(\d{{1,3}}):(\d{{1,3}})")
JOSA = sorted("은 는 이 가 을 를 의 에 에서 에게 으로 로 와 과 도 만 까지 부터 이다 입니다 이며 이고 이요 이라 이란 이니 라는 이라는 "
              "하는 하고 하며 한다 했다 하여 해서 하게 하면 된다 되어 되는 됩니다 합니다 했습니다 이었다 였다 처럼 보다 마다 "
              "께서 한테 이나 나 든지 라고 다고 이요 에는 에도 으로써 로써 인 적 들".split(), key=len, reverse=True)
STOP = set("그 이 저 것 수 때 곧 즉 또 및 더 다 안 잘 그러나 그런데 그래서 그러므로 따라서 바로 이것 그것 여기 거기 우리 "
           "있다 없다 하다 되다 아니다 말 뜻 가리킨다 가리키 말씀 성경 하나님 예수 주님".split())


def stems(text):
    text = re.sub(r"\*+|<[^>]+>", "", text)
    out = []
    for w in re.findall(r"[가-힣0-9]+", text):
        for j in JOSA:
            if len(w) > len(j) + 1 and w.endswith(j):
                w = w[: -len(j)]
                break
        if len(w) >= 2 and w not in STOP:
            out.append(w)
    return out


def g4(text):
    t = norm(re.sub(r"\*+", "", text))
    return {t[i:i + 4] for i in range(len(t) - 3)}


def main():
    files = sorted(p for p in SRC.glob("[0-9][0-9]_*.md"))
    paras = []
    for f in files:
        blocks = parse(f)
        pending_v = set()
        for b in blocks:
            if b["type"] == "quote":
                pending_v |= {f"{m[0]} {m[1]}:{m[2]}" for m in VREF.findall(b["text"])}
            elif b["type"] == "head":
                pending_v = set()
            elif b["type"] == "prose":
                own = {f"{m[0]} {m[1]}:{m[2]}" for m in VREF.findall(b["text"])}
                b["verses"] = own | pending_v
                pending_v = set()
                b["stems"] = stems(b["text"])
                b["g4"] = g4(b["text"])
                if len(norm(b["text"])) >= 20:
                    paras.append(b)
    for i, p in enumerate(paras):
        p["id"] = i
    with open(OUT / "paras.tsv", "w", encoding="utf-8") as fo:
        fo.write("id\tch\tsec\tidx\tline\thead10\tverses\ttext\n")
        for p in paras:
            fo.write("\t".join(map(str, [p["id"], p["ch"], p["sec"], p["idx"], p["line"], p["head10"],
                                         ",".join(sorted(p["verses"])),
                                         p["text"].replace("\t", " ").replace("\n", " ⏎ ")])) + "\n")

    N = len(paras)
    df = Counter()
    for p in paras:
        df.update(set(p["stems"]))
    idf = {w: math.log(N / c) for w, c in df.items()}
    vecs = []
    for p in paras:
        tf = Counter(p["stems"])
        v = {w: (1 + math.log(c)) * idf[w] for w, c in tf.items() if df[w] <= N * 0.15}
        nrm = math.sqrt(sum(x * x for x in v.values())) or 1
        vecs.append({w: x / nrm for w, x in v.items()})
    inv = defaultdict(list)
    for i, v in enumerate(vecs):
        for w, x in v.items():
            inv[w].append((i, x))
    dot = defaultdict(float)
    for w, lst in inv.items():
        if len(lst) > 120:
            continue
        for a in range(len(lst)):
            ia, xa = lst[a]
            for b in range(a + 1, len(lst)):
                ib, xb = lst[b]
                dot[(ia, ib)] += xa * xb
    vdf = Counter()
    for p in paras:
        vdf.update(p["verses"])
    cands = []
    for (a, b), c in dot.items():
        A, B = paras[a], paras[b]
        sv = A["verses"] & B["verses"]
        rare_v = [v for v in sv if vdf[v] <= 12]
        c4 = len(A["g4"] & B["g4"]) / max(1, min(len(A["g4"]), len(B["g4"])))
        score = c + 0.15 * min(len(rare_v), 2) + 0.5 * max(0, c4 - 0.15)
        if c >= 0.30 or (c >= 0.18 and rare_v) or c4 >= 0.30:
            cands.append((round(score, 3), round(c, 2), round(c4, 2), a, b, sorted(sv)))
    cands.sort(reverse=True)
    lines = [f"# 의미 후보 — 단락 {N}, 후보쌍 {len(cands)} (원본 {SRC.name})", "",
             "score | cos | c4 | A | B | 공유 성구", ""]
    for s, c, c4, a, b, sv in cands:
        A, B = paras[a], paras[b]
        lines.append(f"- {s} cos{c} c4{c4} | [{a}] {A['ch']}장 「{A['sec'][:22]}」#{A['idx']} {A['head10']} "
                     f"↔ [{b}] {B['ch']}장 「{B['sec'][:22]}」#{B['idx']} {B['head10']} | {','.join(sv)}")
    (OUT / "cand_semantic.md").write_text("\n".join(lines), encoding="utf-8")
    print(lines[0])
    same = sum(1 for x in cands if paras[x[3]]["ch"] == paras[x[4]]["ch"])
    print(f"같은 장 {same} / 다른 장 {len(cands) - same}")


if __name__ == "__main__":
    main()
