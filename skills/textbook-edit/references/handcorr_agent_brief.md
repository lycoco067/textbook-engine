# 손교정 사진 판독 브리프

BOOK=claudedocs/<책>
사진 폴더: $BOOK/교정/  (인쇄본 페이지에 저자가 펜으로 고친 사진)
원고: $BOOK/chapters/*.md  (인쇄본의 원문. 읽기만, 절대 수정 금지)

## 할 일 (배정된 chunk_NN.tsv의 사진 각각)
1. Read 툴로 사진을 본다. 손글씨가 작으면 sips로 잘라 확대해서 다시 본다
   (`sips -c H W --cropOffset Y X in.jpeg --out $SCRATCH/x.jpg`, 결과 파일은 자기 scratch 폴더에).
2. 페이지 하단 쪽번호, 오른쪽/왼쪽 탭의 장 번호를 읽는다.
3. 인쇄된 문장을 grep으로 chapters에서 찾아, 손글씨가 걸린 **문장(들)만** 원문 그대로 before에 복사한다(`**굵게**` 표기 그대로).
4. 손글씨(삽입·삭제·대체·화살표)를 반영한 문장을 after에 쓴다. 삽입문 자리는 손글씨가 적힌 곳이 아니라 **선이 인쇄 글줄에서 뽑혀 나온 시작점**이다. 선을 끝까지 따라가 찾고, 선이 안 보이면 q에 "자리 추정"을 적는다(룰: `.claude/skills/textbook-rules/rules/30_author-patterns.md` 「판독: 삽입 자리 = 선 시작점」). 손글씨 말 그대로 옮기고, 자연스럽게 잇기 위한 조사·어미만 최소로 맞춘다. 원고에 없는 내용을 지어내지 않는다. 띄어쓰기는 맞춤법대로.
5. 판독이 애매하거나 들어갈 자리가 불확실하면 q에 짧게 적는다(가장 그럴듯한 판독은 after에 반영).
6. 밑줄·동그라미만 있고 고친 말이 없으면 항목을 만들지 않는다. 손교정이 전혀 없으면 items는 빈 배열.

## 출력
$BOOK/교정_비교/parts/chunk_NN.json 에 JSON 배열 하나(UTF-8, ensure_ascii=False):
[{"no":"001","photo":"KakaoTalk_...jpeg","page":88,"chapter":"13장","items":[{"before":"...","after":"...","q":"(선택)"}]}]
- no·photo는 tsv 그대로. 사진 순서 유지, 사진 하나도 빠뜨리지 않는다.
- 저장 후 `python3 -I -c "import json;d=json.load(open('<경로>'));print(len(d))"`로 개수가 tsv 줄 수와 같은지 확인.

## 보고
한 줄: 저장 경로, 사진 수, 항목 수, q 개수. 다른 설명 금지.

## 주의 (원문 기준)
작업 트리의 chapters는 인쇄 뒤에 일부 고쳐진 상태다. before는 **인쇄된 사진 글자와 일치하는 원문**이어야 하므로
`git -C . show HEAD:"claudedocs/<책>/chapters/<파일명>"`으로 HEAD 원문을 보고 복사한다.
HEAD도 사진과 다르면 사진에 인쇄된 글자를 그대로 옮긴다.
