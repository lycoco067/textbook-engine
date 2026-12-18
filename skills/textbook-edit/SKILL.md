---
name: textbook-edit
description: 이미 만든(출간한) 원자료(강의·인터뷰·녹음 등) 녹취 기반 교재를 출판사 편집 방식으로 교정 본다. 맥락이 꼬이고 중구난방인 원고를 통독 → 역개요(단락당 한 줄) → 단락 재배치(같은 주제 모으기·결론 먼저·되돌아간 말 정리) → 흐름 편집(아는 말 앞·새 말 뒤, 단락 첫 문장=주제, 핵심 문장 독립, 문장 끝 강조, 구어 삭제·치환·삽입) 순으로 끝까지 자동으로 고치고, 핵심 주장·인용·핵심어는 한 글자도 안 바꾼다. 저자가 손교정에서 반복한 특징(빠진 주어 채우기·때 명시·근거 출처 괄호·고정 표기)을 기본으로 반영한다. 끝나면 PDF를 다시 뽑고 교정 전/후를 형광펜으로 칠한 비교샷 10장을 만든다. 저자가 인쇄본에 펜으로 고쳐 사진(카톡)으로 보내면 판독해 사진|교정 전|교정 후 3칸 비교 PDF를 만들고 원고에 반영한 뒤 손교정 패턴을 갱신한다. "교정 봐줘", "교정보기", "교정 편집", "형광펜 쳐줘", "단락 더 나눠", "부 예고 속표지", "맥락이 꼬였어", "중구난방이야", "글이 안 읽혀", "흡입력 있게", "매끄럽게 읽히게", "출판사처럼 다듬어", "책 전체 교정", "비포 애프터 비교샷", "손교정 사진 왔어", "교정 사진 판독해", "카톡으로 교정 받았어", "교정본처럼 수정해", "손교정 패턴 적용해", "3부만 손교정 패턴" 처럼 완성된 교재 한 권·여러 장의 읽힘을 손보려는 말이 나오면 이름을 안 대도 이 스킬을 쓴다. 한 단락 문장만 잇는 가벼운 손질은 textbook-polish 몫이다. 룰(핵심 주장 가드·보존가드·문체·저자 패턴·집필 규격)은 이 스킬의 rules/ 하나에 모여 있고, 새 교재 집필(textbook-maker)도 같은 룰을 읽는다.
---

# Textbook Edit (교정보기)

녹취로 만든 교재가 꼬이는 이유는 문장이 아니라 **순서**다. 그래서 출판 편집처럼 큰 것부터 고친다: **통독 → 구조 → 흐름 → 문장 → 지면**. 목적은 독자가 끝까지 읽는 책이고, 핵심 주장은 한 글자도 바꾸지 않는다.

## 룰 먼저 (교재 공통)

교재 일은 집필·교정·손교정·편성·디자인 모두 같은 룰을 봐야 한 책 안에서, 책과 책 사이에서 말이 어긋나지 않는다(2026-12-07 사용자 "존재하는 모든 룰을 바라보게 설정해줘"). 작업 전에 아래를 읽고, 이번 작업에 걸리는 것을 적용한다.

- 룰 정본: `.claude/skills/textbook-rules/rules/`의 `.md` 전부. `00_INDEX.md`부터 읽되 INDEX에 아직 없는 파일도 읽는다. 사본을 만들지 않는다.
- 핵심 주장·순서·도표: `.claude/skills/textbook-dict/assets/core-claims/feast-order.md`(🔒 뼈대 주장), `three-eras.md`, 그림·도식은 `guide_core-claims-board.md`(빼는 건 자유, 보드와 어긋나는 건 금지).
- 용어·원어·말투 데이터: `.claude/skills/textbook-dict/assets/dictionary/`(용어집·원어집·말투 상황별, 정본 기준).
- 정본 락: `.claude/skills/textbook-rules/assets/canon-lock.txt`에 적힌 책의 `chapters/*.md`는 사용자가 풀기 전엔 고치지 않는다.
- 수정 전 커밋·허락 리스트: 원고(`chapters/*.md`)에 손대기 전에 `.claude/skills/textbook-edit/references/pre-edit-commit_allowlist.md`를 읽고 그 순서대로 한다(2026-12-10 사용자 "지적하지 않은 걸 왜 고치냐"). 작업 시작마다 `pre_edit_commit.py <책>`으로 고치기 전 원고를 커밋하고, 고칠 것은 허락 리스트(손교정 = 저자 수정사항, 사용자 지시 = 그 지시만)에 적은 것만 고치고, 끝나면 `allowlist_diff.py`로 허락 밖 변경 0을 확인한다. 원어 병기와 출처 표기는 허락 리스트에 그 줄이 있을 때만 빼거나 옮기거나 넣는다. 전후 비교 보드(`textbook-compare`)는 사용자가 시킬 때만 돌린다.

## 엔진 (룰 전 항목을 기계로 돌린다)

룰 정본은 `rules/`, 실행 정본은 [engine/](engine/README.md). 교정 전·후 `python3 .claude/skills/textbook-edit/engine/run.py check <책>`로 룰 전 항목의 건수 표(0건=확인함)를 만들고 block 0건을 맞춘다. 제작 상태는 `run.py status <책>`, 렌더는 `run.py render <책>`(block 0건이어야 실행), 디자인 계약은 `run.py design`. 새 룰은 engine/README의 RULE 2대로 registry·selftest까지 넣는다.

## 룰은 rules/ 하나에 있다

작업 전에 [rules/00_INDEX.md](../textbook-rules/rules/00_INDEX.md)를 읽고, 단계가 요구하는 파일만 연다. 룰이 쌓이는 방식도 거기 적혀 있다(같은 말을 하는 기존 룰에 합치고, 이력은 `../textbook-rules/rules/CHANGELOG.md`). 룰 사본을 다른 곳에 만들지 않는다.

| 단계 | 읽을 룰 |
|---|---|
| 모든 작업 | [10_core-claims-guard](../textbook-rules/rules/10_core-claims-guard.md)(도표는 `.claude/skills/textbook-dict/references/guide_core-claims-board.md`), [12_glossary](../textbook-rules/rules/12_glossary.md), [13_source-language](../textbook-rules/rules/13_source-language.md), [15_preservation-guard](../textbook-rules/rules/15_preservation-guard.md), 손교정이 든 책이면 [16_handwritten-edits-scope](../textbook-rules/rules/16_handwritten-edits-scope.md) |
| 구조·흐름 | [20_structure-flow](../textbook-rules/rules/20_structure-flow.md), 근거는 [methods](references/methods.md) |
| 저자 특징(c2) | [30_author-patterns](../textbook-rules/rules/30_author-patterns.md), [35_tone-dictionary](../textbook-rules/rules/35_tone-dictionary.md) |
| 문장 | [40_style](../textbook-rules/rules/40_style.md), [41_honorific-style](../textbook-rules/rules/41_honorific-style.md) |
| 표기·지면·읽힘 마감 | [50_notation](../textbook-rules/rules/50_notation.md) |
| 쪽 편집: 꼭지·표·인용·한눈에 보기가 쪽에서 어떻게 끊기고 넘어가는지 | [55_page-layout](../textbook-rules/rules/55_page-layout.md) |
| 새 책 집필 | [60_writing-spec](../textbook-rules/rules/60_writing-spec.md) |
| 같은 책 안 중복 제거 | [70_repetition](../textbook-rules/rules/70_repetition.md). 지우는 룰과 "중복 아님"으로 두는 룰이 함께 있다 |

저자가 인쇄본에 펜으로 고친 **사진**이 들어오면 [references/handwritten_corrections.md](references/handwritten_corrections.md) 절차(모으기 → 판독 → 3칸 비교 PDF → 검토 → 원고 반영 → 30번 갱신)를 따른다.

## 판단하지 말고 전 항목을 돌린다 (최우선)

스킬을 돌린다는 건 **20·30·40·50의 룰 전 항목(문장·구조·저자 패턴·책 용어·읽힘 마감·디자인 렌더 포함)을 이 원고에 적용해 검토**한다는 뜻이다. 교정·읽힘 마감·디자인 렌더는 한 묶음이라 "읽힘 마감도 해줘", "디자인도 적용해"를 따로 말하지 않아도 항상 한다. "이미 정돈돼 있다", "최소 수정이면 된다", "이전에 한 번 돌렸다(멱등)", "이 항목은 해당 없을 것 같다"로 건너뛰는 판단은 하지 않는다. 항목마다 원고를 실제로 훑어 찾고, 없으면 "0건(확인함)"으로 적는다. 서브에이전트 프롬프트에도 같은 문장을 넣는다.

- 장마다 보고서에 **룰 항목별 적용 건수**(R1·R2·R3·R4·R4-2·R5·R6·R10, 30번 1~13, 40번 원칙·체크리스트, 존댓말·띄어쓰기)를 한 줄씩 낸다. 항목이 빠진 보고서는 미완료다.
- 끝난 뒤 메인이 기계 점검을 한다: 불릿 수(장 끝 `한눈에 보기` 요약 섹션 안은 제외하고 본문 전부 0), 본문 `~다.` 종결 수(인용 블록 제외 0), 어색한 띄어쓰기. 남아 있으면 그 장을 다시 돌린다.
- 판단이 필요한 것(핵심 주장 의심, 의도 불명)만 고치지 말고 "확인 필요"로 보고한다. 그 외에는 룰대로 고친다.

## 모드

- **전체 교정** (기본): 아래 워크플로우 1~7. 새 룰이 생겼으면 그 룰까지 얹어 책 전체에 돌린다.
- **손교정 패턴 모드** ("3부만 손교정 패턴"): 이미 교정된 책·부에 30번 룰만 덧입힌다. 대상 장을 `_edit/before_handpattern_<날짜>/`에 복사 → 장 단위 서브에이전트(동시 최대 3)로 c2만 적용(고정 표기 4번은 메인이 대상 장 범위 grep) → 보존가드 → `_edit/report.md` 한 줄 → `compare_board.py <before_handpattern> chapters … --bw` → 통합본은 마지막에 한 번만 렌더.
- **룰 일괄 적용** ("새 룰 적용"): 20·30·40·50의 전 항목을 장 단위로 돌린다. 반영 여부를 추측해 건너뛰지 않고 항목마다 원고를 훑는다(이미 맞는 곳은 결과적으로 안 바뀐다). 순서는 R5 중복 통합(같은 책 안 중복은 [70_repetition](../textbook-rules/rules/70_repetition.md)대로, 장을 넘는 중복은 책 단위 계획표를 먼저 만들어 장마다 나눠 준다) → R1·R3·R6 문장 → c2 저자 패턴 → R2 "?" → 읽힘 마감.
- **변경분만 교정** ("룰 바뀐 것만 다시", "새 룰 버전 적용"): `python3 .claude/skills/textbook-edit/scripts/rule_version.py diff claudedocs/<책>`로 그 책이 마지막으로 받은 룰 버전 뒤에 바뀐 CHANGELOG 줄만 뽑는다. 그 항목만 장 단위(장 1개 = 에이전트 1개, 동시 최대 3)로 적용하고 가드·렌더를 돈다. 교정이력이 없는 책은 전체 교정부터 한다.
- **책 전체 중복 검토** ("중복 찾아", "중복 보드"): [70_repetition](../textbook-rules/rules/70_repetition.md) 「책 전체 되풀이」 절차(문단 라벨 → 묶음 → 판정 → 재검증 → `교정_비교/중복보드/중복_보드.html` → 사용자 선택 → 텍스트 일치로 삭제 → 렌더·보드). 확실한 것만 AI가 지우고 헷갈리는 것은 보드로 준다.
- **손교정 반영 뒤 교정**: 손교정을 반영한 책은 반영 뒤에 이 스킬 전체 교정을 따로 돈다([16_handwritten-edits-scope](../textbook-rules/rules/16_handwritten-edits-scope.md) 「손교정 반영 뒤 교정 엔진은 따로 돈다」).
- **읽힘 마감** (전체 교정에 항상 포함, 따로 요청할 필요 없음): 단락·형광펜·글씨 크기·부 예고. 글자는 그대로([50_notation](../textbook-rules/rules/50_notation.md)).

## 저자 교정 지시는 노션에 가감 없이 적는다

저자가 문구·삭제·"A -> B"를 주면 원고에 반영하면서 그 책의 노션 한일 DB 페이지(예: 「<책> 4부수정」)에 지시 원문을 그대로 덧붙이고, 반영 장과 "렌더 대기"를 괄호로 적는다. 페이지는 fetch 뒤 `insert_content`(끝)·`update_content`로만 고치고 `replace_content`는 쓰지 않는다. 노션 연결이 끊겼으면 책의 `_edit/notion_pending_<이름>.md`에 같은 형식으로 쌓아 두었다가 복구되면 붙인다.

## 워크플로우

책 폴더(`claudedocs/<책>/`)의 `chapters/*.md`가 대상이다. 장을 지정하면 그 장만. 장 1개 = 서브에이전트 1개, 동시 최대 3개(3개가 끝나면 다음 3개).

### 1. 백업
```bash
BOOK=claudedocs/<책>
mkdir -p $BOOK/_edit/before $BOOK/_edit/outline
cp -n $BOOK/chapters/*.md $BOOK/_edit/before/    # 이미 있으면 덮지 않는다(최초 원본 보존)
```
비교의 기준은 최초 원본이다. 룰 일괄 적용처럼 이미 교정된 책에 다시 돌릴 때는 `_edit/before_<작업명>_<날짜>/`를 따로 떠서 그 작업의 기준으로 쓴다.

### 1-2. 장 사이 중복 계획표 (책 단위, 장 교정 전에 한 번)
[70_repetition](../textbook-rules/rules/70_repetition.md)의 룰 1(강의마다 기본 틀 재강의)·룰 2(같은 표 3번 이상)는 여러 장에 걸치므로 장 에이전트가 따로 판단하면 서로 지우거나 둘 다 남긴다. 그래서 장 교정 전에 에이전트 하나가 책 전체를 읽고 `_edit/cross_plan.md`를 만든다: 뼈대·표 계열마다 기준 장, 줄일 장(남길 전제 한두 문장, "제N장에서 본 것처럼" 자리), 기준 장으로 옮길 새 구절, 그대로 둘 장. 그 아래 `## NN장`마다 그 장 에이전트가 할 일만 적는다. 룰로 안 갈리는 곳은 "그대로 둠(애매)"으로 둔다.

### 2. 장마다 교정 (한 장은 한 에이전트가 순서대로)
같은 장 파일을 두 에이전트가 동시에 고치지 않는다. 장 1개 = 에이전트 1개가 아래 세 단계를 **차례로** 돌리고, 단계 사이에 사본을 떠서 단계별로 검사할 수 있게 한다. 병렬은 서로 다른 장 사이에서만(동시 최대 3).
1. **중복 제거**: 70_repetition의 지우는 룰을 장 안에 적용하고, 장 사이는 `cross_plan.md`의 자기 장 항목만 한다. "중복 아님" 룰에 든 것은 건드리지 않는다. 도식 박스(```)는 표처럼 보고 지우지 않는다(2026-11-11부터는 흑백 도식 그림으로 바꾼다, 60번). 저자 손교정 문구가 든 쪽은 지우지 말고 다른 쪽을 지우거나 "확인 필요"로 올린다. 끝나면 `_edit/after_dedup_<날짜>/`에 사본.
2. **교정**: 20번 a~d, c2(30 저자 패턴·35 말투사전), 40 문체, 50 표기. 원어 어원 표(두 칸 이상 사슬)를 만나면 `textbook-etym` 스킬로 어원 그림을 만들어 표 설명 문단 뒤에 넣는다(60번). 그 밖의 그림·도표(도식 박스 교체 포함)는 `textbook-figure` 스킬의 7종 가운데 하나로 만든다(종류·규격 정본). 핵심 주장 가드(10)와 보존가드(15)는 단계마다 지킨다. 핵심 주장에 닿는 의심은 고치지 말고 "확인 필요". 끝나면 `_edit/before_readfinish_<날짜>/`에 사본.
3. **읽힘 마감**: 아래 4-2.

서브에이전트 프롬프트에 이 SKILL.md, `rules/00_INDEX.md`, 대상 장 경로를 주고 위 세 단계를 시킨다. 프롬프트에 "원문에 없는 주장·일화·요약 추가 금지"를 적는다. 끝나면 "고친 곳 목록(구조 이동 / 쪼갬 / 합침 / 축소 / 흐름)", 삽입 목록, 추가한 인용 출처, 확인 필요를 돌려준다.

### 3. 결과 수거
장이 끝날 때마다 `_edit/report.md`에 모은다. 모든 장이 끝나면 30번 4번 표의 고정 표기를 책 전체에서 grep으로 일괄 치환한다. "추가한 인용 출처"는 메인이 인용 내용과 문장이 맞는지 하나씩 확인하고 안 맞으면 뺀다. 서브에이전트의 "삽입" 목록은 `_edit/before/`와 대조해 원문에 없는 주장 문장을 지운다.

### 4. 보존가드
```bash
python3 .claude/skills/textbook-edit/scripts/preserve_guard.py $BOOK/_edit/before $BOOK/chapters
```
중복 제거를 돌린 책은 기준을 `_edit/after_dedup_<날짜>/`로 둔다. 중복 제거는 표·박스·굵은어를 일부러 빼므로 최초 원본과 대조하면 ❌가 나는 게 정상이고, 중복 제거 단계는 장 보고서의 "지운 원문" 목록으로 따로 확인한다. ❌가 나오면 해당 장을 복구하고 통과할 때까지 다음 단계로 가지 않는다.

같은 자리에서 용어가드도 돌린다: `python3 .claude/skills/textbook-edit/scripts/term_guard.py $BOOK/chapters`. ❌는 [12_glossary](../textbook-rules/rules/12_glossary.md)의 맞는 표기로 고치고, ⚠️는 문맥을 보고 정한다.

핵심 주장 가드도 같은 자리에서 돌린다: `python3 .claude/skills/textbook-edit/scripts/doctrine_guard.py $BOOK/chapters`. 뼈대 주장 `.claude/skills/textbook-dict/assets/core-claims/feast-order.md`(🔒 고정)에 대 날짜 짝·순서·금지 짝이 어긋난 줄을 낸다. 걸린 곳은 [10_core-claims-guard](../textbook-rules/rules/10_core-claims-guard.md)대로 고치거나 「확인 필요」로 올리고, 0건이 될 때까지 렌더로 가지 않는다.

### 4-2. 읽힘 마감 (항상)
장마다 [50_notation](../textbook-rules/rules/50_notation.md)의 읽힘 마감을 적용한다: 단락 더 나누기, 형광펜 4~6곳(`<mark>`), "책 용어" 치환(제N강→제N장, 이 강의는→이 장은), 부 예고 속표지(마지막 부 제외). 전/후로 `scripts/text_unchanged.py <base> chapters --mark`를 돌려 글자가 그대로인지 확인한다(책 용어 치환·형광펜 태그 제외). 이 단계도 장 1개 = 서브에이전트 1개, 동시 최대 3개.

### 5. PDF 다시 뽑기 (디자인 렌더 항상)
`book.conf`가 없는 책은 이미 렌더한 다른 책의 것을 복사해 책 제목·표지 문구·`VERSE_DESIGN="rotate"`를 채우고, `목차.md`를 엔진 형식(`## 제N부 · 제목 — 부제 (N장)` + `| 장 | 제목 |` 표)으로 맞춘 뒤 엔진(`render_book.sh`)으로 렌더한다. 구형 `textbook/흑백고딕/make_book.py`는 인용 블록·소제목 번호 칸·구분선 제거·출처 표기 줄 끊김 방지가 없어 교정본 렌더에 쓰지 않는다. 렌더 뒤 PDF에 인용 블록 디자인이 적용됐는지 한 쪽을 눈으로 확인한다.
`_edit/report.md`가 있는지 확인하고 렌더 관문을 통과시킨다(출처 범위 `-`는 `--fix`가 `~`로 바꾼다). 관문이 실패하면 PDF가 만들어지지 않는다.
```bash
BOOK_ROOT=$BOOK python3 .claude/skills/textbook-render/scripts/proof_gate.py --fix
cd $BOOK && bash .claude/skills/textbook-render/scripts/render_book.sh
```
기본은 흑백(book.conf `MODE`). 쪽수 변화를 기록한다. 렌더 뒤 쪽 나눔은 [55_page-layout](../textbook-rules/rules/55_page-layout.md)대로 확인한다.

### 6. 비교샷
```bash
python3 .claude/skills/textbook-edit/scripts/compare_board.py $BOOK/_edit/before $BOOK/chapters $BOOK/_edit/compare --top 10
```
바뀐 폭이 가장 큰 구간 10개를 한 장씩 PNG로 찍는다(헤드리스). 노랑 = 새로 들어오거나 바뀐 말, 분홍 취소선 = 빠진 말, 하늘색 = 자리만 옮긴 문장. `_edit/compare/index.html` 경로를 사용자에게 준다. 보드를 열어 보여 주는 건 사용자가 "열어줘"라고 할 때만 한다.

### 6-2. 교정이력 남기기
어떤 모드로 돌렸든 끝나면 그 책에 지금 룰 버전을 남긴다. 다음 교정이 바뀐 룰만 골라 돌 수 있게 하려는 것이다.
```bash
python3 .claude/skills/textbook-edit/scripts/rule_version.py stamp $BOOK "전체 교정 · 01~23장"
```

### 6-3. 룰 이중 검증 (꼭 이어서, 2026-12-08)
원고를 고친 일은 모두(교정·손교정 반영·중복 정리·연결 문구·장 빼기·그림 넣기 등 한 장이라도) 끝나면 묻지 않고 `textbook-audit` 스킬을 이어서 돌린다. 1차 기계 + 2차 독립 에이전트로 룰을 빠짐없이 지켰는지 보고 도장을 찍는다. `python3 .claude/skills/textbook-audit/scripts/audit.py status $BOOK` 이 ✅가 되기 전에는 "끝났다"고 보고하지 않는다. 사용자가 "원고만 고쳐"라고 해도 검증은 돈다(원고만 읽음).

### 7. 커밋과 보고
```bash
git add $BOOK/chapters $BOOK/_edit $BOOK/_흑백고딕/*.pdf
git commit -m "docs(<책>): <무엇을 했나>"
```
보고는 3줄: 무엇을 했는지(장 수, 이동/합침/쪼갬 건수), 가드·룰 이중 검증 결과와 쪽수 변화, 비교 보드 경로.
