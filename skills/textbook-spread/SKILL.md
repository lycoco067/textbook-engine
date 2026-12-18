---
name: textbook-spread
description: 저자 교재의 인쇄용 표지 펼침면(뒷날개 · 뒤표지 · 책등 · 앞표지 · 앞날개)을 승인본과 같은 규격으로 찍어낸다. 책마다 바뀌는 건 데이터 JSON 한 파일(제목 · 강조색 · 점묘 상징 · 앞뒤 문구 · 수록 내용 8~9줄)뿐이고, 글꼴 · 위치 · 약력 · 「함께 보면 좋은 책」 · 책등은 고정이다. 그림과 색이 다른 책과 겹치면 빌드가 멈추고, 끝나면 사용자가 그림 · 앞뒤 문구 · 수록 내용만 확인하는 검증 보드를 만든다. "표지 펼침면 만들어", "이 책 표지 찍어", "인쇄 표지", "책등 · 날개까지 표지", "승인본처럼 표지", "표지 규격대로", "뒤표지 수록 내용", "함께 보면 좋은 책 바꿔", "표지 그림 상징", "새 책 표지"처럼 교재 인쇄 표지 얘기가 나오면 이름을 안 대도 이 스킬을 쓴다. textbook-maker(필사)가 책을 낼 때 기본 표지 단계다. 레퍼런스를 보고 앞표지 디자인을 새로 짜는 일(핀터레스트 · 눈누 글꼴)은 textbook-cover 몫이다.
---

# textbook-spread: 교재 표지 펼침면 찍어내기

첫 승인본 펼침면을 사용자와 30번 넘게 주고받으며 다듬은 규격을 그대로 굳힌 스킬이다. 사용자는 앞으로 책마다 디자인을 다시 보지 않고 **찍어만 낸다.** 그래서 이 스킬의 일은 둘뿐이다.

1. 책 데이터 JSON 하나를 원고에서 채운다.
2. `build.py`로 찍고, 사용자에게 검증 보드를 준다. 사용자는 **그림 · 앞뒤 문구 · 수록 내용**만 본다.

규격(5구역 · 글꼴 · 위치 · 앞날개 약력 · 책등 배치)은 템플릿에 박혀 있어 건드릴 일이 없다. 손대야 할 게 생기면 그건 데이터가 아니라 스킬 수정이고, 사용자 승인을 받는다.

앞표지 아래는 시안 5 구조다. 검은 문구 두 줄과 색 문구 두 줄을 왼쪽 정렬하고, 그 밑에 원 배지 3개(저자 경력 문구 셋, `common.json` `front_badges`)를 그 책 강조색으로 깔고, 오른쪽에 저자 누끼 `art/author_cut.png`를 둔다. 배지 글자는 전 책 공통이라 `common.json`만 고친다.

**시작 전에 `references/rules.md`를 읽는다.** 사용자 지시 원문을 룰 36개로 옮긴 것이다. 특히 [집필] 룰(문구 · 수록 내용 · 뒷날개 글)은 데이터를 채울 때마다 지킨다.

## 파일

| 경로 | 내용 |
|---|---|
| `scripts/build.py` | 책 JSON → `spread_<slug>.html` + `out3/spread_<slug>.png` + 썸네일 + 검증 보드 2개 |
| `scripts/front_cover.py` | 책 JSON `book_pdfs`에 적힌 종합본 PDF의 1쪽을 펼침면 앞표지(고해상도)로 바꾼다. 표지를 고치거나 종합본을 다시 렌더한 뒤 돌린다(R36) |
| `assets/head.html` · `front_flap.html` · `guides.html` | 승인본에서 떼어낸 고정 부분(글꼴 · CSS · 앞날개 약력 · 재단선 가이드) |
| `assets/symbols.js` | 점묘 상징 라이브러리(keychain · clock · human · robe · roads · ajar · tree · tablets · door …) |
| `assets/data/common.json` | 전 책 공통(앞표지 맨 위 문구 · 저자 · 직함 · 출판사 · 앞표지 원 배지 3개 `front_badges`) |
| `assets/data/catalog.json` | 뒷날개 「함께 보면 좋은 책」 책별 제목 · 썸네일 · 검은 글 · 회색 글 · 순서 |
| `assets/data/registry.json` | 책별 상징 · 강조색 등록부(겹침 검사 기준) |
| `assets/data/books/<책>.json` | 책 한 권 데이터. 들어 있는 책 JSON이 승인본 예시 |

작업 폴더(workdir)는 `--workdir` 또는 `SPREAD_WORKDIR` 환경변수로 준다(없으면 안내 후 멈춘다). 여기에 `fonts/`와 `art/`(저자 사진 · 썸네일)가 있어서 모든 책 펼침면을 이 폴더에서 찍는다.

## 흐름

### 1. 등록부 확인 → 상징 · 색 정하기
`assets/data/registry.json`에 그 책이 있으면 그 상징과 색으로 시작한다(`예약` 상태). 없으면 책 핵심에서 상징 2~3안을 골라 추천과 함께 사용자에게 묻는다(R18). 고르면 `symbols.js`에 상징을 더하고 registry에 등록한다. 색은 기존 책들과 색상 차이가 나게 고른다. build.py가 0.15 미만이면 멈춘다.

새 상징은 `S.<이름> = {in:(x,y)=>bool, hole?}` 하나다. 좌표는 가로 1000, 세로 230~584 안에 그린다. 가는 선은 점에 묻혀 안 읽히니 굵게(선 폭 30 이상) 그리고, 속이 빈 모양(시계판 · 문틈)은 `hole`로 후광 점을 막는다. 장식 무늬는 넣지 않는다(R20).

### 2. 책 JSON 채우기
`assets/data/books/` 안의 기존 책 JSON(예: `example.json`)을 복사해서 채운다.

| 필드 | 어디서 | 룰 |
|---|---|---|
| `key` · `title` · `title_lines` | book.conf / 사용자 확정 제목 | 3~4자 제목은 한 줄, 길면 두 줄 |
| `accent` · `spine_bg` · `copy_accent` · `dot_accent` · `spine_sub` | registry 색 | 보통 셋 다 같은 색, `spine_sub`는 그 색의 아주 옅은 톤, `dot_accent`는 조금 밝게 |
| `symbol` | registry | R16~R20 |
| `front.black` | 목차 · 표지문구 초안 | 질문형 두 줄(R12) |
| `front.accent` | 같은 곳 | 선언형 두 줄(R13) |
| `back.top` | 책 핵심 한 문장 | R5 · R6 |
| `back.heading` | book.conf `BOOK_SUBTITLE` 또는 책의 큰 질문 | 두 줄 |
| `back.items` | 각 장 「한눈에 보기」 | 흥미로운 것만 8~9줄, 한 줄에 들어가게(R8) |
| `sources` | 위 글을 어디서 땄는지 | 검증 때 근거 |

「한눈에 보기」 모으기:
```bash
cd <책 폴더>/chapters && for f in *.md; do echo "## $f"; awk '/한눈에 보기/{f=1;next} f&&/^#/{exit} f' "$f" | grep '^-' | head -4; done
```

### 3. 뒷날개 카탈로그 갱신
새 책이면 `catalog.json`의 `books`에 넣고 `order`에 자리를 준다. 검은 글은 그 책 전용, 회색 글은 그 책 목차에서만(R23 · R24). 펼침면을 찍은 뒤에는 그 책 thumb을 `art/thumbs/<slug>-spread.png`로 바꾼다. 카탈로그가 바뀌면 이미 찍은 책도 같이 다시 찍는다(뒷날개가 공유라서).

### 4. 찍기
```bash
python3 .claude/skills/textbook-spread/scripts/build.py .claude/skills/textbook-spread/assets/data/books/<책>.json [다른 책.json ...]
```
- 겹침이 있으면 이유를 찍고 멈춘다. 사용자가 그래도 가자고 하면 `--allow-dup`.
- 결과: `spread_<slug>.html`, `out3/spread_<slug>.png`, `out3/check_<slug>_symbol.png`, `art/thumbs/<slug>-spread.png`, `board_spread.html`(전체 펼침면), `board_check.html`(검증용).
- 찍은 뒤 바뀐 구역을 잘라서 직접 본다(R31). 줄 끝 한 글자 떨어짐, 겹침, 넘침이 흔한 실수다.

### 5. 사용자 검증
`board_check.html` 링크를 준다(http로 서빙: workdir에서 `python3 -m http.server`). 보드에는 책마다 **그림 크롭 · 앞표지 문구 3묶음 · 뒤표지 문구 2묶음 · 수록 내용 번호 목록**만 있다. 사용자가 "3번 빼", "이 문구 굵게"처럼 말하면 JSON만 고치고 다시 찍는다. 규격을 바꾸는 지시(위치 · 글꼴 · 선)는 템플릿이나 build.py를 고치고, 이미 찍은 모든 책을 다시 찍는다. 고친 룰은 `references/rules.md`에 한 줄 더한다.

## 보고
한 일 1~2줄 + 검증 보드 링크. 그림 · 문구에서 사용자 판단이 필요한 것(상징 후보, 해석이 둘인 문구)만 따로 묻는다.
