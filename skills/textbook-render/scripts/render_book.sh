#!/bin/bash
# 강의 교재 통합 PDF 빌드: 표지 + 앞부속 + 목차(면수 자동 계산) + 본문(장별) + 뒷부속
set -e
export LC_ALL=ko_KR.UTF-8

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="${BOOK_ROOT:-$PWD}"
export BOOK_ROOT="$ROOT"
cd "$ROOT"

if [ ! -f "$ROOT/book.conf" ]; then
  echo "book.conf 가 없다. ${SKILL_DIR}/book.conf.example 을 ${ROOT}/book.conf 로 복사해 채워라." >&2
  exit 1
fi
# book.conf 는 bash 가 그대로 source 할 수 있는 KEY="value" 형식이다
# (파이썬 쪽은 bookconf.py 가 같은 파일을 정규식으로 읽는다 — 파서를 둘로 안 만든다).
source "$ROOT/book.conf"

# 모드 — 흑백(bw)이 기본이다. 첫 인자가 book.conf 의 MODE 보다 앞선다.
#   render_book.sh          → book.conf 의 MODE, 비어 있으면 bw
#   render_book.sh color    → 컬러 명조본(아래 파이프라인, OUT_PDF)
#   render_book.sh bw       → 흑백 고딕본(render_bw.py, $BOOK_ROOT/_흑백고딕/)
# 교정 관문 — 통과 못 하면 렌더하지 않는다 (SKIP_GATE=1 은 사용자가 명시했을 때만)
if [ "${SKIP_GATE:-0}" != 1 ]; then
  python3 "$SKILL_DIR/proof_gate.py" || { echo "교정 관문 실패 — textbook-edit 로 고친 뒤 다시 렌더" >&2; exit 1; }
fi

AUDIT=".claude/skills/textbook-audit/scripts/audit.py"
[ -f "$AUDIT" ] && [ -d "${ROOT}/chapters" ] && { python3 "$AUDIT" status "$ROOT" || echo "⚠️ 룰 이중 검증(textbook-audit)이 이 원고에 아직 안 돌았다 — 렌더는 계속하지만 보고에 「룰 이중 검증 미완」을 적는다" >&2; }   # 2026-12-08
MODE="${1:-${MODE:-bw}}"
case "$MODE" in
  bw)    python3 "$SKILL_DIR/verify_book.py" || true
         exec python3 "$SKILL_DIR/render_bw.py" ;;
  color) ;;
  *)     echo "모드는 bw 또는 color — 받은 값: $MODE" >&2; exit 1 ;;
esac

WEASY="${WEASYPRINT:-weasyprint}"
OUT_PDF="${OUT_PDF:-book.pdf}"

# CSS 는 book.conf 키가 아니다 — $BOOK_ROOT/style_book.css 를 우선 찾고, 없으면
# $BOOK_ROOT/style_*.css 아무거나(마귀론처럼 책 이름을 붙인 경우), 그것도 없으면
# 스킬 기본 CSS 를 쓴다.
CSS="$ROOT/style_book.css"
if [ ! -f "$CSS" ]; then
  CSS=$(ls "$ROOT"/style_*.css 2>/dev/null | head -1)
fi
[ -n "$CSS" ] && [ -f "$CSS" ] || CSS="$SKILL_DIR/../assets/style_book.css"

WORK="$(mktemp -d)"
TMP="$WORK/body.md"

# 1) 챕터 markdown 생성 (표지 제외)
# 목차 지면은 목차.md(SSOT)에서 make_toc.py 가 별도 HTML 로 만들어 따로 렌더한다.
# 마크다운 표를 본문에 섞으면 팔레트가 어긋나기 때문이다. 본문은 챕터만 담는다.
#
# 목차 면수는 2패스로 만든다. 본문을 한 번 뽑아 장이 실제로 시작하는 면을 읽고(book_pages.py),
# 그 면수를 목차에 넣어 다시 찍는다. 1패스에서는 면수 없이 찍어 지면 수만 잰다.
python3 "$SKILL_DIR/verify_book.py" || true
rm -f "${ROOT}/pages.json"
python3 "$SKILL_DIR/make_toc.py"

# 부 간지 경계 — case 문 하드코딩 대신 목차.md 에서 동적으로 뽑는다(parts.py).
# "시작장|부번호|제목|부제" 한 줄씩. 장 루프에서 매 장마다 awk 로 자기 번호를 찾는다.
PARTS_TSV="$WORK/parts.tsv"
python3 "$SKILL_DIR/parts.py" "$ROOT" > "$PARTS_TSV"

: > "$TMP"
for f in $(ls -1 chapters/[0-9][0-9]_*.md | grep -v 연설문 | sort); do
  num=$(basename "$f" | grep -oE '^[0-9]+')
  n=$((10#$num))

  # 부 간지 — 각 부의 첫 장 앞에 한 페이지를 세운다
  part_line=$(awk -F'|' -v n="$n" '$1==n{print; exit}' "$PARTS_TSV")
  if [ -n "$part_line" ]; then
    PNO=$(echo "$part_line" | cut -d'|' -f2)
    PT=$(echo "$part_line" | cut -d'|' -f3)
    PS=$(echo "$part_line" | cut -d'|' -f4)
    # .part-tab 은 빈 표지 요소다. 책 CSS 가 running element 로 빼서 사이드 인덱스 탭을
    # 그릴 때 쓴다(마귀론). CSS 가 없으면 높이 0 이라 모양이 그대로다. 본문을 div 로
    # 감싸는 방식은 쓰지 않는다 — 감싸기만 해도 조판이 흔들려 쪽수가 밀렸다.
    CUR_PART=$(echo "$PNO" | grep -oE '[0-9]+')
    printf '\n\n<div class="partdiv"><div class="part-tab part-tab-%s"></div><div class="pd-no">%s</div><div class="pd-title">%s</div><div class="pd-rule"></div><div class="pd-sub">%s</div></div>\n\n' \
      "$CUR_PART" "$PNO" "$PT" "$PS" >> "$TMP"
  fi

  printf '\n\n<div style="page-break-before: always;"></div>\n\n' >> "$TMP"
  # 장 첫 면에서 탭을 갈아 끼운다 — 같은 부 위치에 장 번호를 더한다. 번호는 data-ch 에만
  # 두고 CSS(::after)가 그린다. 텍스트로 넣으면 탭 CSS 가 없는 책에 숫자가 드러난다.
  [ -n "${CUR_PART:-}" ] && printf '\n\n<div class="part-tab part-tab-%s" data-ch="%s"></div>\n\n' "$CUR_PART" "$n" >> "$TMP"
  # 앵커({#chN})는 붙이지 않는다. 목차가 별도 PDF 로 뽑혀 pdfunite 로 붙기 때문에
  # 앵커가 살아 있어도 링크가 작동하지 않는다. 목차는 면수로 찾는다.
  cat "$f" >> "$TMP"
done

# 2) pandoc → HTML
# 본문 첫 면이 통합본에서 갖는 면수(offset)를 CSS 로 주입한다. 앞부속·목차 지면 수가
# 바뀌어도 쪽번호가 따라오게 하려고 style_book.css 에 박지 않고 여기서 만든다.
render_body() {
  cat > "$WORK/offset.css" <<CSSEOF
@page :first { counter-reset: page $1; }
CSSEOF
  pandoc "$TMP" -f markdown -t html5 -s -c "$CSS" -c "$WORK/offset.css" --embed-resources \
    --resource-path="${ROOT}/chapters:${ROOT}" --metadata title="" -o "$WORK/body.html"
  python3 "$SKILL_DIR/glyph_guard.py" fix "$WORK/body.html"   # 네모(?)·컬러 이모지 막기(2026-12-07)
  "$WEASY" -e utf-8 "$WORK/body.html" "$WORK/body.pdf"
}

# 3) 표지 PDF 렌더 — $BOOK_ROOT/cover.html 이 있으면 그걸, 없으면 스킬 기본 템플릿을 쓴다.
#    표지조차 없는 첫 빌드도 있을 수 있으니 그때는 표지 없이 건너뛴다(그래도 PDF 는 나와야 한다).
COVER_SRC="$ROOT/cover.html"
[ -f "$COVER_SRC" ] || COVER_SRC="$SKILL_DIR/../assets/cover.html"
HAVE_COVER=0
if [ -f "$COVER_SRC" ]; then
  python3 "$SKILL_DIR/render_template.py" "$COVER_SRC" "$WORK/cover.html"
  "$WEASY" -e utf-8 "$WORK/cover.html" "$WORK/cover.pdf"
  HAVE_COVER=1
else
  echo "[render] cover.html 없음 — 표지 생략"
fi

# 4-b) 앞부속 PDF 렌더 (속표지·판권·머리말·일러두기)
FRONT_SRC="$ROOT/frontmatter.html"
[ -f "$FRONT_SRC" ] || FRONT_SRC="$SKILL_DIR/../assets/frontmatter.html"
HAVE_FRONT=0
if [ -f "$FRONT_SRC" ]; then
  python3 "$SKILL_DIR/render_template.py" "$FRONT_SRC" "$WORK/front.html"
  "$WEASY" -e utf-8 "$WORK/front.html" "$WORK/front.pdf"
  HAVE_FRONT=1
else
  echo "[render] frontmatter.html 없음 — 앞부속 생략"
fi

# 4-c) 목차 PDF 렌더 (make_toc.py 가 목차.md 로부터 생성한 지면)
"$WEASY" -e utf-8 "${ROOT}/목차.html" "$WORK/toc.pdf"

# 4-d) 뒷부속 PDF 렌더 (강의 원본 목록 + 맺음). make_backmatter.py 는 VIDEO_LIST 가
# 비어 있어도(book.conf) 알아서 건너뛰고 뒷부속.html 을 만든다.
python3 "$SKILL_DIR/make_backmatter.py"
BACK_SRC="${ROOT}/뒷부속.html"
HAVE_BACK=0
if [ -f "$BACK_SRC" ]; then
  python3 "$SKILL_DIR/render_template.py" "$BACK_SRC" "$WORK/back.html"
  "$WEASY" -e utf-8 "$WORK/back.html" "$WORK/back.pdf"
  HAVE_BACK=1
fi

# 5) 본문 PDF 렌더 — 목차 면수 2패스
pages_of() { pdfinfo "$1" | awk '/^Pages:/{print $2}'; }
FRONT_P=0
[ "$HAVE_FRONT" = "1" ] && FRONT_P=$(pages_of "$WORK/front.pdf")
COVER_P=0
[ "$HAVE_COVER" = "1" ] && COVER_P=1

# 1패스: 지금 목차 지면 수로 offset 을 잡아 본문을 뽑고, 장이 시작하는 면을 읽는다.
TOC_P=$(pages_of "$WORK/toc.pdf")
# 본문 첫 면은 앞 지면들 '다음' 면이다. 표지(있으면 1) + 앞부속 + 목차 + 1.
OFFSET=$((COVER_P + FRONT_P + TOC_P + 1))
render_body "$OFFSET"
python3 "$SKILL_DIR/book_pages.py" "$WORK/body.pdf" "$OFFSET"

# 2패스: 면수를 넣어 목차를 다시 찍는다. 면수 열이 늘어 목차 지면 수가 바뀌면
# offset 이 밀리므로, 지면 수가 안정될 때까지 다시 잡는다(보통 한 번이면 끝난다).
for _ in 1 2 3; do
  python3 "$SKILL_DIR/make_toc.py" >/dev/null
  "$WEASY" -e utf-8 "${ROOT}/목차.html" "$WORK/toc.pdf"
  NEW_TOC_P=$(pages_of "$WORK/toc.pdf")
  NEW_OFFSET=$((COVER_P + FRONT_P + NEW_TOC_P + 1))
  [ "$NEW_OFFSET" = "$OFFSET" ] && break
  echo "  목차 지면이 ${TOC_P}→${NEW_TOC_P}면으로 바뀌었다. 면수를 다시 잡는다."
  OFFSET=$NEW_OFFSET; TOC_P=$NEW_TOC_P
  render_body "$OFFSET"
  python3 "$SKILL_DIR/book_pages.py" "$WORK/body.pdf" "$OFFSET"
done
echo "본문 첫 면 = ${OFFSET}면 (표지 ${COVER_P} + 앞부속 ${FRONT_P} + 목차 ${TOC_P})"

# 6) 합치기 — 표지(있으면) → 앞부속(있으면) → 목차+본문 → 뒷부속(있으면)
PARTS_PDF=()
[ "$HAVE_COVER" = "1" ] && PARTS_PDF+=("$WORK/cover.pdf")
[ "$HAVE_FRONT" = "1" ] && PARTS_PDF+=("$WORK/front.pdf")
PARTS_PDF+=("$WORK/toc.pdf" "$WORK/body.pdf")
[ "$HAVE_BACK" = "1" ] && PARTS_PDF+=("$WORK/back.pdf")
pdfunite "${PARTS_PDF[@]}" "${ROOT}/${OUT_PDF}"
python3 "$SKILL_DIR/glyph_guard.py" check "${ROOT}/${OUT_PDF}" || exit 1   # 네모·컬러 이모지가 남으면 내보내지 않는다(2026-12-07)

# 7) 추가 사본 (DEST_COPY 가 book.conf 에 설정된 경우만 — 예전엔 /Volumes/... 경로가 박혀 있었다)
if [ -n "$DEST_COPY" ] && [ -d "$DEST_COPY" ]; then
  cp "${ROOT}/${OUT_PDF}" "${DEST_COPY}/${OUT_PDF}"
  echo "사본 → ${DEST_COPY}/${OUT_PDF}"
fi
echo "OK → ${OUT_PDF}"
