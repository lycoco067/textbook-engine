#!/usr/bin/env bash
# 교재 챕터 산문 다듬기 무결성 점검
# 다듬기로 '내용/교리/인용'이 바뀌지 않았는지 보존 마커를 센다.
#
# 사용법:
#   integrity_check.sh <챕터.md>                # 현재 상태의 마커 카운트만 출력
#   integrity_check.sh <before.md> <after.md>   # 다듬기 전/후 비교 (권장)
#
# 권장 흐름: 다듬기 전에 `cp 챕터.md /tmp/before.md`로 백업 후,
#            다듬기 완료 후 `integrity_check.sh /tmp/before.md 챕터.md` 실행.
set -euo pipefail

count_markers() {
  local f="$1"
  # 섹션 제목 (## N. ...) — 번호 섹션만
  local sections; sections=$(grep -cE '^## ' "$f" || true)
  # 성경 인용 블록 라인 (> 로 시작) — 한 글자도 변경 금지 대상
  local quotes; quotes=$(grep -cE '^> ' "$f" || true)
  # 굵은 핵심어 (**...**) 개수
  local bolds; bolds=$(grep -oE '\*\*[^*]+\*\*' "$f" | wc -l | tr -d ' ' || true)
  # 성경 장절 참조 (계 11:3, 사 43:10 류) — 인용/사실 보존 보조 지표
  local refs; refs=$(grep -oE '[가-힣]+ ?[0-9]+:[0-9]+' "$f" | wc -l | tr -d ' ' || true)
  # 표 구분선 (| --- |) — 표 구조 보존
  local tables; tables=$(grep -cE '^\|[-: |]+\|$' "$f" || true)
  # 이미지/칠판 임베드
  local imgs; imgs=$(grep -cE '^!\[' "$f" || true)
  echo "$sections $quotes $bolds $refs $tables $imgs"
}

print_row() {
  printf '%-22s %8s %8s %8s %8s %8s %8s\n' "$@"
}

if [[ $# -eq 1 ]]; then
  read -r s q b r t i < <(count_markers "$1")
  print_row "지표" "섹션(##)" "인용(>)" "굵은어" "장절참조" "표" "이미지"
  print_row "$(basename "$1")" "$s" "$q" "$b" "$r" "$t" "$i"
  echo ""
  echo "단일 파일 모드: 비교하려면 before/after 두 인자로 다시 실행하세요."
  exit 0
fi

if [[ $# -ne 2 ]]; then
  echo "사용법: $0 <챕터.md>  또는  $0 <before.md> <after.md>" >&2
  exit 2
fi

read -r bs bq bb br bt bi < <(count_markers "$1")
read -r as aq ab ar at ai < <(count_markers "$2")

print_row "지표" "섹션(##)" "인용(>)" "굵은어" "장절참조" "표" "이미지"
print_row "BEFORE" "$bs" "$bq" "$bb" "$br" "$bt" "$bi"
print_row "AFTER " "$as" "$aq" "$ab" "$ar" "$at" "$ai"
echo ""

fail=0
check() {
  local name="$1" before="$2" after="$3"
  if [[ "$before" != "$after" ]]; then
    echo "⚠️  $name 변동: $before → $after  (의도한 변경인지 확인하세요)"
    fail=1
  fi
}
# 섹션/인용/표/이미지는 다듬기로 변하면 안 됨 (구조 보존). 변동 시 경고.
check "섹션(##)"   "$bs" "$as"
check "인용블록(>)" "$bq" "$aq"
check "표"          "$bt" "$at"
check "이미지"      "$bi" "$ai"
check "장절참조"    "$br" "$ar"

# 굵은어는 dedup/곁가지 절단으로 의도적으로 줄 수 있음 → 줄면 알리되 실패는 아님
if [[ "$bb" != "$ab" ]]; then
  echo "ℹ️  굵은 핵심어: $bb → $ab  (곁가지 절단으로 줄었다면 보고서에 명시)"
fi

if [[ "$fail" -eq 0 ]]; then
  echo "✅ 구조 보존 마커 일치 (섹션·인용·표·이미지·장절참조)."
else
  echo "❌ 보존 마커 변동 감지 — diff로 원인 확인 후 의도된 변경인지 판단하세요."
  echo "   diff <(grep -nE '^(##|>|\\!\\[|\\|)' \"$1\") <(grep -nE '^(##|>|\\!\\[|\\|)' \"$2\")"
fi
exit 0
