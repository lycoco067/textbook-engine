# textbook-images - AI 이미지 프롬프트 가이드

`/textbook-v2 --images` 플래그 사용 시 참조되는 이미지 프롬프트 생성 가이드입니다.

---

## 🔴 한글 최소화 원칙

AI 이미지 모델은 한글을 정확히 렌더링하지 못합니다.

| 허용 ✅ | 금지 ❌ |
|---------|---------|
| 숫자: 1, 2, 100% | 긴 한글 문장 |
| 영어: Hades, Hell | 5글자 이상 한글 |
| 짧은 한글: 선, 악 (2-3글자) | 긴 인용 텍스트 |

**대안**: 긴 텍스트 → 아이콘 + 영어 라벨 / PDF 캡션에서 한글 설명

---

## API 정보

| 항목 | 값 |
|------|-----|
| **모델** | `gemini-3-pro-image-preview` |
| **가격** | ~$0.039/image |
| **해상도** | 1K, 2K, 4K |
| **비율** | 1:1, 16:9, 9:16, 4:3 |

---

## 프롬프트 템플릿

### 1. 통계 비교 (Before/After)

```
Infographic, split screen comparison:

LEFT (dark #4A4A4A):
- Title: "[Year]" (English)
- People icons showing [X]% (grayed)
- Large: "[Number]"

RIGHT (cream #FFFDF5):
- Title: "Today" (English)
- People icons showing [Y]% (colored)
- Large: "[Number]"

Style: Clean educational, minimal text, English labels only
```

### 2. 프로세스/순서

```
Educational infographic, process flow:

Title: "[Process Name]" (English)

Steps [horizontal/vertical]:
1. [Icon] "[Step 1]" (English label)
2. [Icon] "[Step 2]" (English label)
3. [Icon] "[Step 3]" (English label)

Arrows connecting steps
Colors: Primary #4A90D9, Secondary #F5A623, BG #FFFDF5
Style: Flat design, icons-first, minimal text
```

### 3. 타임라인

```
Historical timeline infographic:

Title: "[Timeline Title]" (English)

Timeline bar: [Start] to [End]

Events with icons:
- [Year]: [Icon] + English label (1-2 words)
- [Year]: [Icon] + English label

Style: Cream BG #FFFDF5, black timeline, colored markers
Numbers for dates, icons for events
```

### 4. 핵심 개념 카드

```
Educational concept card:

Large icon: [Emoji/Icon]
Title: "[Concept]" (English or 2-3 Korean chars)
Statistic: "[Number]" large bold (#4A90D9)
Subtitle: "[Description]" (English)

3 icons representing key points

BG: Cream #FFFDF5, Border: 3px black, radius 16px
Icon-based design, avoid long text
```

### 5. 분류 구조 (분야 특화)

```
Category structure infographic:

Title: "[Category]" (English)

Visual hierarchy:
- [Icon] [Category] → numbered sub-items
- Color coding by type

Colors (분류 6개 예시):
- 분류 1: #D4A373
- 분류 2: #A8DADC
- 분류 3: #E9C46A
- 분류 4: #F4A261
- 분류 5: #E76F51
- 분류 6: #2A9D8F

English category names, numbers for quantities
```

---

## 색상 팔레트

```css
--nb-primary: #4A90D9;      /* 블루 */
--nb-secondary: #F5A623;    /* 오렌지 */
--nb-success: #7ED321;      /* 그린 */
--nb-bg-cream: #FFFDF5;     /* 크림 */
--nb-bg-dark: #4A4A4A;      /* 다크 */
--nb-border: #333333;       /* 테두리 */
```

---

## 출력 형식

`--images` 플래그 사용 시 생성되는 파일:

**경로**: `.claude/skills/textbook-figure/assets/prompts/[제목]_prompts.md`

```markdown
# 이미지 프롬프트: [교재 제목]

> 원본: [URL]
> 생성일: [날짜]

---

## Image 1: [이미지 제목]

**파일명**: `01_[영문명].png`
**비율**: 16:9
**해상도**: 2K

**프롬프트**:
[프롬프트 내용]

**한글 캡션** (PDF용):
*Figure 1.1: [한글 설명]. (출처: 강의 00:00)*

---
```

---

## 워크플로우

```
1. /textbook-v2 [URL] --images
   ↓
2. 교재 마크다운 생성 → claudedocs/textbook/[제목].md
   ↓
3. 프롬프트 생성 → .claude/skills/textbook-figure/assets/prompts/[제목]_prompts.md
   ↓
4. 사용자: Gemini API로 이미지 생성 (수동)
   ↓
5. 이미지 검증 (Claude에게 텍스트 확인)
   ↓
6. 검증 통과 → claudedocs/textbook/images/ 저장
   ↓
7. PDF 변환 (이미지 삽입)
```

---

## 이미지 삽입 마크다운

```markdown
<!-- IMAGE: 01_comparison.png -->
*Figure 1.1: 설명 (출처: 강의 05:30)*

[마크다운 대안 - 이미지 없을 때]
| 1820년 | 오늘날 |
|:------:|:------:|
| 👤👤👤👤👤👤👤👤👤🧑 | 🧑🧑🧑🧑🧑🧑🧑🧑🧑👤 |
| **12%** | **87%** |
```

---

## 검증 체크리스트

```
[✅] 모든 텍스트 정확히 렌더링
[✅] 깨진 한글 없음
[✅] 숫자/영어 올바르게 표시
[✅] 아이콘/시각 요소 명확
```

**깨진 한글 발견 시**: 영어로 대체 또는 텍스트 없는 아이콘 버전 재생성
