"""편성 소스마다 원고 겹침을 잰다(중복 빼기용, 2026-12-07).

python3 overlap_scan.py 편성.tsv [--skip 책이름 ...] [--base 이름=폴더 ...] > overlap.tsv
  편성.tsv = 코드\t책\t장제목 (_편성/편성_17권.tsv 형식)
  --base 기본값 = 정본 4권 + 확정 책(요한복음·새 언약·육체 구원·에덴의 회복)
출력 열: 코드, 책, 장제목, 그램 수, 기준책 최대 겹침, 그 장, 다른 소스 최대 겹침, 그 소스, 누락
겹침 = 이 소스 8글자 조각 중 상대에 있는 비율. 0.5 이상이면 같은 원고(그 책 장 자체이거나 재업로드)다.
"""
import argparse, collections, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import srcpath
R = srcpath.ROOT
BASE = ["계시록=계시록", "종말론=종말론", "구원론=구원론", "마귀론=마귀론", "요한복음=요한복음",
        "새언약=육체구원과에덴의회복/1권_새언약", "육체구원=육체구원과에덴의회복/2권_육체구원_새편성",
        "에덴회복=육체구원과에덴의회복/3권_에덴의회복"]
ap = argparse.ArgumentParser()
ap.add_argument("plan"); ap.add_argument("--skip", nargs="*", default=[]); ap.add_argument("--base", nargs="*", default=BASE)
a = ap.parse_args()
pool = {l.split("\t")[0]: l.split("\t") for l in (R / "_편성/소스풀.tsv").read_text().splitlines()[1:]}

def sid_of(part):
    if part in pool: return pool[part][2]
    c = part[2:]
    return next((f[2] for f in pool.values() if f[1] == "녹음" and c in f[2][2:].split("+")), None)

def text_of(code):
    out, miss = [], []
    for part in re.findall(r"V\d{3}|R-[rv]\d{3}(?:\+[rv]\d{3})*", code):
        sid = sid_of(part); ps, why = srcpath.resolve(sid) if sid else ([], "풀에 없음")
        (out.append(srcpath.body(ps[0])) if ps else miss.append(f"{part}:{why}"))
    return "\n".join(out), miss

def grams(t, n=8):
    t = re.sub(r"[^가-힣0-9]", "", t)
    return {t[i:i + n] for i in range(max(0, len(t) - n + 1))}

items = [l.split("\t")[:3] for l in Path(a.plan).read_text().splitlines() if l.strip()]
items = [x for x in items if x[1] not in a.skip]
G, M = {}, {}
for c, _, _ in items:
    G[c], M[c] = (lambda t: (grams(t[0]), t[1]))(text_of(c))
inv = collections.defaultdict(set)
for spec in a.base:
    name, folder = spec.split("=")
    for f in sorted((R / folder / "chapters").glob("[0-9]*.md")):
        if ".proof" in f.name or ".hanspell" in f.name: continue
        for x in grams(srcpath.body(f)): inv[x].add(f"B:{name}/{f.stem[:30]}")
for c in G:
    for x in G[c]: inv[x].add("S:" + c)
print("코드\t책\t장제목\t그램\t기준책최대\t기준책짝\t소스최대\t소스짝\t누락")
for c, b, t in items:
    n = len(G[c]) or 1; cnt = collections.Counter(k for x in G[c] for k in inv[x] if k != "S:" + c)
    bm = max(((v / n, k) for k, v in cnt.items() if k[0] == "B"), default=(0, "  "))
    sm = max(((v / n, k) for k, v in cnt.items() if k[0] == "S"), default=(0, "  "))
    print(f"{c}\t{b}\t{t}\t{len(G[c])}\t{bm[0]:.2f}\t{bm[1][2:]}\t{sm[0]:.2f}\t{sm[1][2:]}\t{';'.join(M[c])}")
