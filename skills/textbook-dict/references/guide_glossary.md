# 용어 오타 잡기 사용설명서

원자료(강의·인터뷰·녹음 등) STT에서 잘못 들린 용어가 교정을 거치고도 책에 남는다. 이 문서는 그런 오타를 찾아 고치는 순서다. 금지 표기 표와 허용·저자확인 목록은 `.claude/skills/textbook-rules/rules/12_glossary.md`에 있다.

## 기준은 완료된 책

용어집은 완료된 책을 기준으로 한다. 기준 책은 정본 목록 `canon-lock.txt`에 적힌 책이다(사용자 지시 "정본을 락을 걸고 그걸 기준으로 용어집"). 진행 중이거나 빠진 책은 넣지 않는다. 스크립트는 이 책들의 굵은 글씨 낱말(4번 이상)과 glossary.md를 정본 용어로 삼고, 전 책에서 정본 용어와 한 글자만 다른 드문 꼴을 후보로 뽑는다.

진행 중인 책은 기준에 넣지 않고 검사 대상으로만 둔다. 책이 하나 완료되면 `--ref`에 그 책을 더하고 `term_scan.py`의 `--ref` 기본값도 같이 고친다.

완료된 책에도 오타가 있을 수 있다. 1~2번 나온 오타는 정본 용어에 들지 않으니, 완료된 책에서 나온 후보도 똑같이 판정한다.

## 순서

1. 후보를 뽑는다. 세 가지로 돌린다.
   ```bash
   python3 -I .claude/skills/textbook-dict/scripts/term_scan.py --mode sub   --out claudedocs/textbook/term_scan_후보.tsv  # 한 글자 바뀐 꼴
   python3 -I .claude/skills/textbook-dict/scripts/term_scan.py --mode indel --out <경로>.tsv   # 가운데 한 글자 빠지거나 더한 꼴
   python3 -I .claude/skills/textbook-dict/scripts/term_scan.py --mode orig  --out <경로>.tsv   # 같은 원어에 붙은 음역이 둘 이상인 곳
   ```
2. 자리마다 판정한다. 원고 앞뒤 3줄, 그 장의 STT(`<책>/stt/` 또는 `<책>/txt/`), 손교정 판독 JSON을 보고 오타 / 원래 말 / 애매로 가른다. 결과는 `claudedocs/textbook/term_scan_판정.tsv`에 한 줄씩 적는다.
   - 낱말이 손교정 판독 JSON에서 왔으면 사진(`<책>/교정/`)부터 다시 본다. 판독이 비슷한 글자를 다른 낱말로 읽은 일이 있다. 반대로 이상해 보여도 저자가 손으로 쓴 글자 그대로인 경우도 있다.
   - `>` 인용(출처 인용) 줄은 원문 그대로라 고치지 않는다.
3. 오타만 고친다. 자리마다 한 곳씩 고치고 일괄 치환하지 않는다. 그 문장이 손교정 보존 목록(`<책>/_edit/handcorr_protect/NN.md`)이나 판독 JSON(`<책>/교정_비교/parts/chunk_NN.json`)에 있으면 거기도 같은 글자로 고친다. 안 고치면 다음 교정 때 옛 글자로 돌아간다.
4. 애매한 것은 보드에 올린다. 보드에는 문장(지금 / 고치면)과 근거 한 줄, 필요하면 손교정 사진 조각만 넣는다. "정본 | 의심 꼴 | 나온 수" 같은 표는 넣지 않는다. 예: `claudedocs/textbook/용어_애매_보드.html`. 보려면 `cd claudedocs && python3 -m http.server 8012` 뒤 `http://localhost:8012/textbook/용어_애매_보드.html`. 답이 오면 3번으로 돌아간다.
5. 12_glossary에 적는다. 오타는 「금지 표기」에 근거와 범위(전 책 / 문맥: …)를 채워 넣고, 원래 말은 「허용」, 정할 수 없으면 「저자확인」에 넣는다. 룰 파일을 고쳤으면 `python3 .claude/skills/textbook-edit/scripts/rule_version.py bump "12_glossary · 무엇"`을 돌리고, 고친 책마다 `rule_version.py stamp claudedocs/<책> "무엇"`을 남긴다.
6. 검사한다. `term_guard.py`는 전 책에서 ❌ 0이어야 하고, 고친 장은 `preserve_guard.py <전 폴더> <후 폴더>`가 통과해야 한다.
   ```bash
   for b in claudedocs/*/chapters; do python3 .claude/skills/textbook-edit/scripts/term_guard.py $b | tail -1; done
   ```
7. 고친 책만 다시 렌더하고, PDF에서 고친 글자가 나오는지 `pdftotext`로 확인한다.
   ```bash
   TMPDIR=<쓰기 되는 폴더> BOOK_ROOT=claudedocs/<책> \
     bash .claude/skills/textbook-render/scripts/render_book.sh
   ```
   게이트를 건너뛰어야 하는 책은 앞에 `SKIP_GATE=1`을 붙인다. Playwright 임시 폴더 권한 때문에 TMPDIR을 따로 준다.

## 주의

- 스크립트나 sed는 대상 책 경로에만 돌린다. `*/_edit/handcorr_protect` 같은 glob이 다른 책 보존 목록까지 건드린 적이 있다.
- 다른 세션이 같은 룰 파일이나 원고를 동시에 고치고 있을 수 있다. 커밋은 내가 고친 파일만 `git commit -- <경로>`로 한다.
