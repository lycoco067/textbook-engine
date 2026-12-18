#!/usr/bin/env python3
"""교정·제작 엔진 CLI. 룰은 registry.py 하나, 판정은 기계가 하고 판단 룰은 에이전트 몫으로 따로 표시한다.

  run.py rules [--cat 문구]                 레지스트리 전체(룰 id·출처·분류·방식)
  run.py status <책폴더>                     제작 파이프라인 0~9 단계 상태 + 다음 할 일
  run.py check  <책폴더> [--ch 01,02] [--cat 문구|표기|구조|디자인|교리] [--only P01,S01]
                [--before DIR] [--base DIR] [--pdf PDF] [--json] [--no-report]
                                           룰 전 항목을 장마다 돌려 항목별 건수 표를 낸다(0건=확인함)
  run.py design [<책폴더>] [--pdf PDF]       엔진 CSS·스크립트 계약 + (PDF 누수·띄어쓰기)
  run.py render <책폴더> [--color] [--skip-gate]   block 룰 0건이어야 render_book.sh 실행
  run.py new <책폴더> [--title T]            제작 단계 0: 폴더·book.conf·목차·소스목록 뼈대(기존 파일 안 덮음)
  run.py brief <책폴더> <장> [--mode write|proof]   서브에이전트 브리프(읽을 룰·기계 룰·판단 룰·고정 문장)
  run.py chapter <책폴더> <장>               장 단독 렌더(단계 9) · run.py toc <책폴더> 목차 생성
종료 코드: block 룰이 남았으면 1.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "scripts"))
import designcheck as D  # noqa: E402
import pipeline as P  # noqa: E402
import registry as RG  # noqa: E402
import textcheck as T  # noqa: E402

SKILL = HERE.parent


def book_of(a):
    b = Path(a).resolve()
    if not (b / "chapters").is_dir():
        sys.exit(f"책 폴더가 아니다(chapters/ 없음): {b}")
    return b


def pick_chapters(book, ch):
    fs = P.chapters(book)
    if ch:
        want = set()
        for c in ch.split(","):   # "9-16" 범위도 받는다(2026-12-09: 범위가 0장으로 읽혀 검사가 빈 채로 통과)
            a, _, b = c.strip().partition("-")
            want |= {str(n).zfill(2) for n in range(int(a), int(b or a) + 1)}
        fs = [f for f in fs if f.name[:2] in want]
        if not fs:
            sys.exit(f"--ch {ch}: 맞는 장이 없다")
    return fs


def run_rules(a):
    print("| id | 룰 | 출처 | 분류 | 방식 | 등급 | 단계 |\n|---|---|---|---|---|---|---|")
    for r in RG.RULES:
        if a.cat in (None, r.cat):
            print(f"| {r.id} | {r.name} | {r.src} | {r.cat} | {r.kind} | {r.sev} | {r.phase} |")
    for i, n, s, c, sev, _, _ in RG.EXTERNAL:
        if a.cat in (None, c):
            print(f"| {i} | {n} | {s} | {c} | script | {sev} | 교정 |")
    for i, n, s, c in RG.AGENT:
        if a.cat in (None, c):
            print(f"| {i} | {n} | {s} | {c} | agent | - | 교정 |")
    print(f"\n룰 {len(RG.RULES)} 기계 · {len(RG.EXTERNAL)} 스크립트 · {len(RG.AGENT)} 에이전트 판단")


def run_status(a):
    b = book_of(a.book)
    nxt = None
    print(f"# {b.name}\n| 단계 | 이름 | 게이트 | 상태 | 근거 |\n|---|---|---|---|---|")
    for sid, name, gate, tool, fn in P.STAGES:
        ok, why = fn(b)
        mark = "…" if ok is None else ("✅" if ok else "⬜")
        if ok is False and nxt is None:
            nxt = (sid, name, tool, gate)
        print(f"| {sid} | {name} | {gate or '-'} | {mark} | {why} |")
    if nxt:
        print(f"\n다음: 단계 {nxt[0]} {nxt[1]} → {nxt[2]}" + ("  (게이트: 사용자 확인 후 진행)" if nxt[3] else ""))
    else:
        print("\n모든 단계 산출물 있음. 변경은 단계 9(교정 반영 루프).")


def run_check(a):
    b = book_of(a.book)
    fs = pick_chapters(b, a.ch)
    only = set(a.only.split(",")) if a.only else None
    res = {}  # id -> {"rule":Rule, "by": {ch: [(no,txt)]}, "note": {ch: str}}
    for f in fs:
        lines = T.parse(f)
        ch = f.name[:2]
        for r in RG.RULES:
            if (only and r.id not in only) or (a.cat and r.cat != a.cat):
                continue
            if r.fn == "image_exists":
                hits, note = T.c_image_exists(lines, f)
            else:
                hits, note = r.fn(lines)
            e = res.setdefault(r.id, {"rule": r, "by": {}, "note": {}})
            e["by"][ch] = hits
            if note:
                e["note"][ch] = note
    waive = load_waive(b)
    ext = run_external(b, a, only)
    report, blocks = render_report(b, fs, res, ext, a, waive)
    if a.json:
        print(json.dumps({"book": b.name, "blocks": blocks, "rules": {k: {c: len(v) for c, v in e["by"].items()} for k, e in res.items()}}, ensure_ascii=False))
    else:
        print(report)
    if not a.no_report:
        out = b / "_edit" / "engine_report.md"
        out.parent.mkdir(exist_ok=True)
        out.write_text(report, encoding="utf-8")
    if a.pdf:
        run_design(argparse.Namespace(book=str(b), pdf=a.pdf))
    sys.exit(1 if blocks else 0)


def run_external(b, a, only):
    out = {}
    for i, n, s, c, sev, script, need in RG.EXTERNAL:
        if (only and i not in only) or (a.cat and c != a.cat):
            continue
        sp = SKILL / script
        if need == "chapters":
            cmd = ["python3", str(sp), str(b / "chapters")]
        elif need == "before" and a.before:
            cmd = ["python3", str(sp), a.before, str(b / "chapters")]
        elif need == "base" and a.base:
            cmd = ["python3", str(sp), a.base, str(b / "chapters")]
        else:
            out[i] = (n, sev, None, f"--{need} 필요(건너뜀)")
            continue
        r = subprocess.run(cmd, capture_output=True, text=True)
        tail = (r.stdout.strip().splitlines() or [""])[-1]
        out[i] = (n, sev, r.returncode, tail)
    return out


def load_waive(b):
    """책별 면제: <책>/_edit/engine.json {"waive": {"P11": "사유(날짜·사용자 말)"}}. 면제는 사유 필수, 보고에 그대로 남는다."""
    p = b / "_edit" / "engine.json"
    return json.loads(p.read_text(encoding="utf-8")).get("waive", {}) if p.exists() else {}


def render_report(b, fs, res, ext, a, waive=None):
    waive = waive or {}
    L = [f"# 교정 엔진 보고 — {b.name} ({len(fs)}장)\n", "| id | 룰 | 방식 | 등급 | 합계 | 걸린 장(건수) | 판정 |", "|---|---|---|---|---|---|---|"]
    blocks = 0
    for rid, e in res.items():
        r = e["rule"]
        tot = sum(len(v) for v in e["by"].values())
        where = " ".join(f"{c}:{len(v)}" for c, v in e["by"].items() if v)
        if rid in waive and tot:
            v = "면제: " + waive[rid][:40]
            L.append(f"| {rid} | {r.name} | {r.kind} | {r.sev} | {tot} | {where[:90] or '-'} | {v} |")
            continue
        if r.kind == "heur":
            v = "후보 " + str(tot) if tot else "0건(확인함)"
        else:
            v = "❌" if (tot and r.sev == "block") else ("⚠️" if tot else "0건(확인함)")
        if tot and r.sev == "block" and r.kind == "auto":
            blocks += 1
        L.append(f"| {rid} | {r.name} | {r.kind} | {r.sev} | {tot} | {where[:90] or '-'} | {v} |")
    for i, (n, sev, rc, tail) in ext.items():
        if rc is None:
            L.append(f"| {i} | {n} | script | {sev} | - | - | {tail} |")
        else:
            if rc and sev == "block":
                blocks += 1
            L.append(f"| {i} | {n} | script | {sev} | {'❌' if rc else '0'} | {tail[:60]} | {'❌' if rc else '0건(확인함)'} |")
    ag = [x for x in RG.AGENT if a.cat in (None, x[3])] if not a.only else []
    if ag:
        L.append("\n## 에이전트 판단 룰 (기계 검사 없음 — 장 보고에 항목별 \"적용/0건(확인함)\" 필수)\n")
        L += [f"- {i} {n} — {s}" for i, n, s, c in ag]
    pr = [(rid, e) for rid, e in res.items() if e["rule"].id in ("P02", "S08") and any(e["by"].values())]
    L.append(f"\n**block 걸린 룰 {blocks}개**" + ("" if blocks else " — 렌더 가능"))
    first = []
    for rid, e in res.items():
        for c, v in e["by"].items():
            for no, t in v[:2]:
                first.append(f"{rid} {c}장:{no} {t}")
    if first and not a.json:
        L.append("\n## 샘플(룰마다 장당 최대 2줄, 앞 40줄)\n")
        L += [f"- {x}" for x in first[:40]]
    return "\n".join(L), blocks


def run_design(a):
    print("\n## 디자인 계약\n| 항목 | 출처 | 판정 |\n|---|---|---|")
    bad = 0
    rows = D.check_css() + D.check_scripts() + (D.check_bookconf(Path(a.book)) + D.check_assets(a.book) if getattr(a, "book", None) else [])
    for name, src, ok, where in rows:
        bad += not ok
        print(f"| {name} | {src} | {'✅' if ok else '❌ ' + where} |")
    if getattr(a, "pdf", None):
        print("\n## PDF 실측\n| 항목 | 출처 | 건수 | 상세 |\n|---|---|---|---|")
        for name, src, n, det in D.check_pdf(a.pdf, load_waive(Path(a.book)) if getattr(a, "book", None) else None):
            if name == "__gaps__":
                if det and getattr(a, "book", None):
                    gp = Path(a.book) / "_edit" / "gap_report.md"
                    gp.parent.mkdir(exist_ok=True)
                    gp.write_text("# 띄어쓰기 벌어짐 (쪽 · pt · 줄 앞 · 다음 줄로 밀린 덩어리)\n\n| 쪽 | pt | 줄 | 밀린 덩어리 |\n|---|---|---|---|\n" + "\n".join(f"| {p} | {t} | {x} | {c} |" for p, t, x, c in det) + "\n", encoding="utf-8")
                    print(f"\n벌어진 줄 목록 → {gp}")
                continue
            bad += n > 0 and name != "쪽수"
            print(f"| {name} | {src} | {n} | {'; '.join(map(str, det))[:80]} |")
    print(f"\n디자인 계약 위반 {bad}건")
    return bad


def run_render(a):
    b = book_of(a.book)
    if not a.skip_gate:
        chk = argparse.Namespace(book=str(b), ch=None, cat=None, only=None, before=None, base=None, pdf=None, json=False, no_report=False)
        try:
            run_check(chk)
        except SystemExit as e:
            if e.code:
                sys.exit("block 룰이 남아 렌더 중단 (_edit/engine_report.md). 사용자가 명시했을 때만 --skip-gate")
    au = __import__("pathlib").Path(__file__).resolve().parents[2] / "textbook-audit/scripts/audit.py"
    if au.exists():   # 룰 이중 검증 도장(2026-12-08): 없거나 낡았으면 알린다
        r = subprocess.run([sys.executable, str(au), "status", str(b)], capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip())
    cmd = ["bash", str(P.ENGINE / "scripts/render_book.sh")] + (["color"] if a.color else [])
    env = {**__import__("os").environ, "BOOK_ROOT": str(b)}
    env["SKIP_GATE"] = "1"  # 엔진 관문(면제 반영)을 통과했거나 사용자가 우회를 명시했다. 옛 proof_gate 는 면제를 몰라 중복 차단한다
    sys.exit(subprocess.run(cmd, env=env).returncode)


def run_new(a):
    """새 책 뼈대(단계 0): 폴더·book.conf·목차·소스목록 틀. 이미 있는 파일은 덮지 않는다."""
    b = Path(a.book).resolve()
    for d in ("chapters", "assets", "_edit", "txt", "md"):
        (b / d).mkdir(parents=True, exist_ok=True)
    conf = b / "book.conf"
    if not conf.exists():
        src = (P.ENGINE / "scripts/book.conf.example").read_text(encoding="utf-8")
        src = src.replace('BOOK_TITLE="마귀론"', f'BOOK_TITLE="{a.title or b.name}"').replace('OUT_PDF="마귀론_교재_표지포함_통합.pdf"', f'OUT_PDF="{a.title or b.name}_교재_표지포함_통합.pdf"')
        src = src.replace('BW_GAP_FIX=""', 'BW_GAP_FIX="1"') if 'BW_GAP_FIX=""' in src else src + '\nBW_GAP_FIX="1"\n'
        conf.write_text(src, encoding="utf-8")
    for name, body in (("목차.md", (P.ENGINE / "assets/toc.sample.md").read_text(encoding="utf-8") if (P.ENGINE / "assets/toc.sample.md").exists() else "| 번호 | 제목 |\n|---|---|\n"),
                       ("00_소스목록.md", f"# {a.title or b.name} 소스 목록\n\n(🚦1 사용자 확인 전)\n")):
        if not (b / name).exists():
            (b / name).write_text(body, encoding="utf-8")
    print(f"뼈대 생성: {b}\n다음: book.conf 값 채우기 → run.py status {a.book}")


def run_brief(a):
    """집필·교정 서브에이전트 브리프: 읽을 룰 파일, 집필 단계에 걸리는 기계 룰, 보고 양식. 장 보고에 그대로 붙여 쓴다."""
    ph = "집필" if a.mode == "write" else "교정"
    print(f"# 장 {a.ch} {('집필' if a.mode == 'write' else '교정')} 브리프 — {Path(a.book).name}\n")
    print("## 먼저 읽을 것 (전부)\n- rules/00_INDEX.md 가 가리키는 파일 전부 (10·12·15·16·20·30·35·40·41·50·60·70)\n- 책의 doctrine.md · glossary.md · .claude/skills/textbook-dict/assets/core-claims/feast-order.md\n")
    print("## 지킬 기계 룰 (끝나면 `run.py check <책> --ch %s` 가 block 0건)\n" % a.ch)
    for r in RG.RULES:
        if ph in r.phase:
            print(f"- {r.id} [{r.sev}] {r.name} — {r.src}")
    print("\n## 판단 룰 (보고에 항목별 `적용 N건 / 0건(확인함)`)\n")
    for i, n, s, c in RG.AGENT:
        print(f"- {i} {n} — {s}")
    print("\n## 고정 문장 (그대로 프롬프트에)\n- 판단하지 말고 전 항목을 돌린다. '이미 정돈됨·멱등·해당 없을 것 같다'로 건너뛰지 않는다.\n- raw_material(녹취)에 없는 메타 narrative·시리즈 약속·일화 추가 금지. 교리·성구·굵은 핵심어는 한 글자도 바꾸지 않는다.\n- 동시 에이전트 최대 3. 확인 필요는 고치지 말고 보고한다.")


def run_correct(a):
    """자동 교정. 기본은 미리보기, --apply 로 쓴다. 쓰기 전 백업, 쓴 뒤 보존가드(실패 시 되돌림), 전/후 건수."""
    import correct as C
    b = book_of(a.book)
    fs = pick_chapters(b, a.ch)
    only = set(a.only.split(",")) if a.only else None
    waive = load_waive(b)
    ids = {x[0] for x in C.TEXT_FIXERS}
    skip = (set(waive) & ids)
    only = (only or ids) - skip if (only or skip) else None
    summary, changed = C.run_text(b, fs, only, a.aggressive)
    print(f"# correct — {b.name} ({len(fs)}장) {'적용' if a.apply else '미리보기'}{' · aggressive' if a.aggressive else ''}")
    if skip:
        print(f"면제로 건너뜀: {', '.join(sorted(skip))}")
    print("| id | 고침 | 건수 |\n|---|---|---|")
    for rid, (name, n) in sorted(summary.items()):
        print(f"| {rid} | {name} | {n} |")
    if not summary:
        print("| - | 고칠 것 없음(0건 확인함) | 0 |")
    import difflib
    shown = 0
    for f, new in changed.items():
        old = f.read_text(encoding="utf-8").split("\n")
        for d in difflib.unified_diff(old, new.split("\n"), lineterm="", n=0):
            if d.startswith(("---", "+++", "@@")) or shown >= 12:
                continue
            print(f"  {f.name[:2]}장 {d[:90]}")
            shown += 1
    msgs = C.run_design(b, a.apply) if not a.no_design else []
    for m in msgs:
        print("디자인:", m)
    if not a.apply:
        return
    bak = C.apply_changes(b, changed) if changed else None
    if bak:
        base = bak
        if "P11" in summary:  # 범위 기호 정규화는 표기 변경이라 보존가드 기준선도 같게 맞춘다
            base = bak.parent / (bak.name + "_guardbase")
            base.mkdir(exist_ok=True)
            for f in bak.glob("*.md"):
                base.joinpath(f.name).write_text(re.sub(r"(\d+:\d+)-(\d+)", r"\1~\2", re.sub(r"(\d+장 \d+)-(\d+절)", r"\1~\2", f.read_text(encoding="utf-8"))), encoding="utf-8")
        r = subprocess.run(["python3", str(SKILL / "scripts/preserve_guard.py"), str(base), str(b / "chapters")], capture_output=True, text=True)
        tail = (r.stdout.strip().splitlines() or [""])[-3:]
        if r.returncode:
            C.revert(changed, bak)
            print("보존가드 실패 → 되돌림:", " / ".join(tail))
            sys.exit(1)
        print(f"백업 {bak.name} · 보존가드 통과")
    chk = argparse.Namespace(book=str(b), ch=a.ch, cat=None, only=",".join(sorted(only)) if only else None, before=None, base=None, pdf=None, json=False, no_report=True)
    try:
        run_check(chk)
    except SystemExit:
        pass


def counts_for(b, ch):
    """장 하나의 기계 룰 건수 {id: n}."""
    f = next(f for f in P.chapters(b) if f.name[:2] == ch.zfill(2))
    L = T.parse(f)
    out = {}
    for r in RG.RULES:
        out[r.id] = len(T.c_image_exists(L, f)[0] if r.fn == "image_exists" else r.fn(L)[0])
    return out


def run_report_template(a):
    """장 보고 양식: 기계 룰 건수는 채워 넣고, 판단 룰은 근거 후보 건수와 함께 비워 둔다."""
    import agent_rules as AR
    b = book_of(a.book)
    c = counts_for(b, a.ch)
    L = [f"# 장 {a.ch.zfill(2)} 보고 — {b.name}", "", "## 기계 룰 (엔진이 채움)"]
    L += [f"- {r.id} {r.name}: {c[r.id]}건" for r in RG.RULES]
    L += ["", "## 판단 룰 (에이전트가 채움: `적용 N건` 또는 `0건(확인함)` + 위치)"]
    for k, v in AR.SPEC.items():
        hint = ", ".join(f"{h}={c[h]}" for h in v["hint"] if h in c) or "근거 후보 없음(원고를 직접 훑는다)"
        L += [f"- {k} {v['name']} [{v['src']}] 후보: {hint}", f"  - 찾는 것: {v['find']}", f"  - 고치는 법: {v['fix']}", f"  - 지킬 선: {v['keep']}", f"  - 보고: {v['report']}", f"  - 결과: "]
    print("\n".join(L))


def run_verify_report(a):
    """보고 파일에 모든 판단 룰 id 가 있고 결과가 `N건` 또는 `0건(확인함)` 인지, 기계 룰 건수가 현재 원고와 같은지 검사."""
    import agent_rules as AR
    t = Path(a.file).read_text(encoding="utf-8")
    bad = []
    for k, v in AR.SPEC.items():
        m = re.search(rf"^- {k} .*?\n(?:  - .*\n)*?  - 결과:(.*)$", t, re.M)
        if not m:
            bad.append(f"{k} 항목 없음")
        elif not re.search(r"\d+\s*건|0건\(확인함\)|해당 없음\(이유", m.group(1)):
            bad.append(f"{k} 결과 비어 있음(`N건`·`0건(확인함)`)")
    ch = re.search(r"# 장 (\d+) 보고 — (.+)", t)
    if ch:
        b = Path(a.book).resolve() if a.book else None
        if b:
            c = counts_for(b, ch.group(1))
            for r in RG.RULES:
                m = re.search(rf"^- {r.id} .*?: (\d+)건", t, re.M)
                if m and int(m.group(1)) != c[r.id] and r.sev == "block":
                    bad.append(f"{r.id} 보고 {m.group(1)}건 ≠ 현재 {c[r.id]}건(고친 뒤 보고를 다시 뽑는다)")
    print("보고 검사:", "통과" if not bad else f"미완료 {len(bad)}건")
    for x in bad:
        print(" -", x)
    sys.exit(1 if bad else 0)


def run_chapter(a):
    env = {**__import__("os").environ, "BOOK_ROOT": str(book_of(a.book))}
    sys.exit(subprocess.run(["bash", str(P.ENGINE / "scripts/render_chapter.sh"), a.ch], env=env).returncode)


def run_toc(a):
    env = {**__import__("os").environ, "BOOK_ROOT": str(book_of(a.book))}
    sys.exit(subprocess.run(["python3", str(P.ENGINE / "scripts/make_toc.py")], env=env).returncode)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("rules"); s.add_argument("--cat"); s.set_defaults(f=run_rules)
    s = sp.add_parser("status"); s.add_argument("book"); s.set_defaults(f=run_status)
    s = sp.add_parser("check"); s.add_argument("book")
    for k in ("--ch", "--cat", "--only", "--before", "--base", "--pdf"):
        s.add_argument(k)
    s.add_argument("--json", action="store_true"); s.add_argument("--no-report", action="store_true"); s.set_defaults(f=run_check)
    s = sp.add_parser("design"); s.add_argument("book", nargs="?"); s.add_argument("--pdf"); s.set_defaults(f=lambda a: sys.exit(1 if run_design(a) else 0))
    s = sp.add_parser("render"); s.add_argument("book"); s.add_argument("--color", action="store_true"); s.add_argument("--skip-gate", action="store_true"); s.set_defaults(f=run_render)
    s = sp.add_parser("new"); s.add_argument("book"); s.add_argument("--title"); s.set_defaults(f=run_new)
    s = sp.add_parser("brief"); s.add_argument("book"); s.add_argument("ch"); s.add_argument("--mode", choices=["write", "proof"], default="write"); s.set_defaults(f=run_brief)
    s = sp.add_parser("chapter"); s.add_argument("book"); s.add_argument("ch"); s.set_defaults(f=run_chapter)
    s = sp.add_parser("correct"); s.add_argument("book")
    for k in ("--ch", "--only"):
        s.add_argument(k)
    for k in ("--apply", "--aggressive", "--no-design"):
        s.add_argument(k, action="store_true")
    s.set_defaults(f=run_correct)
    s = sp.add_parser("report-template"); s.add_argument("book"); s.add_argument("ch"); s.set_defaults(f=run_report_template)
    s = sp.add_parser("verify-report"); s.add_argument("file"); s.add_argument("--book"); s.set_defaults(f=run_verify_report)
    s = sp.add_parser("toc"); s.add_argument("book"); s.set_defaults(f=run_toc)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
