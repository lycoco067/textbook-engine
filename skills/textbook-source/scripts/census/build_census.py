#!/usr/bin/env python3
"""채널 영상 전수표: 영상마다 장원고·전사본·같은강의를 찾아 할일을 정한다. 읽기만 하고 refs/에만 쓴다.

장원고 근거 두 가지:
  ID   = 장 프런트매터(source_stt/source_video)에 영상ID, 없으면 책 소스목록 표의 같은 장 행에 영상ID
  6gram = 장의 source_stt에 영상ID가 없는 장(폰녹음·하드강의·출처 미확인)은 그 STT와 영상 전사본의
          6-gram 문자 겹침(공백 제거, 작은 쪽 기준) 0.3 이상이면 그 영상의 원고로 본다(가장 높은 영상 하나만)
같은강의 = 전사본 있는 영상끼리 6-gram 겹침 0.6 이상.
"""
import os
import re
import zlib
from pathlib import Path

import numpy as np

HERE = Path(os.environ.get("CENSUS_DIR", "claudedocs/영상교재/refs")).resolve()   # 전수표를 쓰는 폴더
CD = Path(os.environ.get("CLAUDEDOCS", "claudedocs")).resolve()
REPO = CD.parent
VIDEO_MD = Path(os.environ.get("VIDEO_LIST", str(CD / "_편성/롱폼_전체목록.md")))   # 채널 영상 목록 md (| 번호 | 행)
TH = 0.6
TH_CH = 0.3   # 장 STT ↔ 영상 전사본: 전사 엔진이 달라도 같은 강의는 0.5대, 다른 강의 기준선은 0.07 이하
SRC_FILES = ["00_소스목록.md", "00_영상목록.md", "_sources.tsv", "mapping.tsv"]
SKIP_PARTS = ("venv", "/_edit/", "/chapters/", "/교정", "_backup", "/refs", "pending", "/영상교재/", "__pycache__")


def load_videos():
    rows = []
    for line in VIDEO_MD.read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| \d+ \|", line):
            continue
        f = [x.strip() for x in line.strip().strip("|").split(" | ")]
        title = " | ".join(f[1:-4])
        st = f[-2]
        if re.match(r"^\W*(멤버[쉽십]|회원\s*전용)", title):
            st = "멤버십"
        rows.append(dict(no=f[0], id=f[-1], title=title, length=f[-4], status=st))
    return rows


# ---------- 장 원고 ----------
def chapter_dirs():
    out = []
    for d in sorted(CD.glob("*/chapters")) + sorted(CD.glob("*/*/chapters")):
        if any(s in str(d) for s in ("_edit", "_backup", "textbook/")):
            continue
        if list(d.glob("*.md")):
            out.append(d)
    return out


def front_matter(p):
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    if not lines or not lines[0].startswith("---"):
        return {}
    fm = {}
    for ln in lines[1:40]:
        if ln.startswith("---"):
            break
        if ":" in ln:
            k, v = ln.split(":", 1)
            fm[k.strip()] = v.strip()
    return fm


def ids_in(text, idset):
    return {t for t in re.findall(r"(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{11}(?![A-Za-z0-9_-])", text) if t in idset} | \
           {i for i in re.findall(r"youtu\.be/([A-Za-z0-9_-]{11})", text) if i in idset}


def ids_in_name(name, idset):
    return {i for i in idset if i in name}


def clean_src(text):
    """build_pool.clean과 같은 규칙: '다른 책 재사용'·'중복' 열, '미검증' 행, '제외' 절, 취소선 행을 뺀다."""
    out, drop, skip = [], [], False
    for ln in text.splitlines():
        if ln.startswith("#"):
            skip = "제외" in ln
        if skip or "~~" in ln:
            continue
        if not ln.startswith("|"):
            drop = []
            out.append(ln)
            continue
        cells = ln.strip().strip("|").split("|")
        if any(re.search(r"다른 책|중복", c) for c in cells):
            drop = [i for i, c in enumerate(cells) if re.search(r"다른 책|중복", c)]
            out.append(ln)
            continue
        if "미검증" in ln:
            continue
        out.append("|".join("" if i in drop else c for i, c in enumerate(cells)))
    return "\n".join(out)


def src_rows(book_dir, idset):
    """소스목록 표에서 (권 또는 None, 장번호, {ID}) 행을 뽑는다."""
    res = []
    for fn in SRC_FILES:
        p = book_dir / fn
        if not p.exists():
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if fn.endswith(".md"):
            txt = clean_src(txt)
        for ln in txt.splitlines():
            ids = ids_in(ln, idset)
            if not ids:
                continue
            vol = None
            m = re.search(r"(\d)권\s*(\d+)장", ln)
            if m:
                vol, ch = m.group(1), int(m.group(2))
            else:
                m = re.search(r"제(?:\d+부\s*)?(\d+)[장강]", ln) or re.search(r"(?:^|\|)\s*제?\d+부\s*(\d+)장", ln)
                if not m:
                    if fn.endswith(".tsv"):
                        f = ln.split("\t")
                        if len(f) > 2 and f[0].isdigit() and f[2].isdigit():      # _sources.tsv: 권 이름 장
                            vol, ch = f[0], int(f[2])
                        elif f[0].isdigit():                                    # mapping.tsv: 장 ...
                            ch = int(f[0])
                        else:
                            continue
                    else:
                        continue
                else:
                    ch = int(m.group(1))
            res.append((vol, ch, ids))
    return res


def rel(p):
    return str(Path(p).resolve().relative_to(REPO)) if str(Path(p).resolve()).startswith(str(REPO)) else str(p)


def collect_chapters(idset):
    """반환: chapters = [{path, book, ids(set), stts([Path])}]"""
    chs = []
    for d in chapter_dirs():
        book = str(d.parent.relative_to(CD))
        files = sorted(p for p in d.glob("*.md") if not p.name.startswith("_"))
        by_num = {}
        for p in files:
            m = re.match(r"^(\d+)_", p.name)
            if m:
                by_num.setdefault(int(m.group(1)), []).append(p)
        recs = {}
        for p in files:
            fm = front_matter(p)
            src = " ".join(v for k, v in fm.items() if k.startswith("source"))
            ids = ids_in(src, idset) | {i for s in src.split() for i in ids_in_name(Path(s).name, idset)}
            stts = []
            for part in re.split(r"\s*[+,]\s*", fm.get("source_stt", "")):
                part = part.strip().split("  ")[0]
                if part:
                    q = REPO / part
                    if q.exists():
                        stts.append(q)
            if not stts and not fm.get("source_stt"):
                for sub in ("txt", "stt"):
                    q = d.parent / sub / f"{p.stem}.txt"
                    if q.exists():
                        stts.append(q)
                        break
            recs[p] = dict(path=p, book=book, ids=ids, stts=stts, how="ID" if ids else "")
        # 소스목록 보충: 프런트매터에 ID 없는 장만
        vol_dirs = {}
        if d.parent.name.startswith(("1권", "2권", "3권")):
            vol_dirs = {d.parent.name[0]: d}
        srcbooks = [d.parent] + ([d.parent.parent] if vol_dirs else [])
        for sb in srcbooks:
            for vol, ch, ids in src_rows(sb, idset):
                if vol_dirs and vol is not None and vol not in vol_dirs:
                    continue
                if vol_dirs and vol is None and sb != d.parent:
                    continue
                for p in by_num.get(ch, []):
                    if not recs[p]["ids"] or recs[p]["how"] == "목록":
                        recs[p]["ids"] |= ids
                        recs[p]["how"] = "목록"
        chs.extend(recs.values())
    return chs


# ---------- 전사본 ----------
def transcript_candidates():
    out = []
    for ext in ("txt", "srt", "sbv", "vtt"):
        for p in list(CD.rglob(f"*.{ext}")) + list((REPO / "temp").rglob(f"*.{ext}")):
            s = str(p)
            if any(x in s for x in SKIP_PARTS) or ".hanspell" in p.name or ".proof" in p.name:
                continue
            if "/폰녹음/" in s:
                continue
            out.append(p)
    return out


def rank(p):
    s = str(p)
    if s.endswith(".txt") and "/stt/" in s:
        r = 0
    elif s.endswith(".txt") and "/txt/" in s:
        r = 1
    elif "_stt_raw" in s:
        r = 2
    elif p.suffix in (".srt", ".vtt", ".sbv"):
        r = 3
    else:
        r = 4
    return (r, -p.stat().st_size)


TS = re.compile(r"^\s*(\d+|WEBVTT.*|Kind:.*|Language:.*|NOTE.*|[\d:.,]+\s*(-->\s*[\d:.,]+.*)?|[\d:.,]+,[\d:.,]+)\s*$")


def read_text(p):
    raw = p.read_text(encoding="utf-8", errors="ignore")
    if p.suffix in (".srt", ".vtt", ".sbv"):
        lines, prev = [], None
        for ln in raw.splitlines():
            if TS.match(ln):
                continue
            ln = re.sub(r"<[^>]+>", "", ln).strip()
            if ln and ln != prev:
                lines.append(ln)
            prev = ln
        raw = "\n".join(lines)
    return raw


def shingles(p, k=6, keep=4):
    t = re.sub(r"\s+", "", read_text(p))
    if len(t) < 300:
        return None
    hs = {zlib.crc32(t[i:i + k].encode("utf-8")) for i in range(len(t) - k)}
    a = np.fromiter((h for h in hs if h % keep == 0), dtype=np.uint32)
    a.sort()
    return a


def ov(a, b):
    m = min(len(a), len(b))
    if m == 0:
        return 0.0
    return len(np.intersect1d(a, b, assume_unique=True)) / m


def main():
    videos = load_videos()
    idset = {v["id"] for v in videos}

    # 전사본
    cands = transcript_candidates()
    tr = {}
    for p in cands:
        for i in ids_in_name(p.name, idset):
            tr.setdefault(i, []).append(p)
    best = {}
    for i, ps in tr.items():
        ps = sorted(ps, key=rank)
        for p in ps:
            if p.stat().st_size >= 1000:
                best[i] = p
                break

    # 장
    chs = collect_chapters(idset)
    vid_ch = {}
    for c in chs:
        for i in c["ids"]:
            vid_ch.setdefault(i, {})[rel(c["path"])] = "ID" if c["how"] == "ID" else "목록"

    # 6-gram
    sh = {i: shingles(p) for i, p in best.items()}
    sh = {i: a for i, a in sh.items() if a is not None and len(a)}
    tids = sorted(sh)
    same = {i: {} for i in tids}
    for x in range(len(tids)):
        for y in range(x + 1, len(tids)):
            a, b = tids[x], tids[y]
            o = ov(sh[a], sh[b])
            if o >= TH:
                same[a][b] = o
                same[b][a] = o

    # ID 없는 장 ↔ 영상 전사본
    stt_cache = {}
    six_owner = {}   # chapter rel -> (vid, o)
    six_other = {}   # vid -> {chapter rel: (owner, o)}
    six_scores = {}
    for c in chs:
        if c["ids"] or not c["stts"]:
            continue
        hits = []
        for q in c["stts"]:
            if q not in stt_cache:
                stt_cache[q] = shingles(q)
            s = stt_cache[q]
            if s is None or not len(s):
                continue
            for i in tids:
                o = ov(s, sh[i])
                if o >= TH_CH:
                    hits.append((o, i))
        if hits:
            hits.sort(reverse=True)
            r = rel(c["path"])
            six_scores[r] = hits
            six_owner[r] = (hits[0][1], hits[0][0])

    for r, (vid, o) in six_owner.items():
        vid_ch.setdefault(vid, {})[r] = f"6gram {o:.2f}"
    for r, hits in six_scores.items():
        own = six_owner[r][0]
        for o, i in hits[1:]:
            if i != own:
                six_other.setdefault(i, {})[r] = (own, o)

    # 그래도 못 찾은 장: 하드 강의 번호 → 영상 제목 번호, 그다음 장 제목·STT 파일명 → 영상 제목(한 편만 걸릴 때)
    def nz(s):
        s = re.sub(r"^[\W\d_]*(번|강|탄)?\)", "", s)
        return re.sub(r"[^0-9A-Za-z가-힣]", "", s)
    by_no = {}
    for v in videos:
        m = re.match(r"^\W*(\d{2,3})\s*번?\)", v["title"])
        if m:
            by_no.setdefault(int(m.group(1)), []).append(v["id"])
    vt = {v["id"]: nz(v["title"]) for v in videos}
    lecno = {}
    for d in {c["path"].parent.parent for c in chs}:
        for fn in ("00_소스목록.md", "mapping.tsv"):
            p = d / fn
            if not p.exists():
                continue
            for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                m = re.search(r"제(\d+)[장강].*?하드 강의 (\d+)번", ln) or re.match(r"^(\d+)\t\d+\t[^\t]*\t[^\t]*\t\W*(\d{2,3})\s*번?\)", ln)
                if m:
                    lecno[(d, int(m.group(1)))] = int(m.group(2))
    for c in chs:
        r = rel(c["path"])
        if c["ids"] or r in six_owner:
            continue
        m = re.match(r"^(\d+)_", c["path"].name)
        n = lecno.get((c["path"].parent.parent, int(m.group(1)))) if m else None
        if n and len(by_no.get(n, [])) == 1:
            vid_ch.setdefault(by_no[n][0], {})[r] = f"번호 {n}"
            continue
        fm = front_matter(c["path"])
        keys = [nz(re.split(r"\s[—(-]\s?|\(", fm.get("title", ""))[0])]
        keys += [nz(re.sub(r"^\d+_", "", Path(x.strip()).stem)) for x in re.split(r"[+,]", fm.get("source_stt", "")) if x.strip()]
        keys = [k for k in keys if len(k) >= 6 and not re.fullmatch(r"[rv]\d+", k)]
        hits = {i for k in keys for i, t in vt.items() if k in t or (len(t) >= 8 and t in k)}
        if len(hits) == 1:
            vid_ch.setdefault(hits.pop(), {})[r] = "제목"

    # 행 만들기
    rows = []
    for v in videos:
        i = v["id"]
        chap = vid_ch.get(i, {})
        same_ids = dict(same.get(i, {}))
        for r, (own, o) in six_other.get(i, {}).items():
            same_ids.setdefault(own, o)
        if chap:
            todo = "렌더만"
        elif any(vid_ch.get(j) for j in same_ids):
            todo = "중복제외"
        elif i in best:
            todo = "새로집필"
        else:
            todo = "전사필요"
        rows.append(dict(
            번호=v["no"], 영상ID=i, 제목=v["title"], 길이=v["length"], 공개=v["status"],
            장원고=";".join(sorted(chap)), 전사본=rel(best[i]) if i in best else "",
            같은강의=";".join(f"{j}({o:.2f})" for j, o in sorted(same_ids.items(), key=lambda t: -t[1])),
            할일=todo, 장원고근거=";".join(sorted(set(chap.values())))))

    cols = ["번호", "영상ID", "제목", "길이", "공개", "장원고", "전사본", "같은강의", "할일", "장원고근거"]
    with (HERE / "영상_전수표.tsv").open("w", encoding="utf-8") as f:
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join(str(r[c]).replace("\t", " ") for c in cols) + "\n")

    # 콘솔 요약(요약.md는 따로 쓴다)
    from collections import Counter
    print("할일", Counter(r["할일"] for r in rows))
    print("전사본 있음", sum(1 for r in rows if r["전사본"]), "/ 6gram 대상", len(tids))
    print("장 수", len(chs), "ID장", sum(1 for c in chs if c["ids"]), "6gram장", len(six_owner))
    bk = Counter()
    for r in rows:
        if r["할일"] == "렌더만":
            for b in {"/".join(Path(x).parts[1:-2]) for x in r["장원고"].split(";")}:
                bk[b] += 1
    print("책별 렌더만", dict(bk))
    print("전사필요 공개", Counter(r["공개"] for r in rows if r["할일"] == "전사필요"))
    print("장원고근거", Counter(r["장원고근거"] for r in rows if r["장원고근거"]))
    print("새로집필 중 같은강의 묶음", sum(1 for r in rows if r["할일"] == "새로집필" and r["같은강의"]))
    # 장에 걸렸는데 그 장이 다른 영상에도 걸린 경우
    chap_v = Counter()
    for r in rows:
        for x in filter(None, r["장원고"].split(";")):
            chap_v[x] += 1
    print("영상 2편 이상이 걸린 장", sum(1 for n in chap_v.values() if n > 1))
    linked = {x for d in vid_ch.values() for x in d}
    unmatched = [rel(c["path"]) for c in chs if rel(c["path"]) not in linked]
    print("영상 못 찾은 장", len(unmatched))
    (HERE / "_영상없는_장.txt").write_text("\n".join(unmatched) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
