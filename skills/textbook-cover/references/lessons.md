# 표지 만들기: 실측 노하우

첫 실행(2026-10-14, `claudedocs/<책>/표지시안/`)에서 겪은 것들. 3단계 작업 중 막히면 여기부터 본다.

## 1. 레퍼런스 글꼴 분위기 → 눈누 글꼴 대응표

| 레퍼런스 글꼴 분위기 (예) | 눈누 글꼴 (id) | 파일 / 비고 |
|---|---|---|
| 얇은 모던 세리프 제목 ("아주 오래된 질문들") | 함렛 (757) Light·ExtraLight | `Hahmlet-Light.woff2`. 레퍼런스와 맞대 보면 Light가 가장 비슷했다 |
| 고딕 블랙레터·고대비 디스플레이 세리프 ("Memento Vivere") | 우아한 세리프 (1800) | `GraceSerif-Regular.woff2`. 글자 폭이 넓어서 한 줄 다섯 글자면 148px가 한계다. `scaleY(1.3)`로 세로를 늘리면 블랙레터처럼 길쭉해진다 |
| 압축 고대비 세리프 | 스텔라체 (1907) | `Stellar_Serif_Bold_Condensed.woff2` |
| Century Gothic·Futura 같은 기하 산세리프 | 에스코어드림 (223) 1Thin~9Black | `S-CoreDream-*`. 원형 ㅇ이 기하 산세리프 느낌을 그대로 낸다 |
| 단정한 책 명조 + 세로쓰기 ("문신과 무신") | 을유1945 (620) | 세로쓰기가 정상으로 나온다. 한자도 들어 있다 |
| 부제·작은 본문 명조 | 마루 부리 (487) | `hangeul.pstatic.net/hangeul_static/webfont/MaruBuri/MaruBuri-{ExtraLight,Light,Regular,SemiBold,Bold}.woff2` |
| 굵은 고딕 제목 ("몰락의 시간") | 본고딕 (34) = Noto Sans KR 700 | 눈누 페이지는 구글 링크라 `github.com/google/fonts/raw/main/ofl/notosanskr/NotoSansKR%5Bwght%5D.ttf` 를 받는다 |
| 굵은 기하 산세리프 (Futura Bold) | 지마켓 산스 Bold, 페이퍼로지 (1456) 7Bold~9Black | |
| 판타지·게임·다크 | 넥슨 워헤이븐 (1292), 빛의계승자체 (442), 날선체 (1912) | 날선체는 글자 수가 적은 부분 글꼴이다 |
| 클래식 바탕 | 순바탕 (289), 리디바탕 (324), 경기천년바탕 (13), 국민대 성곡 세리프 (1863) | |
| 붓글씨 **한자** (文·武 같은 큰 붓 한자) | 눈누에 한자 들어간 붓 글꼴이 없음 → 구글 Ma Shan Zheng | `github.com/google/fonts/raw/main/ofl/mashanzheng/MaShanZheng-Regular.ttf`. 神·魔처럼 간체·번체가 같은 글자만 쓴다 |

가는 기하 산세리프·명조 대부분은 한자가 없어서 시스템 글꼴로 대체돼 보인다. 한자가 들어 있는 건 을유1945, 경기천년바탕, 함초롬바탕, 조선궁서체, 에스코어드림이다.

2차 실행(세 권)에서 맞대 보고 고른 것:
- 소프트한 굵은 명조 제목("두 번째 엔딩"): 함렛 Bold
- 굵은 압축 고딕 세로 제목("빨간 책"): 검은고딕(Black Han Sans, 구글)
- Poppins류 굵은 기하 산세리프("Standing Out"): 지마켓 산스 Bold, 이탤릭 세리프 한 단어는 함렛 Light + `skewX(-12deg)`
- 압축 굵은 포스터 제목(픽사·올리 모스풍): 페이퍼로지 9Black, 검은고딕
- 9Marks 계열 단정한 산세리프: 에스코어드림 3Light~5Medium

## 2. 실패했던 것

- **병렬 서브에이전트가 멈춤:** 세 권을 동시에 맡긴 에이전트들이 렌더까지 해 놓고 2시간 넘게 아무 응답이 없었다. 기다리지 말고 각 폴더의 `out/` 수정 시각을 본다. 결과가 있는데 20분 넘게 조용하면 멈추고, 남은 책은 메인에서 직접 마친다. 끝으로 표지에 들어간 문장이 원고에 실제로 있는지 `grep -rl -- "<문장>" <책폴더>`로 확인한다.

- **글꼴을 "느낌"으로 고르면 사용자가 바로 알아본다**("글꼴이 다 별로야"). 반드시 `font_sheet.py`로 레퍼런스 제목 크롭 옆에 후보를 같은 크기로 놓고 고른다.
- **CDN 404:** `webfontworld` 경로(gmarket·kopub·chosunilbo·ridibatang·sandoll)는 404가 났다. 눈누 상세 페이지에 있는 `cdn.jsdelivr.net/gh/projectnoonnu/...` 주소를 쓰면 된다(`noonnu.py`가 그걸 뽑는다). 지마켓 산스: `fastly.jsdelivr.net/gh/projectnoonnu/noonfonts_2001@1.1/GmarketSans{Light,Medium,Bold}.woff`.
- **세로쓰기에서 글자가 눕는 글꼴:** 김정철명조, 함초롬바탕은 `writing-mode: vertical-rl`에서 글자가 옆으로 누웠다. 세로 제목은 을유1945, 마루 부리, 본명조로 한다.
- **한 줄 제목이 넘치거나 두 줄로 접힘:** 한글은 1em 폭에 가깝다. `white-space:nowrap`을 주고, 글자 수에 맞게 폰트 크기를 직접 계산한다. 가운데 정렬 박스는 넉넉히 넓게(`left:-500px;width:2000px`) 잡아야 넘친 글자가 가운데 남는다.
- **사선으로 돌린 글자 배치:** `transform:translate(x,y) rotate(-33deg)`의 기준점은 줄 상자의 왼쪽 위다. 실제 글자 기준선은 법선 방향으로 약 0.85em 아래에 있다. 진행 방향 u=(cosθ,−sinθ), 법선 n=(sinθ,cosθ)로 경계선과 만나는 점을 먼저 계산하고, 거기서 거꾸로 원점을 구한다. 눈대중으로 놓으면 흰 글자가 흰 면으로 넘어간다.
- **SVG 뱀·실루엣 구멍:** 몸통과 머리를 한 path에 넣으면 겹친 부분이 감김 방향 때문에 뚫린다. 머리는 따로 그린다.
- **양쪽 정렬 단락:** `text-align:justify;text-align-last:justify`만 주면 한글이 음절 단위로 쪼개진다. `word-break:keep-all`을 같이 준다.
- **크롬 MCP의 javascript_tool:** 반환값에 쿼리스트링·쿠키처럼 보이는 문자열이 있으면 `[BLOCKED]`로 막힌다. 눈누는 `noonnu.py`(curl과 같은 방식)로 읽는 게 빠르다. 사용자가 "크롬 엠씨피로" 받으라고 하면 크롬으로 눈누를 열어 보여 주고, 실제 파일은 그 페이지에 나온 주소로 받는다.
- **캡처가 "저장이 안 됐다":** 실제로는 바탕화면에 저장돼 있었다. 파인더가 이름순이라 S 줄에 묻혔을 뿐이다(보기 > 정렬 기준 > 추가된 날짜). 붙여 넣은 이미지가 옛 캡처일 수도 있으니 메시지의 `[Image: source: ...]` 경로와 시각을 확인한다.

## 3. 레퍼런스 좌표 → 1000×1500 표지 좌표

레퍼런스 스크린샷의 표지 영역이 (x0..x1, y0..y1)이면:
`X = (x − x0) × 1000/(x1 − x0)`, `Y = (y − y0) × 1500/(y1 − y0)`.
레퍼런스가 2:3이 아니면(포스터 4:5 등) 세로는 늘려서 같은 비율 위치에 둔다. 제목·그림·작은 글자의 위치를 이렇게 숫자로 옮긴 뒤 CSS `left/top`에 넣고, 렌더를 보고 고친다.

색은 눈대중하지 말고 뽑는다:
```python
from PIL import Image
im = Image.open("ref/ref_1.png").convert("RGB"); print('#%02x%02x%02x' % im.getpixel((30, 60)))
```

## 4. 그림 만들기

- **평면 벡터 레퍼런스**(실루엣, 빛 원뿔, 사선 면, 기하 도형): SVG로 직접 그린다. 사람 실루엣은 머리 원 + 몸통 path 정도면 충분하다.
- **판화·사진 레퍼런스:** `wm_get.py search`로 위키미디어 커먼즈에서 Public domain / CC0만 찾는다. 이번에 쓴 것:
  - 인물 판화: "John Milton Met DP886207.jpg", "Dante Alighieri bulino.jpg" 같은 옛 초상 판화
  - 건축: "Cologne Cathedral - DPLA - c680205fd3e906cf65fbb38abeec66b2.jpg"
  - 옛 목판화: 뒤러 목판화 연작
- **누끼(배경 제거):** `from rembg import remove, new_session; out = remove(img, session=new_session("birefnet-general"))`. 모델은 `~/.u2net`에 이미 있다. 판화 얼굴은 머리 위부터 턱까지 넉넉히 잘라 누끼를 따고 턱선에서 평평하게 자르면 "선 위로 고개를 내민" 모양이 된다. 가장자리에 배경 조각이 남으면 그 부분만 잘라 낸다.
- **어두운 고대비 사진 톤**(Memento Vivere 성당): 하얗게 날아간 사진은 감마만으로는 안 어두워진다. 원본 흑백에 CLAHE(`cv2.createCLAHE(3.0,(12,12))`)를 걸고 `((v−0.25)/0.75)^2 × 235` 곡선을 쓴다.

## 5. 프로젝트 기본값

- 저자 이름과 발행처는 사용자에게 받은 값을 글자 그대로 쓴다. 지어내지 않는다.
- 표지 시안 폴더: `claudedocs/<책>/표지시안/` (ref/, fonts/, art/, covers.html, out/).
- 여러 책에 두루 쓸 후보 레퍼런스: `claudedocs/교재_표지_레퍼런스_후보/` (주제별 하위폴더, 예: `길/`).
- 표지에 들어가는 작은 본문은 그 책 원고(`claudedocs/<책>/chapters/*.md` 또는 `md/`)에서 글자 그대로 옮긴다.
- 제목은 원고 속 실제 주장 + 사람들이 검색하는 말(구글·유튜브 자동완성 `suggestqueries.google.com/complete/search?client=firefox&hl=ko&gl=kr&q=`, 유튜브는 `&ds=yt`)로 정했다. 같은 말에 표기가 둘이면 검색해 보고, 다른 낱말로만 잡히는 표기는 피하고 그 뜻으로 검색되는 표기를 제목에 쓴다.
