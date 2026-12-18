# 교재 엔진 (교정 + 제작)

룰은 `rules/*.md`(사람이 읽는 정본), 실행은 이 폴더(기계가 읽는 정본). 구조는 jennie-x-engine(CLAUDE.md RULE 1·2 + voice-check 금지 목록 + learnings)을 따른다.

## RULE 1: 쓰거나 고치기 전에
`rules/00_INDEX.md`를 읽고, 책 폴더에서 `python3 .claude/skills/textbook-edit/engine/run.py status <책>`로 단계 상태를 본다. 교정·집필을 마친 뒤 `run.py check <책>`를 돌려 보여 주기 전에 block 0건을 만든다.

## RULE 2: 고친 것은 모두 룰이 된다
사용자가 고치라고 한 것은 같은 날 ① 해당 `rules/*.md`에 합치고(날짜·사용자 말·사례) ② 기계로 잡을 수 있으면 `registry.py`에 룰 한 줄 + `textcheck*.py` 검사 + `fixtures.py`에 (어긴 글, 깨끗한 글) 한 쌍 ③ `scripts/rule_version.py bump`. 책 하나만의 예외는 `<책>/_edit/engine.json`의 `waive`(사유 필수)에 둔다. 사용자가 말하지 않아도 매번 한다: 프로젝트 `CLAUDE.md`(견본 `templates/CLAUDE.md`)에 이 룰을 두고, 정지 훅 `textbook-rules/assets/hooks/rule_stop_guard.py`가 원고만 바뀐 턴을 막고, 손으로 고친 원고는 `textbook-learn-edits`가 쌍을 뽑아 확인받는다.

## 명령
| 명령 | 하는 일 |
|---|---|
| `run.py rules [--cat 문구]` | 룰 전체 목록: 기계 64(30 저자 패턴·40 문체 원칙 1~12·35·50·60 포함) + 스크립트 3 + 에이전트 판단 18 |
| `run.py status <책>` | 제작 단계 0~9와 게이트 🚦1~3 상태, 다음 할 일 |
| `run.py check <책> [--ch 01,02] [--cat ..] [--only P01] [--before D] [--base D] [--pdf P]` | 룰 전 항목을 장마다 돌려 항목별 건수(0건=확인함), `_edit/engine_report.md` 기록 |
| `run.py design [<책>] [--pdf P]` | 엔진 CSS·렌더 스크립트 계약 + PDF 누수·띄어쓰기 실측 |
| `run.py render <책> [--color] [--skip-gate]` | block 룰 0건이어야 `render_book.sh` 실행 |
| `run.py new <책> [--title]` | 제작 단계 0: 폴더·book.conf(BW_GAP_FIX=1)·목차·소스목록 뼈대 |
| `run.py brief <책> <장> [--mode write\|proof]` | 서브에이전트 브리프(읽을 룰·단계별 기계 룰·판단 룰·고정 문장) |
| `run.py chapter <책> <장>` · `toc <책>` | 장 단독 렌더(단계 9) · 목차 생성 |
| `selftest.py` | 어긴 장이 걸리고 깨끗한 장이 안 걸리는지 시험 (검사 고친 뒤 필수) |

## 룰 방식
- **auto**: 기계 확정. **heur**: 후보만 뽑음(판정은 에이전트). **script**: 기존 가드 호출(교리·보존·글자 불변). **agent**: 판단 룰, 장 보고에 항목별 "적용/0건(확인함)".
- 등급 block은 렌더 관문에 걸린다. 면제는 `engine.json`에만.

## 제작 파이프라인 (textbook-maker 단계 0~9)
0 뼈대 → 1 목록(🚦1) → 2 원고 → 3 목차(🚦2) → 4 집필 → 5 장별 마감 → 6 교정 → 7 렌더·실측 → 8 중복(🚦3) → 9 반영 루프. 정의는 `pipeline.py`, 상태는 파일로만 판정한다.

## 파일
`registry.py` 룰표 · `textcheck.py` 문구·구조 검사 · `designcheck.py` 디자인 계약·PDF · `pipeline.py` 제작 단계 · `run.py` CLI · `fixtures.py` 룰마다 (어긴 글, 깨끗한 글) 한 쌍 · `selftest.py` 시험(시험 없는 룰이 있으면 실패). 렌더 엔진 본체는 `.claude/skills/textbook-render/`(변경 기록 `references/engine_layout.md`).
