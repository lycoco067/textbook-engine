# 가이드 2: 첫 원고까지 (엔진 단계 3~7)

목표: 목차(부·장)를 사용자와 함께 확정하고, 장마다 첫 원고를 쓰고, PDF를 뽑는다. 자세한 방법은 `.claude/skills/textbook-arrange`, `textbook-write`, `textbook-audit`, `textbook-render` 스킬에 있다.

파일 규칙 (엔진이 이 이름을 센다):
- 목차: `claudedocs/<책>/목차.md`. 형식은 `.claude/skills/textbook-render/assets/toc.sample.md` 그대로.
- 장 원고: `claudedocs/<책>/chapters/01_<장제목>.md`처럼 두 자리 번호. 형식은 `.claude/skills/textbook-rules/rules/60_writing-spec.md`의 「출력물 A」.

## 시작할 때 사용자에게

"이제 목차를 같이 짤게요. 책 전체를 큰 덩어리(부)부터 정하고, 그 안의 장을 정할 거예요."

## A. 목차 짜기 (여기서 꼭 사용자와 합의)

1. `00_소스목록.md`의 자료를 주제별로 묶어 부(3~6개) 후보를 보여 준다. 부마다 한 줄 요지와 들어갈 자료 번호를 붙인다.
2. 묻기: "이 순서가 읽는 사람에게 맞나요? 꼭 지키고 싶은 순서나 원리가 있으면 알려 주세요." (예: 역사 순서, 쉬운 것에서 어려운 것)
3. 사용자가 말한 원리는 이유와 함께 `BOOK.md`에 적고, 그 원리로 장 순서를 짠다.
4. 장마다 제목과 한 문장 요지, 근거 자료 번호를 붙여 보여 준다. 사용자가 자료를 더하거나 빼라고 하면 `00_소스목록.md`에서 찾아 반영한다.
5. 사용자가 "확정"이라고 하면 `목차.md`에 저장한다.

## B. 시험으로 한 장

1. 첫 장 하나만 `chapters/01_<제목>.md`로 쓴다. 원자료에 없는 내용은 넣지 않고, 무엇을 근거로 썼는지 자료 번호를 남긴다.
2. 장 PDF를 만들어 연다.

   ```bash
   python3 .claude/skills/textbook-edit/engine/run.py chapter claudedocs/<책> 01
   ```

3. 묻기: "말투, 길이, 제목 모양이 괜찮나요? 고칠 곳을 짚어 주세요." 짚은 곳은 `guide/3_edit.md`의 A로 고치고 룰에 한 줄씩 넣은 뒤 이 자리로 돌아온다. 이렇게 해야 나머지 장이 처음부터 그 말투로 나온다.

## C. 나머지 장과 초고 PDF (묻지 않고 한 번에)

목차와 장 원고가 있으면 표지·머리말·맺음말까지 모두 들어간 초고 PDF가 한 번에 나와야 한다. 아래를 순서대로 다 하고, 끝에 결과만 알린다. 사용자에게 중간에 묻지 않는다. 단, `머리말_취향.md`의 저자 정보가 비어 있으면 그것만 묻는다.

1. 사용자가 "다 써"라고 하면 부 단위로 나눠 나머지 장을 쓴다(`textbook-write`).
2. `book.conf`를 채운다: `BOOK_TITLE`, `BOOK_SUBTITLE`, `INSTITUTE`, `AUTHOR`, `OUT_PDF`(파일 이름). 저자·소속·출판사는 프로젝트 루트 `머리말_취향.md`에서 가져온다.
3. 머리말·맺음말: `머리말_취향.md`(말투·분량·고정 문구)를 먼저 읽고, 장마다 「한눈에 보기」에서 본문을 쓴다. 머리말은 4~5문단, 맺음말은 5~7문단이고, 책에 없는 말은 쓰지 않는다. `claudedocs/<책>/머리말맺음말_시안/머리말_본문.txt`, `맺음말_본문.txt`에 빈 줄로 문단을 나눠 저장한 뒤 돌린다.

   ```bash
   python3 .claude/skills/textbook-preface/scripts/build.py claudedocs/<책> "<BOOK_TITLE>" [맺음말 첫 줄 이름]
   ```

   렌더는 이 두 PDF(`머리말_시안.pdf`, `맺음말_시안.pdf`)를 자동으로 넣는다. 없으면 렌더가 멈춘다.
4. 표지: `textbook-spread`의 현재 디자인(점묘 상징 + 제목 + 앞표지 문구)으로 만든다. `.claude/skills/textbook-spread/assets/data/books/example.json`을 `<slug>.json`으로 복사해 원고에서 채운다(`front_top`, 앞뒤 문구, 수록 내용은 「한눈에 보기」 문장). 상징(`symbol`)과 강조색(`accent`)은 `registry.json`의 내 책들과 겹치지 않게 고르고 등록한다. 그다음 찍는다.

   ```bash
   python3 .claude/skills/textbook-spread/scripts/build.py .claude/skills/textbook-spread/assets/data/books/<slug>.json --workdir claudedocs/<책>/표지
   ```

5. 룰 검증 도장을 찍는다(`textbook-audit`, 마지막은 `audit.py stamp claudedocs/<책>`). 도장이 없으면 PDF가 나오지 않는다.
6. 초고 PDF를 만들고, 1쪽을 새 표지로 바꾼다.

   ```bash
   python3 .claude/skills/textbook-edit/engine/run.py render claudedocs/<책>
   # 책 JSON의 "book_pdfs"를 방금 나온 종합본 경로로 바꾼 뒤
   SPREAD_WORKDIR=claudedocs/<책>/표지 python3 .claude/skills/textbook-spread/scripts/front_cover.py .claude/skills/textbook-spread/assets/data/books/<slug>.json
   ```

   block 룰이 남았다고 멈추면 알려 준 장을 고치고 다시 돌린다. 도장 전에 모양만 보고 싶으면 `--skip-gate`로 미리보기를 뽑고 "도장 전 미리보기"라고 알린다. 결과는 `종합본/<책>_종합본_vN_<날짜>.pdf`에 쌓인다.
7. 알려 주기: 장 수, 쪽 수, PDF 위치. 그리고 "표지 문구, 머리말·맺음말에서 바꿀 곳을 짚어 주세요. 머리말 취향은 `머리말_취향.md`에 남겨 다음 책에도 써요."

신학이 아닌 책이면 신학 책 전용 엔진 룰(예: W01 "예수님께서", W04 성구 괄호, A18 구원 2·3갈래)은 `claudedocs/<책>/_edit/engine.json`에서 waive로 끈다.

## 끝났다는 표시

- [ ] `목차.md`가 사용자 확정으로 저장됐다
- [ ] 목차의 장마다 `chapters/`에 원고가 있다
- [ ] 표지·머리말·맺음말이 들어간 초고 PDF가 한 번 나왔다

다 채우면 `BOOK.md`에 `가이드: 3`을 적고 사용자에게 "이제 읽으면서 고칠 곳을 짚어 주세요"라고 한 뒤 `guide/3_edit.md`를 연다.
