# 교재 제작 엔진

강의 녹취를 책 한 권으로 만드는 에이전트 1개와 스킬 19개입니다. 룰은 `textbook-rules` 한 곳에만 있고, 에이전트와 교정 스킬이 단계마다 같은 룰을 읽습니다.

## 가장 쉬운 시작

이 폴더를 Claude Code로 열고 **"START.md 읽고 시작해 줘"** 한 줄만 보내세요. Claude가 설치하고, 질문 세 개를 하나씩 묻고, 아래 세 가이드로 한 단계씩 데려갑니다. 막히면 "다음에 할 거 뭐야?"라고 물으면 됩니다.

| 파일 | 언제 읽나 |
|---|---|
| `START.md` | 처음 한 번. 설치와 첫 질문 |
| `guide/1_sources.md` | 영상·녹음·손글씨를 전부 글로 모을 때 |
| `guide/2_draft.md` | 목차를 짜고 첫 원고와 PDF를 만들 때 |
| `guide/3_edit.md` | 고칠 때마다 (고친 것은 모두 룰이 된다) |

## 설치

1. `agents/`, `skills/`, `docs/`를 프로젝트의 `.claude/` 아래에 그대로 복사합니다.
2. 책 원고는 프로젝트 루트의 `claudedocs/<책>/` 아래에 둡니다(`chapters/`, `refs/`, `assets/`).
3. `templates/CLAUDE.md`를 프로젝트 루트에 `CLAUDE.md`로, `templates/머리말_취향.md`를 `머리말_취향.md`로 복사합니다(저자 정보·머리말 고정 문구·말투 취향. 머리말·맺음말·표지가 여기서 읽습니다). "이거 고쳐"라고만 해도 Claude가 원고를 고치고 맞는 룰 파일에 한 줄 넣은 뒤 룰 버전을 올립니다(RULE 2).
4. `.claude/settings.json`이 없으면 `templates/settings.hooks.json`을 그대로 복사하고, 있으면 `hooks`만 합칩니다. 클로드를 다시 열어야 켜집니다. 정지 훅은 원고가 바뀐 턴에 룰도 교정이력도 그대로면 턴을 못 끝내게 막고(한 턴에 두 번까지), PreToolUse 훅은 정본 락 책의 원고 수정을 막습니다.

스크립트 경로는 모두 프로젝트 루트 기준 상대경로입니다. 명령은 프로젝트 루트에서 실행합니다.

스킬 폴더는 `SKILL.md`, `scripts/`, `references/`, `assets/` 네 칸이 기본입니다. 예외는 실행 엔진 `engine/`(textbook-edit, textbook-handcorr)과 룰 본문 `rules/`(textbook-rules), 시험 케이스 `evals/`(textbook-cover) 셋입니다.

## 구조

```
textbook-engine/
├── README.md
├── docs/
│   └── rules_tree_en.png        룰 파일 지도
├── templates/
│   ├── CLAUDE.md                프로젝트 루트용 견본 (RULE 1·2, 고친 것은 모두 룰이 된다)
│   └── settings.hooks.json      훅 견본 (룰 가드 정지 훅 + 정본 락)
├── agents/
│   └── textbook-maker.md        집필 파이프라인 지휘 (게이트 셋, 단계 0~9)
└── skills/                      SKILL.md + scripts/ + references/ + assets/
    │  룰·데이터 (모든 단계가 공유)
    ├── textbook-rules/          룰 17개 + CHANGELOG, 정본 락, 훅(assets/hooks: canon_lock.sh, rule_stop_guard.py)
    ├── textbook-dict/           용어집·원어집·출처 표기 모음·말투사전·핵심 주장표와 생성 스크립트, 성경 인용 책용 본문 조회(krv.py)
    │  1 소스·편성
    ├── textbook-source/         소스 수집
    │     scripts/subs/          yt-dlp 자막 받기, vtt·sbv를 평문으로
    │     scripts/stt/           mlx-whisper 재전사(10분 조각·목록 일괄), 배터리·큐 감시
    │     scripts/census/        채널 영상 전수표, 같은 강의 찾기, 권 배정
    ├── textbook-arrange/        부·장 편성, 목차 PDF, 책소스풀 보드(build_pool.py)
    │  2 집필·교정
    ├── textbook-write/          부 단위 병렬 집필, 장별 마감
    ├── textbook-edit/           교정 실행 엔진, 단락 나누기·형광펜 후보
    │     scripts/dedup/         장 사이·책 안 중복 후보 찾기
    ├── textbook-polish/         문장만 가볍게 잇기
    ├── textbook-audit/          룰 이중 검증과 도장
    ├── textbook-compare/        전후 비교 보드, 형광펜 비교샷
    ├── textbook-handcorr/       저자 손교정 사진 판독과 반영, 검토·검수·초록·재판독·요청 모음 보드
    ├── textbook-handcorr-2/     손교정 2차(추가 수정 모음)
    ├── textbook-learn-edits/    사용자가 손으로 고친 원고를 git diff로 쌍 뽑기, 보드 셋, 확인한 쌍만 룰로
    │  3 부속·도식·디자인
    ├── textbook-preface/        머리말·맺음말, 공통 앞뒤 부속 템플릿
    ├── textbook-figure/         도식 6종과 표, 이미지 프롬프트
    ├── textbook-etym/           원어 어원 도식
    ├── textbook-design/         속표지·인용·본문 레이아웃, 디자인 카탈로그
    ├── textbook-cover/          앞표지 시안
    ├── textbook-spread/         인쇄용 펼침면(날개·책등)
    │  4 빌드
    └── textbook-render/         PDF 렌더, 렌더 전 관문, 버전 도장
```

## 흐름

소스 수집(source) → 편성(arrange) → 집필(write) → 교정(edit, polish) → 검증(audit) → 부속·도식(preface, figure, design) → 렌더(render) → 손교정 반영(handcorr)

에이전트 `textbook-maker`가 이 순서대로 돌고, 사용자 확인은 목록 확정, 부 구성, 덜어낼 것 세 곳에서만 받습니다.

## 룰: 고친 것은 모두 룰이 됩니다

![rules tree](docs/rules_tree_en.png)

룰은 `skills/textbook-rules/rules/` 한 곳에만 있습니다. 사용자가 고친 것은 세 길로 룰에 들어갑니다.

1. **말로 고칠 때**: "이거 고쳐"라고만 하면 Claude가 원고를 고치고, 말투·내용·용어·흐름·중복·지면 중 무엇인지 판단해 `00_INDEX.md`로 룰 파일을 고른 뒤 근거(날짜, 사용자 말, 전/후 문장)와 함께 한 줄 넣고 `rule_version.py bump`까지 합니다. `templates/CLAUDE.md`의 RULE 2입니다.
2. **빠뜨렸을 때**: 정지 훅 `rule_stop_guard.py`가 원고만 바뀌고 룰·CHANGELOG(또는 책 교정이력)가 그대로인 턴을 막고 "룰 한 줄 추가하라"고 알립니다. 한 턴에 두 번까지만 막습니다.
3. **손으로 고쳤을 때**: "내가 직접 고쳤어, 룰로 배워"라고 하면 `textbook-learn-edits`가 마지막 커밋과 비교해 전/후 쌍을 뽑고 보드 셋(검토, 전|후 통합, 이번 건 초록 모음)을 띄웁니다. "1, 3 맞아"처럼 답한 쌍만 룰에 들어갑니다.

## 필요한 것

- python3, weasyprint (PATH에 있거나 `WEASY` 환경변수로 지정)
- jq (정본 락 훅)
- 한글 글꼴: Apple SD Gothic Neo 또는 Noto Sans KR, Noto Serif KR
- 이미지 생성을 쓰면 `GEMINI_API_KEY` 환경변수
- 소스 수집·재전사를 쓰면 yt-dlp, ffmpeg, mlx-whisper(Apple Silicon), 손교정 보드는 poppler(pdftotext, pdftoppm)

## 견본과 직접 채울 것

엔진에는 구조를 보여 주는 견본만 들어 있습니다. 아래는 자기 책으로 다시 채웁니다.

| 항목 | 엔진에 든 것 | 채우는 법 |
|---|---|---|
| 사전(`textbook-dict/assets/dictionary`) | 파일마다 앞 몇 줄 | 정본 책을 정한 뒤 `textbook-dict` 스크립트로 다시 뽑기 |
| 핵심 주장 기준표(`textbook-dict/assets/core-claims`) | 앞 40줄 | 자기 책의 순서·기준으로 새로 쓰기 |
| 룰 10·12·13(핵심 주장·용어집·원어집) | 빈 틀과 예시 한 줄 | 자기 책 손교정·저자 확인으로 줄 더하기 |
| 룰 16·30·35·50(손교정·저자 패턴·말투·표기) | 방법 설명과 중립 예시 하나씩 | 자기 저자 손교정에서 사례 채우기 |
| 룰 CHANGELOG | v1.00 한 줄 | 룰을 바꿀 때마다 `rule_version.py bump` |
| 소스 수집 목록(`mapping.tsv`, `refs/ids.txt`, 채널 영상 목록 md) | 없음 | 자기 채널·녹음으로 만들기, 형식은 각 스크립트 머리 주석 |
| 정본 락 목록 | 빈 목록 | 완성한 책 이름을 한 줄씩 |
| 저자 사진·엠블럼 | 없음 | `textbook-preface/assets`에 넣기 |
| 디자인 카탈로그 그림 | 없음(보드 코드만) | 자기 시안 이미지를 `img/`에 |
| 표지 데이터 | 견본 1권(`계시록.json`) | 책마다 json 하나 |

## 엔진에서 뺀 것

| 뺀 것 | 이유 |
|---|---|
| 책 원고와 결과물(`claudedocs/<책>/`, PDF, 시안 이미지) | 저자 콘텐츠 |
| 편성 작업 데이터(`_편성/`의 tsv와 보드) | 원 저자 책 편성 기록 (보드 템플릿과 빌드 스크립트만 포함) |
| 전사본·자막·녹음·카톡 캡처·판독 JSON | 저자 콘텐츠 (만드는 스크립트만 포함) |
| 원 저자 룰 사례 전부(핵심 주장, 용어 금지 표기 70여 줄, 원어 89개, 손교정 쌍 2천여 개, 룰 변경 이력 160줄) | 원 저자 책에만 맞는 내용 (룰마다 예시 하나만 남김) |
| 책 하나에만 쓴 일회용 스크립트(재판독 장별 crop·ops, 녹음 교재 장별 편집, 표지 시안 옛 render) | 다른 책에 다시 쓸 수 없음 (일반화된 도구만 포함) |
| 폰녹음 큐 연결 스크립트(np_chain, pending, renp) | 그날 큐에 맞춘 한 줄짜리 (`stt/run.sh`, `guard.sh`로 대신) |
| 손글씨 노트 바인더(note-photo-binder) | 아직 스킬화 진행 중인 별도 작업 |
| `/textbook`, `/textbook-v2`, `textbook-v2-refs` 명령 | URL을 교재로 바꾸는 별도 옛 트랙 (이미지 프롬프트 안내만 `textbook-figure`로 옮김) |
| `claudedocs/textbook/proof` | 렌더 엔진 `scripts/proof`의 옛 사본 |
| 인수인계 메모(HANDOFF), 용어 판정 tsv와 보드 | 한 번 쓴 세션 기록과 원 저자 판정 |
| 제품 CONTEXT 문서 | 플랫폼 정보와 테스트 계정이 들어 있음 |
| 엔진 백업 파일, 캐시, venv | 실행 중 생기는 것 |
