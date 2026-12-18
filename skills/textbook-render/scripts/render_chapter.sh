#!/bin/bash
# 장 하나만 뽑는다 — 통합본을 다시 찍지 않고 그 장만 chapters/NN_*.md → PDF.
#
#   BOOK_ROOT=/path/to/book bash render_chapter.sh 7        → 장별/제07장_….pdf
#   BOOK_ROOT=/path/to/book bash render_chapter.sh 7 8 9    → 여러 장
#   BOOK_ROOT=/path/to/book bash render_chapter.sh 2부      → 그 부에 속한 장 전부
#
# 왜 있나 — 문구 한 줄 고칠 때마다 통합본(2패스·pdfunite)을 돌리면 1분씩 걸리고,
# 사람은 300쪽짜리를 스크롤해서 고친 자리를 찾아야 한다. 장 단독본은 5초에 나오고
# 바로 그 장만 열린다. 편집 왕복은 전부 이쪽으로 돈다.
#
# 쪽번호는 pages.json 에 실측된 통합본 면수에서 시작한다. 장별로 봐도 책과 같은 쪽을
# 가리키게 하려는 것이다. pages.json 이 없으면(=통합본을 아직 안 찍었으면) 1부터.
#
# ⚠️ 이건 미리보기다. 통합본 PDF 는 render_book.sh 를 돌려야 바뀐다. 원본은 어느
#    쪽이든 chapters/NN_*.md 하나뿐이고, 장 단독본과 통합본은 그 같은 MD 에서 나온다.
set -e
export LC_ALL=ko_KR.UTF-8

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="${BOOK_ROOT:-$PWD}"
export BOOK_ROOT="$ROOT"
cd "$ROOT"

[ -f "$ROOT/book.conf" ] && source "$ROOT/book.conf"
WEASY="${WEASYPRINT:-weasyprint}"

# CSS 선택 규칙은 render_book.sh 와 같다. 한쪽만 바꾸면 미리보기와 본책의 모양이 갈린다.
CSS="$ROOT/style_book.css"
if [ ! -f "$CSS" ]; then
  CSS=$(ls "$ROOT"/style_*.css 2>/dev/null | head -1)
fi
[ -n "$CSS" ] && [ -f "$CSS" ] || CSS="$SKILL_DIR/../assets/style_book.css"

OUT="$ROOT/장별"
mkdir -p "$OUT"

# 부 → 장 범위. render_book.sh 와 같은 parts.py(목차.md SSOT)를 쓴다. 여기에 경계를
# 따로 적어 두면 반드시 어긋난다 — 실제로 마귀론에서 하드코딩 case 문이 목차.md 보다
# 뒤처져 부 간지가 엉뚱한 장 앞에 서 있었다.
part_range() {
  python3 - "$1" <<'PY'
import subprocess, sys, os, pathlib
skill = pathlib.Path(os.environ["SKILL_DIR"])
root = os.environ["BOOK_ROOT"]
rows = subprocess.run([sys.executable, str(skill / "parts.py"), root],
                      capture_output=True, text=True, check=True).stdout.splitlines()
starts = []
for r in rows:
    if not r.strip():
        continue
    first, no = r.split("|")[0], r.split("|")[1]
    starts.append((int(first), no))
starts.sort()
want = f"제{sys.argv[1]}부"
last = max(int(p.name[:2]) for p in (pathlib.Path(root) / "chapters").glob("[0-9][0-9]_*.md"))
for i, (first, no) in enumerate(starts):
    if no == want:
        end = starts[i + 1][0] - 1 if i + 1 < len(starts) else last
        print(" ".join(str(n) for n in range(first, end + 1)))
        break
PY
}
export SKILL_DIR

TARGETS=""
for a in "$@"; do
  case "$a" in
    *부) TARGETS="$TARGETS $(part_range "${a%부}")" ;;
    *)   TARGETS="$TARGETS $a" ;;
  esac
done
[ -z "${TARGETS// }" ] && { echo "쓰기: BOOK_ROOT=… bash render_chapter.sh <장번호…|N부>" >&2; exit 1; }

for n in $TARGETS; do
  nn=$(printf '%02d' "$n")
  src=$(ls -1 "chapters/${nn}_"*.md 2>/dev/null | head -1)
  [ -z "$src" ] && { echo "  ${n}장 원고 없음 — 건너뜀"; continue; }

  start=$(python3 - "$n" <<'PY'
import json, sys, pathlib
p = pathlib.Path("pages.json")
print(json.loads(p.read_text())["chapters"].get(sys.argv[1], 1) if p.exists() else 1)
PY
)
  # 스타일시트의 `@page :first` 는 통합본 첫 면(표지 자리)을 여백 0·쪽번호 없음으로
  # 만든다. 장 단독본에서는 첫 면이 곧 본문이므로 그 셋을 여기서 되돌린다. 안 되돌리면
  # 첫 장이 여백 없이 가장자리까지 차고 머리말·쪽번호가 사라진다.
  # counter-reset 은 body 가 아니라 @page 에 걸어야 먹는다.
  # 머리말 문구는 기본 @page 에 이미 있는 것을 그대로 다시 쓴다(따로 적으면 갈린다).
  RUNHEAD=$(grep -m1 -o 'content: *"[^"]*"' "$CSS" | sed 's/content: *"//; s/"$//')
  cat > "$ROOT/.chapter_offset.css" <<CSSEOF
@page :first {
  margin: 2.5cm;
  counter-reset: page $((start - 1));
  @top-center { content: "${RUNHEAD:-${BOOK_TITLE:-교재}}"; font-size: 9pt; color: #9aa0a6; }
  @bottom-center { content: counter(page); font-size: 10.5pt; font-weight: 700; color: #1a1a1a; }
}
CSSEOF

  pandoc "$src" -f markdown -t html5 -s -c "$CSS" -c "$ROOT/.chapter_offset.css" --embed-resources \
    --resource-path="${ROOT}/chapters:${ROOT}" --metadata title="" -o "$ROOT/.chapter.html"
  dest="${OUT}/제${nn}장_$(basename "$src" .md | cut -d_ -f2-).pdf"
  "$WEASY" -e utf-8 "$ROOT/.chapter.html" "$dest"
  rm -f "$ROOT/.chapter.html" "$ROOT/.chapter_offset.css"
  echo "OK → 장별/$(basename "$dest")  (쪽 ${start}~)"
done
