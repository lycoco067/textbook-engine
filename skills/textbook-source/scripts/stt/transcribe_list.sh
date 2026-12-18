#!/bin/bash
# 책 한 권 강의 전량 재전사 (mlx-whisper large-v3-turbo).
# 목록: <책>/mapping.tsv (머리줄 1줄 + chapter<TAB>lesson_id<TAB>slug<TAB>src_type<TAB>source)
#   src_type=disk 이면 source 는 DISK 폴더 안 파일명, 그 밖이면 source 는 내려받을 URL.
# 결과: <책>/txt/NN_slug.txt. 재실행 안전: 이미 충분한 크기의 txt 있으면 건너뜀.
# 사용: DISK=<mp4 폴더> transcribe_list.sh <책 폴더>
set -u
ROOT="${1:?책 폴더}"
DISK="${DISK:-$ROOT/mp4}"
TXT="$ROOT/txt"
MAP="$ROOT/mapping.tsv"
LOG="$ROOT/transcribe.log"
MODEL="mlx-community/whisper-large-v3-turbo"
WORK="${TMPDIR:-/tmp}/textbook_whisper"
mkdir -p "$TXT" "$WORK"
export HF_HUB_DISABLE_PROGRESS_BARS=1

echo "=== 전사 시작 $(date '+%H:%M:%S') ===" | tee -a "$LOG"

# 헤더 제외하고 한 줄씩 (FD 3으로 읽어 stdin 격리 — ffmpeg가 TSV 삼키는 버그 방지)
while IFS=$'\t' read -r chapter lesson_id slug src_type source <&3; do
  [ -z "$chapter" ] && continue
  name="${chapter}_${slug}"
  out="$TXT/${name}.txt"

  # 이미 전사됨 → skip
  if [ -f "$out" ]; then
    chars=$(wc -m < "$out" | tr -d ' ')
    if [ "$chars" -gt 5000 ]; then
      echo "[$chapter] SKIP (already $chars chars): $slug" | tee -a "$LOG"
      continue
    fi
  fi

  echo "[$chapter] START ($src_type): $slug  @ $(date '+%H:%M:%S')" | tee -a "$LOG"

  # 소스 mp4 확보
  if [ "$src_type" = "disk" ]; then
    src="$DISK/$source"
    if [ ! -f "$src" ]; then
      echo "[$chapter] ERROR: disk 파일 없음 → $src" | tee -a "$LOG"
      continue
    fi
  else
    # R2 다운로드
    src="$WORK/${name}.mp4"
    echo "[$chapter] R2 다운로드..." | tee -a "$LOG"
    curl -sSL "$source" -o "$src" </dev/null || { echo "[$chapter] ERROR: R2 다운로드 실패" | tee -a "$LOG"; continue; }
  fi

  # 오디오 추출 (-nostdin: ffmpeg가 TSV stdin 삼키지 않게)
  wav="$WORK/${name}.wav"
  ffmpeg -nostdin -y -i "$src" -vn -ar 16000 -ac 1 "$wav" >/dev/null 2>&1 </dev/null
  if [ ! -f "$wav" ]; then
    echo "[$chapter] ERROR: 오디오 추출 실패" | tee -a "$LOG"
    continue
  fi

  # 전사 (--condition-on-previous-text False: whisper 반복 루프 전파 차단)
  mlx_whisper "$wav" --model "$MODEL" --language ko \
    --condition-on-previous-text False --compression-ratio-threshold 2.0 \
    --output-dir "$TXT" --output-name "$name" --output-format txt >/dev/null 2>&1 </dev/null

  if [ -f "$out" ]; then
    chars=$(wc -m < "$out" | tr -d ' ')
    # 루프 재검사 (유니크 비율)
    tl=$(wc -l < "$out" | tr -d ' '); ul=$(sort -u "$out" | wc -l | tr -d ' ')
    pct=100; [ "$tl" -gt 0 ] && pct=$((ul*100/tl))
    if [ "$tl" -gt 50 ] && [ "$pct" -lt 35 ]; then
      echo "[$chapter] ⚠️ LOOP 잔존(유니크 ${pct}%) → temperature fallback 재시도" | tee -a "$LOG"
      mlx_whisper "$wav" --model "$MODEL" --language ko \
        --condition-on-previous-text False --compression-ratio-threshold 1.8 \
        --temperature 0.0 --logprob-threshold -1.0 --no-speech-threshold 0.4 \
        --output-dir "$TXT" --output-name "$name" --output-format txt >/dev/null 2>&1 </dev/null
      tl=$(wc -l < "$out" | tr -d ' '); ul=$(sort -u "$out" | wc -l | tr -d ' ')
      pct=100; [ "$tl" -gt 0 ] && pct=$((ul*100/tl))
    fi
    echo "[$chapter] DONE ($chars chars, 유니크 ${pct}%): $slug  @ $(date '+%H:%M:%S')" | tee -a "$LOG"
  else
    echo "[$chapter] ERROR: 전사 산출 없음" | tee -a "$LOG"
  fi

  # 임시파일 정리 (wav만; R2 mp4는 남겨둠)
  rm -f "$wav"
done 3< <(tail -n +2 "$MAP")

echo "=== 전사 완료 $(date '+%H:%M:%S') ===" | tee -a "$LOG"
echo "txt 파일 수: $(ls "$TXT"/*.txt 2>/dev/null | wc -l | tr -d ' ')" | tee -a "$LOG"
