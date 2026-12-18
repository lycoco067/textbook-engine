---
name: textbook-dict
description: 교재 룰이 기대는 데이터(용어집·원어집·출처 표기집·말투사전 tsv/jsonl, 핵심 주장 순서표)를 만들고 갱신한다. 완성한 책(정본)의 원고와 손교정 기록에서 표를 다시 뽑을 때, "용어집 다시 만들어", "말투사전 갱신", "원어집 뽑아", "출처 표기집", "장절집", "용어 흔들린 데 찾아", "핵심 주장 보드 다시 그려", "교리 보드 다시 그려" 같은 말이 나오면 이름을 안 대도 이 스킬을 쓴다. 룰 문장 자체를 고치는 일은 textbook-rules 몫이다.
---

# 교재 사전

룰은 기준을 말하고, 이 스킬은 그 기준을 실제 사례로 채운다. 저자가 직접 고친 표현이 쌓일수록 룰이 촘촘해진다.

## 데이터 (assets/)

| 파일 | 무엇 | 만드는 스크립트 |
|---|---|---|
| `dictionary/glossary_canonN.tsv` | 표기 통일 목록 | `scripts/build_glossary_canon.py` |
| `dictionary/source-words_canonN.tsv` | 원어 음역 표기 | `scripts/build_original_words.py` |
| `dictionary/verse-links_canonN.tsv` | 어구와 출처 표기(장·절·쪽 등) 연결 | `scripts/build_verse_links.py` |
| `dictionary/tone-by-situation_canonN.jsonl`, `tone-by-situation_summary.md` | 손교정 전후 쌍(상황별) | `scripts/build_tone_data.py` |
| `core-claims/feast-order.md`, `core-claims/three-eras.md` | 핵심 주장 순서표(핵심 주장 가드의 기준) | 손으로 쓴다. 보드는 `scripts/doctrine_board.py` |

kit에 든 파일은 형식을 보여 주는 견본(앞 몇 줄)이다. 자기 책으로 다시 뽑아 채운다.

## 순서

1. 정본으로 삼을 책을 `textbook-rules/assets/canon-lock.txt`에 적는다.
2. 손교정 기록이 있으면 `textbook-handcorr`로 판독 JSON을 먼저 쌓는다(말투사전의 재료).
3. 위 스크립트를 프로젝트 루트에서 돌린다. 예: `python3 -I .claude/skills/textbook-dict/scripts/build_tone_data.py`
4. 새 책을 쓰기 전 `scripts/term_scan.py`로 책 사이 표기 흔들림을 찾아 용어집에 반영한다.

## 참고

- `references/WORKFLOW_glossary.md`, `references/WORKFLOW_tone-dictionary.md`: 표를 처음 만든 절차
- `references/guide_glossary.md`, `references/guide_core-claims-board.md`: 보드 보는 법
