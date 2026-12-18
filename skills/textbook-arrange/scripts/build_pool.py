#!/usr/bin/env python3
"""책소스풀 빌드: 영상 롱폼 + 설교 녹음을 소스 한 줄씩으로 합쳐 소스풀.tsv와 보드.html을 만든다.

입력(읽기만): 롱폼_전체목록 md, 폰녹음/정리본·색인, 각 책의 00_소스목록.md 등.
출력: 소스풀.tsv, 보드.html (이 폴더).
책 배정 근거: 각 책 소스목록의 영상ID·폰녹음 번호(표의 '다른 책 재사용' 열과 '미검증' 행은 제외).
"""
import json
import os
import re
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDEDOCS", "claudedocs")).resolve()
HERE = Path(os.environ.get("POOL_DIR", str(ROOT / "_편성"))).resolve()   # 소스풀.tsv·보드.html 을 쓰는 폴더
VIDEO_MD = Path(os.environ.get("VIDEO_LIST", str(HERE / "롱폼_전체목록.md")))   # 채널 영상 목록 md
REC = ROOT / "폰녹음"

# (칩 이름, 폴더) — 칩 순서
BOOKS = [
    ("계시록", "계시록"),
    ("종말론", "종말론"),
    ("구원론", "구원론"),
    ("마귀론", "마귀론"),
    ("요한복음", "요한복음"),
    ("성경의 비밀 특별판", "사도행전"),
    ("종교개혁", "종교개혁"),
    ("새 언약", "육체구원과에덴의회복/1권_새언약"),
    ("육체 구원", "육체구원과에덴의회복/2권_육체구원"),
    ("에덴의 회복", "육체구원과에덴의회복/3권_에덴의회복"),
    ("재림의 목적과 사역", "재림의목적과사역"),
    ("절기론", "절기론"),
    ("추수론", "추수론"),
    ("두증인이 나타날 때", "두증인이나타날때"),
    ("에덴에서 불못까지", "에덴에서불못까지"),
    ("1·2차 의인과 악인 부활", "의인과악인부활"),
]
# 책들 하위 칩을 둘로 나눈다(2026-12-01 사용자 지정) — 여기 없는 책은 확정
EDITING = {"종교개혁", "재림의 목적과 사역", "절기론", "추수론",
           "두증인이 나타날 때", "에덴에서 불못까지"}  # 1·2차 의인과 악인 부활 = 2026-12-08 사용자 "이책을 확정으로 넘겨" (소스는 계속 편성_17권.tsv)
# 확정 새 목차로 칩을 채우는 책(2026-12-01 사용자 확정): 새목차_편성중.md 의 소스 코드(V###·R-코드)만 근거로 쓴다.
# 옛 소스목록·장 프런트매터·전수표는 보지 않는다(새 편성에서 뺀 소스는 미정으로 돌아간다).
TOC_BOOKS = {"새 언약": "육체구원과에덴의회복/1권_새언약/새목차_편성중.md",
             "육체 구원": "육체구원과에덴의회복/2권_육체구원/새목차_편성중.md",
             "에덴의 회복": "육체구원과에덴의회복/3권_에덴의회복/새목차_편성중.md"}
TOC_FOLDER = "육체구원과에덴의회복"
# 영상 전수표(2026-11-30, 6-gram·장 프런트매터로 장↔영상을 맞춘 표) — 소스목록에 ID가 없는 옛 책도 여기서 잡힌다
CENSUS = ROOT / "영상교재/refs/영상_전수표.tsv"
# 코드(2026-12-01 사용자 승인): 영상 = V + 완료표 번호 3자리, 녹음 = R- + 녹음 코드(합본은 R-v034+v035). 목차 PDF 출처 칸과 같은 코드
DONE = ROOT / "영상교재/refs/완료표.tsv"
# 소스에서 아예 뺀다(2026-12-02 사용자 지시: 찬양·라이브·금요집회·교회 소개·예배 영상은 책 소스가 아님)
EXCLUDE = {"V002", "V022", "V025", "V032", "V034", "V158", "V163", "V167", "V170", "V174", "V178", "V181",
           "V316", "V541", "V542", "V580", "V591", "V648", "V653", "V661", "V662", "V666", "V677",
           "V017", "V329"}  # 세미나 안내·손님 목사 인사
SRC_FILES = ["00_소스목록.md", "00_영상목록.md", "_sources.tsv", "mapping.tsv"]
# 17권 새 편성(2026-12-05): 편성_17권.tsv(코드\t책\t장 제목)가 편성중 칩을 통째로 정한다.
# 옛 편성중 7권과 흩어 배치한 성경의 비밀 특별판은 폴더 소스목록·장원고·전수표·장대조를 보지 않고 이 파일만 근거로 쓴다.
PLAN = HERE / "편성_17권.tsv"
PLAN_OVERRIDE = EDITING | {"성경의 비밀 특별판", "1·2차 의인과 악인 부활"}
CONFIRMED_PLAN = {"1·2차 의인과 악인 부활"}  # 편성_17권.tsv 소스를 쓰되 보드 칩은 확정(2026-12-08 사용자 "이책을 확정으로 넘겨. 보드에서")


def load_plan17():
    if not PLAN.exists():
        return []
    return [tuple(ln.split("\t")[:2]) for ln in PLAN.read_text(encoding="utf-8").splitlines() if ln.strip()]


def plan_books():
    order = []
    for _, book in load_plan17():
        if book not in order:
            order.append(book)
    return order


SKIP = PLAN_OVERRIDE if PLAN.exists() else set()


def norm(s):
    return re.sub(r"[^0-9A-Za-z가-힣]", "", s)


def load_videos():
    rows = []
    for line in VIDEO_MD.read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| \d+ \|", line):
            continue
        f = [x.strip() for x in line.strip().strip("|").split(" | ")]
        rows.append(dict(kind="영상", sid="y:" + f[-1], ref=f[-1], title=" | ".join(f[1:-4]),
                         length=f[-4], date="" if f[-3] == "-" else f[-3], status=f[-2]))
    return rows


def load_recordings():
    rows = []
    for p in sorted((REC / "정리본").glob("*.txt")):
        stem = p.stem
        meta_p = REC / "색인" / f"{stem}.md"
        if not meta_p.exists():
            meta_p = REC / "색인" / f"{stem.split('+')[0]}.md"
        meta = {}
        if meta_p.exists():
            for ln in meta_p.read_text(encoding="utf-8").splitlines()[:12]:
                if ": " in ln:
                    k, v = ln.split(": ", 1)
                    meta[k.strip()] = v.strip()
        rows.append(dict(kind="녹음", sid="r:" + stem, ref=stem, title=meta.get("소제목", stem),
                         length=meta.get("본문", ""), date=meta.get("날짜", ""), status=""))
    return rows


# 제목풀.md는 원문 그대로 두고, 보드에서만 이 칩 셋으로 묶는다(2026-11-02 사용자 지정)
TITLE_GROUPS = ["시리즈몰", "아무거나", "마귀론만"]
TITLE_MERGE = {"시리즈": "아무거나", "절기론만": "아무거나"}
# 시리즈몰 중 아직 책으로 안 낸 것 — 칩 안에서 맨 위로 올리고 아래에 구분선을 긋는다
TITLE_TODO = {"★유일무이한 <하나님의 절기론>", "★유일무이한 <추수때의 메시야관>"}


def load_titles():
    group, out = "", []
    for ln in (ROOT / "_편성/책제목_후보/제목풀.md").read_text(encoding="utf-8").splitlines():
        h = re.match(r"^## \d+\. ([^(]+)", ln)
        if h:
            group = h.group(1).strip()
            group = TITLE_MERGE.get(group, group)
            continue
        m = re.match(r"^(?:- |\d+\. )(.+)$", ln)
        if m and group:
            title = m.group(1).strip()
            out.append(dict(group=group, title=title, todo=title in TITLE_TODO))
    out.sort(key=lambda t: (TITLE_GROUPS.index(t["group"]), not t["todo"]))   # 안 낸 것이 칩 맨 위, 나머지 순서는 그대로
    return out


def load_new_titles():
    """새제목풀.md(손글씨 판독본) — ## 확실 / ## 헷갈림 두 칩으로 나눈다(2026-12-03)."""
    group, out = "", []
    for ln in (ROOT / "_편성/책제목_후보/새제목풀.md").read_text(encoding="utf-8").splitlines():
        h = re.match(r"^## (.+)", ln)
        if h:
            group = h.group(1).strip()
            continue
        m = re.match(r"^- (.+)$", ln)
        if m and group:
            out.append(dict(group=group, title=m.group(1).strip()))
    return out


def load_subtitles():
    group, out = "", []
    for ln in (ROOT / "_편성/책제목_후보/소제목풀.md").read_text(encoding="utf-8").splitlines():
        h = re.match(r"^## \d+\. (.+)", ln)
        if h:
            group = h.group(1).strip()
            continue
        m = re.match(r"^- (.+)$", ln)
        if m and group:
            out.append(dict(group=group, title=m.group(1).strip()))
    return out


def clean(text):
    """표의 '다른 책 재사용'·'중복' 열을 지우고 '미검증' 행·'제외' 절을 뺀다(다른 책 ID가 섞여 들어오는 것 방지)."""
    out, drop, skip = [], [], False
    for ln in text.splitlines():
        if ln.startswith("#"):
            skip = "제외" in ln
        if skip:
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


def book_texts():
    out = {}
    for name, folder in BOOKS:
        if name in TOC_BOOKS or name in SKIP:
            out[name] = ""
            continue
        out[name] = clean("\n".join((ROOT / folder / f).read_text(encoding="utf-8")
                                    for f in SRC_FILES if (ROOT / folder / f).exists()))
    return out


def assign(videos, recs):
    texts = book_texts()
    used = {}  # sid -> {book: 근거}

    def mark(sid, book, why):
        used.setdefault(sid, {}).setdefault(book, why)

    vid_by_ref = {v["ref"]: v for v in videos}
    comp2stem = {}
    for r in recs:
        for c in r["ref"].split("+"):
            comp2stem[c] = r["sid"]

    for name, _ in BOOKS:
        t = texts[name]
        ids = set(re.findall(r"youtu\.be/([A-Za-z0-9_-]{11})", t))
        ids |= set(re.findall(r"영상\s+([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])", t))
        for vid in ids:
            if vid in vid_by_ref:
                mark("y:" + vid, name, "영상ID")
        for ids in re.findall(r"폰녹음\s*((?:[rv]\d{3})(?:\s*\+\s*[rv]\d{3})*)", t):
            for c in re.findall(r"[rv]\d{3}", ids):
                if c in comp2stem:
                    mark(comp2stem[c], name, "녹음번호")

    # 장 원고 프런트매터(source_stt·source_audio)의 영상ID·녹음번호 — 소스목록 표가 없는 책도 잡는다(2026-12-01)
    folder2book = {folder: name for name, folder in BOOKS}
    for name, folder in BOOKS:
        if name in TOC_BOOKS or name in SKIP:
            continue
        for md in sorted((ROOT / folder).glob("**/chapters/[0-9][0-9]_*.md")):
            head = "\n".join(l for l in md.read_text(encoding="utf-8").splitlines()[:25] if l.startswith("source"))
            for c in re.findall(r"\b([rv]\d{3})\b", head):
                if c in comp2stem:
                    mark(comp2stem[c], name, "장원고")
            for vid in re.findall(r"(?<![A-Za-z0-9_-])([A-Za-z0-9_-]{11})(?=\.txt|\.ko|\)|\s|$)", head):
                if vid in vid_by_ref:
                    mark("y:" + vid, name, "장원고")
    if CENSUS.exists():
        for ln in CENSUS.read_text(encoding="utf-8").splitlines()[1:]:
            f = ln.split("\t")
            for path in filter(None, f[5].split(";")):
                folder = path.split("/")[1]
                if folder in folder2book and folder2book[folder] not in SKIP and f[1] in vid_by_ref:
                    mark("y:" + f[1], folder2book[folder], "전수표")
    # 장대조.tsv(책\t영상ID\t장) — 소스목록에 ID가 없는 장을 전사본 6-gram 대조로 찾아 손으로 적은 짝(2026-12-01)
    plan_p = HERE / "장대조.tsv"
    if plan_p.exists():
        for ln in plan_p.read_text(encoding="utf-8").splitlines():
            book, vid, _ = ln.split("\t")
            assert "y:" + vid in {"y:" + v for v in vid_by_ref}, vid
            if book in SKIP:
                continue
            mark("y:" + vid, book, "장대조")
    # 확정 새 목차(새목차_편성중.md)의 코드 — "뺀 것" 절 앞까지만 읽는다
    by_code = {s["code"]: s["sid"] for s in videos + recs}
    for r in recs:
        for c in r["ref"].split("+"):
            by_code.setdefault("R-" + c, r["sid"])
    for book, rel in TOC_BOOKS.items():
        body = (ROOT / rel).read_text(encoding="utf-8").split("## 뺀 것")[0]
        for code in re.findall(r"\b(V\d{3}|R-[rv]\d{3})\b", body):
            assert code in by_code, f"{book}: 코드 {code} 없음"
            mark(by_code[code], book, "새목차")
    # 미정 털기(2026-12-02): 편성후보.tsv(코드\t그룹\t칩) — 그룹 = 편성후보(새 책·증보) | 중복
    planned = {code for code, _ in load_plan17()}
    for code, book in load_plan17():
        assert code in by_code, f"편성_17권: 코드 {code} 없음"
        mark(by_code[code], book, "새편성")
    for code, group, chip in load_cand():
        if code in by_code and not (group in ("편성후보", "편성중") and code in planned):
            mark(by_code[code], chip, group)
    return used


def load_cand():
    p = HERE / "편성후보.tsv"
    if not p.exists():
        return []
    return [tuple(ln.split("\t")[:3]) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]


def cand_groups():
    groups = {}
    planned = {code for code, _ in load_plan17()}
    for code, group, chip in load_cand():
        if group == "편성후보" and code in planned:
            continue
        groups.setdefault(group, [])
        if chip not in groups[group]:
            groups[group].append(chip)
    return {g: groups[g] for g in ("편성후보", "중복") if g in groups}


def load_plan(pool):
    """예정배정.tsv(소스ID\t제목)로 미정 소스를 예정 책에 묶는다. 녹음·영상은 섞지 않고 20편 = 1권."""
    p = HERE / "예정배정.tsv"
    if not p.exists():
        return []
    by_sid = {s["sid"]: s for s in pool}
    groups = {}
    for ln in p.read_text(encoding="utf-8").splitlines():
        sid, title = ln.split("\t")
        if sid not in by_sid:  # EXCLUDE로 뺀 소스
            continue
        groups.setdefault((title, by_sid[sid]["kind"]), []).append(by_sid[sid])
    labels = []
    for (title, kind), rows in sorted(groups.items(), key=lambda g: (g[0][1] != "녹음", -len(g[1]))):
        label = f"{title} · {kind} {max(1, int(len(rows) / 20 + 0.5))}권"
        for s in rows:
            s["plan"] = label
        labels.append(label)
    return labels


def load_confirmed():
    """확정배정.tsv(녹음)·확정배정_영상.tsv(영상) → 종류별 확정 책 목록(책제목·편수). 보드엔 책제목만 보인다."""
    out = {}
    for kind, name in (("녹음", "확정배정.tsv"), ("영상", "확정배정_영상.tsv")):
        p = HERE / name
        order = {}
        if p.exists():
            for ln in p.read_text(encoding="utf-8").splitlines():
                title = ln.split("\t")[1]
                order[title] = order.get(title, 0) + 1
        out[kind] = [dict(title=t, n=n) for t, n in order.items()]
    return out


def add_codes(videos, recs):
    num = {}
    for ln in DONE.read_text(encoding="utf-8").splitlines()[1:]:
        f = ln.split("\t")
        num[f[1]] = int(f[0])
    miss = [v["ref"] for v in videos if v["ref"] not in num]
    assert not miss, f"완료표에 없는 영상 {len(miss)}: {miss[:5]}"
    for v in videos:
        v["code"] = f"V{num[v['ref']]:03d}"
    for r in recs:
        r["code"] = "R-" + r["ref"]


def main():
    videos, recs = load_videos(), load_recordings()
    add_codes(videos, recs)
    videos = [v for v in videos if v["code"] not in EXCLUDE]
    used = assign(videos, recs)
    pool = videos + recs
    for s in pool:
        u = used.get(s["sid"], {})
        s["books"] = list(u.keys())
        s["why"] = "/".join(sorted(set(u.values())))
        s["n"] = len(u)

    cols = ["code", "kind", "sid", "title", "length", "date", "status", "n", "books", "why"]
    with (HERE / "소스풀.tsv").open("w", encoding="utf-8") as f:
        f.write("\t".join(["코드", "종류", "소스ID", "제목", "길이·본문", "날짜", "공개", "횟수", "책", "근거"]) + "\n")
        for s in pool:
            f.write("\t".join(";".join(s[c]) if c == "books" else str(s[c]) for c in cols) + "\n")

    plans = load_plan(pool)
    titles = load_titles()
    assert {t["group"] for t in titles} == set(TITLE_GROUPS), "제목풀 분류가 칩과 다르다"
    cg = cand_groups()
    if PLAN.exists():
        fixed = [b for b, _ in BOOKS if b not in PLAN_OVERRIDE or b in CONFIRMED_PLAN]
        editing = [b for b in plan_books() if b not in CONFIRMED_PLAN]
    else:
        fixed = [b for b, _ in BOOKS if b not in EDITING]
        editing = [b for b, _ in BOOKS if b in EDITING]
    data = dict(books=fixed + editing + [c for v in cg.values() for c in v],
                bookGroups={"확정": fixed, "편성중": editing, **cg}, titleGroups=TITLE_GROUPS, sources=pool, titles=titles, plans=plans, confirmed=load_confirmed(), subtitles=load_subtitles(), newTitles=load_new_titles())
    tp = HERE / "board-template.html"   # 편성 폴더에 고친 사본이 있으면 그것, 없으면 스킬 assets 기본
    tpl = (tp if tp.exists() else Path(__file__).resolve().parents[1] / "assets" / "board-template.html").read_text(encoding="utf-8")
    (HERE / "보드.html").write_text(tpl.replace("/*DATA*/", json.dumps(data, ensure_ascii=False)), encoding="utf-8")

    print(f"소스 {len(pool)} (영상 {len(videos)} · 녹음 {len(recs)}) · 미정 {sum(1 for s in pool if s['n'] == 0)} · 제목풀 {len(titles)}")
    for b in data["books"]:
        print(f"  {b}: {sum(1 for s in pool if b in s['books'])}")


if __name__ == "__main__":
    main()
