#!/usr/bin/env python3
"""룰 이중 검증(2026-12-08): 교정·집필이 끝난 책이 룰을 빠짐없이 지켰는지 두 번 독립으로 본다.

  audit.py checklist <책>   검증 항목표 _edit/룰감사/checklist.md (판단 룰 A01~ + 최근 바뀐 룰 줄 + 룰 파일별 확인)
  audit.py pass1 <책> [--ch 19,20]   1차 = 기계: 엔진 check(block 0) + selftest → _edit/룰감사/pass1.md (--ch = 사용자가 지명한 장만)
  audit.py merge <책>       2차 보고(_edit/룰감사/pass2_*.md): 1판은 항목표 전부, 2판부터 확인판. 두 판이 같은 결론인 위반만 확정 → merge.md
  audit.py stamp <책>       1차 block 0 + 2차 빠짐 0 + 남은 위반 0 일 때만 도장(stamp.json, 원고 해시·룰 버전)
  audit.py status <책>      도장 뒤 원고가 바뀌었는지(이어서 돌려야 하는지) 보여 준다. 바뀌었으면 exit 1
"""
import hashlib, json, re, subprocess, sys, datetime
from pathlib import Path

LMS = Path(__file__).resolve().parents[4]
TE = LMS / ".claude/skills/textbook-edit"
RULES = LMS / ".claude/skills/textbook-rules/rules"
RECENT_DAYS = 30


def book(p):
    b = Path(p)
    b = b if b.is_absolute() else (LMS / "claudedocs" / p if not b.exists() else b.resolve())
    if not (b / "chapters").is_dir():
        sys.exit(f"책 폴더가 아니다: {b}")
    return b


def adir(b):
    d = b / "_edit/룰감사"
    d.mkdir(parents=True, exist_ok=True)
    return d


def chapters(b):
    return sorted(p for p in (b / "chapters").glob("[0-9][0-9]_*.md"))


def rule_version():
    m = re.search(r"현재 룰 버전: \*\*(v[\d.]+)\*\*", (RULES / "CHANGELOG.md").read_text(encoding="utf-8"))
    return m.group(1) if m else "?"


def items():
    """검증 항목: (id, 출처, 내용). A = 판단 룰(엔진 agent_rules), N = 최근 룰 줄, F = 룰 파일 전체 훑기."""
    out = []
    sys.path.insert(0, str(TE / "engine"))
    import agent_rules
    for k, v in agent_rules.SPEC.items():
        out.append((k, v["src"], f'{v["name"]} — 찾을 것: {v["find"]}'))
    cut = datetime.date.today() - datetime.timedelta(days=RECENT_DAYS)
    n = 0
    for f in sorted(RULES.glob("[0-9][0-9]_*.md")):
        for i, l in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            ds = re.findall(r"20\d\d-\d\d-\d\d", l)
            if not ds or not l.strip() or l.startswith("|"):
                continue
            try:
                d = max(datetime.date.fromisoformat(x) for x in ds)
            except ValueError:
                continue
            if d >= cut and (l.lstrip().startswith(("- ", "**", "## ")) or l.startswith("  - ")):
                n += 1
                txt = re.sub(r"\s+", " ", re.sub(r"[*`]", "", l)).strip()[:160]
                out.append((f"N{n:02d}", f"{f.stem}:{i}", txt))
    for f in sorted(RULES.glob("[0-9][0-9]_*.md")):
        out.append((f"F{f.stem[:2]}", f.stem, f"룰 파일 전체를 훑어 위 항목에 없는 룰도 어긴 곳이 없는지"))
    return out


def cmd_checklist(b):
    it = items()
    L = [f"# 룰 이중 검증 항목표 · {b.name} · 룰 {rule_version()} · {datetime.date.today()}", "",
         "2차 검증 에이전트는 항목마다 한 줄씩 채운다. 결과 칸 = `0건(확인함)` | `고침 N` | `위반 N` | `해당없음`. 근거 칸 = `장:줄` 또는 이유.",
         "", "| 항목 | 출처 | 내용 |", "|---|---|---|"]
    L += [f"| {i} | {s} | {t.replace('|', '/')} |" for i, s, t in it]
    p = adir(b) / "checklist.md"
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"항목 {len(it)}개 → {p}")


def cmd_pass1(b, ch=None):
    run = TE / "engine/run.py"
    r = subprocess.run([sys.executable, str(run), "check", str(b), "--json"] + (["--ch", ch] if ch else []), capture_output=True, text=True)
    js = None
    for line in r.stdout.splitlines()[::-1]:
        if line.startswith("{"):
            js = json.loads(line); break
    st = subprocess.run([sys.executable, str(TE / "engine/selftest.py")], capture_output=True, text=True)
    blocks = (js or {}).get("blocks", "?")
    L = [f"# 1차(기계) · {b.name} · {datetime.datetime.now():%Y-%m-%d %H:%M} · 룰 {rule_version()}", "",
         f"- 엔진 check block: **{blocks}** (0이어야 통과, 상세 `_edit/engine_report.md`)",
         f"- 엔진 selftest: {st.stdout.strip().splitlines()[-1] if st.stdout.strip() else st.stderr.strip()[-200:]}"]
    warn = []
    for k, v in ((js or {}).get("rules") or {}).items():
        tot = sum(v.values())
        if tot:
            warn.append(f"  - {k}: {tot}건 ({', '.join(f'{c}:{n}' for c, n in v.items() if n)})")
    L += ["- 건수 있는 룰(경고·후보 포함, 2차에서 하나씩 판정):"] + (warn or ["  - 없음"])
    (adir(b) / "pass1.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    sys.exit(0 if blocks == 0 else 1)


ROW = re.compile(r"^\|\s*([AFN]\d{2,3})\s*\|\s*([^|]*)\|\s*([^|]*)\|")


def rounds(b):
    """2차 라운드: pass2_<범위>.md = 1판(항목표 전부), pass2_r2_<범위>.md = 2판(확인판) … 범위마다 모든 판을 라운드 순서로 돌려준다.
    범위 이름은 라운드가 바뀌어도 같게 쓴다(예: 19-19)."""
    out = {}
    for p in sorted(adir(b).glob("pass2_*.md")):
        m = re.match(r"pass2_(?:r(\d+)_)?(.+)\.md$", p.name)
        out.setdefault(m.group(2), []).append((int(m.group(1) or 1), p))
    return {t: sorted(v, key=lambda x: x[0]) for t, v in out.items()}


def read_rows(p):
    got = {}
    for l in p.read_text(encoding="utf-8").splitlines():
        m = ROW.match(l)
        if m:
            got[m.group(1)] = (m.group(2).strip(), m.group(3).strip())
    return got


def is_viol(res):
    return res.startswith("위반") and not res.startswith("위반 0")


def cmd_merge(b):
    """수렴 규칙(2026-12-18): 1판만 항목표 전부를 본다. 2판부터는 확인판 — 지난 판의 위반 행과 이번에 고친 줄에 걸리는 항목만 다시 본다.
    항목마다 가장 최근 판정이 위반이 아니면 풀린다. 위반이면 바로 앞 판정도 위반일 때 「확정」(고친다), 아니면 「미확정」(다음 확인판에서
    그 행만 한 번 더 본다. 두 판이 같은 결론일 때만 위반으로 남는다). 시험 책에서 판마다 새 검토자가 새 위반을 1~3건씩 찾아
    6판을 돌아도 끝나지 않은 일 때문에 바꿨다."""
    need = [i for i, _, _ in items()]
    rs = rounds(b)
    if not rs:
        sys.exit("2차 보고가 없다(_edit/룰감사/pass2_*.md). 독립 에이전트로 2차를 먼저 돌린다.")
    rnd = max(r for v in rs.values() for r, _ in v)
    miss, bad, sure, unsure = [], [], [], []
    def span(name):   # 보고 범위(…_NN-MM)의 장. 범위가 없으면 책 전체
        m = re.search(r"(\d+)-(\d+)$", name)
        chs = [p for p in chapters(b) if not m or int(m.group(1)) <= int(p.name[:2]) <= int(m.group(2))]
        return chs or chapters(b)
    for tag, reps in rs.items():
        last = reps[-1][1]
        if any(p.stat().st_mtime > last.stat().st_mtime for p in span(tag)):   # 마지막 판 뒤에 원고가 바뀜
            bad.append(f"원고가 {last.name} 뒤에 바뀜 → 확인판 pass2_r{reps[-1][0] + 1}_{tag}.md (위반 행 + 고친 줄에 걸리는 항목만)")
        first = read_rows(reps[0][1])
        miss += [f"{reps[0][1].name}:{i}" for i in need if i not in first]   # 1판은 항목표 전부
        hist = {}
        for _, r in reps:
            for i, (res, ev) in read_rows(r).items():
                if not re.match(r"^(0건\(확인함\)|고침 \d+|위반 \d+|해당없음)$", res):
                    bad.append(f"{r.name}:{i} 결과 칸 형식 「{res}」")
                if res == "해당없음" and not re.match(r"^(사용자 결정|보고만|룰 원문)", ev):
                    bad.append(f"{r.name}:{i} 해당없음 근거는 「사용자 결정: / 보고만: / 룰 원문:」으로 시작해야 한다")
                hist.setdefault(i, []).append((r.name, res, ev))
        for i, h in hist.items():
            name, res, ev = h[-1]
            if not is_viol(res):
                continue
            (sure if len(h) > 1 and is_viol(h[-2][1]) else unsure).append(f"{name}:{i} {res} · {ev}")
    L = [f"# 2차 합치기 · {b.name} · 라운드 {rnd} · 범위 {len(rs)}개 · 항목 {len(need)}개", "",
         f"- 빠진 항목: {len(miss)}", *[f"  - {x}" for x in miss[:80]],
         f"- 형식 어긋남: {len(bad)}", *[f"  - {x}" for x in bad[:40]],
         f"- 남은 위반: {len(sure) + len(unsure)}",
         f"  - 확정(두 판이 위반, 고친다): {len(sure)}", *[f"    - {x}" for x in sure],
         f"  - 미확정(한 판만 위반, 다음 확인판에서 그 행만 다시): {len(unsure)}", *[f"    - {x}" for x in unsure]]
    (adir(b) / "merge.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    sys.exit(0 if not (miss or bad or sure or unsure) else 1)


def digest(b):
    return {p.name: hashlib.sha1(p.read_bytes()).hexdigest()[:12] for p in chapters(b)}


def cmd_stamp(b):
    d = adir(b)
    p1 = (d / "pass1.md").read_text(encoding="utf-8") if (d / "pass1.md").exists() else ""
    mg = (d / "merge.md").read_text(encoding="utf-8") if (d / "merge.md").exists() else ""
    if "block: **0**" not in p1:
        sys.exit("1차(기계) block 0 이 아니다 → pass1 부터")
    if not mg or "빠진 항목: 0" not in mg or "형식 어긋남: 0" not in mg or "남은 위반: 0" not in mg:
        sys.exit("2차 합치기가 통과하지 않았다 → 위반을 고치고 그 장만 2차를 다시 돌린 뒤 merge")
    st = {"book": b.name, "rule_version": rule_version(), "at": f"{datetime.datetime.now():%Y-%m-%d %H:%M}", "chapters": digest(b)}
    (d / "stamp.json").write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    subprocess.run([sys.executable, str(TE / "scripts/rule_version.py"), "stamp", str(b), "룰 이중 검증 통과(textbook-audit)"])
    print(f"✅ 도장 · 룰 {st['rule_version']} · 장 {len(st['chapters'])}")


def cmd_status(b):
    s = adir(b) / "stamp.json"
    if not s.exists():
        print(f"❌ {b.name}: 룰 이중 검증 도장 없음 → textbook-audit 를 이어서 돌린다"); sys.exit(1)
    st = json.loads(s.read_text(encoding="utf-8"))
    now = digest(b)
    ch = sorted(k for k in set(now) | set(st["chapters"]) if now.get(k) != st["chapters"].get(k))
    rv = rule_version()
    if ch or rv != st["rule_version"]:
        print(f"❌ {b.name}: 도장({st['at']}, 룰 {st['rule_version']}) 뒤 바뀜 — 장 {len(nums := sorted({c[:2] for c in ch}))}개{': ' + ', '.join(nums) if nums else ''}"
              f"{'' if rv == st['rule_version'] else f' · 룰 {rv}로 올라감'} → 바뀐 장만 이어서 검증")
        sys.exit(1)
    print(f"✅ {b.name}: 도장 유효({st['at']}, 룰 {rv})")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    ch = sys.argv[sys.argv.index("--ch") + 1] if "--ch" in sys.argv else None
    if ch and sys.argv[1] != "pass1":
        sys.exit("--ch 는 pass1 에만 쓴다(2차는 한 장씩 pass2_NN-NN.md 로 낸다)")
    cmd = {"checklist": cmd_checklist, "pass1": cmd_pass1, "merge": cmd_merge, "stamp": cmd_stamp, "status": cmd_status}[sys.argv[1]]
    cmd(book(sys.argv[2]), ch) if sys.argv[1] == "pass1" else cmd(book(sys.argv[2]))
