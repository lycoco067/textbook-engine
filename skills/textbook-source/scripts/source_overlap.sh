#!/bin/bash
# 새 책 후보 출처가 다른 책에서 이미 쓰였는지 찾는다.
# 기본 대조: claudedocs/*/00_소스목록.md (책 폴더마다 하나, 이번 책 폴더는 뺀다)
# 사용: source_overlap.sh <이번책폴더명> ids.txt
#   ids.txt = 한 줄에 출처 하나 (유튜브 영상ID 11자 또는 폰녹음 번호 v177·r056)
# 출력(stdout): 출처<TAB>재사용 위치(『책폴더』 권·장 칸, 여럿이면 " / ", 없으면 -)
# 출력(stderr): 00_소스목록.md가 없어 대조 못 한 출간 책 폴더 → 보고에 그대로 적는다.
# DEEP=1 이면 그 책 폴더들의 파일(md·tsv·stt 등)까지 긁어 『책폴더』(폴더)로 표시한다. 1~2분 걸린다.
set -u
self=$1
ids="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
cd "${CLAUDEDOCS:-claudedocs}" || exit 1
BOOKS=${BOOKS:-}   # 이미 낸 책 폴더 이름들(공백 구분). 예: BOOKS="책A 책B"
[ -z "$BOOKS" ] && { echo "BOOKS 환경변수에 책 폴더 이름을 공백으로 넣어라. 예: BOOKS=\"책A 책B\" $0 ..." >&2; exit 1; }
tmp=$(mktemp -d)
missing=()
for d in $BOOKS; do
  [ "$d" = "$self" ] && continue
  [ -f "$d/00_소스목록.md" ] && continue
  missing+=("$d")
  if [ "${DEEP:-0}" = 1 ] && [ -d "$d" ]; then
    { find "$d" -type f \( -name '*.md' -o -name '*.tsv' -o -name '*.conf' -o -name '*.json' -o -name '*.txt' -o -name '*.srt' -o -name '*.vtt' -o -name '*.sbv' \) -not -path '*venv*' -size -3M -print0 | xargs -0 cat 2>/dev/null
      find "$d" -not -path '*venv*'; } > "$tmp/$d"
  fi
done
pat() { if [[ "$1" =~ ^[rv][0-9]{3}$ ]]; then echo "(^|[^0-9A-Za-z])$1([^0-9]|$)"; else printf '%s' "$1" | sed 's/[-]/\\-/g'; fi; }
while read -r id; do
  [ -z "$id" ] && continue
  p=$(pat "$id"); out=()
  for f in */00_소스목록.md; do
    b=${f%%/*}; [ "$b" = "$self" ] && continue
    while IFS= read -r line; do
      cell=$(printf '%s' "$line" | awk -F'|' '{gsub(/^ +| +$/,"",$2); print $2}')
      out+=("『${b}』 $cell")
    done < <(awk '/^#/{skip=($0 ~ /제외/)} !skip && /^\|/' "$f" | grep -E -- "$p")   # 표 줄만, 「제외」 절은 안 쓴 것이라 뺀다
  done
  for f in "$tmp"/*; do
    [ -e "$f" ] || continue
    grep -qE -- "$p" "$f" && out+=("『$(basename "$f")』(폴더)")
  done
  if [ ${#out[@]} -eq 0 ]; then printf '%s\t-\n' "$id"
  else printf '%s\t' "$id"; printf '%s\n' "${out[@]}" | sort -u | paste -sd'|' - | sed 's/|/ \/ /g'; fi
done < "$ids"
[ ${#missing[@]} -gt 0 ] && echo "대조 불가(00_소스목록.md 없음): ${missing[*]}" >&2
rm -rf "$tmp"
