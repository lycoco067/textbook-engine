# 병렬 집필자에게 넘길 브리프 (단계 4)

부 하나를 맡는 작가 에이전트에게 그대로 붙여 넣는 틀이다. **최대 3조.** 3조가 끝나야 다음 3조를 띄운다.

---

## 브리프 틀

```
너는 「<책 제목>」 제<N>부(<M>~<K>장)를 집필한다.

## 규약 (SSOT: 복사본을 만들지 말고 이 경로를 읽어라)
.claude/skills/textbook-rules/rules/60_writing-spec.md      챕터 뼈대·도식 작도
.claude/skills/textbook-rules/rules/40_style.md      문장 원칙
.claude/skills/textbook-rules/rules/41_honorific-style.md    본문 존댓말 (정본)
claudedocs/<책>/glossary.md               용어 정본
claudedocs/<책>/doctrine.md               핵심 주장 SSOT
.claude/skills/textbook-rules/rules/30_author-patterns.md   저자 손교정 패턴 (집필 때부터 적용)
.claude/skills/textbook-rules/rules/10_core-claims-guard.md   핵심 주장 가드 (최우선)

## 저본
$BOOK_ROOT/stt/<원고ID>.txt   ← 이 원자료가 실제로 말한 것

## 산출
$BOOK_ROOT/chapters/NN_제목.md
첫 줄은 `# 제N장 · 제목`. 목차.md의 제목과 한 글자도 달라선 안 된다.

## 경계표 (이걸 어기면 인접 장과 같은 내용을 두 번 쓴다)
| 장 | 맡는 것 | 금지 |
|---|---|---|
| 30 | 인물·사건 | 공간·기간 서술 |
| 31 | 공간·기간 | 인물 재소개 |

## 공유 파일: 절대 직접 수정 금지
glossary.md · doctrine.md · keep.yml · asr_fixes.yml
고칠 것이 있으면 $BOOK_ROOT/refs/pending_<네이름>.md 에 제안만 쌓아라.

## 관통 원칙 넷 (위반 시 즉시 차단)
1. STT가 이긴다. 겹침을 피하려 원자료가 실제로 말한 것을 자르면 명제가 무너진다.
   지침과 어긋나면 STT를 따르고 어긴 사실과 이유를 원고 끝에 밝혀라.
2. doctrine이 STT를 이기는 경우는 하나: 여러 원자료를 가로질러 확정된 핵심 주장과
   한 원자료의 말실수가 충돌할 때. 바꾼 자리를 전부 기록해라.
3. 정타는 산문에만. 인용 블록(>)은 원문 표기를 그대로 둔다.
4. 인용 출처는 발화 순서가 아니라 논지로 검증한다. 화자가 말하다 스스로 고치는 경우가 있다.

## 문체
본문 산문은 존댓말(합니다체 주력, 해요체 섞음). `proof.py --report-only` 존댓말 100%.
화자 = 저자 1인칭. 저자를 「강연자는 ~」처럼 3인칭으로 쓰지 마라.

## 도식은 그리지 마라
본문이 확정된 뒤 별도로 그린다. 먼저 그리면 본문이 그림에 끌려간다.

## 마감
python3 .claude/skills/textbook-render/scripts/proof/proof.py <원고>
hanspell 제안은 자동 반영 금지. <원고>.hanspell.txt 를 사람이 고른다.
```

---

## 회수할 때 확인할 것

- [ ] `# 제N장 · 제목`이 목차.md와 일치
- [ ] 타임스탬프(`출처: 0:00`) 잔존 0건
- [ ] 종결어미 존댓말 100%
- [ ] 인용 블록 원문 표기 유지
- [ ] `refs/pending_<작가>.md`에 쌓인 제안 회수 후 한 사람이 공유 파일에 반영
- [ ] 인접 장과 닫는 문장·비유가 겹치지 않음 (단계 6 통독에서 재확인)
