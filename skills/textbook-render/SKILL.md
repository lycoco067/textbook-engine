---
name: textbook-render
description: 완성 원고(claudedocs/<책>/chapters)를 흑백고딕 기본 규격의 교재 PDF로 찍는다. 통합본·장 단독·앞뒤부속·목차·버전 도장·렌더 전 관문·쪽 실측 검수·중복 진단까지. "PDF 뽑아", "렌더해", "통합본 다시", "이 장만 찍어", "컬러로", "몇 쪽 나와", "버전 도장", "중복 진단" 같은 말이 나오면 이름을 안 대도 이 스킬을 쓴다. 원고 문장을 고치는 일은 textbook-edit 몫이다.
---

# 교재 렌더

모든 명령은 프로젝트 루트에서 `BOOK_ROOT`로 책 폴더를 가리켜 돌린다. 책마다 다른 값은 `$BOOK_ROOT/book.conf` 하나에 둔다(`scripts/book.conf.example`).

```bash
ENGINE=.claude/skills/textbook-render
BOOK_ROOT=claudedocs/<책> bash $ENGINE/scripts/render_book.sh          # 통합본 (흑백 기본, 컬러는 끝에 color)
BOOK_ROOT=claudedocs/<책> bash $ENGINE/scripts/render_chapter.sh 7     # 장 단독, "2부"면 부 단위
BOOK_ROOT=claudedocs/<책> python3 $ENGINE/scripts/verify_book.py       # 쪽·목차·참조 실측 검수
BOOK_ROOT=claudedocs/<책> python3 $ENGINE/scripts/dedup_report.py      # 장 사이 중복 진단
```

## 관문

`render_book.sh`는 렌더 전에 `proof_gate.py`를 돌리고, 걸리면 PDF를 만들지 않는다. 걸리는 것: 교정 도장(`_edit/report.md`) 없음, `(삭제)`·`[판독` 잔여, `**` 짝 안 맞음, 출처 범위 표기(`-`). 룰 검증(textbook-audit) 도장도 확인한다.

## 구성

| 위치 | 무엇 |
|---|---|
| `scripts/render_bw.py`, `bw_gothic.py` | 흑백고딕 본문 빌드 |
| `scripts/make_toc.py`, `make_backmatter.py`, `make_bw_backmatter.py` | 목차, 뒷부속(인용 출처 색인·찾아보기·용어 해설) |
| `scripts/version_stamp.py` | `종합본/vN` 쌓기와 반표제지 버전 도장 |
| `scripts/proof/` | 장별 proof 킷(ASR 치환표 `asr_fixes.yml`, 보호어 `keep.yml`, 용어 린트) |
| `scripts/bw/` | 출처 약어·출처 표기(장·절) 정규식(`make_book.py`의 BIBLE·REF). 사전과 뒷부속 스크립트가 import한다 |
| `assets/` | 표지·앞부속·뒷부속 템플릿, 본문 css. 안내는 `assets/README.md` |

## 필요한 것

python3, weasyprint(PATH에 있거나 `WEASY` 환경변수), 한글 글꼴(Apple SD Gothic Neo 또는 Noto Sans KR, Noto Serif KR).
