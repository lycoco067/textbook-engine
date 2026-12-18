#!/usr/bin/env python3
"""
Gemini API (Nano Banana Pro)를 사용한 교재 이미지 생성 스크립트
"""

import os
import base64
import time
from pathlib import Path

# google-genai 패키지 필요: pip install google-genai
try:
    from google import genai
    from google.genai import types
except ImportError:
    print("google-genai 패키지를 설치해주세요:")
    print("pip install google-genai")
    exit(1)

# API 키 설정
API_KEY = os.environ.get("GEMINI_API_KEY", "")

# 출력 디렉토리
OUTPUT_DIR = Path(__file__).parent / "images"
OUTPUT_DIR.mkdir(exist_ok=True)

# 이미지 프롬프트 정의
PROMPTS = [
    {
        "filename": "01_bible_structure.png",
        "aspect_ratio": "16:9",
        "prompt": """Infographic style illustration, split screen comparison:

LEFT SIDE (light cream background #FFFDF5):
- Title in Korean: "선 (善)"
- Large white/gold circular symbol representing light
- Icons: Cross, crown, paradise garden
- People icons showing all colored gold/bright
- Text: "하나님의 나라" (Kingdom of God)
- Sub-text: "생명의 부활"

RIGHT SIDE (dark gray background #4A4A4A):
- Title in Korean: "악 (惡)"
- Large dark circular symbol representing darkness
- Icons: Chains, flames, skull
- People icons all grayed out
- Text: "저주의 나라" (Kingdom of Curse)
- Sub-text: "심판의 부활"

Center dividing line: Golden vertical bar

Style: Clean educational infographic, NotebookLM visual style
Black borders (3px), rounded corners (16px), flat vector illustration
Typography: Bold sans-serif for Korean text
No photorealistic elements"""
    },
    {
        "filename": "02_three_kingdoms_curse.png",
        "aspect_ratio": "16:9",
        "prompt": """Educational infographic showing three connected realms:

Title: "저주의 나라 3가지" (Three Kingdoms of Curse)

Three large circular zones connected by arrows:

ZONE 1 (Left, blue-gray #6B7280):
- Label: "음부 (Hades)"
- Icon: Descending figure into darkness
- Duration badge: "6천년"
- Entry method: "죽어서 입장"

ZONE 2 (Center, dark red #7F1D1D):
- Label: "짐승의 나라"
- Icon: Beast/dragon silhouette
- Duration badge: "42달 (후3년반)"
- Entry method: "산채로 입장"

ZONE 3 (Right, black with fire #1F2937):
- Label: "지옥"
- Icon: Eternal flames
- Duration badge: "∞ 영원"
- Entry method: "부활 후 입장"

Arrows connecting: ZONE 1 → ZONE 2 → ZONE 3

Background: Cream #FFFDF5 with subtle dark gradient at bottom
Border: 3px solid black, rounded 16px
Style: Clean educational infographic, dramatic but not scary, theological diagram"""
    },
    {
        "filename": "03_hell_entry_timeline.png",
        "aspect_ratio": "16:9",
        "prompt": """Timeline infographic showing two entry points:

Title: "지옥 입장 순서" (Order of Entry to Hell)

Horizontal timeline bar spanning left to right:
- Starting point: "재림" (Second Coming)
- Middle point: "천년왕국" (Millennium)
- End point: "영원" (Eternity)

FIRST ENTRY (marked with "1차"):
- Position: Right after "재림"
- Icon: Figure being transformed (glowing outline)
- Label: "변화체로 입장"
- Scripture reference: "계 19:20"
- Color accent: Orange #F97316

SECOND ENTRY (marked with "2차"):
- Position: After "천년왕국"
- Icon: Figure rising from grave
- Label: "부활체로 입장"
- Scripture reference: "계 20:13-15"
- Color accent: Red #DC2626

Between entries: "천년" (1000 years) duration marker

Destination zone: "지옥 (불못)" with flame icon

Background: Cream #FFFDF5
Timeline bar: Dark gray with gold markers
Style: Clean educational timeline, NotebookLM visual style"""
    },
    {
        "filename": "04_resurrection_types.png",
        "aspect_ratio": "1:1",
        "prompt": """Side-by-side comparison card infographic:

Title: "두 가지 부활" (Two Types of Resurrection)

LEFT CARD (Golden background #FEF3C7):
- Header: "생명의 부활"
- Large icon: Rising figure with golden light rays
- Key text: "신령한 몸"
- Scripture: "고전 15:44"
- Destination icon: Crown with "천국"

RIGHT CARD (Dark gray background #374151):
- Header: "심판의 부활"
- Large icon: Figure in chains, descending
- Key text: "저주의 몸"
- Scripture: "마 25:41"
- Destination icon: Flames with "지옥"

Center: "VS" divider

Reference at bottom: "요한복음 5:29"

Border: 3px solid black, rounded 24px
Style: Clean educational comparison, dramatic contrast"""
    },
    {
        "filename": "05_john_5_29_verse.png",
        "aspect_ratio": "16:9",
        "prompt": """Scripture highlight card:

Background: Deep navy blue #1E3A5F with subtle light rays from center

Center content:
- Book icon at top
- Korean text large and prominent:
  "선한 일을 한 자는 생명의 부활로
   악한 일을 한 자는 심판의 부활로 나오리라"
- Attribution: "요한복음 5:29"

Visual elements:
- Left side: Soft golden glow representing "생명의 부활"
- Right side: Subtle red/orange glow representing "심판의 부활"
- Ancient scroll texture overlay (very subtle)

Typography:
- Main verse in traditional Korean serif font
- Large, centered, white text
- Attribution in smaller gold text

Border: 4px gold #C9A962 border, rounded 16px
Style: Reverent, scripture-focused, elegant"""
    },
    {
        "filename": "06_beast_kingdom.png",
        "aspect_ratio": "16:9",
        "prompt": """Infographic showing the Beast Kingdom period:

Title: "짐승의 나라" (Kingdom of the Beast)

Main visual - Timeline section:
- Left marker: "재림" (Second Coming)
- Right marker: "천년왕국 시작"
- Duration bar between: "후 3년 반 (42달)"
- Color: Dark crimson #7F1D1D

Center illustration:
- Three menacing figures in silhouette (용, 짐승, 거짓선지자)
- Number "666" subtly integrated
- Dark atmospheric clouds

Key information boxes:
- Box 1: "지배자: 용 + 짐승 + 거짓선지자"
- Box 2: "입장자: 쭉정이, 가라지"
- Box 3: "성경 근거: 계시록 17:10, 16:13"

Contrast box (lighter):
- "대치되는 곳: 하나님의 예비처 (계 12:6)"

Background: Gradient from cream top to dark bottom
Style: Dramatic theological infographic, ominous but educational
Border: 3px solid black"""
    },
    {
        "filename": "07_hades_explanation.png",
        "aspect_ratio": "16:9",
        "prompt": """Educational concept card:

Title: "음부 (Hades)"

Main visual:
- Circular central icon: Downward-pointing arrow into dark void
- Surrounding: Shadowy figures waiting
- Atmosphere: Deep gray-blue #374151

Four info boxes arranged around center:

Box 1 (top-left):
- Icon: Clock/hourglass
- Text: "기간: 6천년간"

Box 2 (top-right):
- Icon: Gravestone
- Text: "입장 조건: 반드시 죽어서"

Box 3 (bottom-left):
- Icon: People silhouettes
- Text: "대상: 예수 안 믿고 죽은 자"

Box 4 (bottom-right):
- Icon: Gavel/scales
- Text: "결말: 백보좌 심판 때 내어줌"

Scripture reference at bottom:
"바다와 사망과 음부도 그 가운데서 죽은 자들을 내어주고" - 계시록 20:13

Background: Dark gradient, mysterious but not scary
Border: 3px solid black, rounded 16px
Style: Clean educational infographic"""
    },
    {
        "filename": "08_matthew_25_41_verse.png",
        "aspect_ratio": "16:9",
        "prompt": """Scripture highlight card with dramatic presentation:

Background: Deep black #0F0F0F with subtle flame effects at bottom

Center content:
- Flame icon at top (stylized, not realistic)
- Korean text prominent:
  "저주를 받은 자들아 나를 떠나
   마귀와 그 사자들을 위하여 예비된
   영영한 불에 들어가라"
- Attribution: "마태복음 25:41"

Visual elements:
- Subtle orange/red glow from bottom
- Dark silhouettes of figures on sides
- "왼편에 있는 자들" label at top

Typography:
- Main verse in bold Korean font
- White text with subtle red tint
- Attribution in gold

Context note at bottom: "재림 때 주님의 선언"

Border: 4px dark red #7F1D1D border, rounded 16px
Style: Solemn, dramatic, warning tone"""
    },
    {
        "filename": "09_full_summary.png",
        "aspect_ratio": "16:9",
        "prompt": """Comprehensive summary infographic:

Title: "저주의 나라 전체 구조"

Main layout - Vertical flow chart:

TOP SECTION (Light):
- "현재 시대" (6천년)
- Left path: "믿는 자 → 낙원" (gold arrow)
- Right path: "불신자 → 음부" (gray arrow)

MIDDLE SECTION (Transitional):
- Event marker: "재림" (Second Coming star burst)
- Split into two:
  - "알곡 → 육체 구원" (gold)
  - "쭉정이 → 짐승의 나라 (42달)" (red)

LOWER SECTION (Dark):
- "1차 지옥 입장" (after 재림)
- "천년왕국" (period marker)
- "2차 지옥 입장" (after 천년)

BOTTOM SECTION (Darkest):
- "지옥 (영벌)" with infinity symbol
- Flame icons

Legend box showing:
- Yellow/Gold = Salvation path
- Gray/Red = Curse path

Scripture references in corners: 요 5:29, 계 19:20, 계 20:13-15, 마 25:41

Background: Gradient from cream (top) to dark (bottom)
Style: Comprehensive educational diagram
Border: 3px solid black"""
    },
    {
        "filename": "10_body_comparison.png",
        "aspect_ratio": "1:1",
        "prompt": """Comparison infographic card:

Title: "부활체 비교"

Split design - Left and Right:

LEFT HALF (Golden background #FEF3C7):
- Header: "신령한 몸"
- Large icon: Radiant human silhouette with light rays
- Sub-text: "영광의 몸"
- Scripture: "고전 15:44"
- Path indicator: Arrow pointing up to "천국"
- Characteristic: "생명의 부활"

RIGHT HALF (Dark background #1F2937):
- Header: "저주의 몸"
- Large icon: Dark human silhouette with chains
- Sub-text: "심판의 몸"
- Scripture: "마 25:41"
- Path indicator: Arrow pointing down to "지옥"
- Characteristic: "심판의 부활"

Center divider: Vertical golden line

Bottom note: "모든 사람은 반드시 하나의 몸으로 부활한다"

Border: 3px solid black, rounded 24px
Style: Clear contrast, educational, theological"""
    }
]


def generate_image(client, prompt_data: dict) -> bool:
    """단일 이미지 생성"""
    filename = prompt_data["filename"]
    aspect_ratio = prompt_data["aspect_ratio"]
    prompt = prompt_data["prompt"]

    output_path = OUTPUT_DIR / filename

    print(f"\n{'='*50}")
    print(f"생성 중: {filename}")
    print(f"비율: {aspect_ratio}")

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash-exp-image-generation",  # 이미지 생성 지원 모델
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
            )
        )

        # 응답에서 이미지 추출
        for part in response.candidates[0].content.parts:
            if hasattr(part, 'inline_data') and part.inline_data:
                image_data = part.inline_data.data
                with open(output_path, "wb") as f:
                    f.write(base64.b64decode(image_data) if isinstance(image_data, str) else image_data)
                print(f"✅ 저장 완료: {output_path}")
                return True

        print(f"⚠️ 이미지 데이터 없음: {filename}")
        return False

    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        return False


def main():
    print("=" * 60)
    print("Gemini API 이미지 생성 스크립트")
    print("=" * 60)
    print(f"출력 디렉토리: {OUTPUT_DIR}")
    print(f"생성할 이미지: {len(PROMPTS)}개")

    # 클라이언트 초기화
    client = genai.Client(api_key=API_KEY)

    success_count = 0
    fail_count = 0

    for i, prompt_data in enumerate(PROMPTS, 1):
        print(f"\n[{i}/{len(PROMPTS)}]", end="")

        if generate_image(client, prompt_data):
            success_count += 1
        else:
            fail_count += 1

        # API 요청 간 딜레이
        if i < len(PROMPTS):
            time.sleep(2)

    print("\n" + "=" * 60)
    print(f"완료! 성공: {success_count}, 실패: {fail_count}")
    print(f"이미지 위치: {OUTPUT_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
