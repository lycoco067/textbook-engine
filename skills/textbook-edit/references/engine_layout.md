# 엔진 변경 기록 (읽힘 마감용)

`.claude/skills/textbook-render/` 은 이 저장소 밖이라 git에 안 남는다. 엔진이 초기화되거나 다른 컴퓨터에서 다시 세팅할 때 아래 변경을 되살린다. 같은 엔진을 쓰는 모든 책에 번지므로 바꾸기 전에 사용자에게 알린다.

## 1. `assets/bw/style_bw-gothic.css` 맨 아래에 추가된 규칙 (2026-10-17~20)

```css
/* ── 부 예고 속표지 (부 끝 장 맨 뒤, 한 쪽 전체) ───────── */
.partnext {
  page-break-before: always;
  page-break-after: always;
  height: 24cm;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
}
.partnext .pd-no { font-size: 12pt; font-weight: 700; letter-spacing: 0.4em; text-indent: 0.4em; color: #000; }
.partnext .pd-title { font-size: 26pt; font-weight: 900; margin-top: 0.5em; line-height: 1.3; color: #000; }
.partnext .pd-rule { width: 32%; border-top: 1px solid #000; margin: 1.1em 0 0.9em; }
.partnext .pd-sub { max-width: 68%; font-size: 11.5pt; line-height: 2; word-break: keep-all; color: #000; }

/* ── 2026-10-17 가독성: 본문 12pt, 인용은 절(행)마다 한 줄, 형광펜은 회색 바탕 + 흰 글자 ── */
body { font-size: 12pt; }
table { font-size: 11pt; }
blockquote p { white-space: pre-line; }
/* padding·clone을 쓰면 weasyprint가 형광펜 앞에서 줄을 억지로 끊어 윗줄 글자 간격이 벌어진다 → 둘 다 뺀다 */
mark { background: #111; color: #fff; padding: 0.28em 0; box-decoration-break: slice; -webkit-box-decoration-break: slice; }
.partnext .pd-sub { font-size: 12pt; }
/* 형광펜 안의 굵은 글씨도 같은 흰색. 굵게(strong) 규칙이 검정으로 덮어쓰지 않게 한다 */
mark strong, mark b, mark em { color: #fff; }

/* 굵은 핵심어는 기울여서도 보이게 한다. 한글은 font-style 로 안 기울어 em.ref 처럼 skewX 를 쓴다.
   인용 속 절 번호는 제외(블록 전체가 이미 이탤릭이라 번호까지 기울이면 읽기 어렵다). */
strong, b { display: inline-block; transform: skewX(-13deg); margin: 0 0.06em; }
blockquote strong, blockquote b { display: inline; transform: none; margin: 0; }

/* ── 2026-10-20 소제목·출처 표기 개편 + 끊김 방지 ─────────────────────────
   소제목: 검정 번호 칸 + 제목 + 가는 밑줄. 출처 표기는 원래 모양 그대로, 줄 끝에서만 안 끊기게. */
h2 { border-left: none; border-bottom: 1.5px solid #000; padding: 0 0 0.3em; margin: 1.9em 0 0.8em; font-size: 15pt; }
h2 .hn { display: inline-block; min-width: 1.45em; padding: 0.04em 0.28em; margin-right: 0.55em; background: #111; color: #fff; text-align: center; font-size: 0.88em; }
em.ref { font-style: normal; font-weight: 700; display: inline-block; transform: skewX(-13deg); margin: 0 0.08em; white-space: nowrap; }  /* 출처 표기 디자인은 보류(사용자가 따로 함). 원래 기울임 + 줄 안 끊김만 */
.rw { white-space: nowrap; }
/* 쪽·줄 중간에서 끊기지 않게: 제목은 다음 글과 붙이고, 인용·표·그림은 한 덩어리로, 단락은 한두 줄만 남기지 않는다 */
h1, h2, h3, h4 { page-break-after: avoid; break-after: avoid; }
blockquote, table, tr, pre, figure, img { page-break-inside: avoid; break-inside: avoid; }
p { orphans: 3; widows: 3; }
```

- 부 예고 속표지(`.partnext`), 12pt 본문, 인용 절(행)별 줄바꿈(`blockquote p pre-line`), 형광펜(`mark`: 검정 바탕+흰 글자, 세로 여백만), 굵은 말 기울기(`strong` skew, 인용 속 번호 제외), 소제목 검정 번호 칸, 출처 표기 줄 안 끊김, 끊김 방지.
- 형광펜에 가로 여백(`padding`)이나 `box-decoration-break: clone`을 쓰면 weasyprint가 형광펜 앞에서 줄을 억지로 끊어 윗줄 글자 간격이 벌어진다. 쓰지 않는다.
- 한글은 `font-style: italic`으로는 기울지 않아 `skewX(-13deg)`를 쓴다(엔진이 출처 표기 `em.ref`에 이미 쓰던 방식).

## 2. `scripts/render_bw.py`

pandoc 호출에 `--wrap=preserve`를 넣어 md의 줄 구분(인용의 절(행)마다 한 줄)을 살린다. pandoc이 줄을 이어 붙여 다시 감으면 `pre-line`이 소용없다.

pandoc 직후의 후처리 (굵은 말 낱말 분리, 소제목 번호 칸):

```python
# 굵은 말에 기울기(skewX)를 주려면 inline-block 이어야 하는데, 그러면 줄이 안 끊겨 윗줄이 벌어진다.
    # 띄어쓰기가 있는 굵은 말은 낱말마다 따로 감싸 줄 끝에서 끊기게 한다.
    h = open(f'{work}/body.html').read()
    h = re.sub(r'<strong>([^<]*?)</strong>', lambda m: ' '.join(f'<strong>{w}</strong>' for w in m.group(1).split(' ')) if ' ' in m.group(1) else m.group(0), h)
    h = re.sub(r'<h2([^>]*)>(\d+)\.\s+', r'<h2\1><span class="hn">\2</span>', h)   # 소제목 번호는 검정 칸으로
    open(f'{work}/body.html', 'w').write(h)
```

출처 표기를 감싸는 함수(괄호·뒤 쉼표까지 한 덩어리):

```python
def mark_refs(text):
    """출처 표기(장·절)만 <em class="ref"> 로 감싼다 (CSS 에서 기울임). 프런트매터·이미지·HTML 줄은 건너뛴다."""
    out, in_yaml, in_code = [], False, False
    for i, l in enumerate(text.split('\n')):
        if l.strip() == '---' and (i == 0 or in_yaml):
            in_yaml = not in_yaml; out.append(l); continue
        if l.lstrip().startswith(('```', '~~~')):  # 코드 박스 안은 HTML 로 안 풀려 태그가 글자로 찍힌다
            in_code = not in_code; out.append(l); continue
        if in_yaml or in_code or l.lstrip().startswith(('![', '<')):
            out.append(l); continue
        l = REF.sub(r'<em class="ref">\1</em>', l)
        # 출처 표기가 든 괄호는 여는 괄호·닫는 괄호·뒤따르는 쉼표/마침표까지 한 덩어리로 묶어 줄·쪽 끝에서 끊기지 않게 한다
        l = re.sub(r'\(([^()]*<em class="ref">[^()]*)\)([,.?]?)', r'<span class="rw">(\1)\2</span>', l)
        out.append(l)
    return '\n'.join(out)
```

## 본문 구분선 숨김 (2026-10-27)

`style_bw-gothic.css`의 `hr`를 `display: none`으로 바꿨다. 원고의 `---`(도입과 `## 1.` 사이)가 소제목 위에 회색 선으로 나와 꼭지의 검정 번호 칸·아래 줄과 겹쳤기 때문이다. 꼭지(h2) 디자인은 그대로다. 원래 값은 `border:none; border-top:1px solid #ddd; margin:2em 0;`. 엔진을 쓰는 모든 책에 적용된다(textbook-design 규격의 "꼭지 위 구분선 금지"와 같은 방향).

## 쪽 편집 (2026-12-04, 룰은 rules/55_page-layout.md)

- `scripts/keep_sections.py`: 쪽 높이 70% 아래에서 시작해 다음 쪽으로 잘리는 꼭지를, 장 쪽수가 안 늘고 아래 걸린 꼭지 수가 줄 때만 다음 쪽 첫머리로 내린다. `render_bw.py`가 book.conf `BW_KEEP_SECTION="1"`일 때 body.html에 돌린다.
- `scripts/table_pull.py`: 표가 통째로 다음 쪽 맨 위로 밀려 앞 쪽 본문 칸이 25% 이상 비면, 표 뒤 문단·목록(최대 4블록, 꼭지·p.lead·인용·그림·표는 안 넘음)을 표 앞으로 당기고 표 앞 문단 마침표 앞에 "(아래 표)"를 붙인다. `render_bw.py`가 book.conf `BW_TABLE_PULL="1"`일 때 keep_sections 뒤에 돌린다(2026-12-05).
- `render_bw.py` `BW_WIDOWS`(문단 orphans/widows, CSS 기본 3)·`BW_LEAD_SHORT`(p.lead 를 보이는 글자 N자 이하 여는 문단에만, 빈 값이면 전부): 2026-12-05 쪽 아래 빈칸 대응.
- `scripts/box_tight.py`: 인용 상자 언저리 빈칸. M3 뒤 문단이나 M3 자체가 넘어가면 그 상자만 아래 여백 30→16mm, 여는 문단이 상자와 같이 넘어가 앞 쪽 15% 이상 비면 묶음 풀기. 시험해 올라오면 확정. 순서(2026-12-05): 표 끌어올림 → box_tight → keep_sections(`BW_KEEP_SECTION` 숫자 = 제목+본문 N줄 이하 걸린 꼭지도 내림, 장 앞 꼭지부터) → 표 끌어올림 → box_tight. `BW_TABLE_PULL` 숫자 = 기준 %.
- `render_bw.py` `.sumkeep`: 「한눈에 보기」(제목+불릿)를 `break-before: page` + `break-inside: avoid`로 감싸 무조건 새 쪽에서 시작하고 쪼개지 않는다(2026-12-01 `break-inside`만 → 2026-12-04 새 쪽 추가).
- `scripts/gap_track.py`(2026-12-07): 띄어쓰기에 더해진 폭이 2.5pt를 넘는 줄이 있는 문단만 자간을 ±0.01~0.05em 차례로 바꿔 보고, 문단 줄 수가 그대로이면서 벌어짐이 사라지는 첫 값을 head 의 `[data-gt]` 속성 선택자로 준다. 줄 수가 같아 쪽 배치는 그대로다. `render_bw.py`가 `BW_GAP_TRACK`(규격 기본값 켬)일 때 꼭지 내림·빈칸 메우기 뒤, 마지막 본문 렌더 바로 앞에 돌린다. 디버그용 `BW_KEEP_HTML=1`이면 작업 폴더에 body.html 을 남긴다. 시험 책에서 벌어진 줄 20 → 1. 규칙은 rules/55 R8-2 ④.
- `assets/bw/style_bw-gothic.css` `.partnext`(2026-12-07): 부 예고 쪽의 `page-break-after: always`를 뺐다. 장 사이 구분 div(`page-break-before: always`)와 겹쳐 그 빈 div만 든 쪽이 부마다 하나씩 생겼다(시험 책에서 300 → 296쪽). 다음 장은 구분 div가 새 쪽에서 연다.
- `keep_sections.py` `KEEP_FORCE`(book.conf `BW_KEEP_FORCE="10,13"`, 2026-12-10): 지정한 장은 내렸을 때 뒤 꼭지가 대신 걸려 바닥 걸림 수가 안 줄어도, 내린 꼭지 자신이 더 걸리지 않으면 확정하고 앞 꼭지부터 차례로 내린다. 저자 쪽정리 메모(「몇 쪽 몇 번 꼭지를 다음 쪽으로」)대로 내려야 하는데 보류로 남던 꼭지를 위한 것이다. 이때 같이 켠 값: `BW_KEEP_SECTION="4"`·`BW_TABLE_PULL="10"`·`BW_WIDOWS="2"`·`BW_LEAD_SHORT="90"`·`BW_BOX_TIGHT="1"`. 장 끝 2~3줄+인용 상자만 따로 남는 쪽은 앞 쪽에 빈자리가 없으면 남는다.
- `keep_sections.py` `KEEP_NOPUSH`(book.conf `BW_KEEP_NOPUSH="20:8"`, 2026-12-10): 장:꼭지 목록은 내림 후보에서 뺀다. 그 꼭지를 내리면 장이 한 쪽 늘어 끝 쪽에 3줄+상자만 남는 경우다(저자 「줄 올리기」 메모).
- `version_stamp.py`(2026-12-10, 사용자 「pdf 버전 표기를 진입해서 할 때마다 버전 표시」「종합본 PDF도 하나의 폴더로」): `render_bw.py`가 책 전체 렌더(BW_ONLY·BW_BODY_ONLY·BW_OUT_PDF 없음) 끝에 부른다. `<책>/종합본/<책>_종합본_vN_YYYYMMDD.pdf`로 쌓고, 반표제지(없으면 맨 끝 쪽) 아래에 「<책> 종합본 vN · 날짜 시각」 도장, `종합본/버전기록.md`에 한 줄. 기존 합본은 `--backfill`로 이름 속 날짜순 v1… 로 옮겨 담았다(옛 판은 도장 없음, 최신만 도장). 저자에게 보낼 때는 종합본/ 의 가장 큰 vN 을 보낸다.
